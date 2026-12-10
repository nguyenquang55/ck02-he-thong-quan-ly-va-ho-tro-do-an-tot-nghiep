"""Cấu hình đọc từ biến môi trường (.env). Không ghi bí mật trong mã nguồn."""
import os
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("DATA_DIR", GOC / "data"))
OUT = Path(os.getenv("OUT_DIR", GOC / "out"))
OUT.mkdir(parents=True, exist_ok=True)
DB_PATH = os.getenv("DB_PATH", str(OUT / "app.db"))

LLM_MODE = os.getenv("LLM_MODE", "auto")            # auto | ollama | offline
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MO_HINH_SINH = os.getenv("MO_HINH_SINH", "qwen2.5:3b")
MO_HINH_NHUNG = os.getenv("MO_HINH_NHUNG", "bge-m3")

AUTH_MODE = os.getenv("AUTH_MODE", "demo")          # demo (X-Ma-SV) | header (X-Remote-User)
ADMIN_KEY = os.getenv("ADMIN_KEY", "")
ADMIN_GROUP = os.getenv("ADMIN_GROUP", "thu_ky_khoa")
ALLOWED_ORIGINS = [o for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:8000").split(",") if o]

# Ngưỡng phát hiện trùng đề tài (F1) và RAG quy chế (F3)
NGUONG_CANH_BAO_OFFLINE = float(os.getenv("NGUONG_CANH_BAO_OFFLINE", "0.21"))
NGUONG_CHAN_OFFLINE = float(os.getenv("NGUONG_CHAN_OFFLINE", "0.31"))
NGUONG_CANH_BAO_OLLAMA = float(os.getenv("NGUONG_CANH_BAO_OLLAMA", "0.68"))
NGUONG_CHAN_OLLAMA = float(os.getenv("NGUONG_CHAN_OLLAMA", "0.76"))

NGUONG_RAG_OFFLINE = float(os.getenv("NGUONG_RAG_OFFLINE", "0.20"))
NGUONG_RAG_OLLAMA = float(os.getenv("NGUONG_RAG_OLLAMA", "0.48"))
TOP_K = int(os.getenv("TOP_K", "3"))
SO_VONG_AGENT = int(os.getenv("SO_VONG_AGENT", "4"))
