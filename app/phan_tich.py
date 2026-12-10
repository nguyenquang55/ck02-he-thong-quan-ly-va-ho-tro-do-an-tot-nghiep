"""Phân tích dữ liệu, 4 phép kiểm hồ sơ dữ liệu, chỉ số tiến độ và biểu đồ trung thực (F5 — Buổi 8)."""
import sqlite3

from . import config

HO_SO = {
    "trung": """
        SELECT ma_sv, UPPER(TRIM(ma_moc)) AS ma_moc, COUNT(*) AS so_lan
          FROM nop_bai
         GROUP BY ma_sv, UPPER(TRIM(ma_moc))
        HAVING COUNT(*) > 1
    """,
    "khong_chuan": """
        SELECT id, ma_sv, ma_moc
          FROM nop_bai
         WHERE ma_moc <> UPPER(TRIM(ma_moc))
    """,
    "trong": """
        SELECT id, ma_sv, ma_moc
          FROM nop_bai
         WHERE TRIM(COALESCE(ngay_nop, '')) = ''
    """,
    "nguoi_la": """
        SELECT n.id, n.ma_sv, UPPER(TRIM(n.ma_moc)) AS ma_moc
          FROM nop_bai n
          LEFT JOIN de_tai d ON d.ma_sv = n.ma_sv AND d.trang_thai != 'da_huy'
         WHERE d.ma_sv IS NULL
    """,
}

CHI_SO = {
    "TL_SV_CO_DE_TAI": (
        "Sinh viên đã đăng ký đề tài hoạt động ÷ tổng sinh viên trong danh sách (%)",
        """
        SELECT COALESCE(
            COUNT(DISTINCT CASE WHEN d.trang_thai != 'da_huy' THEN d.ma_sv END) * 100.0
            / NULLIF((SELECT COUNT(*) FROM sinh_vien), 0),
            0.0
        )
          FROM de_tai d
        """,
    ),
    "TL_LAP_DAY_HAN_MUC": (
        "Tổng số đề tài đang hoạt động ÷ tổng hạn mức hướng dẫn của giảng viên (%)",
        """
        SELECT COALESCE(
            (SELECT COUNT(*) FROM de_tai WHERE trang_thai != 'da_huy') * 100.0
            / NULLIF((SELECT SUM(han_muc) FROM giang_vien), 0),
            0.0
        )
        """,
    ),
    "TL_NOP_DUNG_HAN_M2": (
        "Sinh viên có đề tài nộp M2 đúng hạn (bỏ trùng, chuẩn hóa mã mốc, bỏ ô trống, loại người lạ) ÷ số đề tài hoạt động (%)",
        """
        SELECT COALESCE(
            (
                SELECT COUNT(DISTINCT n.ma_sv)
                  FROM nop_bai n
                  JOIN de_tai d ON d.ma_sv = n.ma_sv AND d.trang_thai != 'da_huy'
                  JOIN moc_nop m ON m.ma_moc = UPPER(TRIM(n.ma_moc))
                 WHERE UPPER(TRIM(n.ma_moc)) = 'M2_TIEN_DO_GIUA_KY'
                   AND TRIM(COALESCE(n.ngay_nop, '')) <> ''
                   AND TRIM(n.ngay_nop) <= m.han_nop
            ) * 100.0
            / NULLIF((SELECT COUNT(*) FROM de_tai WHERE trang_thai != 'da_huy'), 0),
            0.0
        )
        """,
    ),
}


def ho_so(db: sqlite3.Connection) -> dict:
    return {k: [dict(r) for r in db.execute(q).fetchall()] for k, q in HO_SO.items()}


def chi_so(db: sqlite3.Connection) -> dict:
    kq = {}
    for k, (dinh_nghia, q) in CHI_SO.items():
        val = db.execute(q).fetchone()[0]
        kq[k] = {"dinh_nghia": dinh_nghia, "gia_tri": round(float(val or 0.0), 1)}
    return kq


