"""F04 — Tự động nhắc mốc, phát hiện nộp trễ và hàng đợi duyệt xin gia hạn."""
from datetime import date, datetime, timedelta, timezone
import hashlib
from pathlib import Path
import random
import re
import sqlite3
import time

from . import config, db, kiem_tra_docx

DUOI_MINH_CHUNG_HOP_LE = (".pdf", ".png", ".jpg", ".jpeg", ".docx")
KICH_THUOC_MINH_CHUNG_MAX = 5 * 1024 * 1024
KICH_THUOC_NOP_BAI_MAX = 15 * 1024 * 1024


def _ma_an_toan(val: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", (val or "").strip()) or "tep"


def _luu_tep_an_toan(thu_muc_con: str, ten_tep_luu: str, raw_bytes: bytes) -> str:
    goc = config.lay_uploads_dir().resolve()
    dest_dir = (goc / thu_muc_con).resolve()
    if not dest_dir.is_relative_to(goc):
        raise ValueError("Đường dẫn lưu trữ không hợp lệ.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = (dest_dir / ten_tep_luu).resolve()
    if not dest_file.is_relative_to(dest_dir):
        raise ValueError("Tên tệp lưu trữ không hợp lệ.")
    dest_file.write_bytes(raw_bytes)
    return f"{thu_muc_con}/{ten_tep_luu}"


def _doc_tep_luu(rel_path: str) -> bytes:
    rel = (rel_path or "").strip()
    if not rel:
        raise db.LoiNghiepVu(404, "CHUA_CO_TEP_LUU", "Mục này chưa có tệp đính kèm được lưu trên máy chủ.")
    goc = config.lay_uploads_dir().resolve()
    target = (goc / rel).resolve()
    if not target.is_relative_to(goc) or not target.is_file():
        raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_TEP", "Không tìm thấy tệp gốc trên máy chủ lưu trữ.")
    return target.read_bytes()


def _parse_date(ngay_str: str) -> date:
    return datetime.strptime(ngay_str, "%Y-%m-%d").date()


def lay_danh_sach_moc(db_path: str | None = None) -> list[dict]:
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            "SELECT ma_moc, ten_moc, han_nop, mo_ta, thu_tu FROM moc_tien_do ORDER BY thu_tu ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def chay_nhac_moc(
    ngay_tham_chieu: str | None = None,
    so_ngay_truoc: int = 3,
    nguoi_thuc_hien: str = "he_thong",
    db_path: str | None = None,
) -> dict:
    """Quét toàn bộ mốc tiến độ và ghi nhắc mốc idempotent (chạy lại cùng ngày gửi trùng = 0)."""
    ngay_chuan = ngay_tham_chieu or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ngay_dt = _parse_date(ngay_chuan)

    with db.ket_noi(db_path) as conn:
        dot_ht = db.lay_dot_hien_tai(conn=conn)
        rows = conn.execute(
            """
            SELECT dt.ma_sv, dt.ho_ten_sv, dt.ma_de_tai, dt.ma_gv,
                   m.ma_moc, m.ten_moc,
                   COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop) AS han_nop,
                   COALESCE(nb.trang_thai, 'chua_nop') AS trang_thai_nop
            FROM de_tai dt
            CROSS JOIN moc_tien_do m
            LEFT JOIN nop_bai nb ON nb.ma_sv = dt.ma_sv AND nb.ma_moc = m.ma_moc
            WHERE dt.trang_thai = 'da_duyet'
              AND dt.dot = ?
              AND COALESCE(nb.trang_thai, 'chua_nop') IN ('chua_nop', 'nop_tre')
            ORDER BY m.thu_tu ASC, dt.ma_sv ASC
            """,
            (dot_ht,),
        ).fetchall()

        so_gui_moi = 0
        so_bo_qua_trung = 0
        so_sap_den_han = 0
        so_nop_tre = 0
        danh_sach_gui = []

        for r in rows:
            han_dt = _parse_date(r["han_nop"])
            chenh_lech = (han_dt - ngay_dt).days

            if 0 <= chenh_lech <= so_ngay_truoc and r["trang_thai_nop"] == "chua_nop":
                loai = "sap_den_han"
                noi_dung = (
                    f"[Nhắc mốc {r['ma_moc']}] Sinh viên {r['ma_sv']} ({r['ho_ten_sv']}) "
                    f"còn {chenh_lech} ngày tới hạn nộp '{r['ten_moc']}' ({r['han_nop']})."
                )
            elif chenh_lech < 0:
                loai = "nop_tre"
                so_ngay_tre = abs(chenh_lech)
                noi_dung = (
                    f"[Cảnh báo nộp trễ {r['ma_moc']}] Sinh viên {r['ma_sv']} ({r['ho_ten_sv']}) "
                    f"đã quá hạn '{r['ten_moc']}' ({r['han_nop']}) {so_ngay_tre} ngày."
                )
                # Cập nhật trạng thái phát hiện nộp trễ
                conn.execute(
                    "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu) "
                    "VALUES (?, ?, ?, 'nop_tre', '', 'Tự động ghi nhận quá hạn') "
                    "ON CONFLICT(ma_sv, ma_moc) DO UPDATE SET trang_thai = 'nop_tre' "
                    "WHERE nop_bai.trang_thai = 'chua_nop'",
                    (r["ma_sv"], r["ma_de_tai"], r["ma_moc"]),
                )
            else:
                continue

            khoa = f"{r['ma_sv']}:{r['ma_moc']}:{loai}:{ngay_chuan}"
            cur = conn.execute(
                "INSERT OR IGNORE INTO nhac_moc_log (ma_sv, ma_moc, loai_nhac, ngay_gui, noi_dung, khoa_chong_trung) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (r["ma_sv"], r["ma_moc"], loai, ngay_chuan, noi_dung, khoa),
            )
            if cur.rowcount == 1:
                so_gui_moi += 1
                if loai == "sap_den_han":
                    so_sap_den_han += 1
                else:
                    so_nop_tre += 1
                danh_sach_gui.append({
                    "ma_sv": r["ma_sv"],
                    "ma_moc": r["ma_moc"],
                    "loai_nhac": loai,
                    "noi_dung": noi_dung,
                    "khoa_chong_trung": khoa,
                })
            else:
                so_bo_qua_trung += 1

        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "chay_nhac_moc",
            ngay_chuan,
            {
                "so_gui_moi": so_gui_moi,
                "so_bo_qua_trung": so_bo_qua_trung,
                "so_sap_den_han": so_sap_den_han,
                "so_nop_tre": so_nop_tre,
            },
            conn=conn,
        )

    return {
        "ngay_tham_chieu": ngay_chuan,
        "so_gui_moi": so_gui_moi,
        "so_bo_qua_trung": so_bo_qua_trung,
        "so_sap_den_han": so_sap_den_han,
        "so_nop_tre": so_nop_tre,
        "danh_sach_gui": danh_sach_gui,
    }


