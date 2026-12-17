"""Phân hệ Khiếu nại & Bộ đếm SLA 48 giờ làm việc theo [Điều 10, Khoản 2]."""
import random
import sqlite3
import time
from datetime import datetime, timedelta, timezone

from . import db

LOAI_KHIEU_NAI_HOP_LE = ("trung_de_tai", "gia_han", "danh_gia_moc", "hoi_dong", "khac")


def _parse_iso(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _format_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tinh_han_sla_48h(bat_dau: datetime) -> datetime:
    """Cộng đúng 48 giờ làm việc (Thứ 2 – Thứ 6, loại trừ Thứ 7 và Chủ nhật)."""
    cur = bat_dau.astimezone(timezone.utc)
    gio_da_cong = 0
    while gio_da_cong < 48:
        cur = cur + timedelta(hours=1)
        if cur.weekday() < 5:
            gio_da_cong += 1
    return cur


def bo_sung_trang_thai_sla(item: dict, now_dt: datetime | None = None) -> dict:
    """Bổ sung động số giờ còn lại và cờ quá hạn SLA 48h làm việc."""
    hien_tai = (now_dt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    han_dt = _parse_iso(item["han_phan_hoi"])
    dang_mo = item["trang_thai"] in ("moi_tiep_nhan", "dang_xu_ly")
    con_lai_gio = round((han_dt - hien_tai).total_seconds() / 3600.0, 1)
    ket_qua = dict(item)
    ket_qua["con_lai_gio"] = con_lai_gio if dang_mo else 0.0
    ket_qua["qua_han_sla"] = bool(dang_mo and hien_tai > han_dt)
    return ket_qua


def tao_khieu_nai(
    nguoi_gui: str,
    vai_tro_gui: str,
    loai_khieu_nai: str,
    doi_tuong: str,
    tieu_de: str,
    noi_dung: str,
    thoi_diem_tao: datetime | None = None,
    db_path: str | None = None,
) -> dict:
    """Sinh viên hoặc Giảng viên gửi khiếu nại chính thức với hạn SLA 48h làm việc."""
    if vai_tro_gui not in ("sinh_vien", "giang_vien"):
        raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Sinh viên hoặc Giảng viên mới gửi đơn khiếu nại.")
    if loai_khieu_nai not in LOAI_KHIEU_NAI_HOP_LE:
        raise db.LoiNghiepVu(422, "LOAI_KHIEU_NAI_KHONG_HOP_LE", "Loại khiếu nại không hợp lệ.")

    bat_dau = (thoi_diem_tao or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ngay_tao = _format_iso(bat_dau)
    han_phan_hoi = _format_iso(tinh_han_sla_48h(bat_dau))

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                so_tiep = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM khieu_nai").fetchone()[0]
                ma_kn = f"KN{so_tiep:04d}"
                while conn.execute("SELECT 1 FROM khieu_nai WHERE ma_khieu_nai = ?", (ma_kn,)).fetchone():
                    so_tiep += 1
                    ma_kn = f"KN{so_tiep:04d}"

                conn.execute(
                    "INSERT INTO khieu_nai "
                    "(ma_khieu_nai, nguoi_gui, vai_tro_gui, loai_khieu_nai, doi_tuong, tieu_de, noi_dung, trang_thai, han_phan_hoi, ngay_tao) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, 'moi_tiep_nhan', ?, ?)",
                    (ma_kn, nguoi_gui, vai_tro_gui, loai_khieu_nai, doi_tuong.strip(), tieu_de.strip(), noi_dung.strip(), han_phan_hoi, ngay_tao),
                )
                db.ghi_nhat_ky(
                    nguoi_gui,
                    "tao_khieu_nai",
                    ma_kn,
                    {"loai": loai_khieu_nai, "doi_tuong": doi_tuong.strip(), "han_phan_hoi": han_phan_hoi},
                    conn=conn,
                )
                row = dict(conn.execute("SELECT * FROM khieu_nai WHERE ma_khieu_nai = ?", (ma_kn,)).fetchone())
                conn.execute("COMMIT")
                return bo_sung_trang_thai_sla(row, now_dt=bat_dau)
            except Exception:
                conn.execute("ROLLBACK")
                raise
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and lan < 29:
                time.sleep(random.uniform(0.005, 0.03))
                continue
            raise
        finally:
            conn.close()

    raise db.LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")


def lay_danh_sach_khieu_nai(
    user: dict,
    trang_thai: str | None = None,
    now_dt: datetime | None = None,
    db_path: str | None = None,
) -> list[dict]:
    """Liệt kê khiếu nại theo phạm vi vai trò và sắp xếp ưu tiên ca quá hạn SLA / đang mở."""
    dieu_kien = []
    tham_so: list = []
    if user["vai_tro"] in ("sinh_vien", "giang_vien"):
        dieu_kien.append("nguoi_gui = ?")
        tham_so.append(user["ma_lien_ket"])
    if trang_thai:
        dieu_kien.append("trang_thai = ?")
        tham_so.append(trang_thai)
    where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""

    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM khieu_nai {where_sql} ORDER BY id DESC LIMIT 200",
            tuple(tham_so),
        ).fetchall()

    ds = [bo_sung_trang_thai_sla(dict(r), now_dt=now_dt) for r in rows]
    ds.sort(key=lambda x: (not x["qua_han_sla"], x["trang_thai"] not in ("moi_tiep_nhan", "dang_xu_ly"), -x["id"]))
    return ds


def xu_ly_khieu_nai(
    ma_khieu_nai: str,
    trang_thai_moi: str,
    phan_hoi: str,
    nguoi_xu_ly: str,
    db_path: str | None = None,
) -> dict:
    """Thư ký khoa hoặc Chủ tịch HĐ tiếp nhận / giải quyết khiếu nại kèm phản hồi chính thức."""
    code = ma_khieu_nai.strip().upper()
    if trang_thai_moi not in ("dang_xu_ly", "da_giai_quyet", "tu_choi"):
        raise db.LoiNghiepVu(422, "TRANG_THAI_KHONG_HOP_LE", "Trạng thái xử lý không hợp lệ.")
    ph_sach = (phan_hoi or "").strip()
    if len(ph_sach) < 5:
        raise db.LoiNghiepVu(422, "THIEU_PHAN_HOI", "Phải nhập nội dung phản hồi rõ ràng tối thiểu 5 ký tự ([Điều 10, Khoản 2]).")

    ngay_xl = _format_iso(datetime.now(timezone.utc))
    with db.ket_noi(db_path) as conn:
        row = conn.execute("SELECT * FROM khieu_nai WHERE ma_khieu_nai = ?", (code,)).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_KHIEU_NAI", f"Không tìm thấy khiếu nại '{code}'.")
        if row["trang_thai"] in ("da_giai_quyet", "tu_choi"):
            raise db.LoiNghiepVu(409, "DA_XU_LY", f"Khiếu nại '{code}' đã kết thúc ở trạng thái '{row['trang_thai']}'.")

        conn.execute(
            "UPDATE khieu_nai SET trang_thai = ?, phan_hoi = ?, nguoi_xu_ly = ?, ngay_xu_ly = ? WHERE ma_khieu_nai = ?",
            (trang_thai_moi, ph_sach, nguoi_xu_ly, ngay_xl, code),
        )
        db.ghi_nhat_ky(
            nguoi_xu_ly,
            "xu_ly_khieu_nai",
            code,
            {"trang_thai_moi": trang_thai_moi, "phan_hoi": ph_sach},
            conn=conn,
        )
        sau = dict(conn.execute("SELECT * FROM khieu_nai WHERE ma_khieu_nai = ?", (code,)).fetchone())
    return bo_sung_trang_thai_sla(sau)
