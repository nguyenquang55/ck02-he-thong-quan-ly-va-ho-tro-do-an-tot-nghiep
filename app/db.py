"""Tầng cơ sở dữ liệu SQLite (WAL, ràng buộc toàn vẹn và giao dịch nguyên tử).

Nguyên tắc:
- 100% câu lệnh SQL dùng tham số `?`, tuyệt đối không nối chuỗi đầu vào người dùng.
- Cưỡng chế hạn mức GVHD bằng hai lớp:
  1) Giao dịch nguyên tử `BEGIN IMMEDIATE` với `UPDATE ... WHERE so_sv_hien_tai < han_muc`
  2) Trigger `trg_chan_vuot_han_muc_gv` và ràng buộc `CHECK (so_sv_hien_tai <= han_muc)`
"""
import csv
import hashlib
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
    dot TEXT NOT NULL DEFAULT '2026-HK2',
    xac_nhan_gv TEXT NOT NULL DEFAULT 'da_nhan',
    ghi_chu_gv TEXT NOT NULL DEFAULT ''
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
    ten_tep TEXT NOT NULL DEFAULT '',
    sha256_tep TEXT NOT NULL DEFAULT '',
    dat_chuan_docx INTEGER NOT NULL DEFAULT 0 CHECK (dat_chuan_docx IN (0, 1)),
    tong_loi_docx INTEGER NOT NULL DEFAULT 0,
    duong_dan_tep TEXT NOT NULL DEFAULT '',
    han_nop_hieu_luc TEXT NOT NULL DEFAULT '',
    danh_gia_gv TEXT NOT NULL DEFAULT 'chua_danh_gia',
    nhan_xet_gv TEXT NOT NULL DEFAULT '',
    ngay_danh_gia_gv TEXT NOT NULL DEFAULT '',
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
    ngay_duyet TEXT NOT NULL DEFAULT '',
    y_kien_gv TEXT NOT NULL DEFAULT 'chua_co_y_kien',
    ghi_chu_gv TEXT NOT NULL DEFAULT '',
    nguoi_y_kien_gv TEXT NOT NULL DEFAULT '',
    tep_minh_chung TEXT NOT NULL DEFAULT '',
    sha256_minh_chung TEXT NOT NULL DEFAULT '',
    duong_dan_minh_chung TEXT NOT NULL DEFAULT '',
    ngay_xin_tham_chieu TEXT NOT NULL DEFAULT ''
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

