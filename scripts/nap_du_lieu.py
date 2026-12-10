"""Nạp toàn bộ dữ liệu mô phỏng CSV trong data/ vào cơ sở dữ liệu SQLite."""
import _goc  # noqa: F401
from app import config, db

if __name__ == "__main__":
    k = db.ket_noi()
    kq = db.nap_du_lieu(k)
    k.close()
    print(f"Đã nạp vào {config.DB_PATH}: {kq}")
