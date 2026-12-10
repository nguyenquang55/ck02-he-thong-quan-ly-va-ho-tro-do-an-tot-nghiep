"""Đặc tả spec.md Mục 3 (F4, M9) — nhắc mốc chạy lại an toàn, phát hiện nộp trễ và hàng đợi gia hạn."""
import pytest
from conftest import admin, sv

from app import db as csdl


@pytest.fixture()
def k():
    c = csdl.ket_noi()
    csdl.nap_du_lieu(c)
    yield c
    c.close()


def test_nhac_moc_chay_lai_an_toan(client, k):
    # SV gọi endpoint quản trị bị 403
    assert client.post("/api/tu-dong/nhac-moc", headers=sv("22020001")).status_code == 403

    r1 = client.post(
        "/api/tu-dong/nhac-moc",
        json={"ngay_kiem_tra": "2026-12-10"},
        headers=admin(),
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["gui_moi"] > 0

    # Chạy lần 2 liền kề không được gửi trùng
    r2 = client.post(
        "/api/tu-dong/nhac-moc",
        json={"ngay_kiem_tra": "2026-12-10"},
        headers=admin(),
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["gui_moi"] == 0
    assert d2["da_gui_truoc"] == d1["gui_moi"]


def test_phat_hien_nop_tre(k):
    from app import tu_dong

    ds_tre = tu_dong.danh_sach_nop_tre(k)
    assert len(ds_tre) > 0
    assert all(item["ngay_nop"] > item["han_nop"] for item in ds_tre)
    assert any(item["ma_moc"] == "M2_TIEN_DO_GIUA_KY" for item in ds_tre)


def test_hang_doi_gia_han_va_phan_quyen(client, k):
    # Sinh viên gửi đơn xin gia hạn
    r_gui = client.post(
        "/api/gia-han",
        json={
            "ma_moc": "M3_BAN_THAO_BAO_CAO",
            "ly_do": "Nhập viện điều trị có giấy xác nhận bệnh viện",
            "han_de_xuat": "2026-12-12",
        },
        headers=sv("22020001"),
    )
    assert r_gui.status_code == 201
    id_don = r_gui.json()["id"]

    # Sinh viên tự duyệt bị chặn 403
    assert client.post(
        f"/api/gia-han/{id_don}/duyet",
        json={"trang_thai": "da_duyet", "ghi_chu": "tự duyệt"},
        headers=sv("22020001"),
    ).status_code == 403

    # Thư ký khoa xem danh sách và duyệt
    r_ds = client.get("/api/gia-han", headers=admin())
    assert r_ds.status_code == 200
    assert any(d["id"] == id_don and d["trang_thai"] == "cho_duyet" for d in r_ds.json()["yeu_cau"])

    r_duyet = client.post(
        f"/api/gia-han/{id_don}/duyet",
        json={"trang_thai": "da_duyet", "ghi_chu": "Đã kiểm tra minh chứng hợp lệ"},
        headers=admin(),
    )
    assert r_duyet.status_code == 200
    assert r_duyet.json()["trang_thai"] == "da_duyet"

    # Kiểm tra nhật ký quyết định đã ghi nhận
    nk = k.execute(
        "SELECT COUNT(*) FROM nhat_ky_quyet_dinh WHERE hanh_dong = 'duyet_gia_han' AND doi_tuong = ?",
        (id_don,),
    ).fetchone()[0]
    assert nk == 1
