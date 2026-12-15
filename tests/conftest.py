"""Cấu hình kiểm thử cô lập: dùng CSDL tạm, chế độ offline, không phụ thuộc .env cục bộ."""
import os
import sys
import tempfile
from pathlib import Path

_t = tempfile.mkdtemp()
os.environ["DB_PATH"] = os.path.join(_t, "test.db")
os.environ["OUT_DIR"] = _t
os.environ["LLM_MODE"] = "offline"
os.environ["ADMIN_KEY"] = ""
os.environ["AUTH_MODE"] = "session"
os.environ["SESSION_SECRET"] = "test-secret-ck02"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402


def dang_nhap_client(client: TestClient, ten_dang_nhap: str, mat_khau: str = "ck02@2026") -> dict[str, str]:
    """Đăng nhập và trả về header Authorization Bearer (cùng cookie tự động trên client)."""
    r = client.post("/api/auth/login", json={"ten_dang_nhap": ten_dang_nhap, "mat_khau": mat_khau})
    assert r.status_code == 200, f"Đăng nhập {ten_dang_nhap} thất bại: {r.text}"
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
