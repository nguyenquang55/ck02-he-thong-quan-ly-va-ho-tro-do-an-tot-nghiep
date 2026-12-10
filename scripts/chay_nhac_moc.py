"""Tác vụ nhắc mốc theo lịch (M9, Buổi 9): chạy lại an toàn không gửi trùng.

Chạy thử 2 lần liên tiếp: python scripts/chay_nhac_moc.py 2026-12-10
"""
import sys

import _goc  # noqa: F401
from app import db, tu_dong

if __name__ == "__main__":
    ngay = sys.argv[1] if len(sys.argv) > 1 else "2026-12-10"
    k = db.ket_noi()
    if k.execute("SELECT COUNT(*) FROM de_tai").fetchone()[0] == 0:
        db.nap_du_lieu(k)
    lan1 = tu_dong.chay_nhac_moc(k, ngay)
    lan2 = tu_dong.chay_nhac_moc(k, ngay)
    print("Lần 1:", lan1)
    print("Lần 2:", lan2)
    print("ĐẠT (gửi trùng = 0)" if lan2["gui_moi"] == 0 else "KHÔNG ĐẠT")
    k.close()
