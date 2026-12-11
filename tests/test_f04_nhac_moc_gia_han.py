"""Kiểm thử F04: Chạy nhắc mốc idempotent (0 gửi trùng) và hàng đợi gia hạn."""
from fastapi.testclient import TestClient

from app import db
from app.main import app


def test_f04_nhac_moc_chay_hai_lan_gui_trung_bang_0():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)

    r1 = client.post("/api/nhac-moc/chay", json={"ngay_tham_chieu": "2026-05-08", "so_ngay_truoc": 3})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["so_gui_moi"] > 0

    r2 = client.post("/api/nhac-moc/chay", json={"ngay_tham_chieu": "2026-05-08", "so_ngay_truoc": 3})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["so_gui_moi"] == 0
    assert d2["so_bo_qua_trung"] == d1["so_gui_moi"]


def test_f04_hang_doi_gia_han_ranh_gioi_va_duyet():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)

    # Ranh giới ngoài: 0 ngày và 8 ngày -> 422
    assert client.post("/api/gia-han", json={"ma_sv": "SV22001", "ma_moc": "M3", "so_ngay_xin": 0, "ly_do": "Xin 0 ngày"}).status_code == 422
    assert client.post("/api/gia-han", json={"ma_sv": "SV22001", "ma_moc": "M3", "so_ngay_xin": 8, "ly_do": "Xin 8 ngày"}).status_code == 422

    # Ranh giới hợp lệ: 1 ngày và 7 ngày -> 201 cho_duyet
    r1 = client.post("/api/gia-han", json={"ma_sv": "SV22001", "ma_moc": "M3", "so_ngay_xin": 1, "ly_do": "Ốm có giấy khám bệnh"})
    r7 = client.post("/api/gia-han", json={"ma_sv": "SV22002", "ma_moc": "M3", "so_ngay_xin": 7, "ly_do": "Sự cố mất dữ liệu phòng máy"})
    assert r1.status_code == 201 and r1.json()["trang_thai"] == "cho_duyet"
    assert r7.status_code == 201 and r7.json()["trang_thai"] == "cho_duyet"

    gh_id = r1.json()["id"]
    r_duyet = client.post(f"/api/gia-han/{gh_id}/duyet", json={"chap_nhan": True, "nguoi_duyet": "thu_ky_khoa", "ghi_chu": "Đã kiểm giấy xác nhận"})
    assert r_duyet.status_code == 200
    assert r_duyet.json()["trang_thai"] == "da_duyet"

    # Duyệt lại lần 2 -> 409
    r_duyet_lai = client.post(f"/api/gia-han/{gh_id}/duyet", json={"chap_nhan": False, "nguoi_duyet": "thu_ky_khoa"})
    assert r_duyet_lai.status_code == 409
