"""Kiểm thử RBAC 5 vai trò & Trang Quản trị Hệ thống (Admin Console)."""
import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import dang_nhap_client


def test_admin_tong_quan_va_phan_quyen_chat_che():
    c_adm = TestClient(app)
    h_adm = dang_nhap_client(c_adm, "admin")
    r_ov = c_adm.get("/api/admin/tong-quan", headers=h_adm)
    assert r_ov.status_code == 200
    data = r_ov.json()
    assert data["tai_khoan"]["tong"] >= 1
    assert data["tai_khoan"]["theo_vai_tro"].get("admin", 0) >= 1
    assert data["giang_vien"]["tong"] == 25
    assert "db_bytes" in data["ha_tang"]
    assert "llm" in data

    # Các vai trò khác bị chặn 403 trên API quản trị hệ thống độc quyền của admin
    for user in ("SV22001", "GV03", "chutich", "thuky"):
        c = TestClient(app)
        h = dang_nhap_client(c, user)
        assert c.get("/api/admin/tong-quan", headers=h).status_code == 403
        assert c.get("/api/admin/phien", headers=h).status_code == 403
        assert c.get("/api/admin/sao-luu-db", headers=h).status_code == 403


def test_admin_crud_tai_khoan_dat_lai_mk_va_thu_ky_khong_khoa_admin():
    c_adm = TestClient(app)
    h_adm = dang_nhap_client(c_adm, "admin")

    # Tạo tài khoản mới
    r_new = c_adm.post(
        "/api/admin/tai-khoan",
        headers=h_adm,
        json={
            "ten_dang_nhap": "SV23999",
            "mat_khau": "matkhau@123",
            "ho_ten": "Sinh viên Test Admin",
            "vai_tro": "sinh_vien",
            "ma_lien_ket": "SV23999",
            "ty_le_tin_chi": 88.5,
            "bi_ky_luat": False,
        },
    )
    assert r_new.status_code == 201
    assert r_new.json()["ten_dang_nhap"] == "SV23999"

    # Tạo trùng -> 409
    assert (
        c_adm.post(
            "/api/admin/tai-khoan",
            headers=h_adm,
            json={
                "ten_dang_nhap": "SV23999",
                "mat_khau": "matkhau@123",
                "ho_ten": "Trùng",
                "vai_tro": "sinh_vien",
            },
        ).status_code
        == 409
    )

    # Tài khoản mới đăng nhập được
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV23999", "matkhau@123")
    assert c_sv.get("/api/auth/me", headers=h_sv).status_code == 200

    # Đổi vai trò -> tự thu hồi phiên cũ
    r_upd = c_adm.post(
        "/api/admin/tai-khoan/SV23999",
        headers=h_adm,
        json={"ho_ten": "Đã cập nhật tên", "vai_tro": "giang_vien", "ma_lien_ket": "GV99"},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["vai_tro"] == "giang_vien"
    assert c_sv.get("/api/auth/me", headers=h_sv).status_code == 401

    # Admin không thể tự hạ quyền của mình
    assert (
        c_adm.post("/api/admin/tai-khoan/admin", headers=h_adm, json={"vai_tro": "sinh_vien"}).status_code == 400
    )

    # Đặt lại mật khẩu -> đăng nhập bằng mật khẩu mới OK, mật khẩu cũ fail
    r_rp = c_adm.post(
        "/api/admin/tai-khoan/SV23999/dat-lai-mat-khau",
        headers=h_adm,
        json={"mat_khau_moi": "matkhau@moi456"},
    )
    assert r_rp.status_code == 200
    assert c_sv.post("/api/auth/login", json={"ten_dang_nhap": "SV23999", "mat_khau": "matkhau@123"}).status_code == 401
    h_sv_new = dang_nhap_client(c_sv, "SV23999", "matkhau@moi456")
    assert c_sv.get("/api/auth/me", headers=h_sv_new).status_code == 200

    # Thư ký khoa không thể khóa tài khoản admin
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")
    assert (
        c_tk.post("/api/admin/tai-khoan/admin/trang-thai", headers=h_tk, json={"trang_thai": "khoa"}).status_code == 403
    )


def test_admin_crud_giang_vien_phien_va_sao_luu_db():
    c_adm = TestClient(app)
    h_adm = dang_nhap_client(c_adm, "admin")

    # Thêm GVHD mới
    r_gv = c_adm.post(
        "/api/admin/giang-vien",
        headers=h_adm,
        json={
            "ma_gv": "GV90",
            "ho_ten": "TS. Nguyễn Test Admin",
            "hoc_vi": "TS",
            "nganh": "CNTT",
            "chuyen_mon": "Hệ thống phân tán",
            "han_muc": 7,
            "email": "gv90@mophong.edu.vn",
        },
    )
    assert r_gv.status_code == 201
    assert r_gv.json()["ma_gv"] == "GV90"

    # Không thể giảm hạn mức xuống thấp hơn số SV đang hướng dẫn (GV01 đang đầy)
    gv_list = c_adm.get("/api/giang-vien", headers=h_adm).json()["danh_sach"]
    gv_full = next(g for g in gv_list if g["so_sv_hien_tai"] >= 2)
    r_bad_hm = c_adm.post(
        f"/api/admin/giang-vien/{gv_full['ma_gv']}",
        headers=h_adm,
        json={"han_muc": max(1, gv_full["so_sv_hien_tai"] - 1)},
    )
    assert r_bad_hm.status_code == 409

    # Giám sát phiên & thu hồi phiên của user khác
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    sessions = c_adm.get("/api/admin/phien?chi_hoat_dong=true", headers=h_adm).json()["danh_sach"]
    sv_sess = next(s for s in sessions if s["ten_dang_nhap"] == "SV22001" and s["con_hieu_luc"])
    assert c_adm.post(f"/api/admin/phien/{sv_sess['token_hash']}/thu-hoi", headers=h_adm).status_code == 200
    assert c_sv.get("/api/auth/me", headers=h_sv).status_code == 401

    # Dọn phiên hết hạn
    r_clean = c_adm.post("/api/admin/phien/don-dep", headers=h_adm)
    assert r_clean.status_code == 200
    assert "so_phien_da_xoa" in r_clean.json()

    # Tải sao lưu SQLite (.db) hợp lệ
    r_bak = c_adm.get("/api/admin/sao-luu-db", headers=h_adm)
    assert r_bak.status_code == 200
    assert len(r_bak.content) > 10000
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp.write(r_bak.content)
        tmp_path = Path(tmp.name)
    try:
        conn = sqlite3.connect(str(tmp_path))
        try:
            cnt = conn.execute("SELECT COUNT(*) FROM tai_khoan WHERE vai_tro = 'admin'").fetchone()[0]
            assert cnt >= 1
        finally:
            conn.close()
    finally:
        tmp_path.unlink(missing_ok=True)
