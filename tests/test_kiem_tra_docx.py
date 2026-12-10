"""Đặc tả spec.md Mục 2 (F2) — kiểm tra định dạng báo cáo .docx không sửa thay tệp gốc."""
import hashlib
import io

import pytest
from docx import Document
from docx.shared import Cm, Pt
from conftest import sv

from app import config, db as csdl


@pytest.fixture()
def k():
    c = csdl.ket_noi()
    csdl.nap_du_lieu(c)
    yield c
    c.close()


def _tao_docx_bytes(
    *,
    le_trai_cm: float = 3.5,
    le_khac_cm: float = 2.0,
    phong: str = "Times New Roman",
    co_chu_pt: int = 13,
    thieu_cam_doan: bool = False,
    trich_dan_mo_coi: bool = False,
) -> bytes:
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = Cm(le_trai_cm)
    sec.right_margin = Cm(le_khac_cm)
    sec.top_margin = Cm(le_khac_cm)
    sec.bottom_margin = Cm(le_khac_cm)
    doc.styles["Normal"].font.name = phong
    doc.styles["Normal"].font.size = Pt(co_chu_pt)

    def them(tieu_de: str, noi_dung: str):
        h = doc.add_heading(tieu_de, level=1)
        for r in h.runs:
            r.font.name = phong
        p = doc.add_paragraph()
        run = p.add_run(noi_dung)
        run.font.name = phong
        run.font.size = Pt(co_chu_pt)

    if not thieu_cam_doan:
        them("Lời cam đoan", "Tôi cam đoan công trình là của bản thân.")
    them("Mục lục", "1. Mở đầu ... 1")
    them("Mở đầu", "Tham khảo [1] và [3]." if trich_dan_mo_coi else "Tham khảo [1] và [2].")
    them("Kết luận", "Hệ thống hoàn thành tốt.")
    them("Tài liệu tham khảo", "[1] Quy chế A.\n[2] Nghị định 30/2020/NĐ-CP.")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_docx_chuan_khong_loi(client, k):
    duong_dan = config.DATA / "bao_cao_mau" / "BC01.docx"
    du_lieu = duong_dan.read_bytes()
    hash_truoc = hashlib.sha256(du_lieu).hexdigest()

    r = client.post(
        "/api/bao-cao/kiem-tra",
        files={"tep": ("BC01.docx", du_lieu, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=sv("22020001"),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["so_loi"] == 0 and body["hop_le"] is True
    assert hashlib.sha256(duong_dan.read_bytes()).hexdigest() == hash_truoc


def test_docx_phat_hien_du_loi_va_vi_tri(client, k):
    du_lieu = _tao_docx_bytes(le_trai_cm=1.5, phong="Arial", co_chu_pt=11, thieu_cam_doan=True)
    r = client.post(
        "/api/bao-cao/kiem-tra",
        files={"tep": ("loi.docx", du_lieu, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=sv("22020001"),
    )
    assert r.status_code == 200
    body = r.json()
    loai = {e["loai_loi"] for e in body["loi_phat_hien"]}
    vi_tri_tat_ca = " ".join(e["vi_tri"] for e in body["loi_phat_hien"])
    assert {"le_trang", "phong_chu", "co_chu", "thieu_muc"}.issubset(loai)
    assert "Section" in vi_tri_tat_ca and "Đoạn" in vi_tri_tat_ca


def test_docx_trich_dan_mo_coi(client, k):
    du_lieu = _tao_docx_bytes(trich_dan_mo_coi=True)
    r = client.post(
        "/api/bao-cao/kiem-tra",
        files={"tep": ("mo_coi.docx", du_lieu, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=sv("22020001"),
    )
    assert r.status_code == 200
    body = r.json()
    assert any(e["loai_loi"] == "trich_dan" and "[3]" in e["mo_ta"] for e in body["loi_phat_hien"])


def test_docx_sai_dinh_dang_422(client, k):
    r = client.post(
        "/api/bao-cao/kiem-tra",
        files={"tep": ("khong_phai_word.txt", b"day la file text", "text/plain")},
        headers=sv("22020001"),
    )
    assert r.status_code == 422 and r.json()["detail"] == "TEP_KHONG_HOP_LE"
