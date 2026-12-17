"""Phân hệ Ngân hàng Đề tài gợi ý của Giảng viên (Topic Bank).

Quy tắc:
- Giảng viên đăng đề tài gợi ý với 1–5 suất, có thể đóng/mở đề tài của mình.
- Khi Sinh viên bấm 'Chọn đăng ký', hệ thống chạy ĐẦY ĐỦ:
  1) Kiểm tra Điều 1 (>= 85% tín chỉ, không bị kỷ luật) và chưa có đề tài hoạt động.
  2) Kiểm tra tương đồng ngữ nghĩa chống trùng đề tài (Điều 2).
  3) Giao dịch nguyên tử `BEGIN IMMEDIATE` khóa đồng thời suất đề tài gợi ý (`da_nhan_suat < so_suat`)
     và hạn mức GVHD (`so_sv_hien_tai < han_muc`), tự gán `xac_nhan_gv = 'da_nhan'`.
"""
import random
import sqlite3
import time
from datetime import datetime, timezone

from . import db, trung_de_tai


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lay_danh_sach_goi_y(
    nganh: str | None = None,
    trang_thai: str | None = None,
    q: str | None = None,
    db_path: str | None = None,
) -> list[dict]:
    dieu_kien = []
    tham_so: list = []
    if nganh:
        dieu_kien.append("gy.nganh = ?")
        tham_so.append(nganh.strip().upper())
    if trang_thai:
        dieu_kien.append("gy.trang_thai = ?")
        tham_so.append(trang_thai.strip())
    if q and q.strip():
        like = f"%{q.strip()}%"
        dieu_kien.append("(gy.ma_goi_y LIKE ? OR gy.ten_de_tai LIKE ? OR gy.tu_khoa LIKE ? OR gy.ma_gv LIKE ?)")
        tham_so.extend([like, like, like, like])
    where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""

    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT gy.*, gv.ho_ten AS ten_gv, gv.hoc_vi, gv.han_muc AS gv_han_muc, gv.so_sv_hien_tai AS gv_so_sv_hien_tai
            FROM de_tai_goi_y gy
            JOIN giang_vien gv ON gv.ma_gv = gy.ma_gv
            {where_sql}
            ORDER BY CASE gy.trang_thai WHEN 'mo' THEN 0 WHEN 'da_du' THEN 1 ELSE 2 END, gy.id DESC
            LIMIT 200
            """,
            tuple(tham_so),
        ).fetchall()
    return [dict(r) for r in rows]


def tao_de_tai_goi_y(
    ten_de_tai: str,
    tom_tat: str,
    tu_khoa: str,
    nganh: str,
    yeu_cau_ky_nang: str,
    ma_gv: str,
    so_suat: int,
    nguoi_tao: str,
    db_path: str | None = None,
) -> dict:
    gv_code = ma_gv.strip().upper()
    if not (1 <= so_suat <= 5):
        raise db.LoiNghiepVu(422, "SO_SUAT_KHONG_HOP_LE", "Số suất cho mỗi đề tài gợi ý phải từ 1 đến 5.")

    ngay_tao = _now_iso()
    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                gv = conn.execute("SELECT ma_gv FROM giang_vien WHERE ma_gv = ?", (gv_code,)).fetchone()
                if not gv:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên {gv_code}.")

                so_tiep = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM de_tai_goi_y").fetchone()[0]
                ma_gy = f"GY{so_tiep:03d}"
                while conn.execute("SELECT 1 FROM de_tai_goi_y WHERE ma_goi_y = ?", (ma_gy,)).fetchone():
                    so_tiep += 1
                    ma_gy = f"GY{so_tiep:03d}"

                dot_ht = db.lay_dot_hien_tai(conn=conn)
                conn.execute(
                    "INSERT INTO de_tai_goi_y "
                    "(ma_goi_y, ten_de_tai, tom_tat, tu_khoa, nganh, yeu_cau_ky_nang, ma_gv, so_suat, da_nhan_suat, trang_thai, dot, ngay_tao) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'mo', ?, ?)",
                    (
                        ma_gy,
                        ten_de_tai.strip(),
                        tom_tat.strip(),
                        tu_khoa.strip(),
                        nganh.strip().upper(),
                        yeu_cau_ky_nang.strip(),
                        gv_code,
                        so_suat,
                        dot_ht,
                        ngay_tao,
                    ),
                )
                db.ghi_nhat_ky(
                    nguoi_tao,
                    "tao_de_tai_goi_y",
                    ma_gy,
                    {"ma_gv": gv_code, "nganh": nganh.strip().upper(), "so_suat": so_suat},
                    conn=conn,
                )
                sau = dict(conn.execute("SELECT * FROM de_tai_goi_y WHERE ma_goi_y = ?", (ma_gy,)).fetchone())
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


def cap_nhat_trang_thai_goi_y(
    ma_goi_y: str,
    trang_thai: str,
    nguoi_thuc_hien: str,
    ma_gv_kiem_tra: str | None = None,
    db_path: str | None = None,
) -> dict:
    code = ma_goi_y.strip().upper()
    if trang_thai not in ("mo", "dong"):
        raise db.LoiNghiepVu(422, "TRANG_THAI_KHONG_HOP_LE", "Chỉ hỗ trợ chuyển trạng thái 'mo' hoặc 'dong'.")

    with db.ket_noi(db_path) as conn:
        row = conn.execute("SELECT * FROM de_tai_goi_y WHERE ma_goi_y = ?", (code,)).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GOI_Y", f"Không tìm thấy đề tài gợi ý '{code}'.")
        if ma_gv_kiem_tra and row["ma_gv"] != ma_gv_kiem_tra:
            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Giảng viên chỉ được cập nhật đề tài gợi ý do mình đăng.")
        if trang_thai == "mo" and row["da_nhan_suat"] >= row["so_suat"]:
            raise db.LoiNghiepVu(409, "HET_SUAT_DE_TAI_GOI_Y", "Đề tài gợi ý đã đủ suất, không thể mở lại.")

        conn.execute("UPDATE de_tai_goi_y SET trang_thai = ? WHERE ma_goi_y = ?", (trang_thai, code))
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "cap_nhat_de_tai_goi_y",
            code,
            {"trang_thai_moi": trang_thai},
            conn=conn,
        )
        sau = dict(conn.execute("SELECT * FROM de_tai_goi_y WHERE ma_goi_y = ?", (code,)).fetchone())
    return sau


def chon_dang_ky_goi_y(
    ma_goi_y: str,
    ma_sv: str,
    ho_ten_sv: str,
    nguoi_thuc_hien: str,
    db_path: str | None = None,
) -> dict:
    """Sinh viên chọn đăng ký từ Ngân hàng đề tài gợi ý qua đúng luồng kiểm tra Điều 1, chống trùng và khóa nguyên tử."""
    code = ma_goi_y.strip().upper()

    with db.ket_noi(db_path) as conn:
        gy_pre = conn.execute("SELECT * FROM de_tai_goi_y WHERE ma_goi_y = ?", (code,)).fetchone()
        if not gy_pre:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GOI_Y", f"Không tìm thấy đề tài gợi ý '{code}'.")
        if gy_pre["trang_thai"] != "mo" or gy_pre["da_nhan_suat"] >= gy_pre["so_suat"]:
            raise db.LoiNghiepVu(409, "HET_SUAT_DE_TAI_GOI_Y", f"Đề tài gợi ý '{code}' đã hết suất hoặc đang đóng.")
        db.kiem_tra_dieu_kien_sv(conn, ma_sv)
        sv_ton_tai = conn.execute(
            "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (ma_sv,),
        ).fetchone()
        if sv_ton_tai:
            raise db.LoiNghiepVu(
                409,
                "SV_DA_DANG_KY",
                f"Sinh viên {ma_sv} đã có đề tài đang hoạt động ({sv_ton_tai['ma_de_tai']}).",
            )

    kho = db.lay_danh_sach_de_tai_de_so_sanh(db_path)
    kq_trung = trung_de_tai.kiem_tra_tuong_dong(
        gy_pre["ten_de_tai"], gy_pre["tom_tat"], kho, tu_khoa=gy_pre["tu_khoa"], top_k=5
    )
    if kq_trung["muc_do"] == "chan":
        raise db.LoiNghiepVu(409, "TRUNG_DE_TAI", kq_trung["thong_bao"], kq_trung)

    trang_thai_dt = "cho_duyet" if kq_trung["muc_do"] == "canh_bao" else "da_duyet"
    ma_trung = kq_trung["ket_qua_gan_nhat"][0]["ma_de_tai"] if kq_trung["ket_qua_gan_nhat"] else ""
    ly_do_cb = kq_trung["thong_bao"] if trang_thai_dt == "cho_duyet" else ""
    ngay_hom_nay = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                db.kiem_tra_dieu_kien_sv(conn, ma_sv)
                sv_ton_tai = conn.execute(
                    "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
                    (ma_sv,),
                ).fetchone()
                if sv_ton_tai:
                    raise db.LoiNghiepVu(409, "SV_DA_DANG_KY", f"Sinh viên {ma_sv} đã có đề tài hoạt động.")

                cur_gy = conn.execute(
                    "UPDATE de_tai_goi_y "
                    "SET da_nhan_suat = da_nhan_suat + 1, "
                    "    trang_thai = CASE WHEN da_nhan_suat + 1 >= so_suat THEN 'da_du' ELSE 'mo' END "
                    "WHERE ma_goi_y = ? AND trang_thai = 'mo' AND da_nhan_suat < so_suat",
                    (code,),
                )
                if cur_gy.rowcount != 1:
                    raise db.LoiNghiepVu(409, "HET_SUAT_DE_TAI_GOI_Y", f"Đề tài gợi ý '{code}' vừa hết suất.")

                gv_row = conn.execute("SELECT han_muc, so_sv_hien_tai FROM giang_vien WHERE ma_gv = ?", (gy_pre["ma_gv"],)).fetchone()
                cur_gv = conn.execute(
                    "UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 "
                    "WHERE ma_gv = ? AND so_sv_hien_tai < han_muc",
                    (gy_pre["ma_gv"],),
                )
                if cur_gv.rowcount != 1:
                    raise db.LoiNghiepVu(
                        409,
                        "VUOT_HAN_MUC_GVHD",
                        f"Giảng viên {gy_pre['ma_gv']} đã đạt hạn mức tối đa ({gv_row['han_muc']} sinh viên).",
                    )

                so_tiep = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM de_tai").fetchone()[0]
                ma_de_tai = f"DT{so_tiep:04d}"
                while conn.execute("SELECT 1 FROM de_tai WHERE ma_de_tai = ?", (ma_de_tai,)).fetchone():
                    so_tiep += 1
                    ma_de_tai = f"DT{so_tiep:04d}"

                dot_ht = db.lay_dot_hien_tai(conn=conn)
                conn.execute(
                    "INSERT INTO de_tai "
                    "(ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, "
                    " diem_trung_max, de_tai_trung_ma, ly_do_canh_bao, ngay_dang_ky, dot, xac_nhan_gv, ghi_chu_gv) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'da_nhan', ?)",
                    (
                        ma_de_tai,
                        gy_pre["ten_de_tai"],
                        gy_pre["tom_tat"],
                        gy_pre["tu_khoa"],
                        gy_pre["nganh"],
                        ma_sv,
                        ho_ten_sv,
                        gy_pre["ma_gv"],
                        trang_thai_dt,
                        round(float(kq_trung["diem_cao_nhat"]), 4),
                        ma_trung,
                        ly_do_cb,
                        ngay_hom_nay,
                        dot_ht,
                        f"Chọn từ Ngân hàng đề tài gợi ý {code}",
                    ),
                )

                ds_moc = conn.execute("SELECT ma_moc FROM moc_tien_do").fetchall()
                for m in ds_moc:
                    tt_m = "da_nop" if m["ma_moc"] == "M1" and trang_thai_dt == "da_duyet" else "chua_nop"
                    ngay_m = ngay_hom_nay if tt_m == "da_nop" else ""
                    conn.execute(
                        "INSERT OR IGNORE INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (ma_sv, ma_de_tai, m["ma_moc"], tt_m, ngay_m, f"Khởi tạo từ đề tài gợi ý {code}"),
                    )

                gy_sau = dict(conn.execute("SELECT * FROM de_tai_goi_y WHERE ma_goi_y = ?", (code,)).fetchone())
                gv_sau = conn.execute("SELECT so_sv_hien_tai, han_muc FROM giang_vien WHERE ma_gv = ?", (gy_pre["ma_gv"],)).fetchone()
                db.ghi_nhat_ky(
                    nguoi_thuc_hien,
                    "chon_de_tai_goi_y",
                    ma_de_tai,
                    {"ma_goi_y": code, "ma_sv": ma_sv, "ma_gv": gy_pre["ma_gv"], "trang_thai": trang_thai_dt},
                    conn=conn,
                )
                conn.execute("COMMIT")
                return {
                    "ma_de_tai": ma_de_tai,
                    "ma_goi_y": code,
                    "ten_de_tai": gy_pre["ten_de_tai"],
                    "ma_sv": ma_sv,
                    "ma_gv": gy_pre["ma_gv"],
                    "trang_thai": trang_thai_dt,
                    "xac_nhan_gv": "da_nhan",
                    "goi_y_da_nhan_suat": gy_sau["da_nhan_suat"],
                    "goi_y_so_suat": gy_sau["so_suat"],
                    "goi_y_trang_thai": gy_sau["trang_thai"],
                    "gv_so_sv_hien_tai": gv_sau["so_sv_hien_tai"],
                    "gv_han_muc": gv_sau["han_muc"],
                    "kiem_tra_trung": kq_trung,
                }
            except Exception:
                conn.execute("ROLLBACK")
                raise
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and lan < 29:
                time.sleep(random.uniform(0.005, 0.03))
                continue
            raise
        except sqlite3.IntegrityError as exc:
            msg = str(exc)
            if "VUOT_HAN_MUC_GVHD" in msg or "so_sv_hien_tai" in msg:
                raise db.LoiNghiepVu(409, "VUOT_HAN_MUC_GVHD", f"Giảng viên {gy_pre['ma_gv']} đã đạt hạn mức tối đa.") from exc
            if "uq_de_tai_sv_hoat_dong" in msg:
                raise db.LoiNghiepVu(409, "SV_DA_DANG_KY", f"Sinh viên {ma_sv} đã có đề tài hoạt động.") from exc
            raise
        finally:
            conn.close()

    raise db.LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")
