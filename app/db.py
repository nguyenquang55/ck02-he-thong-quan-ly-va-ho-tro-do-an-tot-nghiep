"""Cơ sở dữ liệu SQLite WAL: lược đồ 9 bảng, ràng buộc toàn vẹn, nạp dữ liệu CSV và nhật ký quyết định."""
import csv
import sqlite3

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS giang_vien (
    ma_gv TEXT PRIMARY KEY,
    ho_ten TEXT NOT NULL,
    hoc_vi TEXT NOT NULL,
    nganh TEXT NOT NULL,
    linh_vuc TEXT NOT NULL,
    han_muc INTEGER NOT NULL CHECK (han_muc > 0)
);

CREATE TABLE IF NOT EXISTS sinh_vien (
    ma_sv TEXT PRIMARY KEY,
    ho_ten TEXT NOT NULL,
    lop TEXT NOT NULL,
    nganh TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS de_tai (
    ma_dt TEXT PRIMARY KEY,
    ma_sv TEXT NOT NULL,
    ma_gv TEXT NOT NULL REFERENCES giang_vien(ma_gv),
    ten_de_tai TEXT NOT NULL,
    tom_tat TEXT NOT NULL,
    tu_khoa TEXT NOT NULL,
    nganh TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'da_dang_ky'
        CHECK (trang_thai IN ('da_dang_ky', 'cho_duyet', 'da_huy')),
    do_tuong_dong_max REAL NOT NULL DEFAULT 0.0,
    tao_luc TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_de_tai_sv_active
    ON de_tai(ma_sv) WHERE trang_thai != 'da_huy';

CREATE TABLE IF NOT EXISTS moc_nop (
    ma_moc TEXT PRIMARY KEY,
    ten_moc TEXT NOT NULL,
    han_nop TEXT NOT NULL,
    bat_buoc INTEGER NOT NULL DEFAULT 1 CHECK (bat_buoc IN (0, 1))
);

CREATE TABLE IF NOT EXISTS nop_bai (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sv TEXT NOT NULL,
    ma_moc TEXT NOT NULL,
    ngay_nop TEXT,
    tep_bao_cao TEXT,
    trang_thai TEXT NOT NULL DEFAULT 'da_nop'
);

CREATE TABLE IF NOT EXISTS nhac_moc_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_sv TEXT NOT NULL,
    ma_moc TEXT NOT NULL,
    loai_nhac TEXT NOT NULL CHECK (loai_nhac IN ('sap_den_han', 'qua_han')),
    ngay_chay TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    UNIQUE (ma_sv, ma_moc, loai_nhac)
);

CREATE TABLE IF NOT EXISTS yeu_cau_gia_han (
    id TEXT PRIMARY KEY,
    ma_sv TEXT NOT NULL REFERENCES sinh_vien(ma_sv),
    ma_moc TEXT NOT NULL REFERENCES moc_nop(ma_moc),
    ly_do TEXT NOT NULL,
    han_de_xuat TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'cho_duyet'
        CHECK (trang_thai IN ('cho_duyet', 'da_duyet', 'tu_choi')),
    nguoi_duyet TEXT,
    ghi_chu_duyet TEXT,
    tao_luc TEXT DEFAULT CURRENT_TIMESTAMP,
    xu_ly_luc TEXT
);

CREATE TABLE IF NOT EXISTS hanh_dong_cho (
    id TEXT PRIMARY KEY,
    ma_sv TEXT NOT NULL,
    cong_cu TEXT NOT NULL,
    tham_so TEXT NOT NULL,
    cau_xac_nhan TEXT NOT NULL,
    tao_luc TEXT DEFAULT CURRENT_TIMESTAMP,
    trang_thai TEXT NOT NULL DEFAULT 'cho'
        CHECK (trang_thai IN ('cho', 'da_lam', 'tu_choi'))
);

CREATE TABLE IF NOT EXISTS nhat_ky_quyet_dinh (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tac_nhan TEXT NOT NULL,
    vai_tro TEXT NOT NULL,
    hanh_dong TEXT NOT NULL,
    doi_tuong TEXT NOT NULL,
    chi_tiet TEXT NOT NULL,
    tao_luc TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def ket_noi(path: str | None = None) -> sqlite3.Connection:
    """Mỗi yêu cầu một kết nối; isolation_level=None để mỗi lệnh tự commit nguyên tử."""
    db = sqlite3.connect(
        path or config.DB_PATH,
        check_same_thread=False,
        isolation_level=None,
        timeout=15,
    )
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=15000")
    db.executescript(SCHEMA)
    return db


def nap_du_lieu(db: sqlite3.Connection, xoa_cu: bool = True) -> dict[str, int]:
    """Nạp dữ liệu CSV mô phỏng từ thư mục data/ vào SQLite."""
    bang_csv = ["giang_vien", "sinh_vien", "de_tai", "moc_nop", "nop_bai"]
    if xoa_cu:
        for b in ["nhat_ky_quyet_dinh", "hanh_dong_cho", "yeu_cau_gia_han", "nhac_moc_log", "nop_bai", "de_tai", "moc_nop", "sinh_vien", "giang_vien"]:
            db.execute(f"DELETE FROM {b}")
    so: dict[str, int] = {}
    for bang in bang_csv:
        tep = config.DATA / f"{bang}.csv"
        with open(tep, encoding="utf-8") as f:
            dong = list(csv.DictReader(f))
        if dong:
            cot = list(dong[0].keys())
            placeholders = ",".join("?" * len(cot))
            db.executemany(
                f"INSERT OR IGNORE INTO {bang} ({','.join(cot)}) VALUES ({placeholders})",
                [tuple(d[c] for c in cot) for d in dong],
            )
        so[bang] = db.execute(f"SELECT COUNT(*) FROM {bang}").fetchone()[0]
    return so


def ghi_nhat_ky(db: sqlite3.Connection, tac_nhan: str, vai_tro: str, hanh_dong: str, doi_tuong: str, chi_tiet: str) -> None:
    """Lưu vết mọi quyết định quan trọng để hậu kiểm (M6)."""
    db.execute(
        "INSERT INTO nhat_ky_quyet_dinh (tac_nhan, vai_tro, hanh_dong, doi_tuong, chi_tiet) VALUES (?, ?, ?, ?, ?)",
        (tac_nhan, vai_tro, hanh_dong, doi_tuong, chi_tiet),
    )
