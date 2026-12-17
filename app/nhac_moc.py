"""F04 — Tự động nhắc mốc, phát hiện nộp trễ và hàng đợi duyệt xin gia hạn."""
from datetime import date, datetime, timedelta, timezone
import random
import sqlite3
import time

from . import config, db, kiem_tra_docx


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
            (config.DOT_HIEN_TAI,),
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
    db_path: str | None = None,
) -> dict:
    if not (1 <= so_ngay_xin <= 7):
        raise db.LoiNghiepVu(422, "SO_NGAY_KHONG_HOP_LE", "Số ngày xin gia hạn phải từ 1 đến 7 ngày theo Điều 5.")
    if not ly_do or not ly_do.strip():
        raise db.LoiNghiepVu(422, "THIEU_LY_DO", "Phải nêu rõ lý do xin gia hạn theo Điều 5.")

    ngay_tao = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with db.ket_noi(db_path) as conn:
        dt_row = conn.execute(
            "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (ma_sv,),
        ).fetchone()
        if not dt_row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_SV", f"Sinh viên {ma_sv} chưa có đề tài đang hoạt động.")

        moc_row = conn.execute("SELECT ma_moc FROM moc_tien_do WHERE ma_moc = ?", (ma_moc,)).fetchone()
        if not moc_row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_MOC", f"Không tìm thấy mốc tiến độ {ma_moc}.")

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
            "INSERT INTO hang_doi_gia_han (ma_sv, ma_de_tai, ma_moc, so_ngay_xin, ly_do, trang_thai, ngay_tao) "
            "VALUES (?, ?, ?, ?, ?, 'cho_duyet', ?)",
            (ma_sv, dt_row["ma_de_tai"], ma_moc, so_ngay_xin, ly_do.strip(), ngay_tao),
        )
        yeu_cau_id = cur.lastrowid
        db.ghi_nhat_ky(
            ma_sv,
            "tao_yeu_cau_gia_han",
            f"GH-{yeu_cau_id}",
            {"ma_moc": ma_moc, "so_ngay_xin": so_ngay_xin, "ly_do": ly_do.strip()},
            conn=conn,
        )
        row = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
    return dict(row)


def lay_hang_doi_gia_han(trang_thai: str | None = None, db_path: str | None = None) -> list[dict]:
    with db.ket_noi(db_path) as conn:
        if trang_thai:
            rows = conn.execute(
                "SELECT * FROM hang_doi_gia_han WHERE trang_thai = ? ORDER BY id DESC",
                (trang_thai,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM hang_doi_gia_han ORDER BY id DESC").fetchall()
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
    """Sinh viên nộp bài theo mốc M1–M5, kiểm định .docx read-only (nếu có tệp) và lưu SHA-256."""
    moc = ma_moc.strip().upper()
    ket_qua_docx = None
    if raw_bytes:
        if not ten_tep.lower().endswith(".docx"):
            raise db.LoiNghiepVu(400, "TEP_KHONG_HOP_LE", "Chỉ hỗ trợ nộp tệp định dạng .docx.")
        try:
            ket_qua_docx = kiem_tra_docx.kiem_tra_bao_cao_bytes(raw_bytes, ten_tep=ten_tep)
        except ValueError as exc:
            raise db.LoiNghiepVu(400, "DOCX_LOI", str(exc)) from exc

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
        ghi_chu_luu = ghi_chu.strip() or (f"Nộp trực tuyến ({'Đạt chuẩn' if dat_chuan else f'{tong_loi} lỗi .docx'})")

        conn.execute(
            "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu, ten_tep, sha256_tep, dat_chuan_docx, tong_loi_docx) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(ma_sv, ma_moc) DO UPDATE SET "
            "trang_thai = excluded.trang_thai, ngay_nop = excluded.ngay_nop, ghi_chu = excluded.ghi_chu, "
            "ten_tep = excluded.ten_tep, sha256_tep = excluded.sha256_tep, "
            "dat_chuan_docx = excluded.dat_chuan_docx, tong_loi_docx = excluded.tong_loi_docx",
            (ma_sv, dt["ma_de_tai"], moc, tt_nop, ngay_nop, ghi_chu_luu, ten, sha, dat_chuan, tong_loi),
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
                   COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop) AS han_hieu_luc,
                   COALESCE(nb.trang_thai, 'chua_nop') AS trang_thai,
                   COALESCE(nb.ngay_nop, '') AS ngay_nop,
                   COALESCE(nb.ten_tep, '') AS ten_tep,
                   COALESCE(nb.sha256_tep, '') AS sha256_tep,
                   COALESCE(nb.dat_chuan_docx, 0) AS dat_chuan_docx,
                   COALESCE(nb.tong_loi_docx, 0) AS tong_loi_docx,
                   COALESCE(nb.ghi_chu, '') AS ghi_chu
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
    m4 = by_moc.get("M4")
    if m4 and m4["ten_tep"] and not m4["dat_chuan_docx"]:
        ly_do_thieu.append(f"Bản thảo M4 ({m4['ten_tep']}) còn {m4['tong_loi_docx']} lỗi định dạng .docx ([Điều 8, Khoản 1]).")

    return {
        "ma_sv": ma_sv,
        "de_tai": dict(dt) if dt else None,
        "cac_moc": cac_moc,
        "du_dieu_kien_bao_ve": len(ly_do_thieu) == 0,
        "ly_do_thieu": ly_do_thieu,
        "dieu_khoan": "[Điều 8, Khoản 1]",
    }
