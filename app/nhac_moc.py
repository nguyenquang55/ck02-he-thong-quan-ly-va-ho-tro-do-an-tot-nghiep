"""F04 — Tự động nhắc mốc, phát hiện nộp trễ và hàng đợi duyệt xin gia hạn."""
from datetime import date, datetime, timezone

from . import db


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
                   m.ma_moc, m.ten_moc, m.han_nop,
                   COALESCE(nb.trang_thai, 'chua_nop') AS trang_thai_nop
            FROM de_tai dt
            CROSS JOIN moc_tien_do m
            LEFT JOIN nop_bai nb ON nb.ma_sv = dt.ma_sv AND nb.ma_moc = m.ma_moc
            WHERE dt.trang_thai = 'da_duyet'
              AND dt.dot = '2026-HK2'
              AND COALESCE(nb.trang_thai, 'chua_nop') IN ('chua_nop', 'nop_tre')
            ORDER BY m.thu_tu ASC, dt.ma_sv ASC
            """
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
    with db.ket_noi(db_path) as conn:
        hien_tai = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
        if not hien_tai:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GIA_HAN", f"Không tìm thấy yêu cầu gia hạn #{yeu_cau_id}.")
        if hien_tai["trang_thai"] != "cho_duyet":
            raise db.LoiNghiepVu(
                409,
                "DA_XU_LY_TRUOC_DO",
                f"Yêu cầu gia hạn #{yeu_cau_id} đã ở trạng thái '{hien_tai['trang_thai']}'.",
            )

        conn.execute(
            "UPDATE hang_doi_gia_han SET trang_thai = ?, nguoi_duyet = ?, ghi_chu_duyet = ?, ngay_duyet = ? "
            "WHERE id = ?",
            (trang_thai_moi, nguoi_duyet, ghi_chu.strip(), ngay_duyet, yeu_cau_id),
        )
        db.ghi_nhat_ky(
            nguoi_duyet,
            "duyet_gia_han",
            f"GH-{yeu_cau_id}",
            {"chap_nhan": chap_nhan, "trang_thai_moi": trang_thai_moi, "ghi_chu": ghi_chu.strip()},
            conn=conn,
        )
        sau = conn.execute("SELECT * FROM hang_doi_gia_han WHERE id = ?", (yeu_cau_id,)).fetchone()
    return dict(sau)
