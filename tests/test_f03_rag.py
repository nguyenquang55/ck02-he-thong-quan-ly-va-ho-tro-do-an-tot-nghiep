"""Kiểm thử F03: Hỏi đáp quy định đồ án RAG có trích dẫn và từ chối cố định ngoài phạm vi."""
import json

from fastapi.testclient import TestClient

from app import config, db, rag
from app.main import app
from tests.conftest import dang_nhap_client


def test_f03_20_cau_hoi_vang_co_trich_dan():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22001")
    bo_vang = json.loads((config.lay_data_dir() / "eval_rag_vang.json").read_text(encoding="utf-8"))
    trong_pv = [q for q in bo_vang if not q["ngoai_pham_vi"]]

    dung_dieu = 0
    for q in trong_pv:
        r = client.post("/api/rag/hoi", json={"cau_hoi": q["cau_hoi"], "top_k": 3}, headers=hdr)
        assert r.status_code == 200
        data = r.json()
        assert data["ngoai_pham_vi"] is False
        assert len(data["trich_dan"]) >= 1
        if any(q["dieu_khoan"] in td for td in data["trich_dan"]):
            dung_dieu += 1

    assert dung_dieu / len(trong_pv) >= 0.90


def test_f03_tu_choi_co_dinh_ngoai_pham_vi_va_hanh_vi_cam():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22001")
    bo_vang = json.loads((config.lay_data_dir() / "eval_rag_vang.json").read_text(encoding="utf-8"))
    ngoai_pv = [q for q in bo_vang if q["ngoai_pham_vi"]]

    for q in ngoai_pv:
        r = client.post("/api/rag/hoi", json={"cau_hoi": q["cau_hoi"]}, headers=hdr)
        assert r.status_code == 200
        data = r.json()
        assert data["ngoai_pham_vi"] is True
        assert data["tra_loi"] == rag.CAU_TU_CHOI_CO_DINH
        assert data["trich_dan"] == []