def lay_lich_su_nhac_moc(limit: int = 100, db_path: str | None = None) -> list[dict]:
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            "SELECT id, ma_sv, ma_moc, loai_nhac, ngay_gui, noi_dung, khoa_chong_trung "
            "FROM nhac_moc_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def tao_yeu_cau_gia_han(
    ma_sv: str,
    ma_moc: str,
    so_ngay_xin: int,
    ly_do: str,
    ngay_xin_tham_chieu: str | None = None,
    tep_minh_chung: str = "",
    raw_minh_chung: bytes | None = None,
    bo_qua_cua_so: bool = False,
    db_path: str | None = None,
) -> dict:
    if not (1 <= so_ngay_xin <= 7):
        raise db.LoiNghiepVu(422, "SO_NGAY_KHONG_HOP_LE", "Số ngày xin gia hạn phải từ 1 đến 7 ngày theo Điều 5.")
    if not ly_do or not ly_do.strip():
        raise db.LoiNghiepVu(422, "THIEU_LY_DO", "Phải nêu rõ lý do xin gia hạn theo Điều 5.")

    ten_mc = (tep_minh_chung or "").strip()
    sha_mc = ""
    duong_dan_mc = ""
    if raw_minh_chung is not None and len(raw_minh_chung) > 0:
        if not ten_mc.lower().endswith(DUOI_MINH_CHUNG_HOP_LE):
            raise db.LoiNghiepVu(
                400,
                "MINH_CHUNG_KHONG_HOP_LE",
                f"Tệp minh chứng chỉ hỗ trợ định dạng {', '.join(DUOI_MINH_CHUNG_HOP_LE)}.",
            )
        if len(raw_minh_chung) > KICH_THUOC_MINH_CHUNG_MAX:
            raise db.LoiNghiepVu(400, "MINH_CHUNG_KHONG_HOP_LE", "Tệp minh chứng vượt quá dung lượng tối đa 5 MB.")
        sha_mc = hashlib.sha256(raw_minh_chung).hexdigest()
        ext = Path(ten_mc).suffix.lower()
        duong_dan_mc = _luu_tep_an_toan(
            "evidence",
            f"{_ma_an_toan(ma_sv)}_{_ma_an_toan(ma_moc)}_{sha_mc[:12]}{ext}",
            raw_minh_chung,
        )

    ngay_tao = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ngay_xin_str = (ngay_xin_tham_chieu or "").strip()
    with db.ket_noi(db_path) as conn:
        dt_row = conn.execute(
            "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (ma_sv,),
        ).fetchone()
        if not dt_row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_SV", f"Sinh viên {ma_sv} chưa có đề tài đang hoạt động.")

        moc_row = conn.execute("SELECT ma_moc, han_nop FROM moc_tien_do WHERE ma_moc = ?", (ma_moc,)).fetchone()
        if not moc_row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_MOC", f"Không tìm thấy mốc tiến độ {ma_moc}.")

        if ngay_xin_str and not bo_qua_cua_so:
            nb_han = conn.execute(
                "SELECT han_nop_hieu_luc FROM nop_bai WHERE ma_sv = ? AND ma_moc = ?",
                (ma_sv, ma_moc),
            ).fetchone()
            han_hieu_luc = (nb_han["han_nop_hieu_luc"] if nb_han and nb_han["han_nop_hieu_luc"] else moc_row["han_nop"])
            try:
                ngay_xin_dt = _parse_date(ngay_xin_str)
            except ValueError as exc:
                raise db.LoiNghiepVu(422, "NGAY_KHONG_HOP_LE", "Ngày xin tham chiếu phải có định dạng YYYY-MM-DD.") from exc
            if ngay_xin_dt > _parse_date(han_hieu_luc) + timedelta(days=1):
                raise db.LoiNghiepVu(
                    422,
                    "QUA_HAN_XIN_GIA_HAN",
                    f"Đã quá thời hạn gửi đơn xin gia hạn (chỉ chấp nhận trước hoặc trong vòng 24 giờ sau hạn mốc {han_hieu_luc} theo [Điều 5, Khoản 1]).",
                    {"han_hieu_luc": han_hieu_luc, "ngay_xin": ngay_xin_str},
                )

        cho_trung = conn.execute(
            "SELECT id FROM hang_doi_gia_han WHERE ma_sv = ? AND ma_moc = ? AND trang_thai = 'cho_duyet'",
            (ma_sv, ma_moc),
        ).fetchone()
        if cho_trung:
            raise db.LoiNghiepVu(
                409,
                "GIA_HAN_DANG_CHO",
                f"Sinh viên {ma_sv} đã có yêu cầu gia hạn mốc {ma_moc} đang chờ duyệt (#{cho_trung['id']}).",
            )

        cur = conn.execute(
            "INSERT INTO hang_doi_gia_han "
            "(ma_sv, ma_de_tai, ma_moc, so_ngay_xin, ly_do, trang_thai, ngay_tao, tep_minh_chung, sha256_minh_chung, duong_dan_minh_chung, ngay_xin_tham_chieu) "
            "VALUES (?, ?, ?, ?, ?, 'cho_duyet', ?, ?, ?, ?, ?)",
            (ma_sv, dt_row["ma_de_tai"], ma_moc, so_ngay_xin, ly_do.strip(), ngay_tao, ten_mc, sha_mc, duong_dan_mc, ngay_xin_str),
        )
        yeu_cau_id = cur.lastrowid
        db.ghi_nhat_ky(
            ma_sv,
            "tao_yeu_cau_gia_han",
            f"GH-{yeu_cau_id}",
            {
                "ma_moc": ma_moc,
                "so_ngay_xin": so_ngay_xin,
                "ly_do": ly_do.strip(),
                "tep_minh_chung": ten_mc,
                "sha256_minh_chung": sha_mc,
            },
            conn=conn,
        )
        row = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
    return dict(row)


