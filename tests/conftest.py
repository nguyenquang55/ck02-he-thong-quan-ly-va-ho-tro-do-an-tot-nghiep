"""Mỗi lần chạy test dùng một cơ sở dữ liệu tạm và chế độ offline — không đụng dữ liệu thật, không cần Ollama."""
import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp()
os.environ.update(
    DB_PATH=os.path.join(_tmp, "test.db"),
    OUT_DIR=_tmp,
    LLM_MODE="offline",
    ADMIN_KEY="khoa-test",
)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def sv(ma: str = "22020201") -> dict[str, str]:
    return {"X-Ma-SV": ma}


def admin() -> dict[str, str]:
    return {"X-Admin-Key": "khoa-test"}
