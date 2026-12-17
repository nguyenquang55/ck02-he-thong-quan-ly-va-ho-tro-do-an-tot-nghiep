"""Kiểm thử F05: Thống kê SQL khớp tính tay trên tập nhỏ và biểu đồ PNG trung thực."""
import os
import tempfile

from fastapi.testclient import TestClient

from app import db, thong_ke
from app.main import app
from tests.conftest import dang_nhap_client


def test_f05_sql_khop_tinh_tay_tren_tap_nho():
    with tempfile.TemporaryDirectory() as tmp:
        db_nho = os.path.join(tmp, "tap_nho.db")
        db.khoi_tao_csdl(db_nho)
        with db.ket_noi(db_nho) as conn:
            conn.execute(
                "INSERT INTO giang_vien (ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email) "
                "VALUES ('GV91', 'TS. A', 'TS', 'CNTT', 'Web', 7, 2, 'a@m.vn'), "
                "('GV92', 'ThS. B', 'ThS', 'KHMT', 'AI', 6, 1, 'b@m.vn')"
            )
            conn.execute(
                "INSERT INTO moc_tien_do (ma_moc, ten_moc, han_nop, thu_tu) VALUES "
                "('M1', 'Đề cương', '2026-03-15', 1), ('M2', 'Đợt 1', '2026-04-15', 2)"
            )
            conn.execute(
                "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, ngay_dang_ky) VALUES "
                "('DT901', 'Đề tài 1', 'Tóm tắt 1', 'CNTT', 'SV01', 'SV 1', 'GV91', 'da_duyet', '2026-03-01'), "
                "('DT902', 'Đề tài 2', 'Tóm tắt 2', 'CNTT', 'SV02', 'SV 2', 'GV91', 'da_duyet', '2026-03-01'), "
                "('DT903', 'Đề tài 3', 'Tóm tắt 3', 'KHMT', 'SV03', 'SV 3', 'GV92', 'cho_duyet', '2026-03-02')"
            )
            conn.execute(
                "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop) VALUES "
                "('SV01', 'DT901', 'M1', 'da_nop', '2026-03-10'), "
                "('SV01', 'DT901', 'M2', 'da_nop', '2026-04-10'), "
                "('SV02', 'DT902', 'M1', 'da_nop', '2026-03-11'), "
                "('SV02', 'DT902', 'M2', 'nop_tre', '2026-04-18')"
            )
        tk = thong_ke.thong_ke_tong_quan(db_nho)
        tq = tk["tong_quan"]
        assert tq["tong_giang_vien"] == 2
        assert tq["de_tai_hoat_dong"] == 3
        assert tq["de_tai_cho_duyet"] == 1
        assert tq["tong_luot_moc"] == 4
        assert tq["luot_da_nop"] == 3
        assert tq["luot_nop_tre"] == 1
        assert tq["ty_le_hoan_thanh_moc_pct"] == 75.0


def test_f05_bieu_do_png_va_giao_dien_web():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "chutich")
    for loai in ("giang_vien", "nganh", "moc"):
        r = client.get(f"/api/thong-ke/bieu-do/{loai}", headers=hdr)
        assert r.status_code == 200
        assert r.headers["content-type"] == "image/png"
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n"

    assert client.get("/api/thong-ke/bieu-do/khong_co", headers=hdr).status_code == 404
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "auth-view" in r_home.text
    assert client.get("/static/styles.css").status_code == 200
    for asset in (
        "/static/styles/tokens.css",
        "/static/styles/shell.css",
        "/static/styles/components.css",
        "/static/styles/login.css",
        "/static/js/api.js",
        "/static/js/ui.js",
        "/static/js/rbac.js",
        "/static/js/loginCanvas.js",
        "/static/js/views/topics.js",
        "/static/js/views/defense.js",
        "/static/js/views/operations.js",
        "/static/js/views/home.js",
    ):
        assert client.get(asset).status_code == 200
    r_js = client.get("/static/app.js")
    assert r_js.status_code == 200
    assert "/api/auth/login" in r_js.text
