"""Kiểm thử Login / Logout, thu hồi phiên và phân quyền RBAC 4 vai trò."""
from fastapi.testclient import TestClient
from conftest import dang_nhap_client

from app import db
from app.main import app


def test_auth_login_logout_va_thu_hoi_phien():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)

    # Chưa đăng nhập -> 401 trên cả /api/auth/me lẫn endpoint nghiệp vụ
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/giang-vien").status_code == 401
    assert client.get("/api/thong-ke/tong-quan").status_code == 401

    # Sai mật khẩu -> 401
    r_sai = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22001", "mat_khau": "sai-mat-khau"})
    assert r_sai.status_code == 401

    # Đăng nhập đúng -> 200, set cookie + access_token
    r_ok = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22001", "mat_khau": "ck02@2026"})
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["nguoi_dung"]["vai_tro"] == "sinh_vien"
    assert body["nguoi_dung"]["ma_lien_ket"] == "SV22001"
    token_cu = body["access_token"]
    assert "ck02_session" in client.cookies

    # /api/auth/me hợp lệ với cookie hoặc Bearer token
    r_me = client.get("/api/auth/me")
    assert r_me.status_code == 200
    assert r_me.json()["ten_dang_nhap"] == "SV22001"

    # Đăng xuất -> thu hồi phiên thật trên CSDL
    r_out = client.post("/api/auth/logout")
    assert r_out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    # Replay token cũ cũng phải bị 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token_cu}"}).status_code == 401


def test_rbac_sinh_vien_khong_gia_mao_va_khong_chay_quan_tri():
    db.nap_du_lieu_mau_neu_trong()
    client_sv = TestClient(app)
    hdr_sv = dang_nhap_client(client_sv, "SV22001")

    # SV không thể chạy nhắc mốc, duyệt gia hạn, xác nhận Agent, xem nhật ký
    assert client_sv.post("/api/nhac-moc/chay", json={}, headers=hdr_sv).status_code == 403
    assert client_sv.post("/api/gia-han/1/duyet", json={"chap_nhan": True}, headers=hdr_sv).status_code == 403
    assert client_sv.post("/api/agent/xac-nhan/XN-TEST", json={"chap_nhan": True}, headers=hdr_sv).status_code == 403
    assert client_sv.get("/api/nhat-ky", headers=hdr_sv).status_code == 403

    # SV không thể gửi đơn gia hạn hộ SV khác
    r_spoof = client_sv.post(
        "/api/gia-han",
        json={"ma_sv": "SV22002", "ma_moc": "M3", "so_ngay_xin": 2, "ly_do": "Xin hộ bạn khác"},
        headers=hdr_sv,
    )
    assert r_spoof.status_code == 403

    # SV không thể đăng ký đề tài hộ SV khác
    r_spoof_dk = client_sv.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Đề tài giả mạo mã sinh viên khác trong hệ thống",
            "tom_tat": "Kiểm tra hệ thống chặn hành vi mạo danh mã sinh viên.",
            "nganh": "CNTT",
            "ma_sv": "SV22999",
            "ho_ten_sv": "Giả Mạo",
            "ma_gv": "GV03",
        },
        headers=hdr_sv,
    )
    assert r_spoof_dk.status_code == 403


def test_rbac_giang_vien_chu_tich_va_thu_ky_khoa():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22998")
    # Đăng ký đề tài cần duyệt thủ công bằng ngoại lệ hoặc vùng cảnh báo -> dùng SV22998 tạo đề tài ở GV03 bằng cách hạ tạm ngưỡng hoặc tạo trực tiếp cho_duyet
    with db.ket_noi() as conn:
        conn.execute("DELETE FROM de_tai WHERE ma_sv = 'SV22998'")
    # Tạo đề tài ở trạng thái cho_duyet thuộc GV03 để kiểm phân quyền duyệt
    db.dang_ky_de_tai_nguyen_tu(
        ten_de_tai="Đề tài thử nghiệm duyệt phân quyền cho GV03",
        tom_tat="Kiểm tra quyền giảng viên chỉ duyệt được đề tài thuộc mình hướng dẫn.",
        tu_khoa="rbac, phan quyen",
        nganh="HTTT",
        ma_sv="SV22998",
        ho_ten_sv="SV Chờ Duyệt",
        ma_gv="GV03",
        trang_thai="cho_duyet",
    )
    with db.ket_noi() as conn:
        ma_dt = conn.execute("SELECT ma_de_tai FROM de_tai WHERE ma_sv = 'SV22998'").fetchone()[0]

    # Chủ tịch HĐ xem được thống kê & nhật ký (200), nhưng không được duyệt đề tài hay chạy nhắc mốc (403)
    c_ct = TestClient(app)
    h_ct = dang_nhap_client(c_ct, "chutich")
    assert c_ct.get("/api/thong-ke/tong-quan", headers=h_ct).status_code == 200
    assert c_ct.get("/api/nhat-ky", headers=h_ct).status_code == 200
    assert c_ct.post("/api/nhac-moc/chay", json={}, headers=h_ct).status_code == 403
    assert c_ct.post(f"/api/de-tai/{ma_dt}/duyet", json={"chap_nhan": True}, headers=h_ct).status_code == 403

    # GV04 không được duyệt đề tài của GV03 -> 403
    c_gv4 = TestClient(app)
    h_gv4 = dang_nhap_client(c_gv4, "GV04")
    assert c_gv4.post(f"/api/de-tai/{ma_dt}/duyet", json={"chap_nhan": True}, headers=h_gv4).status_code == 403
    assert c_gv4.post("/api/nhac-moc/chay", json={}, headers=h_gv4).status_code == 403

    # GV03 duyệt được đề tài của mình -> 200 da_duyet
    c_gv3 = TestClient(app)
    h_gv3 = dang_nhap_client(c_gv3, "GV03")
    r_duyet = c_gv3.post(
        f"/api/de-tai/{ma_dt}/duyet",
        json={"chap_nhan": True, "ghi_chu": "GVHD đồng ý nhận hướng dẫn"},
        headers=h_gv3,
    )
    assert r_duyet.status_code == 200 and r_duyet.json()["trang_thai"] == "da_duyet"

    # Thư ký khoa thực hiện được tác vụ quản trị (dùng ngày riêng 2026-05-09 để không ảnh hưởng test F04)
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")
    assert c_tk.get("/api/nhat-ky", headers=h_tk).status_code == 200
    assert c_tk.post("/api/nhac-moc/chay", json={"ngay_tham_chieu": "2026-05-09"}, headers=h_tk).status_code == 200

    # Dọn đề tài thử nghiệm để không chiếm slot GV03 của các test khác
    with db.ket_noi() as conn:
        conn.execute("DELETE FROM nop_bai WHERE ma_sv = 'SV22998'")
        conn.execute("DELETE FROM de_tai WHERE ma_sv = 'SV22998'")
        conn.execute("UPDATE giang_vien SET so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1) WHERE ma_gv = 'GV03'")


def test_tai_khoan_bi_khoa_bi_chan():
    db.nap_du_lieu_mau_neu_trong()
    with db.ket_noi() as conn:
        conn.execute("UPDATE tai_khoan SET trang_thai = 'khoa' WHERE ten_dang_nhap = 'SV22005'")
    client = TestClient(app)
    r = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22005", "mat_khau": "ck02@2026"})
    assert r.status_code == 403
