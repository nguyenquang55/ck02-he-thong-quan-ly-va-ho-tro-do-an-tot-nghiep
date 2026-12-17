"""Kiểm thử F02: Kiểm tra định dạng báo cáo .docx không làm thay đổi tệp gốc."""
import base64
import hashlib
import json

from fastapi.testclient import TestClient

from app import config, db
from app.main import app
from tests.conftest import dang_nhap_client


def test_f02_10_bao_cao_mau_dat_nguong_va_giu_nguyen_sha256():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22001")
    thu_muc = config.lay_data_dir() / "bao_cao_mau"
    nhan = json.loads((thu_muc / "nhan_loi.json").read_text(encoding="utf-8"))

    tong_loi_cai = 0
    phat_hien_dung = 0
    for item in nhan["danh_sach"]:
        duong_dan = thu_muc / item["ten_tep"]
        sha_truoc = hashlib.sha256(duong_dan.read_bytes()).hexdigest()

        r = client.post(f"/api/bao-cao/kiem-tra-mau/{item['ten_tep']}", headers=hdr)
        assert r.status_code == 200
        kq = r.json()
        assert kq["khong_sua_tep"] is True
        assert kq["sha256"] == sha_truoc

        sha_sau = hashlib.sha256(duong_dan.read_bytes()).hexdigest()
        assert sha_sau == sha_truoc

        if item["dat_chuan"]:
            assert kq["dat_chuan"] is True
            assert kq["tong_loi"] == 0
        else:
            assert kq["dat_chuan"] is False
            ky_vong = set(item["loai_loi_cai_san"])
            thuc_te = set(kq["loai_loi_phat_hien"])
            tong_loi_cai += len(ky_vong)
            phat_hien_dung += len(ky_vong & thuc_te)

    assert phat_hien_dung / tong_loi_cai >= 0.90


def test_f02_tai_len_multipart_va_base64():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22001")
    duong_dan = config.lay_data_dir() / "bao_cao_mau" / "BC03.pdf"
    raw = duong_dan.read_bytes()

    r_mp = client.post(
        "/api/bao-cao/kiem-tra",
        files={"file": ("BC03.pdf", raw, "application/pdf")},
        headers=hdr,
    )
    assert r_mp.status_code == 200
    assert "le_trang" in r_mp.json()["loai_loi_phat_hien"]

    r_b64 = client.post(
        "/api/bao-cao/kiem-tra",
        json={"ten_tep": "BC03.pdf", "du_lieu_base64": base64.b64encode(raw).decode("ascii")},
        headers=hdr,
    )
    assert r_b64.status_code == 200
    assert r_b64.json()["sha256"] == hashlib.sha256(raw).hexdigest()


def test_f02_tu_choi_tep_khong_hop_le():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22001")
    r_txt = client.post(
        "/api/bao-cao/kiem-tra",
        files={"file": ("ghi_chu.txt", b"khong phai pdf", "text/plain")},
        headers=hdr,
    )
    assert r_txt.status_code == 400

    r_docx = client.post(
        "/api/bao-cao/kiem-tra",
        files={
            "file": (
                "tu_choi.docx",
                b"PK\x03\x04dummy-docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=hdr,
    )
    assert r_docx.status_code == 400

    r_corrupt = client.post(
        "/api/bao-cao/kiem-tra",
        files={"file": ("hong.pdf", b"not-a-valid-pdf", "application/pdf")},
        headers=hdr,
    )
    assert r_corrupt.status_code == 400
