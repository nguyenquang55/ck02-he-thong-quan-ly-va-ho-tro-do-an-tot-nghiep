"""Tự động hóa nhắc mốc chạy lại an toàn, phát hiện nộp trễ và hàng đợi gia hạn (F4 — Buổi 9)."""
import csv
import sqlite3
import uuid
from datetime import datetime

from . import config, db as csdl
from .dang_ky import LoiNghiepVu


def danh_sach_nop_tre(db: sqlite3.Connection) -> list[dict]:
    """Trả về các lượt nộp bài hợp lệ (thuộc SV có đề tài) nhưng ngày nộp sau hạn mốc."""
    rows = db.execute(
        """
        SELECT DISTINCT n.ma_sv, UPPER(TRIM(n.ma_moc)) AS ma_moc, m.ten_moc,
               m.han_nop, TRIM(n.ngay_nop) AS ngay_nop, n.tep_bao_cao
          FROM nop_bai n
          JOIN de_tai d ON d.ma_sv = n.ma_sv AND d.trang_thai != 'da_huy'
          JOIN moc_nop m ON m.ma_moc = UPPER(TRIM(n.ma_moc))
         WHERE TRIM(COALESCE(n.ngay_nop, '')) <> ''
           AND TRIM(n.ngay_nop) > m.han_nop
         ORDER BY ma_moc, n.ma_sv
        """
    ).fetchall()
    return [dict(r) for r in rows]


