"""Phân hệ Quản trị Vòng đời Học kỳ (Term Lifecycle) và cấu hình 5 mốc M1–M5.

Quy tắc:
- Chỉ Thư ký khoa mới có thẩm quyền tạo đợt, kích hoạt đợt, sửa ngày mốc và đóng học kỳ.
- Sửa ngày 5 mốc phải bảo toàn thứ tự thời gian nghiêm ngặt: M1 < M2 < M3 < M4 < M5.
- Đóng học kỳ chuyển đề tài `da_duyet` của đợt sang `luu_tru` (vẫn nằm trong kho so sánh trùng 3 học kỳ
  theo [Điều 2, Khoản 1]), hủy đề tài `cho_duyet`, và tính lại `giang_vien.so_sv_hien_tai` thực tế
  theo [Điều 3, Khoản 3] để giải phóng chỉ tiêu hướng dẫn cho học kỳ mới.
"""
import random
import sqlite3
import time
from datetime import datetime, timezone

from . import db


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ymd(s: str):
    return datetime.strptime(s.strip(), "%Y-%m-%d").date()


def lay_danh_sach_dot(db_path: str | None = None) -> list[dict]:
    """Liệt kê tất cả các đợt đồ án kèm thống kê số đề tài hoạt động / lưu trữ."""
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            """
            SELECT d.ma_dot, d.ten_dot, d.ngay_bat_dau, d.ngay_ket_thuc,
                   d.trang_thai, d.la_dot_hien_tai, d.ngay_tao, d.ngay_dong,
                   (SELECT COUNT(*) FROM de_tai dt WHERE dt.dot = d.ma_dot AND dt.trang_thai IN ('da_duyet', 'cho_duyet')) AS so_hoat_dong,
                   (SELECT COUNT(*) FROM de_tai dt WHERE dt.dot = d.ma_dot AND dt.trang_thai = 'luu_tru') AS so_luu_tru
            FROM dot_do_an d
            ORDER BY d.la_dot_hien_tai DESC, d.ngay_tao DESC, d.ma_dot DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def tao_dot_moi(
    ma_dot: str,
    ten_dot: str,
    ngay_bat_dau: str,
    ngay_ket_thuc: str,
    dat_lam_hien_tai: bool,
    nguoi_thuc_hien: str,
    db_path: str | None = None,
) -> dict:
    """Tạo đợt đồ án mới và tùy chọn đặt làm đợt hiện tại."""
    code = ma_dot.strip().upper()
    try:
        d_start = _parse_ymd(ngay_bat_dau)
        d_end = _parse_ymd(ngay_ket_thuc)
    except ValueError as exc:
        raise db.LoiNghiepVu(422, "NGAY_KHONG_HOP_LE", "Ngày bắt đầu/kết thúc phải theo định dạng YYYY-MM-DD.") from exc
    if d_start >= d_end:
        raise db.LoiNghiepVu(422, "KHOANG_NGAY_KHONG_HOP_LE", "Ngày kết thúc phải lớn hơn ngày bắt đầu học kỳ.")

    ngay_tao = _now_iso()
    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                ton_tai = conn.execute("SELECT 1 FROM dot_do_an WHERE ma_dot = ?", (code,)).fetchone()
                if ton_tai:
                    raise db.LoiNghiepVu(409, "DOT_DA_TON_TAI", f"Đợt đồ án '{code}' đã tồn tại.")

                if dat_lam_hien_tai:
                    conn.execute("UPDATE dot_do_an SET la_dot_hien_tai = 0 WHERE la_dot_hien_tai = 1")

                conn.execute(
                    "INSERT INTO dot_do_an (ma_dot, ten_dot, ngay_bat_dau, ngay_ket_thuc, trang_thai, la_dot_hien_tai, ngay_tao) "
                    "VALUES (?, ?, ?, ?, 'dang_mo', ?, ?)",
                    (code, ten_dot.strip(), ngay_bat_dau.strip(), ngay_ket_thuc.strip(), 1 if dat_lam_hien_tai else 0, ngay_tao),
                )
                db.ghi_nhat_ky(
                    nguoi_thuc_hien,
                    "tao_dot_do_an",
                    code,
                    {"ten_dot": ten_dot.strip(), "dat_lam_hien_tai": dat_lam_hien_tai},
                    conn=conn,
                )
                sau = dict(conn.execute("SELECT * FROM dot_do_an WHERE ma_dot = ?", (code,)).fetchone())
                conn.execute("COMMIT")
                return sau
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


def dat_dot_hien_tai(ma_dot: str, nguoi_thuc_hien: str, db_path: str | None = None) -> dict:
    """Chuyển đợt hiện tại sang một đợt đang mở."""
    code = ma_dot.strip().upper()
    with db.ket_noi(db_path) as conn:
        row = conn.execute("SELECT * FROM dot_do_an WHERE ma_dot = ?", (code,)).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_DOT", f"Không tìm thấy đợt đồ án '{code}'.")
        if row["trang_thai"] != "dang_mo":
            raise db.LoiNghiepVu(409, "DOT_DA_DONG", f"Đợt '{code}' đã đóng lưu trữ, không thể đặt làm đợt hiện tại.")
        conn.execute("UPDATE dot_do_an SET la_dot_hien_tai = 0 WHERE la_dot_hien_tai = 1")
        conn.execute("UPDATE dot_do_an SET la_dot_hien_tai = 1 WHERE ma_dot = ?", (code,))
        db.ghi_nhat_ky(nguoi_thuc_hien, "kich_hoat_dot", code, {}, conn=conn)
        sau = dict(conn.execute("SELECT * FROM dot_do_an WHERE ma_dot = ?", (code,)).fetchone())
    return sau


def cap_nhat_moc_tien_do(
    ma_moc: str,
    han_nop: str,
    ten_moc: str | None = None,
    mo_ta: str | None = None,
    nguoi_thuc_hien: str = "thuky",
    db_path: str | None = None,
) -> dict:
    """Cập nhật ngày hạn / thông tin mốc M1–M5, cưỡng chế thứ tự thời gian nghiêm ngặt M1 < ... < M5."""
    code = ma_moc.strip().upper()
    try:
        ngay_moi = _parse_ymd(han_nop)
    except ValueError as exc:
        raise db.LoiNghiepVu(422, "NGAY_KHONG_HOP_LE", "Hạn nộp phải theo định dạng YYYY-MM-DD.") from exc

    with db.ket_noi(db_path) as conn:
        all_rows = conn.execute("SELECT ma_moc, ten_moc, han_nop, mo_ta, thu_tu FROM moc_tien_do ORDER BY thu_tu ASC").fetchall()
        cur = next((r for r in all_rows if r["ma_moc"] == code), None)
        if not cur:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_MOC", f"Không tìm thấy mốc tiến độ '{code}'.")

        for r in all_rows:
            if r["thu_tu"] < cur["thu_tu"] and ngay_moi <= _parse_ymd(r["han_nop"]):
                raise db.LoiNghiepVu(
                    422,
                    "THU_TU_MOC_KHONG_HOP_LE",
                    f"Hạn mốc {code} ({han_nop}) phải lớn hơn hạn mốc trước {r['ma_moc']} ({r['han_nop']}).",
                )
            if r["thu_tu"] > cur["thu_tu"] and ngay_moi >= _parse_ymd(r["han_nop"]):
                raise db.LoiNghiepVu(
                    422,
                    "THU_TU_MOC_KHONG_HOP_LE",
                    f"Hạn mốc {code} ({han_nop}) phải nhỏ hơn hạn mốc sau {r['ma_moc']} ({r['han_nop']}).",
                )

        ten_luu = ten_moc.strip() if ten_moc and ten_moc.strip() else cur["ten_moc"]
        mo_ta_luu = mo_ta.strip() if mo_ta is not None else cur["mo_ta"]
        conn.execute(
            "UPDATE moc_tien_do SET han_nop = ?, ten_moc = ?, mo_ta = ? WHERE ma_moc = ?",
            (han_nop.strip(), ten_luu, mo_ta_luu, code),
        )
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "cap_nhat_moc_tien_do",
            code,
            {"han_cu": cur["han_nop"], "han_moi": han_nop.strip(), "ten_moc": ten_luu},
            conn=conn,
        )
        sau = dict(conn.execute("SELECT * FROM moc_tien_do WHERE ma_moc = ?", (code,)).fetchone())
    return sau


def dong_hoc_ky_luu_tru(
    ma_dot: str,
    nguoi_thuc_hien: str,
    ghi_chu: str = "",
    db_path: str | None = None,
) -> dict:
    """Đóng học kỳ nguyên tử: chuyển da_duyet -> luu_tru, cho_duyet -> tu_choi và đồng bộ lại slot GVHD."""
    code = ma_dot.strip().upper()
    ngay_dong = _now_iso()

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                dot_row = conn.execute("SELECT * FROM dot_do_an WHERE ma_dot = ?", (code,)).fetchone()
                if not dot_row:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_DOT", f"Không tìm thấy đợt đồ án '{code}'.")
                if dot_row["trang_thai"] == "da_dong":
                    raise db.LoiNghiepVu(409, "DOT_DA_DONG", f"Đợt đồ án '{code}' đã được đóng trước đó.")

                cur_lt = conn.execute(
                    "UPDATE de_tai SET trang_thai = 'luu_tru' WHERE dot = ? AND trang_thai = 'da_duyet'",
                    (code,),
                )
                so_luu_tru = cur_lt.rowcount

                cur_huy = conn.execute(
                    "UPDATE de_tai SET trang_thai = 'tu_choi' WHERE dot = ? AND trang_thai = 'cho_duyet'",
                    (code,),
                )
                so_huy_cho = cur_huy.rowcount

                # Đồng bộ lại toàn bộ chỉ tiêu hướng dẫn thực tế (Điều 3 Khoản 3: lưu trữ không tính vào hạn mức)
                conn.execute(
                    """
                    UPDATE giang_vien
                    SET so_sv_hien_tai = (
                        SELECT COUNT(*) FROM de_tai
                        WHERE de_tai.ma_gv = giang_vien.ma_gv
                          AND de_tai.trang_thai IN ('da_duyet', 'cho_duyet')
                    )
                    """
                )

                conn.execute(
                    "UPDATE dot_do_an SET trang_thai = 'da_dong', la_dot_hien_tai = 0, ngay_dong = ? WHERE ma_dot = ?",
                    (ngay_dong, code),
                )

                # Tự kích hoạt một đợt khác đang mở (nếu có) làm đợt hiện tại
                dot_mo = conn.execute(
                    "SELECT ma_dot FROM dot_do_an WHERE trang_thai = 'dang_mo' ORDER BY ngay_tao DESC LIMIT 1"
                ).fetchone()
                if dot_mo:
                    conn.execute("UPDATE dot_do_an SET la_dot_hien_tai = 1 WHERE ma_dot = ?", (dot_mo["ma_dot"],))

                db.ghi_nhat_ky(
                    nguoi_thuc_hien,
                    "dong_hoc_ky",
                    code,
                    {"so_luu_tru": so_luu_tru, "so_huy_cho_duyet": so_huy_cho, "ghi_chu": (ghi_chu or "").strip()},
                    conn=conn,
                )
                conn.execute("COMMIT")
                return {
                    "ma_dot": code,
                    "trang_thai": "da_dong",
                    "ngay_dong": ngay_dong,
                    "so_de_tai_luu_tru": so_luu_tru,
                    "so_cho_duyet_da_huy": so_huy_cho,
                    "dot_hien_tai_moi": dot_mo["ma_dot"] if dot_mo else "",
                }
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
