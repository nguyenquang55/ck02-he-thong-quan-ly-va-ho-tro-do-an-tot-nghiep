"""Kiểm thử tách biệt mô hình sinh (chat) và mô hình nhúng (embed) khi dùng Ollama."""
from types import SimpleNamespace

from app import config, llm, rag, trung_de_tai


def test_ollama_chat_hoat_dong_khi_khong_co_mo_hinh_nhung(monkeypatch):
    monkeypatch.setattr(config, "LLM_MODE", "auto")
    monkeypatch.setattr(config, "MO_HINH_SINH", "academic-advisor:latest")
    monkeypatch.setattr(config, "MO_HINH_NHUNG", "bge-m3")
    monkeypatch.setitem(llm._trang_thai, "luc", 0.0)

    def fake_get(url, timeout=2):
        return SimpleNamespace(
            status_code=200,
            json=lambda: {"models": [{"name": "academic-advisor:latest"}, {"name": "llama3.2:latest"}]},
        )

    called = {"embed": 0, "chat": 0}

    def fake_embed(texts):
        called["embed"] += 1
        return [[1.0, 0.0] for _ in texts]

    def fake_chat(messages, tools=None):
        called["chat"] += 1
        return {"message": {"content": "Giảng viên Tiến sĩ hướng dẫn tối đa 7 sinh viên [Điều 2, Khoản 1]."}}

    monkeypatch.setattr(llm.httpx, "get", fake_get)
    monkeypatch.setattr(llm, "embed", fake_embed)
    monkeypatch.setattr(llm, "chat", fake_chat)

    assert llm.co_ollama() is True
    assert llm.co_ollama_nhung() is False

    kq_rag = rag.hoi_quy_dinh("Giảng viên học vị Tiến sĩ hướng dẫn tối đa bao nhiêu sinh viên?")
    assert kq_rag["che_do"] == "ollama"
    assert "[Điều 2, Khoản 1]" in kq_rag["tra_loi"]
    assert called["chat"] == 1
    assert called["embed"] == 0

    kho = [{"ma_de_tai": "DT001", "ten_de_tai": "Hệ thống RAG quy chế", "tom_tat": "Tra cứu quy chế"}]
    kq_dup = trung_de_tai.kiem_tra_tuong_dong("Thiết kế bộ định tuyến FPGA", "Verilog trên FPGA", kho)
    assert kq_dup["che_do"] == "offline"
    assert called["embed"] == 0
