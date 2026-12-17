"""F05 — Thống kê tiến độ theo giảng viên, ngành, mốc, biểu đồ thread-safe và xuất CSV."""
import csv
import io
from datetime import datetime, timezone

from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from matplotlib.figure import Figure

from . import db


def thong_ke_tong_quan(db_path: str | None = None, dot: str | None = None) -> dict:
    dot_loc = (dot or "").strip().upper() or None
    with db.ket_noi(db_path) as conn:
        tong_gv = conn.execute("SELECT COUNT(*) FROM giang_vien").fetchone()[0]
        tong_han_muc = conn.execute("SELECT COALESCE(SUM(han_muc), 0) FROM giang_vien").fetchone()[0]
        gv_day = conn.execute("SELECT COUNT(*) FROM giang_vien WHERE so_sv_hien_tai >= han_muc").fetchone()[0]

        if dot_loc:
            tong_dt_kho = conn.execute("SELECT COUNT(*) FROM de_tai WHERE dot = ?", (dot_loc,)).fetchone()[0]
            dt_hoat_dong = conn.execute(
                "SELECT COUNT(*) FROM de_tai WHERE dot = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
                (dot_loc,),
            ).fetchone()[0]
            dt_cho_duyet = conn.execute(
                "SELECT COUNT(*) FROM de_tai WHERE dot = ? AND trang_thai = 'cho_duyet'",
                (dot_loc,),
            ).fetchone()[0]
            nop_stats = conn.execute(
                """
                SELECT
                    COUNT(nb.id) AS tong_luot,
                    SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                    SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                    SUM(CASE WHEN nb.trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop
                FROM nop_bai nb
                JOIN de_tai dt ON dt.ma_de_tai = nb.ma_de_tai
                WHERE dt.dot = ?
                """,
                (dot_loc,),
            ).fetchone()
        else:
            tong_dt_kho = conn.execute("SELECT COUNT(*) FROM de_tai").fetchone()[0]
            dt_hoat_dong = conn.execute(
                "SELECT COUNT(*) FROM de_tai WHERE trang_thai IN ('da_duyet', 'cho_duyet')"
            ).fetchone()[0]
            dt_cho_duyet = conn.execute(
                "SELECT COUNT(*) FROM de_tai WHERE trang_thai = 'cho_duyet'"
            ).fetchone()[0]
            nop_stats = conn.execute(
                """
                SELECT
                    COUNT(*) AS tong_luot,
                    SUM(CASE WHEN trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                    SUM(CASE WHEN trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                    SUM(CASE WHEN trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop
                FROM nop_bai
                """
            ).fetchone()

        gia_han_cho = conn.execute(
            "SELECT COUNT(*) FROM hang_doi_gia_han WHERE trang_thai = 'cho_duyet'"
        ).fetchone()[0]
        de_xuat_cho = conn.execute(
            "SELECT COUNT(*) FROM de_xuat_ghi_ai WHERE trang_thai = 'cho_xac_nhan'"
        ).fetchone()[0]

        if dot_loc:
            theo_gv = conn.execute(
                """
                SELECT gv.ma_gv, gv.ho_ten, gv.hoc_vi, gv.nganh, gv.han_muc, gv.so_sv_hien_tai,
                       ROUND(CAST(gv.so_sv_hien_tai AS REAL) * 100.0 / gv.han_muc, 1) AS ty_le_tai_pct,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS luot_da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS luot_nop_tre
                FROM giang_vien gv
                LEFT JOIN de_tai dt ON dt.ma_gv = gv.ma_gv AND dt.dot = ? AND dt.trang_thai IN ('da_duyet', 'cho_duyet', 'luu_tru')
                LEFT JOIN nop_bai nb ON nb.ma_de_tai = dt.ma_de_tai
                GROUP BY gv.ma_gv
                ORDER BY gv.ma_gv ASC
                """,
                (dot_loc,),
            ).fetchall()
            theo_nganh = conn.execute(
                """
                SELECT dt.nganh,
                       COUNT(DISTINCT dt.ma_de_tai) AS so_de_tai_hoat_dong,
                       COUNT(nb.id) AS tong_luot_moc,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                       SUM(CASE WHEN nb.trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop,
                       CASE WHEN COUNT(nb.id) > 0
                            THEN ROUND(SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) * 100.0 / COUNT(nb.id), 1)
                            ELSE 0.0 END AS ty_le_hoan_thanh_pct
                FROM de_tai dt
                LEFT JOIN nop_bai nb ON nb.ma_de_tai = dt.ma_de_tai
                WHERE dt.dot = ? AND dt.trang_thai IN ('da_duyet', 'cho_duyet', 'luu_tru')
                GROUP BY dt.nganh
                ORDER BY dt.nganh ASC
                """,
                (dot_loc,),
            ).fetchall()
            theo_moc = conn.execute(
                """
                SELECT m.ma_moc, m.ten_moc, m.han_nop, m.thu_tu,
                       COUNT(nb.id) AS tong_sv,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                       SUM(CASE WHEN nb.trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop,
                       CASE WHEN COUNT(nb.id) > 0
                            THEN ROUND(SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) * 100.0 / COUNT(nb.id), 1)
                            ELSE 0.0 END AS ty_le_da_nop_pct
                FROM moc_tien_do m
                LEFT JOIN nop_bai nb ON nb.ma_moc = m.ma_moc
                  AND nb.ma_de_tai IN (SELECT ma_de_tai FROM de_tai WHERE dot = ?)
                GROUP BY m.ma_moc
                ORDER BY m.thu_tu ASC
                """,
                (dot_loc,),
            ).fetchall()
        else:
            theo_gv = conn.execute(
                """
                SELECT gv.ma_gv, gv.ho_ten, gv.hoc_vi, gv.nganh, gv.han_muc, gv.so_sv_hien_tai,
                       ROUND(CAST(gv.so_sv_hien_tai AS REAL) * 100.0 / gv.han_muc, 1) AS ty_le_tai_pct,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS luot_da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS luot_nop_tre
                FROM giang_vien gv
                LEFT JOIN de_tai dt ON dt.ma_gv = gv.ma_gv AND dt.trang_thai IN ('da_duyet', 'cho_duyet')
                LEFT JOIN nop_bai nb ON nb.ma_de_tai = dt.ma_de_tai
                GROUP BY gv.ma_gv
                ORDER BY gv.ma_gv ASC
                """
            ).fetchall()

            theo_nganh = conn.execute(
                """
                SELECT dt.nganh,
                       COUNT(DISTINCT dt.ma_de_tai) AS so_de_tai_hoat_dong,
                       COUNT(nb.id) AS tong_luot_moc,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                       SUM(CASE WHEN nb.trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop,
                       CASE WHEN COUNT(nb.id) > 0
                            THEN ROUND(SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) * 100.0 / COUNT(nb.id), 1)
                            ELSE 0.0 END AS ty_le_hoan_thanh_pct
                FROM de_tai dt
                LEFT JOIN nop_bai nb ON nb.ma_de_tai = dt.ma_de_tai
                WHERE dt.trang_thai IN ('da_duyet', 'cho_duyet')
                GROUP BY dt.nganh
                ORDER BY dt.nganh ASC
                """
            ).fetchall()

            theo_moc = conn.execute(
                """
                SELECT m.ma_moc, m.ten_moc, m.han_nop, m.thu_tu,
                       COUNT(nb.id) AS tong_sv,
                       SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) AS da_nop,
                       SUM(CASE WHEN nb.trang_thai = 'nop_tre' THEN 1 ELSE 0 END) AS nop_tre,
                       SUM(CASE WHEN nb.trang_thai = 'chua_nop' THEN 1 ELSE 0 END) AS chua_nop,
                       CASE WHEN COUNT(nb.id) > 0
                            THEN ROUND(SUM(CASE WHEN nb.trang_thai = 'da_nop' THEN 1 ELSE 0 END) * 100.0 / COUNT(nb.id), 1)
                            ELSE 0.0 END AS ty_le_da_nop_pct
                FROM moc_tien_do m
                LEFT JOIN nop_bai nb ON nb.ma_moc = m.ma_moc
                GROUP BY m.ma_moc
                ORDER BY m.thu_tu ASC
                """
            ).fetchall()

    tong_luot = nop_stats["tong_luot"] or 0
    da_nop = nop_stats["da_nop"] or 0
    ty_le_dung_han = round(da_nop * 100.0 / tong_luot, 1) if tong_luot > 0 else 0.0

    return {
        "tong_quan": {
            "tong_giang_vien": tong_gv,
            "tong_han_muc": tong_han_muc,
            "giang_vien_da_day": gv_day,
            "tong_de_tai_kho": tong_dt_kho,
            "de_tai_hoat_dong": dt_hoat_dong,
            "de_tai_cho_duyet": dt_cho_duyet,
            "tong_luot_moc": tong_luot,
            "luot_da_nop": da_nop,
            "luot_nop_tre": nop_stats["nop_tre"] or 0,
            "luot_chua_nop": nop_stats["chua_nop"] or 0,
            "ty_le_hoan_thanh_moc_pct": ty_le_dung_han,
            "gia_han_cho_duyet": gia_han_cho,
            "de_xuat_ai_cho_xac_nhan": de_xuat_cho,
        },
        "theo_giang_vien": [dict(r) for r in theo_gv],
        "theo_nganh": [dict(r) for r in theo_nganh],
        "theo_moc": [dict(r) for r in theo_moc],
    }