CREATE TABLE IF NOT EXISTS tai_khoan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten_dang_nhap TEXT UNIQUE NOT NULL,
    mat_khau_hash TEXT NOT NULL,
    ho_ten TEXT NOT NULL,
    vai_tro TEXT NOT NULL CHECK (vai_tro IN ('sinh_vien', 'giang_vien', 'thu_ky_khoa', 'chu_tich_hd', 'admin')),
    ma_lien_ket TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'hoat_dong' CHECK (trang_thai IN ('hoat_dong', 'khoa')),
    ty_le_tin_chi REAL NOT NULL DEFAULT 90.0,
    bi_ky_luat INTEGER NOT NULL DEFAULT 0 CHECK (bi_ky_luat IN (0, 1)),
    ngay_tao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS phien_dang_nhap (
    token_hash TEXT PRIMARY KEY,
    tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id) ON DELETE CASCADE,
    het_han_luc TEXT NOT NULL,
    da_thu_hoi INTEGER NOT NULL DEFAULT 0 CHECK (da_thu_hoi IN (0, 1)),
    tao_luc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hoi_dong (
    ma_hd TEXT PRIMARY KEY,
    ten_hoi_dong TEXT NOT NULL,
    nganh TEXT NOT NULL,
    ngay_bao_ve TEXT NOT NULL,
    phong TEXT NOT NULL DEFAULT '',
    chu_tich TEXT NOT NULL,
    thu_ky_hd TEXT NOT NULL DEFAULT '',
    uy_vien_json TEXT NOT NULL DEFAULT '[]',
    trang_thai TEXT NOT NULL DEFAULT 'du_kien' CHECK (trang_thai IN ('du_kien', 'dang_dien_ra', 'da_chot')),
    dot TEXT NOT NULL DEFAULT '2026-HK2',
    ngay_tao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS phan_cong_bao_ve (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_hd TEXT NOT NULL REFERENCES hoi_dong(ma_hd) ON DELETE CASCADE,
    ma_de_tai TEXT UNIQUE NOT NULL REFERENCES de_tai(ma_de_tai),
    ma_sv TEXT NOT NULL,
    ma_gv_huong_dan TEXT NOT NULL REFERENCES giang_vien(ma_gv),
    ma_gv_phan_bien TEXT NOT NULL REFERENCES giang_vien(ma_gv),
    diem_gvhd REAL CHECK (diem_gvhd IS NULL OR (diem_gvhd >= 0 AND diem_gvhd <= 10)),
    diem_gvpb REAL CHECK (diem_gvpb IS NULL OR (diem_gvpb >= 0 AND diem_gvpb <= 10)),
    diem_hoi_dong REAL CHECK (diem_hoi_dong IS NULL OR (diem_hoi_dong >= 0 AND diem_hoi_dong <= 10)),
    diem_tong_ket REAL,
    xep_loai TEXT NOT NULL DEFAULT '',
    nhan_xet_hd TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'da_phan_cong' CHECK (trang_thai IN ('da_phan_cong', 'da_cham', 'da_chot')),
    nguoi_phan_cong TEXT NOT NULL,
    ngay_tao TEXT NOT NULL,
    ngay_chot TEXT NOT NULL DEFAULT '',
    CHECK (ma_gv_phan_bien != ma_gv_huong_dan)
);

CREATE TABLE IF NOT EXISTS dot_do_an (
    ma_dot TEXT PRIMARY KEY,
    ten_dot TEXT NOT NULL,
    ngay_bat_dau TEXT NOT NULL,
    ngay_ket_thuc TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'dang_mo' CHECK (trang_thai IN ('dang_mo', 'da_dong')),
    la_dot_hien_tai INTEGER NOT NULL DEFAULT 0 CHECK (la_dot_hien_tai IN (0, 1)),
    ngay_tao TEXT NOT NULL,
    ngay_dong TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS khieu_nai (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_khieu_nai TEXT UNIQUE NOT NULL,
    nguoi_gui TEXT NOT NULL,
    vai_tro_gui TEXT NOT NULL CHECK (vai_tro_gui IN ('sinh_vien', 'giang_vien')),
    loai_khieu_nai TEXT NOT NULL CHECK (loai_khieu_nai IN ('trung_de_tai', 'gia_han', 'danh_gia_moc', 'hoi_dong', 'khac')),
    doi_tuong TEXT NOT NULL DEFAULT '',
    tieu_de TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'moi_tiep_nhan' CHECK (trang_thai IN ('moi_tiep_nhan', 'dang_xu_ly', 'da_giai_quyet', 'tu_choi')),
    han_phan_hoi TEXT NOT NULL,
    nguoi_xu_ly TEXT NOT NULL DEFAULT '',
    phan_hoi TEXT NOT NULL DEFAULT '',
    ngay_tao TEXT NOT NULL,
    ngay_xu_ly TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS de_tai_goi_y (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_goi_y TEXT UNIQUE NOT NULL,
    ten_de_tai TEXT NOT NULL,
    tom_tat TEXT NOT NULL,
    tu_khoa TEXT NOT NULL DEFAULT '',
    nganh TEXT NOT NULL,
    yeu_cau_ky_nang TEXT NOT NULL DEFAULT '',
    ma_gv TEXT NOT NULL REFERENCES giang_vien(ma_gv),
    so_suat INTEGER NOT NULL DEFAULT 1 CHECK (so_suat BETWEEN 1 AND 5),
    da_nhan_suat INTEGER NOT NULL DEFAULT 0 CHECK (da_nhan_suat >= 0 AND da_nhan_suat <= so_suat),
    trang_thai TEXT NOT NULL DEFAULT 'mo' CHECK (trang_thai IN ('mo', 'da_du', 'dong')),
    dot TEXT NOT NULL DEFAULT '2026-HK2',
    ngay_tao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lich_su_rag (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten_dang_nhap TEXT NOT NULL,
    cau_hoi TEXT NOT NULL,
    tra_loi TEXT NOT NULL,
    che_do TEXT NOT NULL DEFAULT 'offline',
    diem_lien_quan_max REAL NOT NULL DEFAULT 0.0,
    nguon_json TEXT NOT NULL DEFAULT '[]',
    ngoai_pham_vi INTEGER NOT NULL DEFAULT 0 CHECK (ngoai_pham_vi IN (0, 1)),
    thoi_gian TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_de_tai_gv_tt ON de_tai(ma_gv, trang_thai);
CREATE INDEX IF NOT EXISTS idx_nop_bai_dt ON nop_bai(ma_de_tai);
CREATE INDEX IF NOT EXISTS idx_gia_han_sv_moc_tt ON hang_doi_gia_han(ma_sv, ma_moc, trang_thai);
CREATE INDEX IF NOT EXISTS idx_phien_tk ON phien_dang_nhap(tai_khoan_id);
CREATE INDEX IF NOT EXISTS idx_nhat_ky_tg ON nhat_ky_he_thong(thoi_gian DESC);
CREATE INDEX IF NOT EXISTS idx_pcbv_hd ON phan_cong_bao_ve(ma_hd);
CREATE INDEX IF NOT EXISTS idx_pcbv_gvpb ON phan_cong_bao_ve(ma_gv_phan_bien);
CREATE INDEX IF NOT EXISTS idx_khieu_nai_tt ON khieu_nai(trang_thai, han_phan_hoi);
CREATE INDEX IF NOT EXISTS idx_goi_y_nganh_tt ON de_tai_goi_y(nganh, trang_thai);
CREATE INDEX IF NOT EXISTS idx_lich_su_rag_user ON lich_su_rag(ten_dang_nhap, id);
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


def _dam_bao_cot_mo_rong(conn: sqlite3.Connection) -> None:
    """Nâng cấp an toàn cột mới cho các bảng hiện có trên CSDL cũ nếu chưa có."""
    bo_sung = {
        "nop_bai": [
            ("ten_tep", "TEXT NOT NULL DEFAULT ''"),
            ("sha256_tep", "TEXT NOT NULL DEFAULT ''"),
            ("dat_chuan_docx", "INTEGER NOT NULL DEFAULT 0"),
            ("tong_loi_docx", "INTEGER NOT NULL DEFAULT 0"),
            ("duong_dan_tep", "TEXT NOT NULL DEFAULT ''"),
            ("han_nop_hieu_luc", "TEXT NOT NULL DEFAULT ''"),
            ("danh_gia_gv", "TEXT NOT NULL DEFAULT 'chua_danh_gia'"),
            ("nhan_xet_gv", "TEXT NOT NULL DEFAULT ''"),
            ("ngay_danh_gia_gv", "TEXT NOT NULL DEFAULT ''"),
        ],
        "tai_khoan": [
            ("ty_le_tin_chi", "REAL NOT NULL DEFAULT 90.0"),
            ("bi_ky_luat", "INTEGER NOT NULL DEFAULT 0"),
        ],
        "de_tai": [
            ("xac_nhan_gv", "TEXT NOT NULL DEFAULT 'da_nhan'"),
            ("ghi_chu_gv", "TEXT NOT NULL DEFAULT ''"),
        ],
        "hang_doi_gia_han": [
            ("y_kien_gv", "TEXT NOT NULL DEFAULT 'chua_co_y_kien'"),
            ("ghi_chu_gv", "TEXT NOT NULL DEFAULT ''"),
            ("nguoi_y_kien_gv", "TEXT NOT NULL DEFAULT ''"),
            ("tep_minh_chung", "TEXT NOT NULL DEFAULT ''"),
            ("sha256_minh_chung", "TEXT NOT NULL DEFAULT ''"),
            ("duong_dan_minh_chung", "TEXT NOT NULL DEFAULT ''"),
            ("ngay_xin_tham_chieu", "TEXT NOT NULL DEFAULT ''"),
        ],
    }
    for bang, cac_cot in bo_sung.items():
        cot_hien_co = {r[1] for r in conn.execute(f"PRAGMA table_info({bang})").fetchall()}
        for ten_cot, kieu in cac_cot:
            if ten_cot not in cot_hien_co:
                conn.execute(f"ALTER TABLE {bang} ADD COLUMN {ten_cot} {kieu}")

    # Nâng cấp ràng buộc CHECK cho tai_khoan để bổ sung vai trò 'admin' trên CSDL cũ (giữ nguyên ID & dữ liệu)
    tk_sql_row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='tai_khoan'").fetchone()
    if tk_sql_row and tk_sql_row[0] and "'admin'" not in tk_sql_row[0]:
        conn.execute("PRAGMA foreign_keys=OFF")
        try:
            conn.execute(
                """
                CREATE TABLE tai_khoan_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ten_dang_nhap TEXT UNIQUE NOT NULL,
                    mat_khau_hash TEXT NOT NULL,
                    ho_ten TEXT NOT NULL,
                    vai_tro TEXT NOT NULL CHECK (vai_tro IN ('sinh_vien', 'giang_vien', 'thu_ky_khoa', 'chu_tich_hd', 'admin')),
                    ma_lien_ket TEXT NOT NULL DEFAULT '',
                    trang_thai TEXT NOT NULL DEFAULT 'hoat_dong' CHECK (trang_thai IN ('hoat_dong', 'khoa')),
                    ty_le_tin_chi REAL NOT NULL DEFAULT 90.0,
                    bi_ky_luat INTEGER NOT NULL DEFAULT 0 CHECK (bi_ky_luat IN (0, 1)),
                    ngay_tao TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT INTO tai_khoan_new
                    (id, ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao)
                SELECT id, ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao
                  FROM tai_khoan
                """
            )
            conn.execute("DROP TABLE tai_khoan")
            conn.execute("ALTER TABLE tai_khoan_new RENAME TO tai_khoan")
        finally:
            conn.execute("PRAGMA foreign_keys=ON")

    # Đảm bảo luôn tồn tại tài khoản quản trị hệ thống mặc định ('admin' / 'ck02@2026')
    co_tai_khoan = conn.execute("SELECT COUNT(*) FROM tai_khoan").fetchone()[0]
    if co_tai_khoan > 0:
        salt = hashlib.sha256(b"2026:admin").digest()[:16]
        dk = hashlib.scrypt(b"ck02@2026", salt=salt, n=8192, r=8, p=1, dklen=32)
        admin_hash = f"scrypt${salt.hex()}${dk.hex()}"
        conn.execute(
            "INSERT OR IGNORE INTO tai_khoan "
            "(ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao) "
            "VALUES ('admin', ?, 'Quản trị viên hệ thống', 'admin', 'admin', 'hoat_dong', 100.0, 0, '2026-03-01T08:00:00Z')",
            (admin_hash,),
        )

    # Bảo đảm luôn có ít nhất 1 đợt đồ án mặc định trên CSDL cũ/mới
    da_co_dot = conn.execute("SELECT COUNT(*) FROM dot_do_an").fetchone()[0]
    if da_co_dot == 0:
        conn.execute(
            "INSERT OR IGNORE INTO dot_do_an (ma_dot, ten_dot, ngay_bat_dau, ngay_ket_thuc, trang_thai, la_dot_hien_tai, ngay_tao) "
            "VALUES (?, ?, '2026-03-01', '2026-06-30', 'dang_mo', 1, ?)",
            (config.DOT_HIEN_TAI, f"Đợt Đồ án Tốt nghiệp {config.DOT_HIEN_TAI}", _now_iso()),
        )


def lay_dot_hien_tai(conn: sqlite3.Connection | None = None, db_path: str | None = None) -> str:
    """Lấy mã đợt đồ án đang kích hoạt hiện tại trong CSDL (fallback config.DOT_HIEN_TAI)."""
    if conn is not None:
        row = conn.execute(
            "SELECT ma_dot FROM dot_do_an WHERE la_dot_hien_tai = 1 ORDER BY ngay_tao DESC LIMIT 1"
        ).fetchone()
        return row["ma_dot"] if row else config.DOT_HIEN_TAI
    with ket_noi(db_path) as c:
        row = c.execute(
            "SELECT ma_dot FROM dot_do_an WHERE la_dot_hien_tai = 1 ORDER BY ngay_tao DESC LIMIT 1"
        ).fetchone()
    return row["ma_dot"] if row else config.DOT_HIEN_TAI


def kiem_tra_dieu_kien_sv(conn: sqlite3.Connection, ma_sv: str) -> None:
    """Kiểm tra điều kiện học vụ đầu vào theo [Điều 1, Khoản 2]: >= 85% tín chỉ & không bị kỷ luật."""
    row = conn.execute(
        "SELECT ty_le_tin_chi, bi_ky_luat FROM tai_khoan WHERE ma_lien_ket = ? AND vai_tro = 'sinh_vien' LIMIT 1",
        (ma_sv,),
    ).fetchone()
    if row is None:
        return
    if int(row["bi_ky_luat"]) == 1:
        raise LoiNghiepVu(
            403,
            "SV_BI_KY_LUAT",
            f"Sinh viên {ma_sv} đang trong thời gian bị kỷ luật đình chỉ học tập ([Điều 1, Khoản 2]).",
        )
    if float(row["ty_le_tin_chi"]) < 85.0:
        raise LoiNghiepVu(
            403,
            "KHONG_DU_TIN_CHI",
            f"Sinh viên {ma_sv} mới tích lũy {float(row['ty_le_tin_chi']):.1f}% tín chỉ (yêu cầu tối thiểu 85% theo [Điều 1, Khoản 2]).",
            {"ty_le_tin_chi": float(row["ty_le_tin_chi"]), "nguong_toi_thieu": 85.0},
        )


def khoi_tao_csdl(db_path: str | None = None) -> None:
    with ket_noi(db_path) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(LUOC_DO_SQL)
        _dam_bao_cot_mo_rong(conn)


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
            _nap_goi_y_mac_dinh_neu_trong(conn)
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

        tk_csv = thu_muc / "tai_khoan.csv"
        if tk_csv.is_file():
            with open(tk_csv, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    conn.execute(
                        "INSERT OR IGNORE INTO tai_khoan "
                        "(ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai, ngay_tao) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            row["ten_dang_nhap"], row["mat_khau_hash"], row["ho_ten"],
                            row["vai_tro"], row["ma_lien_ket"], row.get("trang_thai", "hoat_dong"),
                            row.get("ngay_tao", "2026-03-01T08:00:00Z"),
                        ),
                    )

        _nap_goi_y_mac_dinh_neu_trong(conn)
        ghi_nhat_ky(
            "he_thong", "nap_du_lieu_mau", "csdl",
            {"nguon": str(thu_muc)}, conn=conn,
        )
    _da_nap_csdl.add(khoa_cache)
    return True


def _nap_goi_y_mac_dinh_neu_trong(conn: sqlite3.Connection) -> None:
    """Nạp 5 đề tài gợi ý mẫu (1 đề tài/ngành) nếu bảng de_tai_goi_y trống (không chiếm slot GVHD)."""
    if conn.execute("SELECT COUNT(*) FROM de_tai_goi_y").fetchone()[0] > 0:
        return
    mau = [
        ("GY001", "CNTT", "Nền tảng giám sát chất lượng không khí đô thị theo thời gian thực qua cảm biến LoRaWAN", "Thu thập, chuẩn hóa và trực quan hóa dữ liệu PM2.5, CO2 theo cụm trạm IoT với cảnh báo ngưỡng tự động.", "LoRaWAN, IoT, giám sát môi trường", "Python, MQTT, FastAPI"),
        ("GY002", "KHMT", "Phát hiện sớm sâu bệnh lá cà phê trên thiết bị biên bằng mạng nơ-ron gọn nhẹ", "Huấn luyện và lượng tử hóa mô hình thị giác máy tính chạy offline trên điện thoại phục vụ nông dân.", "thị giác máy tính, lượng tử hóa, nông nghiệp", "PyTorch, ONNX, Mobile"),
        ("GY003", "HTTT", "Hệ thống truy xuất nguồn gốc chuỗi cung ứng nông sản sạch ứng dụng sổ cái bất biến", "Quản lý lô hàng từ trang trại tới siêu thị với mã QR xác thực chống làm giả chứng từ kiểm định.", "chuỗi cung ứng, truy xuất nguồn gốc, QR", "SQL, REST API, React/JS"),
        ("GY004", "KTPM", "Công cụ tự động phân tích độ phủ kiểm thử đột biến và sinh ca biên cho microservice", "Tích hợp vào luồng CI giúp phát hiện điểm mù kiểm thử và đánh giá độ ổn định giao diện API.", "mutation testing, CI/CD, microservice", "Python/Java, Pytest, Docker"),
        ("GY005", "ATTT", "Hệ thống phát hiện tấn công leo thang đặc quyền trong cụm Kubernetes bằng phân tích eBPF", "Giám sát lời gọi hệ thống cấp nhân Linux theo thời gian thực và cảnh báo hành vi bất thường container.", "eBPF, Kubernetes, phát hiện xâm nhập", "Linux, Go/Python, Security"),
    ]
    dot_ht = lay_dot_hien_tai(conn=conn)
    ngay_tao = _now_iso()
    for ma_gy, nganh, ten, tom_tat, tu_khoa, ky_nang in mau:
        gv = conn.execute(
            "SELECT ma_gv FROM giang_vien WHERE nganh = ? AND so_sv_hien_tai < han_muc ORDER BY (han_muc - so_sv_hien_tai) DESC, ma_gv ASC LIMIT 1",
            (nganh,),
        ).fetchone()
        if not gv:
            gv = conn.execute("SELECT ma_gv FROM giang_vien ORDER BY ma_gv ASC LIMIT 1").fetchone()
        if not gv:
            continue
        conn.execute(
            "INSERT OR IGNORE INTO de_tai_goi_y "
            "(ma_goi_y, ten_de_tai, tom_tat, tu_khoa, nganh, yeu_cau_ky_nang, ma_gv, so_suat, da_nhan_suat, trang_thai, dot, ngay_tao) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 2, 0, 'mo', ?, ?)",
            (ma_gy, ten, tom_tat, tu_khoa, nganh, ky_nang, gv["ma_gv"], dot_ht, ngay_tao),
        )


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
                kiem_tra_dieu_kien_sv(conn, ma_sv)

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

                dot_ht = lay_dot_hien_tai(conn=conn)
                conn.execute(
                    "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, "
                    "ma_gv, trang_thai, diem_trung_max, de_tai_trung_ma, ly_do_canh_bao, ngay_dang_ky, dot, xac_nhan_gv) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv,
                        ma_gv, trang_thai, round(float(diem_trung_max), 4),
                        de_tai_trung_ma, ly_do_canh_bao, ngay_hom_nay, dot_ht, "cho_xac_nhan",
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


def duyet_de_tai_trong_kho(
    ma_de_tai: str,
    chap_nhan: bool,
    nguoi_duyet: str,
    ghi_chu: str = "",
    ma_gv_kiem_tra: str | None = None,
    db_path: str | None = None,
) -> dict:
    """Phê duyệt hoặc từ chối đề tài đang ở trạng thái cho_duyet (GVHD phụ trách hoặc Thư ký khoa)."""
    ma_dt = ma_de_tai.strip().upper()
    trang_thai_moi = "da_duyet" if chap_nhan else "tu_choi"
    with ket_noi(db_path) as conn:
        row = conn.execute(
            "SELECT ma_de_tai, ma_sv, ma_gv, trang_thai FROM de_tai WHERE ma_de_tai = ?",
            (ma_dt,),
        ).fetchone()
        if row is None:
            raise LoiNghiepVu(404, "KHONG_TIM_THAY_DE_TAI", f"Không tìm thấy đề tài {ma_dt}.")
        if ma_gv_kiem_tra and row["ma_gv"] != ma_gv_kiem_tra:
            raise LoiNghiepVu(403, "KHONG_CO_QUYEN", f"Giảng viên {ma_gv_kiem_tra} không phụ trách đề tài {ma_dt}.")
        if row["trang_thai"] != "cho_duyet":
            raise LoiNghiepVu(409, "DA_XU_LY", f"Đề tài {ma_dt} đang ở trạng thái '{row['trang_thai']}', không thể duyệt lại.")

        conn.execute("UPDATE de_tai SET trang_thai = ? WHERE ma_de_tai = ?", (trang_thai_moi, ma_dt))
        if not chap_nhan:
            conn.execute(
                "UPDATE giang_vien SET so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1) WHERE ma_gv = ?",
                (row["ma_gv"],),
            )
        else:
            ngay_m = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            conn.execute(
                "UPDATE nop_bai SET trang_thai = 'da_nop', ngay_nop = ? "
                "WHERE ma_de_tai = ? AND ma_moc = 'M1' AND trang_thai = 'chua_nop'",
                (ngay_m, ma_dt),
            )

        ghi_nhat_ky(
            nguoi_duyet,
            "duyet_de_tai",
            ma_dt,
            {"chap_nhan": chap_nhan, "trang_thai_moi": trang_thai_moi, "ghi_chu": ghi_chu},
            conn=conn,
        )
    return {
        "ma_de_tai": ma_dt,
        "trang_thai": trang_thai_moi,
        "nguoi_duyet": nguoi_duyet,
        "ghi_chu": ghi_chu,
    }


def huy_de_tai_truoc_m2(
    ma_de_tai: str,
    nguoi_thuc_hien: str,
    ly_do: str = "",
    ma_sv_kiem_tra: str | None = None,
    la_thu_ky: bool = False,
    db_path: str | None = None,
) -> dict:
    """Hủy đề tài trước mốc M2 ([Điều 1, Khoản 3]) và hoàn trả hạn mức GVHD nguyên tử."""
    ma_dt = ma_de_tai.strip().upper()
    ly_do_sach = (ly_do or "").strip()
    if len(ly_do_sach) < 3:
        raise LoiNghiepVu(422, "THIEU_LY_DO", "Vui lòng nêu rõ lý do hủy đề tài.")

    for lan in range(30):
        conn = _mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT ma_de_tai, ma_sv, ma_gv, trang_thai FROM de_tai WHERE ma_de_tai = ?",
                    (ma_dt,),
                ).fetchone()
                if row is None:
                    raise LoiNghiepVu(404, "KHONG_TIM_THAY_DE_TAI", f"Không tìm thấy đề tài {ma_dt}.")
                if ma_sv_kiem_tra and row["ma_sv"] != ma_sv_kiem_tra:
                    raise LoiNghiepVu(403, "KHONG_CO_QUYEN", f"Bạn không phải chủ sở hữu đề tài {ma_dt}.")
                if row["trang_thai"] not in ("da_duyet", "cho_duyet"):
                    raise LoiNghiepVu(409, "DA_XU_LY", f"Đề tài {ma_dt} đang ở trạng thái '{row['trang_thai']}', không thể hủy.")

                if not la_thu_ky:
                    m2_row = conn.execute(
                        "SELECT nb.trang_thai, m.han_nop FROM moc_tien_do m "
                        "LEFT JOIN nop_bai nb ON nb.ma_moc = m.ma_moc AND nb.ma_sv = ? "
                        "WHERE m.ma_moc = 'M2'",
                        (row["ma_sv"],),
                    ).fetchone()
                    if m2_row and m2_row["trang_thai"] == "da_nop":
                        raise LoiNghiepVu(
                            409,
                            "DA_QUA_MOC_M2",
                            "Sinh viên đã nộp mốc M2 nên không thể tự hủy đề tài; vui lòng liên hệ Thư ký khoa ([Điều 1, Khoản 3]).",
                        )

                cur = conn.execute(
                    "UPDATE de_tai SET trang_thai = 'tu_choi' WHERE ma_de_tai = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
                    (ma_dt,),
                )
                if cur.rowcount != 1:
                    raise LoiNghiepVu(409, "DA_XU_LY", f"Đề tài {ma_dt} vừa được cập nhật trước đó.")

                conn.execute(
                    "UPDATE giang_vien SET so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1) WHERE ma_gv = ?",
                    (row["ma_gv"],),
                )
                conn.execute("DELETE FROM nop_bai WHERE ma_de_tai = ?", (ma_dt,))
                ghi_nhat_ky(
                    nguoi_thuc_hien,
                    "huy_de_tai",
                    ma_dt,
                    {"ma_sv": row["ma_sv"], "ma_gv": row["ma_gv"], "ly_do": ly_do_sach},
                    conn=conn,
                )
                conn.execute("COMMIT")
                return {
                    "ma_de_tai": ma_dt,
                    "ma_sv": row["ma_sv"],
                    "ma_gv": row["ma_gv"],
                    "trang_thai": "tu_choi",
                    "ly_do": ly_do_sach,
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

    raise LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")


def xac_nhan_gv_de_tai(
    ma_de_tai: str,
    dong_y: bool,
    nguoi_thuc_hien: str,
    ghi_chu: str = "",
    ma_gv_kiem_tra: str | None = None,
    db_path: str | None = None,
) -> dict:
    """GVHD phụ trách (hoặc Thư ký) xác nhận tiếp nhận hướng dẫn hoặc từ chối kèm hoàn trả slot nguyên tử."""
    ma_dt = ma_de_tai.strip().upper()
    ghi_chu_sach = (ghi_chu or "").strip()
    if not dong_y and len(ghi_chu_sach) < 3:
        raise LoiNghiepVu(422, "THIEU_LY_DO", "Vui lòng nêu rõ lý do khi từ chối nhận hướng dẫn đề tài.")

    for lan in range(30):
        conn = _mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT ma_de_tai, ma_sv, ma_gv, trang_thai, xac_nhan_gv FROM de_tai WHERE ma_de_tai = ?",
                    (ma_dt,),
                ).fetchone()
                if row is None:
                    raise LoiNghiepVu(404, "KHONG_TIM_THAY_DE_TAI", f"Không tìm thấy đề tài {ma_dt}.")
                if ma_gv_kiem_tra and row["ma_gv"] != ma_gv_kiem_tra:
                    raise LoiNghiepVu(403, "KHONG_CO_QUYEN", f"Giảng viên {ma_gv_kiem_tra} không phụ trách đề tài {ma_dt}.")
                if row["trang_thai"] not in ("da_duyet", "cho_duyet"):
                    raise LoiNghiepVu(
                        409,
                        "DA_XU_LY",
                        f"Đề tài {ma_dt} đang ở trạng thái '{row['trang_thai']}', không thể xác nhận hướng dẫn.",
                    )

                if dong_y:
                    conn.execute(
                        "UPDATE de_tai SET xac_nhan_gv = 'da_nhan', ghi_chu_gv = ? WHERE ma_de_tai = ?",
                        (ghi_chu_sach, ma_dt),
                    )
                    tt_sau = row["trang_thai"]
                    xn_sau = "da_nhan"
                else:
                    cur = conn.execute(
                        "UPDATE de_tai SET xac_nhan_gv = 'tu_choi', ghi_chu_gv = ?, trang_thai = 'tu_choi' "
                        "WHERE ma_de_tai = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
                        (ghi_chu_sach, ma_dt),
                    )
                    if cur.rowcount != 1:
                        raise LoiNghiepVu(409, "DA_XU_LY", f"Đề tài {ma_dt} vừa được cập nhật trước đó.")
                    conn.execute(
                        "UPDATE giang_vien SET so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1) WHERE ma_gv = ?",
                        (row["ma_gv"],),
                    )
                    tt_sau = "tu_choi"
                    xn_sau = "tu_choi"

                ghi_nhat_ky(
                    nguoi_thuc_hien,
                    "gv_xac_nhan_de_tai",
                    ma_dt,
                    {"dong_y": dong_y, "xac_nhan_gv": xn_sau, "trang_thai": tt_sau, "ghi_chu": ghi_chu_sach},
                    conn=conn,
                )
                conn.execute("COMMIT")
                return {
                    "ma_de_tai": ma_dt,
                    "ma_gv": row["ma_gv"],
                    "xac_nhan_gv": xn_sau,
                    "trang_thai": tt_sau,
                    "ghi_chu_gv": ghi_chu_sach,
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

    raise LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")