def ghi_y_kien_gv_gia_han(
    yeu_cau_id: int,
    dong_thuan: bool,
    ghi_chu: str,
    nguoi_thuc_hien: str,
    ma_gv_kiem_tra: str | None = None,
    db_path: str | None = None,
) -> dict:
    """GVHD phụ trách cho ý kiến đồng thuận / không đồng thuận trước khi Thư ký hoặc Chủ tịch HĐ duyệt cuối."""
    y_kien = "dong_thuan" if dong_thuan else "khong_dong_thuan"
    ghi_chu_sach = (ghi_chu or "").strip()
    if not dong_thuan and len(ghi_chu_sach) < 3:
        raise db.LoiNghiepVu(422, "THIEU_LY_DO", "Vui lòng nêu rõ lý do khi không đồng thuận gia hạn.")

    with db.ket_noi(db_path) as conn:
        gh = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
        if not gh:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GIA_HAN", f"Không tìm thấy yêu cầu gia hạn #{yeu_cau_id}.")
        if gh["trang_thai"] != "cho_duyet":
            raise db.LoiNghiepVu(409, "DA_XU_LY_TRUOC_DO", f"Yêu cầu gia hạn #{yeu_cau_id} đã ở trạng thái '{gh['trang_thai']}'.")
        if ma_gv_kiem_tra:
            dt = conn.execute("SELECT ma_gv FROM de_tai WHERE ma_de_tai = ?", (gh["ma_de_tai"],)).fetchone()
            if not dt or dt["ma_gv"] != ma_gv_kiem_tra:
                raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Giảng viên chỉ được góp ý cho đơn gia hạn của sinh viên mình hướng dẫn.")

        conn.execute(
            "UPDATE hang_doi_gia_han SET y_kien_gv = ?, ghi_chu_gv = ?, nguoi_y_kien_gv = ? WHERE id = ?",
            (y_kien, ghi_chu_sach, nguoi_thuc_hien, yeu_cau_id),
        )
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "y_kien_gv_gia_han",
            f"GH-{yeu_cau_id}",
            {"y_kien_gv": y_kien, "ghi_chu_gv": ghi_chu_sach},
            conn=conn,
        )
        sau = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
    return dict(sau)


