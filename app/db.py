"""Tầng cơ sở dữ liệu SQLite (WAL, ràng buộc toàn vẹn và giao dịch nguyên tử).

Nguyên tắc:
- 100% câu lệnh SQL dùng tham số `?`, tuyệt đối không nối chuỗi đầu vào người dùng.
- Cưỡng chế hạn mức GVHD bằng hai lớp:
  1) Giao dịch nguyên tử `BEGIN IMMEDIATE` với `UPDATE ... WHERE so_sv_hien_tai < han_muc`
  2) Trigger `trg_chan_vuot_han_muc_gv` và ràng buộc `CHECK (so_sv_hien_tai <= han_muc)`
"""
import csv
import json
import random
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import config

LUOC_DO_SQL = """
CREATE TABLE IF NOT EXISTS giang_vien (
    ma_gv TEXT PRIMARY KEY,
    ho_ten TEXT NOT NULL,
    hoc_vi TEXT NOT NULL,
    nganh TEXT NOT NULL,
    chuyen_mon TEXT NOT NULL,
    han_muc INTEGER NOT NULL CHECK (han_muc > 0),
    so_sv_hien_tai INTEGER NOT NULL DEFAULT 0 CHECK (so_sv_hien_tai >= 0 AND so_sv_hien_tai <= han_muc),
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS de_tai (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_de_tai TEXT UNIQUE NOT NULL,
    ten_de_tai TEXT NOT NULL,
    tom_tat TEXT NOT NULL,
    tu_khoa TEXT NOT NULL DEFAULT '',
    nganh TEXT NOT NULL,
    ma_sv TEXT NOT NULL,
    ho_ten_sv TEXT NOT NULL,
    ma_gv TEXT NOT NULL REFERENCES giang_vien(ma_gv),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('da_duyet', 'cho_duyet', 'tu_choi', 'luu_tru')),
    diem_trung_max REAL NOT NULL DEFAULT 0.0,
    de_tai_trung_ma TEXT NOT NULL DEFAULT '',
    ly_do_canh_bao TEXT NOT NULL DEFAULT '',
    ngay_dang_ky TEXT NOT NULL,
    dot TEXT NOT NULL DEFAULT '2026-HK2'
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_de_tai_sv_hoat_dong
ON de_tai(ma_sv)
WHERE trang_thai IN ('da_duyet', 'cho_duyet');

CREATE TRIGGER IF NOT EXISTS trg_chan_vuot_han_muc_gv
BEFORE INSERT ON de_tai
WHEN NEW.trang_thai IN ('da_duyet', 'cho_duyet')
BEGIN
    SELECT CASE
        WHEN (SELECT COUNT(*) FROM de_tai WHERE ma_gv = NEW.ma_gv AND trang_thai IN ('da_duyet', 'cho_duyet'))
             >= (SELECT han_muc FROM giang_vien WHERE ma_gv = NEW.ma_gv)
        THEN RAISE(ABORT, 'VUOT_HAN_MUC_GVHD')
    END;
END;

CREATE TABLE IF NOT EXISTS moc_tien_do (
    ma_moc TEXT PRIMARY KEY,
    ten_moc TEXT NOT NULL,
    han_nop TEXT NOT NULL,
    mo_ta TEXT NOT NULL DEFAULT '',
    thu_tu INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS nop_bai (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sv TEXT NOT NULL,
    ma_de_tai TEXT NOT NULL,
    ma_moc TEXT NOT NULL REFERENCES moc_tien_do(ma_moc),
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('da_nop', 'nop_tre', 'chua_nop')),
    ngay_nop TEXT NOT NULL DEFAULT '',
    ghi_chu TEXT NOT NULL DEFAULT '',
    UNIQUE (ma_sv, ma_moc)
);

CREATE TABLE IF NOT EXISTS nhac_moc_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sv TEXT NOT NULL,
    ma_moc TEXT NOT NULL REFERENCES moc_tien_do(ma_moc),
    loai_nhac TEXT NOT NULL CHECK (loai_nhac IN ('sap_den_han', 'nop_tre')),
    ngay_gui TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    khoa_chong_trung TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS hang_doi_gia_han (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sv TEXT NOT NULL,
    ma_de_tai TEXT NOT NULL,
    ma_moc TEXT NOT NULL REFERENCES moc_tien_do(ma_moc),
    so_ngay_xin INTEGER NOT NULL CHECK (so_ngay_xin BETWEEN 1 AND 7),
    ly_do TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'cho_duyet' CHECK (trang_thai IN ('cho_duyet', 'da_duyet', 'tu_choi')),
    nguoi_duyet TEXT NOT NULL DEFAULT '',
    ghi_chu_duyet TEXT NOT NULL DEFAULT '',
    ngay_tao TEXT NOT NULL,
    ngay_duyet TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS de_xuat_ghi_ai (
    ma_xac_nhan TEXT PRIMARY KEY,
    hanh_dong TEXT NOT NULL,
    tham_so_json TEXT NOT NULL,
    nguoi_yeu_cau TEXT NOT NULL,
    mo_ta TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'cho_xac_nhan' CHECK (trang_thai IN ('cho_xac_nhan', 'da_thuc_thi', 'da_huy')),
    ngay_tao TEXT NOT NULL,
    ngay_xu_ly TEXT NOT NULL DEFAULT '',
    nguoi_xu_ly TEXT NOT NULL DEFAULT '',
    ket_qua_json TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS nhat_ky_he_thong (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thoi_gian TEXT NOT NULL,
    nguoi_thuc_hien TEXT NOT NULL,
    hanh_dong TEXT NOT NULL,
    doi_tuong TEXT NOT NULL,
    chi_tiet_json TEXT NOT NULL
);
"""


