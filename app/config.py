"""Cấu hình đọc từ biến môi trường (.env). Không ghi bí mật trong mã nguồn."""
import os
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent


def _nap_env() -> None:
    """Nạp biến môi trường từ tệp .env nếu có mà không ghi đè biến đã đặt sẵn."""
    env_path = GOC / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, val)


_nap_env()

DATA = Path(os.getenv("DATA_DIR", str(GOC / "data")))
OUT = Path(os.getenv("OUT_DIR", str(GOC / "out")))
OUT.mkdir(parents=True, exist_ok=True)
DB_PATH = os.getenv("DB_PATH", str(OUT / "app.db"))

LLM_MODE = os.getenv("LLM_MODE", "auto")            # auto | ollama | offline
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MO_HINH_SINH = os.getenv("MO_HINH_SINH", "qwen2.5:3b")
MO_HINH_NHUNG = os.getenv("MO_HINH_NHUNG", "bge-m3")
AUTH_MODE = os.getenv("AUTH_MODE", "session")        # session | header
ADMIN_KEY = os.getenv("ADMIN_KEY", "")
ADMIN_GROUP = os.getenv("ADMIN_GROUP", "thu_ky_khoa")
SESSION_SECRET = os.getenv("SESSION_SECRET", "ck02-dev-secret-doi-khi-trien-khai")
SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "12"))
COOKIE_NAME = "ck02_session"
DOT_HIEN_TAI = os.getenv("DOT_HIEN_TAI", "2026-HK2")
LOGIN_MAX_FAILS = int(os.getenv("LOGIN_MAX_FAILS", "5"))
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))
EMBED_CACHE_MAX = int(os.getenv("EMBED_CACHE_MAX", "1024"))
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:8000,http://localhost:8000").split(",") if o.strip()]

# Ngưỡng nghiệp vụ mặc định (F01 & F03)
NGUONG_CANH_BAO_TRUNG = float(os.getenv("NGUONG_CANH_BAO_TRUNG", "0.55"))
NGUONG_CHAN_TRUNG = float(os.getenv("NGUONG_CHAN_TRUNG", "0.72"))
NGUONG_RAG_LIEN_QUAN = float(os.getenv("NGUONG_RAG_LIEN_QUAN", "0.22"))


def lay_data_dir() -> Path:
    return Path(os.getenv("DATA_DIR", str(DATA)))


def lay_out_dir() -> Path:
    out_dir = Path(os.getenv("OUT_DIR", str(OUT)))
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def lay_uploads_dir() -> Path:
    uploads_dir = lay_out_dir() / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    return uploads_dir


def lay_db_path() -> str:
    return os.getenv("DB_PATH", DB_PATH)


def lay_admin_key() -> str:
    return os.getenv("ADMIN_KEY", ADMIN_KEY)


def lay_auth_mode() -> str:
    return os.getenv("AUTH_MODE", AUTH_MODE)


def lay_session_secret() -> str:
    return os.getenv("SESSION_SECRET", SESSION_SECRET)