def lay_hang_doi_gia_han(trang_thai: str | None = None, db_path: str | None = None) -> list[dict]:
    cols = "*, CASE WHEN COALESCE(duong_dan_minh_chung, '') != '' THEN 1 ELSE 0 END AS co_minh_chung"
    with db.ket_noi(db_path) as conn:
        if trang_thai:
            rows = conn.execute(
                f"SELECT {cols} FROM hang_doi_gia_han WHERE trang_thai = ? ORDER BY id DESC",
                (trang_thai,),
            ).fetchall()
        else:
            rows = conn.execute(f"SELECT {cols} FROM hang_doi_gia_han ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def duyet_yeu_cau_gia_han(
    yeu_cau_id: int,
    chap_nhan: bool,
    nguoi_duyet: str,
    ghi_chu: str = "",
    db_path: str | None = None,
) -> dict:
    trang_thai_moi = "da_duyet" if chap_nhan else "tu_choi"
    ngay_duyet = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ngay_hom_nay = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                hien_tai = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
                if not hien_tai:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GIA_HAN", f"Không tìm thấy yêu cầu gia hạn #{yeu_cau_id}.")
                if hien_tai["trang_thai"] != "cho_duyet":
                    raise db.LoiNghiepVu(
                        409,
                        "DA_XU_LY_TRUOC_DO",
                        f"Yêu cầu gia hạn #{yeu_cau_id} đã ở trạng thái '{hien_tai['trang_thai']}'.",
                    )

                cur = conn.execute(
                    "UPDATE hang_doi_gia_han SET trang_thai = ?, nguoi_duyet = ?, ghi_chu_duyet = ?, ngay_duyet = ? "
                    "WHERE id = ? AND trang_thai = 'cho_duyet'",
                    (trang_thai_moi, nguoi_duyet, ghi_chu.strip(), ngay_duyet, yeu_cau_id),
                )
                if cur.rowcount != 1:
                    raise db.LoiNghiepVu(409, "DA_XU_LY_TRUOC_DO", f"Yêu cầu gia hạn #{yeu_cau_id} vừa được xử lý.")

                han_moi = ""
                if chap_nhan:
                    nb_row = conn.execute(
                        "SELECT nb.trang_thai, COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop) AS han_hien_tai "
                        "FROM moc_tien_do m "
                        "LEFT JOIN nop_bai nb ON nb.ma_moc = m.ma_moc AND nb.ma_sv = ? "
                        "WHERE m.ma_moc = ?",
                        (hien_tai["ma_sv"], hien_tai["ma_moc"]),
                    ).fetchone()
                    if nb_row and nb_row["han_hien_tai"]:
                        han_moi = (_parse_date(nb_row["han_hien_tai"]) + timedelta(days=int(hien_tai["so_ngay_xin"]))).strftime("%Y-%m-%d")
                        tt_sau = "chua_nop" if (nb_row["trang_thai"] == "nop_tre" and han_moi >= ngay_hom_nay) else (nb_row["trang_thai"] or "chua_nop")
                        conn.execute(
                            "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu, han_nop_hieu_luc) "
                            "VALUES (?, ?, ?, ?, '', ?, ?) "
                            "ON CONFLICT(ma_sv, ma_moc) DO UPDATE SET "
                            "han_nop_hieu_luc = excluded.han_nop_hieu_luc, "
                            "trang_thai = CASE WHEN nop_bai.trang_thai = 'nop_tre' AND excluded.han_nop_hieu_luc >= ? THEN 'chua_nop' ELSE nop_bai.trang_thai END, "
                            "ghi_chu = excluded.ghi_chu",
                            (
                                hien_tai["ma_sv"],
                                hien_tai["ma_de_tai"],
                                hien_tai["ma_moc"],
                                tt_sau,
                                f"Gia hạn +{hien_tai['so_ngay_xin']} ngày đến {han_moi}",
                                han_moi,
                                ngay_hom_nay,
                            ),
                        )

                db.ghi_nhat_ky(
                    nguoi_duyet,
                    "duyet_gia_han",
                    f"GH-{yeu_cau_id}",
                    {"chap_nhan": chap_nhan, "trang_thai_moi": trang_thai_moi, "ghi_chu": ghi_chu.strip(), "han_nop_hieu_luc": han_moi},
                    conn=conn,
                )
                sau = dict(conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone())
                if han_moi:
                    sau["han_nop_hieu_luc"] = han_moi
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