def ve_bieu_do(loai: str, db_path: str | None = None, dot: str | None = None) -> bytes:
    """Vẽ biểu đồ PNG trung thực: trục số từ 0, hiển thị rõ cỡ mẫu n và định nghĩa chỉ số."""
    dot_loc = (dot or "").strip().upper() or None
    nhan_dot = f" · Đợt {dot_loc}" if dot_loc else ""
    du_lieu = thong_ke_tong_quan(db_path, dot=dot_loc)
    ngay_ve = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    fig = Figure(figsize=(10, 5.2), dpi=130)
    FigureCanvas(fig)
    ax = fig.add_subplot(111)

    if loai == "giang_vien":
        ds = du_lieu["theo_giang_vien"]
        n_gv = len(ds)
        n_sv = sum(r["so_sv_hien_tai"] for r in ds)
        nhan = [r["ma_gv"] for r in ds]
        hien_tai = [r["so_sv_hien_tai"] for r in ds]
        han_muc = [r["han_muc"] for r in ds]
        x = list(range(len(nhan)))

        ax.bar([i - 0.18 for i in x], hien_tai, width=0.36, label="SV đang hướng dẫn", color="#82141A")
        ax.bar([i + 0.18 for i in x], han_muc, width=0.36, label="Hạn mức tối đa", color="#CBD5E1")
        ax.set_xticks(x)
        ax.set_xticklabels(nhan, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("Số sinh viên")
        ax.set_ylim(bottom=0, top=max(han_muc + [8]) + 2)
        ax.set_title(f"Tải hướng dẫn theo Giảng viên (n = {n_gv} GVHD, {n_sv} SV hoạt động){nhan_dot}", fontsize=11, fontweight="bold")
        ax.legend(loc="upper right", fontsize=8)
        chu_thich = f"Định nghĩa: Số đề tài Đã duyệt / Chờ duyệt trên hạn mức quy định (Điều 3) · Ngày {ngay_ve}"

    elif loai == "nganh":
        ds = du_lieu["theo_nganh"]
        n_dt = sum(r["so_de_tai_hoat_dong"] for r in ds)
        n_luot = sum(r["tong_luot_moc"] for r in ds)
        nhan = [r["nganh"] for r in ds]
        da_nop = [r["da_nop"] or 0 for r in ds]
        nop_tre = [r["nop_tre"] or 0 for r in ds]
        chua_nop = [r["chua_nop"] or 0 for r in ds]
        x = list(range(len(nhan)))

        ax.bar(x, da_nop, width=0.5, label="Đã nộp", color="#15803D")
        ax.bar(x, nop_tre, width=0.5, bottom=da_nop, label="Nộp trễ", color="#CF1322")
        tong_duoi = [a + b for a, b in zip(da_nop, nop_tre)]
        ax.bar(x, chua_nop, width=0.5, bottom=tong_duoi, label="Chưa nộp", color="#D97706")

        ax.set_xticks(x)
        ax.set_xticklabels(nhan, fontsize=10)
        ax.set_ylabel("Số lượt mốc nộp bài")
        max_y = max([a + b + c for a, b, c in zip(da_nop, nop_tre, chua_nop)] + [10])
        ax.set_ylim(bottom=0, top=max_y * 1.18)
        ax.set_title(f"Tiến độ nộp mốc theo Ngành (n = {n_dt} đề tài, {n_luot} lượt mốc){nhan_dot}", fontsize=11, fontweight="bold")
        ax.legend(loc="upper right", fontsize=8)
        chu_thich = f"Định nghĩa: Tổng hợp trạng thái nộp bài cho đề tài hoạt động theo ngành · Ngày {ngay_ve}"

    elif loai == "moc":
        ds = du_lieu["theo_moc"]
        n_luot = sum(r["tong_sv"] for r in ds)
        nhan = [f"{r['ma_moc']}\n({r['han_nop']})" for r in ds]
        ty_le = [r["ty_le_da_nop_pct"] for r in ds]
        x = list(range(len(nhan)))

        bars = ax.bar(x, ty_le, width=0.5, color="#82141A")
        for bar, val in zip(bars, ty_le):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 2.0, f"{val:.1f}%", ha="center", va="bottom", fontsize=9)
        ax.set_xticks(x)
        ax.set_xticklabels(nhan, fontsize=9)
        ax.set_ylabel("Tỷ lệ đã nộp (%)")
        ax.set_ylim(bottom=0, top=112)
        ax.set_title(f"Tỷ lệ hoàn thành theo từng Mốc tiến độ (n = {n_luot} lượt bản ghi){nhan_dot}", fontsize=11, fontweight="bold")
        chu_thich = f"Định nghĩa: (Số lượt đã nộp / Tổng lượt theo mốc) × 100% · Trục tung bắt đầu từ 0% · Ngày {ngay_ve}"

    else:
        raise db.LoiNghiepVu(404, "BIEU_DO_KHONG_TON_TAI", f"Không hỗ trợ loại biểu đồ '{loai}'.")

    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.text(0.5, 0.01, chu_thich, ha="center", fontsize=8, color="#475569")
    fig.tight_layout(rect=[0, 0.05, 1, 1])

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()


