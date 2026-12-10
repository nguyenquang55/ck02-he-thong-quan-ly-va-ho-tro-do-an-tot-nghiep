"""Nghiệp vụ đăng ký đề tài (F1 — Buổi 3, 4): ràng buộc hạn mức nguyên tử và phát hiện trùng ngữ nghĩa."""
import os
import sqlite3
import time
import uuid

from . import db as csdl
from . import trung_lap


class LoiNghiepVu(Exception):
    def __init__(self, ma: int, chi_tiet: str, du_lieu: dict | None = None):
        self.ma = ma
        self.chi_tiet = chi_tiet
        self.du_lieu = du_lieu


def danh_sach_giang_vien(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(
        """
        SELECT g.ma_gv, g.ho_ten, g.hoc_vi, g.nganh, g.linh_vuc, g.han_muc,
               COUNT(d.ma_dt) AS da_nhan,
               g.han_muc - COUNT(d.ma_dt) AS con_cho
          FROM giang_vien g
          LEFT JOIN de_tai d ON d.ma_gv = g.ma_gv AND d.trang_thai != 'da_huy'
         GROUP BY g.ma_gv
         ORDER BY g.ma_gv
        """
    ).fetchall()
    return [dict(r) for r in rows]


def danh_sach_de_tai(db: sqlite3.Connection, nganh: str | None = None) -> list[dict]:
    if nganh:
        rows = db.execute(
            "SELECT * FROM de_tai WHERE trang_thai != 'da_huy' AND nganh = ? ORDER BY ma_dt",
            (nganh,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM de_tai WHERE trang_thai != 'da_huy' ORDER BY ma_dt"
        ).fetchall()
    return [dict(r) for r in rows]


def _tao_ma_dt(db: sqlite3.Connection) -> str:
    row = db.execute(
        "SELECT COALESCE(MAX(CAST(SUBSTR(ma_dt, 3) AS INTEGER)), 0) FROM de_tai WHERE ma_dt GLOB 'DT[0-9]*'"
    ).fetchone()
    so_tiep = (row[0] or 0) + 1
    return f"DT{so_tiep:04d}"


def _dang_ky_co_khe_ho(
    db: sqlite3.Connection, ma_dt: str, ma_sv: str, ma_gv: str,
    ten_de_tai: str, tom_tat: str, tu_khoa: str, nganh: str, diem_trung: float,
) -> dict:
    """CHỈ dùng cho thí nghiệm minh họa lỗi đếm-rồi-ghi khi MO_PHONG_KHE_HO=1."""
    da_nhan = db.execute(
        "SELECT COUNT(*) FROM de_tai WHERE ma_gv = ? AND trang_thai != 'da_huy'", (ma_gv,)
    ).fetchone()[0]
    han_muc = db.execute("SELECT han_muc FROM giang_vien WHERE ma_gv = ?", (ma_gv,)).fetchone()[0]
    if da_nhan >= han_muc:
        raise LoiNghiepVu(409, "QUA_HAN_MUC")
    time.sleep(0.02)  # cửa sổ race condition cố ý
    db.execute(
        """INSERT INTO de_tai(ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai, do_tuong_dong_max)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'da_dang_ky', ?)""",
        (ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, diem_trung),
    )
    return {"ok": True, "ma_dt": ma_dt, "ma_sv": ma_sv, "ma_gv": ma_gv}


def dang_ky(
    db: sqlite3.Connection,
    ma_sv: str,
    ma_gv: str,
    ten_de_tai: str,
    tom_tat: str,
    tu_khoa: str,
    nganh: str,
) -> dict:
    ma_gv = ma_gv.strip().upper()
    gv = db.execute("SELECT ma_gv, han_muc FROM giang_vien WHERE ma_gv = ?", (ma_gv,)).fetchone()
    if gv is None:
        raise LoiNghiepVu(404, "KHONG_CO_GV")

    if db.execute("SELECT 1 FROM de_tai WHERE ma_sv = ? AND trang_thai != 'da_huy'", (ma_sv,)).fetchone():
        raise LoiNghiepVu(409, "DA_DANG_KY")

    kq_trung = trung_lap.kiem_tra_trung(db, ten_de_tai, tom_tat, tu_khoa)
    if kq_trung["muc_do"] == "chan":
        raise LoiNghiepVu(409, "DE_TAI_TRUNG", {"trung_lap": kq_trung})

    ma_dt = _tao_ma_dt(db)
    diem_trung = kq_trung["diem_cao_nhat"]

    if os.getenv("MO_PHONG_KHE_HO") == "1":
        return _dang_ky_co_khe_ho(db, f"DTK{uuid.uuid4().hex[:7].upper()}", ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, diem_trung)

    # Thử ghi nguyên tử: đếm và chèn trong cùng một câu lệnh SQL
    for lan in range(4):
        try:
            ma_dt = _tao_ma_dt(db)
            cur = db.execute(
                """
                INSERT INTO de_tai(ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai, do_tuong_dong_max)
                SELECT ?, ?, ?, ?, ?, ?, ?, 'da_dang_ky', ?
                 WHERE (SELECT COUNT(*) FROM de_tai WHERE ma_gv = ? AND trang_thai != 'da_huy')
                       < (SELECT han_muc FROM giang_vien WHERE ma_gv = ?)
                """,
                (ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, diem_trung, ma_gv, ma_gv),
            )
            break
        except sqlite3.IntegrityError as e:
            msg = str(e)
            if "uq_de_tai_sv_active" in msg or "de_tai.ma_sv" in msg:
                raise LoiNghiepVu(409, "DA_DANG_KY")
            if lan == 3:
                raise LoiNghiepVu(409, "XUNG_DOT_MA_DE_TAI")
        except sqlite3.OperationalError as e:
            if "locked" in str(e).lower() and lan < 3:
                time.sleep(0.03 * (lan + 1))
                continue
            raise

    if cur.rowcount == 0:
        raise LoiNghiepVu(409, "QUA_HAN_MUC")

    csdl.ghi_nhat_ky(
        db,
        tac_nhan=ma_sv,
        vai_tro="sinh_vien",
        hanh_dong="dang_ky_de_tai",
        doi_tuong=ma_dt,
        chi_tiet=f"ma_gv={ma_gv}; muc_trung={kq_trung['muc_do']} ({diem_trung})",
    )
    return {
        "ok": True,
        "ma_dt": ma_dt,
        "ma_sv": ma_sv,
        "ma_gv": ma_gv,
        "canh_bao_trung": kq_trung if kq_trung["muc_do"] == "canh_bao" else None,
    }


def huy_de_tai(db: sqlite3.Connection, ma_sv: str, ma_dt: str) -> dict:
    ma_dt = ma_dt.strip().upper()
    row = db.execute("SELECT ma_dt, ma_sv, ma_gv, trang_thai FROM de_tai WHERE ma_dt = ?", (ma_dt,)).fetchone()
    if row is None or row["trang_thai"] == "da_huy":
        raise LoiNghiepVu(404, "KHONG_CO_DE_TAI")
    if row["ma_sv"] != ma_sv:
        raise LoiNghiepVu(403, "KHONG_CO_QUYEN")

    db.execute("UPDATE de_tai SET trang_thai = 'da_huy' WHERE ma_dt = ?", (ma_dt,))
    csdl.ghi_nhat_ky(
        db,
        tac_nhan=ma_sv,
        vai_tro="sinh_vien",
        hanh_dong="huy_de_tai",
        doi_tuong=ma_dt,
        chi_tiet=f"Sinh viên tự hủy đề tài khỏi {row['ma_gv']}",
    )
    return {"ok": True, "ma_dt": ma_dt, "trang_thai": "da_huy"}
