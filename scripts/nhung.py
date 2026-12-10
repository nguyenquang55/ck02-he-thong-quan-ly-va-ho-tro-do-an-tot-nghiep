"""Xây dựng chỉ mục RAG quy chế đồ án (offline TF-IDF hoặc Ollama bge-m3)."""
import _goc  # noqa: F401
from app import rag

if __name__ == "__main__":
    print(rag.xay_chi_muc())