def nop_bai_moc(
    ma_sv: str,
    ma_moc: str,
    raw_bytes: bytes | None = None,
    ten_tep: str = "",
    ghi_chu: str = "",
    ngay_nop_tham_chieu: str | None = None,
    db_path: str | None = None,
) -> dict:
    """Sinh viên nộp bài theo mốc M1–M5 bằng tệp PDF, kiểm định Điều 6 read-only và lưu SHA-256."""
    moc = ma_moc.strip().upper()
    ket_qua_docx = None
    if raw_bytes is not None:
        if not raw_bytes:
            raise db.LoiNghiepVu(400, "TEP_RONG", "Tệp báo cáo PDF rỗng.")
        if len(raw_bytes) > KICH_THUOC_NOP_BAI_MAX:
            raise db.LoiNghiepVu(400, "TEP_QUA_LON", "Tệp báo cáo vượt quá dung lượng tối đa 15 MB.")
        if not ten_tep.lower().endswith(".pdf"):
            raise db.LoiNghiepVu(400, "TEP_KHONG_HOP_LE", "Bắt buộc nộp tệp định dạng .pdf.")
        try:
            ket_qua_docx = kiem_tra_docx.kiem_tra_bao_cao_bytes(raw_bytes, ten_tep=ten_tep)
        except ValueError as exc:
            raise db.LoiNghiepVu(400, "PDF_LOI", str(exc)) from exc

    ngay_nop = ngay_nop_tham_chieu or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with db.ket_noi(db_path) as conn:
        dt = conn.execute(
            "SELECT ma_de_tai, trang_thai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (ma_sv,),
        ).fetchone()
        if not dt:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_DE_TAI", f"Sinh viên {ma_sv} chưa có đề tài hoạt động.")
        if dt["trang_thai"] != "da_duyet":
            raise db.LoiNghiepVu(409, "DE_TAI_CHUA_DUYET", "Đề tài cần được phê duyệt trước khi nộp mốc tiến độ.")

        m_row = conn.execute("SELECT ma_moc, ten_moc, han_nop FROM moc_tien_do WHERE ma_moc = ?", (moc,)).fetchone()
        if not m_row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_MOC", f"Không tìm thấy mốc {moc}.")

        nb_cu = conn.execute(
            "SELECT han_nop_hieu_luc FROM nop_bai WHERE ma_sv = ? AND ma_moc = ?",
            (ma_sv, moc),
        ).fetchone()
        han_chuan = (nb_cu["han_nop_hieu_luc"] if nb_cu and nb_cu["han_nop_hieu_luc"] else m_row["han_nop"])
        tt_nop = "nop_tre" if ngay_nop > han_chuan else "da_nop"

        sha = ket_qua_docx["sha256"] if ket_qua_docx else ""
        dat_chuan = 1 if (ket_qua_docx and ket_qua_docx["dat_chuan"]) else (0 if ket_qua_docx else 1)
        tong_loi = ket_qua_docx["tong_loi"] if ket_qua_docx else 0
        ten = ket_qua_docx["ten_tep"] if ket_qua_docx else ten_tep
        duong_dan_tep = ""
        if raw_bytes and sha:
            duong_dan_tep = _luu_tep_an_toan(
                "submissions",
                f"{_ma_an_toan(ma_sv)}_{moc}_{sha[:12]}.pdf",
                raw_bytes,
            )
        ghi_chu_luu = ghi_chu.strip() or (f"Nộp trực tuyến ({'Đạt chuẩn' if dat_chuan else f'{tong_loi} lỗi .pdf'})")

        conn.execute(
            "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu, ten_tep, sha256_tep, dat_chuan_docx, tong_loi_docx, duong_dan_tep, danh_gia_gv, nhan_xet_gv, ngay_danh_gia_gv) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'chua_danh_gia', '', '') "
            "ON CONFLICT(ma_sv, ma_moc) DO UPDATE SET "
            "trang_thai = excluded.trang_thai, ngay_nop = excluded.ngay_nop, ghi_chu = excluded.ghi_chu, "
            "ten_tep = excluded.ten_tep, sha256_tep = excluded.sha256_tep, "
            "dat_chuan_docx = excluded.dat_chuan_docx, tong_loi_docx = excluded.tong_loi_docx, "
            "duong_dan_tep = excluded.duong_dan_tep, "
            "danh_gia_gv = 'chua_danh_gia', nhan_xet_gv = '', ngay_danh_gia_gv = ''",
            (ma_sv, dt["ma_de_tai"], moc, tt_nop, ngay_nop, ghi_chu_luu, ten, sha, dat_chuan, tong_loi, duong_dan_tep),
        )
        db.ghi_nhat_ky(
            ma_sv,
            "nop_bai_moc",
            f"{dt['ma_de_tai']}:{moc}",
            {"trang_thai": tt_nop, "ten_tep": ten, "sha256": sha, "dat_chuan_docx": bool(dat_chuan), "tong_loi": tong_loi},
            conn=conn,
        )
        row = dict(conn.execute("SELECT * FROM nop_bai WHERE ma_sv = ? AND ma_moc = ?", (ma_sv, moc)).fetchone())
    row["han_nop_chuan"] = han_chuan
    if ket_qua_docx:
        row["kiem_dinh_docx"] = ket_qua_docx
    return row