def _an_toan_csv(val) -> str:
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def xuat_bao_cao_csv(loai: str, db_path: str | None = None, dot: str | None = None) -> tuple[str, bytes]:
    """Xuất CSV kèm UTF-8 BOM an toàn chống CSV formula injection."""
    dot_loc = (dot or "").strip().upper() or None
    hau_to = f"_{dot_loc}" if dot_loc else ""
    buf = io.StringIO()
    writer = csv.writer(buf)

    if loai == "giang_vien":
        ds = thong_ke_tong_quan(db_path, dot=dot_loc)["theo_giang_vien"]
        writer.writerow(["ma_gv", "ho_ten", "hoc_vi", "nganh", "han_muc", "so_sv_hien_tai", "ty_le_tai_pct", "luot_da_nop", "luot_nop_tre"])
        for r in ds:
            writer.writerow([_an_toan_csv(r[k]) for k in ("ma_gv", "ho_ten", "hoc_vi", "nganh", "han_muc", "so_sv_hien_tai", "ty_le_tai_pct", "luot_da_nop", "luot_nop_tre")])
        ten = f"bao_cao_giang_vien{hau_to}.csv"
    elif loai == "nganh":
        ds = thong_ke_tong_quan(db_path, dot=dot_loc)["theo_nganh"]
        writer.writerow(["nganh", "so_de_tai_hoat_dong", "tong_luot_moc", "da_nop", "nop_tre", "chua_nop", "ty_le_hoan_thanh_pct"])
        for r in ds:
            writer.writerow([_an_toan_csv(r[k]) for k in ("nganh", "so_de_tai_hoat_dong", "tong_luot_moc", "da_nop", "nop_tre", "chua_nop", "ty_le_hoan_thanh_pct")])
        ten = f"bao_cao_nganh{hau_to}.csv"
    elif loai == "moc":
        ds = thong_ke_tong_quan(db_path, dot=dot_loc)["theo_moc"]
        writer.writerow(["ma_moc", "ten_moc", "han_nop", "tong_sv", "da_nop", "nop_tre", "chua_nop", "ty_le_da_nop_pct"])
        for r in ds:
            writer.writerow([_an_toan_csv(r[k]) for k in ("ma_moc", "ten_moc", "han_nop", "tong_sv", "da_nop", "nop_tre", "chua_nop", "ty_le_da_nop_pct")])
        ten = f"bao_cao_moc{hau_to}.csv"
    elif loai == "de_tai":
        with db.ket_noi(db_path) as conn:
            if dot_loc:
                rows = conn.execute(
                    "SELECT ma_de_tai, ten_de_tai, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, diem_trung_max, ngay_dang_ky, dot "
                    "FROM de_tai WHERE dot = ? ORDER BY id DESC",
                    (dot_loc,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT ma_de_tai, ten_de_tai, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, diem_trung_max, ngay_dang_ky, dot "
                    "FROM de_tai ORDER BY id DESC"
                ).fetchall()
        writer.writerow(["ma_de_tai", "ten_de_tai", "nganh", "ma_sv", "ho_ten_sv", "ma_gv", "trang_thai", "diem_trung_max", "ngay_dang_ky", "dot"])
        for r in rows:
            writer.writerow([_an_toan_csv(r[k]) for k in ("ma_de_tai", "ten_de_tai", "nganh", "ma_sv", "ho_ten_sv", "ma_gv", "trang_thai", "diem_trung_max", "ngay_dang_ky", "dot")])
        ten = f"danh_sach_de_tai{hau_to}.csv"
    else:
        raise db.LoiNghiepVu(404, "BAO_CAO_KHONG_TON_TAI", f"Không hỗ trợ xuất CSV loại '{loai}'.")

    return ten, buf.getvalue().encode("utf-8-sig")