def chay_nhac_moc(db: sqlite3.Connection, ngay_kiem_tra: str | None = None) -> dict:
    """Chạy nhắc mốc idempotent: khóa UNIQUE(ma_sv, ma_moc, loai_nhac) + INSERT OR IGNORE."""
    ngay = ngay_kiem_tra or datetime.now().strftime("%Y-%m-%d")
    dt_ngay = datetime.strptime(ngay, "%Y-%m-%d")
    cac_moc = db.execute("SELECT ma_moc, ten_moc, han_nop FROM moc_nop ORDER BY han_nop").fetchall()

    tong_can_nhac = 0
    gui_moi = 0
    chi_tiet = []

    for moc in cac_moc:
        dt_han = datetime.strptime(moc["han_nop"], "%Y-%m-%d")
        if dt_ngay > dt_han:
            loai_nhac = "qua_han"
        elif (dt_han - dt_ngay).days <= 3:
            loai_nhac = "sap_den_han"
        else:
            continue

        chua_nop = db.execute(
            """
            SELECT d.ma_sv, d.ma_gv
              FROM de_tai d
             WHERE d.trang_thai != 'da_huy'
               AND NOT EXISTS (
                   SELECT 1 FROM nop_bai n
                    WHERE n.ma_sv = d.ma_sv
                      AND UPPER(TRIM(n.ma_moc)) = ?
                      AND TRIM(COALESCE(n.ngay_nop, '')) <> ''
               )
               AND NOT EXISTS (
                   SELECT 1 FROM yeu_cau_gia_han g
                    WHERE g.ma_sv = d.ma_sv AND g.ma_moc = ?
                      AND g.trang_thai = 'da_duyet' AND g.han_de_xuat >= ?
               )
             ORDER BY d.ma_sv
            """,
            (moc["ma_moc"], moc["ma_moc"], ngay),
        ).fetchall()

        for sv in chua_nop:
            tong_can_nhac += 1
            noi_dung = f"[{loai_nhac}] Nhắc SV {sv['ma_sv']} mốc {moc['ma_moc']} (hạn {moc['han_nop']})"
            cur = db.execute(
                """INSERT OR IGNORE INTO nhac_moc_log(ma_sv, ma_moc, loai_nhac, ngay_chay, noi_dung)
                   VALUES (?, ?, ?, ?, ?)""",
                (sv["ma_sv"], moc["ma_moc"], loai_nhac, ngay, noi_dung),
            )
            gui_moi += cur.rowcount
            chi_tiet.append({"ma_sv": sv["ma_sv"], "ma_moc": moc["ma_moc"], "loai_nhac": loai_nhac, "moi": cur.rowcount == 1})

    ds_tre = danh_sach_nop_tre(db)
    config.OUT.mkdir(parents=True, exist_ok=True)
    with open(config.OUT / "nhac_moc.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["ma_sv", "ma_moc", "loai_nhac", "moi"])
        w.writeheader()
        w.writerows(chi_tiet)
    with open(config.OUT / "nop_tre.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["ma_sv", "ma_moc", "ten_moc", "han_nop", "ngay_nop", "tep_bao_cao"])
        w.writeheader()
        w.writerows(ds_tre)

    dong_log = f"{datetime.now():%Y-%m-%d %H:%M:%S} ngay={ngay} can_nhac={tong_can_nhac} gui_moi={gui_moi} nop_tre={len(ds_tre)}"
    with open(config.OUT / "nhat_ky_nhac_moc.txt", "a", encoding="utf-8") as f:
        f.write(dong_log + "\n")

    return {
        "ngay_kiem_tra": ngay,
        "tong_can_nhac": tong_can_nhac,
        "gui_moi": gui_moi,
        "da_gui_truoc": tong_can_nhac - gui_moi,
        "so_nop_tre": len(ds_tre),
        "nhat_ky": dong_log,
    }


def gui_gia_han(db: sqlite3.Connection, ma_sv: str, ma_moc: str, ly_do: str, han_de_xuat: str) -> dict:
    ma_moc = ma_moc.strip().upper()
    if not db.execute("SELECT 1 FROM moc_nop WHERE ma_moc = ?", (ma_moc,)).fetchone():
        raise LoiNghiepVu(404, "KHONG_CO_MOC")

    id_don = f"GH{uuid.uuid4().hex[:8].upper()}"
    db.execute(
        """INSERT INTO yeu_cau_gia_han(id, ma_sv, ma_moc, ly_do, han_de_xuat, trang_thai)
           VALUES (?, ?, ?, ?, ?, 'cho_duyet')""",
        (id_don, ma_sv, ma_moc, ly_do.strip(), han_de_xuat.strip()),
    )
    csdl.ghi_nhat_ky(db, ma_sv, "sinh_vien", "gui_gia_han", id_don, f"{ma_moc} -> {han_de_xuat}")
    return {"id": id_don, "ma_sv": ma_sv, "ma_moc": ma_moc, "han_de_xuat": han_de_xuat, "trang_thai": "cho_duyet"}


def danh_sach_gia_han(db: sqlite3.Connection, trang_thai: str | None = None) -> list[dict]:
    if trang_thai:
        rows = db.execute(
            "SELECT * FROM yeu_cau_gia_han WHERE trang_thai = ? ORDER BY tao_luc DESC",
            (trang_thai,),
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM yeu_cau_gia_han ORDER BY tao_luc DESC").fetchall()
    return [dict(r) for r in rows]


def duyet_gia_han(
    db: sqlite3.Connection,
    id_don: str,
    trang_thai: str,
    nguoi_duyet: str = "thu_ky_khoa",
    ghi_chu: str = "",
) -> dict:
    if trang_thai not in ("da_duyet", "tu_choi"):
        raise LoiNghiepVu(422, "TRANG_THAI_KHONG_HOP_LE")
    don = db.execute("SELECT * FROM yeu_cau_gia_han WHERE id = ?", (id_don,)).fetchone()
    if don is None:
        raise LoiNghiepVu(404, "KHONG_CO_DON")
    if don["trang_thai"] != "cho_duyet":
        raise LoiNghiepVu(409, "DA_XU_LY")

    now = datetime.now().isoformat(timespec="seconds")
    db.execute(
        """UPDATE yeu_cau_gia_han
              SET trang_thai = ?, nguoi_duyet = ?, ghi_chu_duyet = ?, xu_ly_luc = ?
            WHERE id = ?""",
        (trang_thai, nguoi_duyet, ghi_chu, now, id_don),
    )
    csdl.ghi_nhat_ky(db, nguoi_duyet, "thu_ky_khoa", "duyet_gia_han", id_don, f"{trang_thai}: {ghi_chu}")
    return {"ok": True, "id": id_don, "trang_thai": trang_thai, "nguoi_duyet": nguoi_duyet, "xu_ly_luc": now}