def lay_tien_do_sv(ma_sv: str, db_path: str | None = None) -> dict:
    """Trả về timeline 5 mốc M1–M5 (kèm hạn hiệu lực sau gia hạn) và điều kiện ra hội đồng [Điều 8]."""
    with db.ket_noi(db_path) as conn:
        dt = conn.execute(
            "SELECT ma_de_tai, ten_de_tai, ma_gv, trang_thai, nganh, ngay_dang_ky "
            "FROM de_tai WHERE ma_sv = ? ORDER BY id DESC LIMIT 1",
            (ma_sv,),
        ).fetchone()
        rows = conn.execute(
            """
            SELECT m.ma_moc, m.ten_moc, m.han_nop AS han_goc, m.thu_tu,
                   nb.id AS nop_bai_id,
                   COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop) AS han_hieu_luc,
                   COALESCE(nb.trang_thai, 'chua_nop') AS trang_thai,
                   COALESCE(nb.ngay_nop, '') AS ngay_nop,
                   COALESCE(nb.ten_tep, '') AS ten_tep,
                   COALESCE(nb.sha256_tep, '') AS sha256_tep,
                   COALESCE(nb.dat_chuan_docx, 0) AS dat_chuan_docx,
                   COALESCE(nb.tong_loi_docx, 0) AS tong_loi_docx,
                   CASE WHEN COALESCE(nb.duong_dan_tep, '') != '' THEN 1 ELSE 0 END AS co_tep_luu,
                   COALESCE(nb.ghi_chu, '') AS ghi_chu,
                   COALESCE(nb.danh_gia_gv, 'chua_danh_gia') AS danh_gia_gv,
                   COALESCE(nb.nhan_xet_gv, '') AS nhan_xet_gv,
                   COALESCE(nb.ngay_danh_gia_gv, '') AS ngay_danh_gia_gv
            FROM moc_tien_do m
            LEFT JOIN nop_bai nb ON nb.ma_moc = m.ma_moc AND nb.ma_sv = ?
            ORDER BY m.thu_tu ASC
            """,
            (ma_sv,),
        ).fetchall()

    cac_moc = [dict(r) for r in rows]
    ly_do_thieu = []
    if not dt or dt["trang_thai"] != "da_duyet":
        ly_do_thieu.append("Chưa có đề tài được phê duyệt (da_duyet).")
    by_moc = {m["ma_moc"]: m for m in cac_moc}
    for req in ("M1", "M2", "M3", "M4"):
        m = by_moc.get(req)
        if not m or m["trang_thai"] == "chua_nop":
            ly_do_thieu.append(f"Chưa hoàn thành mốc {req}.")
        elif m.get("danh_gia_gv") == "yeu_cau_sua":
            nx = f": {m['nhan_xet_gv']}" if m.get("nhan_xet_gv") else ""
            ly_do_thieu.append(f"GVHD yêu cầu chỉnh sửa mốc {req}{nx}.")
    m4 = by_moc.get("M4")
    if m4 and m4["ten_tep"] and not m4["dat_chuan_docx"]:
        ly_do_thieu.append(f"Bản thảo M4 ({m4['ten_tep']}) còn {m4['tong_loi_docx']} lỗi định dạng .pdf ([Điều 8, Khoản 1]).")

    return {
        "ma_sv": ma_sv,
        "de_tai": dict(dt) if dt else None,
        "cac_moc": cac_moc,
        "du_dieu_kien_bao_ve": len(ly_do_thieu) == 0,
        "ly_do_thieu": ly_do_thieu,
        "dieu_khoan": "[Điều 8, Khoản 1]",
    }