class LoiNghiepVu(Exception):
    """Lỗi nghiệp vụ có mã HTTP và mã lỗi chuẩn."""

    def __init__(self, status_code: int, ma_loi: str, thong_bao: str, chi_tiet: dict | None = None):
        super().__init__(thong_bao)
        self.status_code = status_code
        self.ma_loi = ma_loi
        self.thong_bao = thong_bao
        self.chi_tiet = chi_tiet or {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _mo_ket_noi(db_path: str | None = None, autocommit: bool = False) -> sqlite3.Connection:
    duong_dan = db_path or config.lay_db_path()
    Path(duong_dan).parent.mkdir(parents=True, exist_ok=True)
    isolation = None if autocommit else ""
    conn = sqlite3.connect(duong_dan, timeout=30.0, isolation_level=isolation, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


_da_nap_csdl: set[tuple[str, str]] = set()


@contextmanager
def ket_noi(db_path: str | None = None):
    conn = _mo_ket_noi(db_path, autocommit=False)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def khoi_tao_csdl(db_path: str | None = None) -> None:
    with ket_noi(db_path) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(LUOC_DO_SQL)


def ghi_nhat_ky(
    nguoi_thuc_hien: str,
    hanh_dong: str,
    doi_tuong: str,
    chi_tiet: dict | None = None,
    conn: sqlite3.Connection | None = None,
    db_path: str | None = None,
) -> None:
    payload = json.dumps(chi_tiet or {}, ensure_ascii=False)
    if conn is not None:
        conn.execute(
            "INSERT INTO nhat_ky_he_thong (thoi_gian, nguoi_thuc_hien, hanh_dong, doi_tuong, chi_tiet_json) "
            "VALUES (?, ?, ?, ?, ?)",
            (_now_iso(), nguoi_thuc_hien, hanh_dong, doi_tuong, payload),
        )
        return
    with ket_noi(db_path) as c:
        c.execute(
            "INSERT INTO nhat_ky_he_thong (thoi_gian, nguoi_thuc_hien, hanh_dong, doi_tuong, chi_tiet_json) "
            "VALUES (?, ?, ?, ?, ?)",
            (_now_iso(), nguoi_thuc_hien, hanh_dong, doi_tuong, payload),
        )


def nap_du_lieu_mau_neu_trong(db_path: str | None = None, data_dir: Path | None = None) -> bool:
    """Nạp dữ liệu CSV từ data/ vào CSDL nếu bảng giang_vien đang trống."""
    duong_dan_db = Path(db_path or config.lay_db_path())
    thu_muc = Path(data_dir) if data_dir else config.lay_data_dir()
    khoa_cache = (str(duong_dan_db.resolve()), str(thu_muc.resolve()))
    if khoa_cache in _da_nap_csdl and duong_dan_db.is_file():
        return False

    khoi_tao_csdl(db_path)
    gv_csv = thu_muc / "giang_vien.csv"
    dt_csv = thu_muc / "de_tai.csv"
    moc_csv = thu_muc / "moc_tien_do.csv"
    nop_csv = thu_muc / "nop_bai.csv"

    if not gv_csv.is_file():
        return False

    with ket_noi(db_path) as conn:
        da_co = conn.execute("SELECT COUNT(*) FROM giang_vien").fetchone()[0]
        if da_co > 0:
            _da_nap_csdl.add(khoa_cache)
            return False

        with open(gv_csv, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                conn.execute(
                    "INSERT INTO giang_vien (ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email) "
                    "VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
                    (
                        row["ma_gv"], row["ho_ten"], row["hoc_vi"], row["nganh"],
                        row["chuyen_mon"], int(row["han_muc"]), row["email"],
                    ),
                )

        if dt_csv.is_file():
            with open(dt_csv, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    trang_thai = row["trang_thai"]
                    if trang_thai in ("da_duyet", "cho_duyet"):
                        cur = conn.execute(
                            "UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 "
                            "WHERE ma_gv = ? AND so_sv_hien_tai < han_muc",
                            (row["ma_gv"],),
                        )
                        if cur.rowcount != 1:
                            raise RuntimeError(f"Dữ liệu mẫu vi phạm hạn mức của {row['ma_gv']}")
                    conn.execute(
                        "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, "
                        "ma_gv, trang_thai, ngay_dang_ky, dot) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            row["ma_de_tai"], row["ten_de_tai"], row["tom_tat"], row.get("tu_khoa", ""),
                            row["nganh"], row["ma_sv"], row["ho_ten_sv"], row["ma_gv"],
                            trang_thai, row["ngay_dang_ky"], row.get("dot", "2026-HK2"),
                        ),
                    )

        if moc_csv.is_file():
            with open(moc_csv, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    conn.execute(
                        "INSERT INTO moc_tien_do (ma_moc, ten_moc, han_nop, mo_ta, thu_tu) VALUES (?, ?, ?, ?, ?)",
                        (row["ma_moc"], row["ten_moc"], row["han_nop"], row.get("mo_ta", ""), int(row["thu_tu"])),
                    )

        if nop_csv.is_file():
            with open(nop_csv, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    conn.execute(
                        "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            row["ma_sv"], row["ma_de_tai"], row["ma_moc"],
                            row["trang_thai"], row.get("ngay_nop", ""), row.get("ghi_chu", ""),
                        ),
                    )

        ghi_nhat_ky(
            "he_thong", "nap_du_lieu_mau", "csdl",
            {"nguon": str(thu_muc)}, conn=conn,
        )
    _da_nap_csdl.add(khoa_cache)
    return True


def lay_danh_sach_de_tai_de_so_sanh(db_path: str | None = None) -> list[dict]:
    with ket_noi(db_path) as conn:
        rows = conn.execute(
            "SELECT ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ma_gv, trang_thai, dot "
            "FROM de_tai WHERE trang_thai IN ('da_duyet', 'cho_duyet', 'luu_tru')"
        ).fetchall()
    return [dict(r) for r in rows]


def dang_ky_de_tai_nguyen_tu(
    ten_de_tai: str,
    tom_tat: str,
    tu_khoa: str,
    nganh: str,
    ma_sv: str,
    ho_ten_sv: str,
    ma_gv: str,
    trang_thai: str,
    diem_trung_max: float = 0.0,
    de_tai_trung_ma: str = "",
    ly_do_canh_bao: str = "",
    nguoi_thuc_hien: str | None = None,
    db_path: str | None = None,
) -> dict:
    """Đăng ký đề tài kèm giữ chỗ hạn mức GVHD nguyên tử trong BEGIN IMMEDIATE."""
    if trang_thai not in ("da_duyet", "cho_duyet"):
        raise ValueError("Trạng thái đăng ký hợp lệ phải là 'da_duyet' hoặc 'cho_duyet'.")

    ngay_hom_nay = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    nguoi = nguoi_thuc_hien or ma_sv

    for lan in range(30):
        conn = _mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                sv_ton_tai = conn.execute(
                    "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
                    (ma_sv,),
                ).fetchone()
                if sv_ton_tai:
                    raise LoiNghiepVu(
                        409,
                        "SV_DA_DANG_KY",
                        f"Sinh viên {ma_sv} đã có đề tài đang hoạt động ({sv_ton_tai['ma_de_tai']}).",
                        {"ma_de_tai_hien_tai": sv_ton_tai["ma_de_tai"]},
                    )

                gv_row = conn.execute(
                    "SELECT ma_gv, ho_ten, han_muc, so_sv_hien_tai FROM giang_vien WHERE ma_gv = ?",
                    (ma_gv,),
                ).fetchone()
                if not gv_row:
                    raise LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên {ma_gv}.")

                cur = conn.execute(
                    "UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 "
                    "WHERE ma_gv = ? AND so_sv_hien_tai < han_muc",
                    (ma_gv,),
                )
                if cur.rowcount != 1:
                    raise LoiNghiepVu(
                        409,
                        "VUOT_HAN_MUC_GVHD",
                        f"Giảng viên {ma_gv} đã đạt hạn mức tối đa ({gv_row['han_muc']} sinh viên).",
                        {"ma_gv": ma_gv, "han_muc": gv_row["han_muc"], "so_sv_hien_tai": gv_row["so_sv_hien_tai"]},
                    )

                so_tiep = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM de_tai").fetchone()[0]
                ma_de_tai = f"DT{so_tiep:04d}"
                while conn.execute("SELECT 1 FROM de_tai WHERE ma_de_tai = ?", (ma_de_tai,)).fetchone():
                    so_tiep += 1
                    ma_de_tai = f"DT{so_tiep:04d}"

                conn.execute(
                    "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, "
                    "ma_gv, trang_thai, diem_trung_max, de_tai_trung_ma, ly_do_canh_bao, ngay_dang_ky, dot) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-HK2')",
                    (
                        ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv,
                        ma_gv, trang_thai, round(float(diem_trung_max), 4),
                        de_tai_trung_ma, ly_do_canh_bao, ngay_hom_nay,
                    ),
                )

                # Khởi tạo trạng thái mốc cho sinh viên nếu đã có danh mục mốc
                ds_moc = conn.execute("SELECT ma_moc FROM moc_tien_do").fetchall()
                for m in ds_moc:
                    tt_m = "da_nop" if m["ma_moc"] == "M1" and trang_thai == "da_duyet" else "chua_nop"
                    ngay_m = ngay_hom_nay if tt_m == "da_nop" else ""
                    conn.execute(
                        "INSERT OR IGNORE INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (ma_sv, ma_de_tai, m["ma_moc"], tt_m, ngay_m, "Khởi tạo khi đăng ký"),
                    )

                gv_sau = conn.execute(
                    "SELECT so_sv_hien_tai, han_muc FROM giang_vien WHERE ma_gv = ?",
                    (ma_gv,),
                ).fetchone()

                ghi_nhat_ky(
                    nguoi,
                    "dang_ky_de_tai",
                    ma_de_tai,
                    {
                        "ma_sv": ma_sv,
                        "ma_gv": ma_gv,
                        "trang_thai": trang_thai,
                        "diem_trung_max": round(float(diem_trung_max), 4),
                    },
                    conn=conn,
                )

                conn.execute("COMMIT")
                return {
                    "ma_de_tai": ma_de_tai,
                    "ten_de_tai": ten_de_tai,
                    "ma_sv": ma_sv,
                    "ma_gv": ma_gv,
                    "trang_thai": trang_thai,
                    "diem_trung_max": round(float(diem_trung_max), 4),
                    "de_tai_trung_ma": de_tai_trung_ma,
                    "ly_do_canh_bao": ly_do_canh_bao,
                    "gv_so_sv_hien_tai": gv_sau["so_sv_hien_tai"],
                    "gv_han_muc": gv_sau["han_muc"],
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
                raise LoiNghiepVu(409, "VUOT_HAN_MUC_GVHD", f"Giảng viên {ma_gv} đã đạt hạn mức tối đa.") from exc
            if "uq_de_tai_sv_hoat_dong" in msg:
                raise LoiNghiepVu(409, "SV_DA_DANG_KY", f"Sinh viên {ma_sv} đã có đề tài đang hoạt động.") from exc
            raise
        finally:
            conn.close()

    raise LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")