def theo_giang_vien(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(
        """
        SELECT g.ma_gv, g.ho_ten, g.nganh, g.han_muc,
               COUNT(DISTINCT d.ma_dt) AS da_nhan,
               COUNT(DISTINCT CASE
                   WHEN n.ma_sv IS NOT NULL AND TRIM(COALESCE(n.ngay_nop, '')) <> ''
                        AND UPPER(TRIM(n.ma_moc)) = 'M2_TIEN_DO_GIUA_KY'
                   THEN d.ma_sv
               END) AS da_nop_m2
          FROM giang_vien g
          LEFT JOIN de_tai d ON d.ma_gv = g.ma_gv AND d.trang_thai != 'da_huy'
          LEFT JOIN nop_bai n ON n.ma_sv = d.ma_sv
         GROUP BY g.ma_gv
         ORDER BY g.ma_gv
        """
    ).fetchall()
    kq = []
    for r in rows:
        item = dict(r)
        item["ty_le_lap_day"] = round(item["da_nhan"] * 100.0 / item["han_muc"], 1) if item["han_muc"] else 0.0
        kq.append(item)
    return kq


def theo_nganh(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(
        """
        SELECT d.nganh,
               COUNT(DISTINCT d.ma_dt) AS so_de_tai,
               COUNT(DISTINCT CASE
                   WHEN TRIM(COALESCE(n.ngay_nop, '')) <> ''
                        AND UPPER(TRIM(n.ma_moc)) = 'M2_TIEN_DO_GIUA_KY'
                        AND TRIM(n.ngay_nop) <= m.han_nop
                   THEN d.ma_sv
               END) AS nop_m2_dung_han
          FROM de_tai d
          LEFT JOIN nop_bai n ON n.ma_sv = d.ma_sv
          LEFT JOIN moc_nop m ON m.ma_moc = UPPER(TRIM(n.ma_moc))
         WHERE d.trang_thai != 'da_huy'
         GROUP BY d.nganh
         ORDER BY d.nganh
        """
    ).fetchall()
    kq = []
    for r in rows:
        item = dict(r)
        item["ty_le_m2_dung_han"] = round(item["nop_m2_dung_han"] * 100.0 / item["so_de_tai"], 1) if item["so_de_tai"] else 0.0
        kq.append(item)
    return kq


def ve_bieu_do(db: sqlite3.Connection, tep=None) -> str:
    """Vẽ biểu đồ tỷ lệ nộp M2 đúng hạn theo ngành: trục tung từ 0, có cỡ mẫu n, có định nghĩa."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tep = tep or (config.OUT / "bieu_do_tien_do.png")
    ds = theo_nganh(db)
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)
    x = list(range(len(ds)))
    vals = [d["ty_le_m2_dung_han"] for d in ds]
    ax.bar(x, vals, color="#1f4e79", width=0.55)
    for i, d in enumerate(ds):
        ax.text(i, d["ty_le_m2_dung_han"] + 1.8, f"{d['ty_le_m2_dung_han']:.1f}%", ha="center", fontsize=9)
    nhan_x = [f"{d['nganh']}\n(n={d['so_de_tai']})" for d in ds]
    ax.set_xticks(x, nhan_x, fontsize=8.5)
    ax.set_ylim(0, 100)
    ax.set_ylabel("%")
    ax.set_title("Tỷ lệ sinh viên nộp M2 đúng hạn theo ngành", loc="left", fontsize=12, fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(
        0.01,
        0.01,
        "Định nghĩa: SV có đề tài hoạt động nộp M2_TIEN_DO_GIUA_KY ≤ hạn nộp (đã loại trùng, ô trống, người lạ) ÷ tổng đề tài ngành · Nguồn: de_tai.csv, nop_bai.csv",
        fontsize=7.5,
        color="#444",
    )
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(tep)
    plt.close(fig)
    return str(tep)