def lay_nop_bai_phu_trach(
    ma_gv: str | None = None,
    ma_moc: str | None = None,
    db_path: str | None = None,
) -> list[dict]:
    """Lấy danh sách bài nộp mốc M1–M5 của SV thuộc GVHD phụ trách (hoặc toàn khoa nếu ma_gv=None)."""
    dieu_kien = ["nb.trang_thai IN ('da_nop', 'nop_tre')", "dt.trang_thai IN ('da_duyet', 'cho_duyet')"]
    tham_so: list = []
    if ma_gv:
        dieu_kien.append("dt.ma_gv = ?")
        tham_so.append(ma_gv)
    if ma_moc:
        dieu_kien.append("nb.ma_moc = ?")
        tham_so.append(ma_moc.strip().upper())
    where_sql = " AND ".join(dieu_kien)
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT nb.id, nb.ma_sv, dt.ho_ten_sv, nb.ma_de_tai, dt.ten_de_tai, dt.ma_gv,
                   nb.ma_moc, m.ten_moc, nb.trang_thai, nb.ngay_nop,
                   nb.ten_tep, nb.sha256_tep, nb.dat_chuan_docx, nb.tong_loi_docx, nb.ghi_chu,
                   CASE WHEN COALESCE(nb.duong_dan_tep, '') != '' THEN 1 ELSE 0 END AS co_tep_luu,
                   COALESCE(nb.danh_gia_gv, 'chua_danh_gia') AS danh_gia_gv,
                   COALESCE(nb.nhan_xet_gv, '') AS nhan_xet_gv,
                   COALESCE(nb.ngay_danh_gia_gv, '') AS ngay_danh_gia_gv
            FROM nop_bai nb
            JOIN de_tai dt ON dt.ma_de_tai = nb.ma_de_tai
            JOIN moc_tien_do m ON m.ma_moc = nb.ma_moc
            WHERE {where_sql}
            ORDER BY nb.id DESC
            LIMIT 200
            """,
            tuple(tham_so),
        ).fetchall()
    return [dict(r) for r in rows]


def danh_gia_nop_bai_gv(
    nop_bai_id: int,
    danh_gia: str,
    nhan_xet: str,
    nguoi_danh_gia: str,
    ma_gv_kiem_tra: str | None = None,
    db_path: str | None = None,
) -> dict:
    """GVHD phụ trách (hoặc Thư ký) chấm Đạt / Yêu cầu sửa cho bài nộp mốc của sinh viên."""
    if danh_gia not in ("dat", "yeu_cau_sua"):
        raise db.LoiNghiepVu(422, "DANH_GIA_KHONG_HOP_LE", "Đánh giá phải là 'dat' hoặc 'yeu_cau_sua'.")
    nx_sach = (nhan_xet or "").strip()
    if danh_gia == "yeu_cau_sua" and len(nx_sach) < 3:
        raise db.LoiNghiepVu(422, "THIEU_NHAN_XET", "Vui lòng ghi rõ nhận xét yêu cầu chỉnh sửa cho sinh viên.")

    ngay_dg = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            "SELECT nb.id, nb.ma_sv, nb.ma_de_tai, nb.ma_moc, nb.trang_thai, dt.ma_gv "
            "FROM nop_bai nb JOIN de_tai dt ON dt.ma_de_tai = nb.ma_de_tai WHERE nb.id = ?",
            (nop_bai_id,),
        ).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_NOP_BAI", f"Không tìm thấy bản ghi nộp bài #{nop_bai_id}.")
        if ma_gv_kiem_tra and row["ma_gv"] != ma_gv_kiem_tra:
            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Giảng viên chỉ được đánh giá bài nộp của sinh viên mình hướng dẫn.")
        if row["trang_thai"] == "chua_nop":
            raise db.LoiNghiepVu(409, "CHUA_NOP_BAI", "Sinh viên chưa nộp bài cho mốc này.")

        conn.execute(
            "UPDATE nop_bai SET danh_gia_gv = ?, nhan_xet_gv = ?, ngay_danh_gia_gv = ? WHERE id = ?",
            (danh_gia, nx_sach, ngay_dg, nop_bai_id),
        )
        db.ghi_nhat_ky(
            nguoi_danh_gia,
            "danh_gia_nop_bai",
            f"{row['ma_de_tai']}:{row['ma_moc']}",
            {"nop_bai_id": nop_bai_id, "ma_sv": row["ma_sv"], "danh_gia_gv": danh_gia, "nhan_xet_gv": nx_sach},
            conn=conn,
        )
        sau = conn.execute("SELECT * FROM nop_bai WHERE id = ?", (nop_bai_id,)).fetchone()
    return dict(sau)


def lay_tai_lieu_nop_bai(nop_bai_id: int, user: dict, db_path: str | None = None) -> tuple[dict, bytes]:
    """Đọc tệp .docx đã nộp kèm kiểm tra chặt chẽ quyền truy cập của cả 4 vai trò."""
    role = user.get("vai_tro", "")
    ma_lk = user.get("ma_lien_ket", "")

    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            """
            SELECT nb.*, dt.ten_de_tai, dt.ho_ten_sv, dt.ma_gv, dt.nganh, m.ten_moc
              FROM nop_bai nb
              JOIN de_tai dt ON dt.ma_de_tai = nb.ma_de_tai
              JOIN moc_tien_do m ON m.ma_moc = nb.ma_moc
             WHERE nb.id = ?
            """,
            (nop_bai_id,),
        ).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_NOP_BAI", f"Không tìm thấy bài nộp #{nop_bai_id}.")

        if role == "sinh_vien":
            if row["ma_sv"] != ma_lk:
                raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Sinh viên chỉ được xem và tải bài nộp của chính mình.")
        elif role == "giang_vien":
            la_gv_pb = conn.execute(
                "SELECT 1 FROM phan_cong_bao_ve WHERE ma_de_tai = ? AND ma_gv_phan_bien = ? LIMIT 1",
                (row["ma_de_tai"], ma_lk),
            ).fetchone()
            if row["ma_gv"] != ma_lk and not la_gv_pb:
                raise db.LoiNghiepVu(
                    403,
                    "KHONG_CO_QUYEN",
                    "Giảng viên chỉ được xem bài nộp của sinh viên mình hướng dẫn hoặc phản biện.",
                )
        elif role not in ("thu_ky_khoa", "chu_tich_hd"):
            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Bạn không có quyền truy cập tài liệu này.")

    info = dict(row)
    raw = _doc_tep_luu(info.get("duong_dan_tep", ""))
    return info, raw


def lay_minh_chung_gia_han(yeu_cau_id: int, user: dict, db_path: str | None = None) -> tuple[dict, bytes]:
    """Đọc tệp minh chứng gia hạn theo đúng phân quyền 4 vai trò."""
    role = user.get("vai_tro", "")
    ma_lk = user.get("ma_lien_ket", "")

    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            """
            SELECT gh.*, dt.ma_gv, dt.ten_de_tai, dt.ho_ten_sv
              FROM hang_doi_gia_han gh
              JOIN de_tai dt ON dt.ma_de_tai = gh.ma_de_tai
             WHERE gh.id = ?
            """,
            (yeu_cau_id,),
        ).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GIA_HAN", f"Không tìm thấy đơn gia hạn #{yeu_cau_id}.")

        if role == "sinh_vien":
            if row["ma_sv"] != ma_lk:
                raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Sinh viên chỉ được xem minh chứng của chính mình.")
        elif role == "giang_vien":
            if row["ma_gv"] != ma_lk:
                raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Giảng viên chỉ được xem minh chứng của sinh viên phụ trách.")
        elif role not in ("thu_ky_khoa", "chu_tich_hd"):
            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Bạn không có quyền truy cập minh chứng này.")

    info = dict(row)
    raw = _doc_tep_luu(info.get("duong_dan_minh_chung", ""))
    return info, raw
