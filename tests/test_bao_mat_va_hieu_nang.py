"""Kiểm thử nâng cấp Phase B & C: Bảo mật Auth, thread-safe PNG, CSV, phân trang & Hybrid AI."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import auth, config, db, llm, rag
from app.main import app
from tests.conftest import dang_nhap_client


def test_doi_mat_khau_va_thu_hoi_phien_cu():
    db.nap_du_lieu_mau_neu_trong()
    auth.xoa_bo_dem_rate_limit()
    c1 = TestClient(app)
    c2 = TestClient(app)
    h1 = dang_nhap_client(c1, "SV22010")
    h2 = dang_nhap_client(c2, "SV22010")

    # Đổi mật khẩu yếu (<8 ký tự) -> 422
    assert c1.post("/api/auth/change-password", json={"mat_khau_cu": "ck02@2026", "mat_khau_moi": "123"}, headers=h1).status_code == 422

    # Đổi mật khẩu hợp lệ trên phiên c1 -> phiên c2 bị thu hồi ngay
    r_ok = c1.post(
        "/api/auth/change-password",
        json={"mat_khau_cu": "ck02@2026", "mat_khau_moi": "matkhau@moi2026"},
        headers=h1,
    )
    assert r_ok.status_code == 200
    assert c2.get("/api/auth/me", headers=h2).status_code == 401
    assert c1.post("/api/auth/login", json={"ten_dang_nhap": "SV22010", "mat_khau": "ck02@2026"}).status_code == 401

    # Khôi phục lại mật khẩu cũ
    h_new = dang_nhap_client(c1, "SV22010", "matkhau@moi2026")
    assert c1.post(
        "/api/auth/change-password",
        json={"mat_khau_cu": "matkhau@moi2026", "mat_khau_moi": "ck02@2026"},
        headers=h_new,
    ).status_code == 200


def test_rate_limit_dang_nhap_429():
    db.nap_du_lieu_mau_neu_trong()
    auth.xoa_bo_dem_rate_limit()
    client = TestClient(app)
    for _ in range(config.LOGIN_MAX_FAILS):
        r = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22011", "mat_khau": "sai-pass"})
        assert r.status_code == 401

    r_429 = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22011", "mat_khau": "ck02@2026"})
    assert r_429.status_code == 429
    auth.xoa_bo_dem_rate_limit()


def test_khoa_tai_khoan_thu_hoi_phien_ngay():
    db.nap_du_lieu_mau_neu_trong()
    auth.xoa_bo_dem_rate_limit()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22012")
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    # Tự khóa mình -> 400
    assert c_tk.post("/api/admin/tai-khoan/thuky/trang-thai", json={"trang_thai": "khoa"}, headers=h_tk).status_code == 400

    # Khóa SV22012 -> phiên cũ bị 401 ngay
    r_lock = c_tk.post("/api/admin/tai-khoan/SV22012/trang-thai", json={"trang_thai": "khoa"}, headers=h_tk)
    assert r_lock.status_code == 200 and r_lock.json()["trang_thai"] == "khoa"
    assert c_sv.get("/api/auth/me", headers=h_sv).status_code == 401

    # Mở khóa lại
    assert c_tk.post("/api/admin/tai-khoan/SV22012/trang-thai", json={"trang_thai": "hoat_dong"}, headers=h_tk).status_code == 200


def test_bieu_do_thread_safe_phan_trang_va_csv():
    db.nap_du_lieu_mau_neu_trong()
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    # 1. Biểu đồ thread-safe đồng thời 8 luồng
    def fetch_chart(i: int) -> tuple[int, bytes]:
        loai = ("giang_vien", "nganh", "moc")[i % 3]
        r = c_tk.get(f"/api/thong-ke/bieu-do/{loai}", headers=h_tk)
        return r.status_code, r.content[:8]

    with ThreadPoolExecutor(max_workers=8) as pool:
        res = list(pool.map(fetch_chart, range(8)))
    assert all(code == 200 and sig == b"\x89PNG\r\n\x1a\n" for code, sig in res)

    # 2. Phân trang & tìm kiếm đề tài
    r_pg = c_tk.get("/api/de-tai?page=1&page_size=5", headers=h_tk)
    assert r_pg.status_code == 200
    assert len(r_pg.json()["danh_sach"]) <= 5
    assert r_pg.json()["tong_so"] >= 100

    # 3. Xuất CSV chống formula injection
    with db.ket_noi() as conn:
        conn.execute(
            "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, ngay_dang_ky) "
            "VALUES ('DT9999', '=CMD|calc', 'Tóm tắt an toàn CSV', 'CNTT', 'SV_CSV_TEST', 'SV CSV', 'GV03', 'luu_tru', '2026-03-01')"
        )
    r_csv = c_tk.get("/api/thong-ke/xuat-csv?loai=de_tai", headers=h_tk)
    assert r_csv.status_code == 200
    txt = r_csv.content.decode("utf-8-sig")
    assert "'=CMD|calc" in txt


def test_rag_hau_kiem_trich_dan_va_hybrid_agent(monkeypatch):
    db.nap_du_lieu_mau_neu_trong()
    monkeypatch.setattr(config, "LLM_MODE", "auto")
    monkeypatch.setattr(config, "MO_HINH_SINH", "academic-advisor:latest")
    monkeypatch.setitem(llm._trang_thai, "luc", 0.0)

    monkeypatch.setattr(
        llm.httpx,
        "get",
        lambda url, timeout=2: SimpleNamespace(status_code=200, json=lambda: {"models": [{"name": "academic-advisor:latest"}]}),
    )

    # Model trả lời ngắn không ghi [Điều X, Khoản Y] -> rag.py tự hậu kiểm nối Căn cứ
    monkeypatch.setattr(
        llm,
        "chat",
        lambda messages, tools=None: {"message": {"content": "Tối đa 7 sinh viên."}},
    )
    kq = rag.hoi_quy_dinh("Giảng viên học vị Tiến sĩ hướng dẫn tối đa bao nhiêu sinh viên?")
    assert kq["che_do"] == "ollama"
    assert "Căn cứ:" in kq["tra_loi"] and "[Điều" in kq["tra_loi"]

    # Hybrid Agent routing + 2 công cụ đọc mới
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    r_gv = c_sv.post("/api/agent/nhiem-vu", json={"yeu_cau": "Gợi ý GVHD còn chỗ ngành CNTT"}, headers=h_sv)
    assert r_gv.status_code == 200 and r_gv.json()["cong_cu"] == "goi_y_gvhd_con_cho"

    r_bv = c_sv.post("/api/agent/nhiem-vu", json={"yeu_cau": "Kiểm tra điều kiện bảo vệ của SV22001"}, headers=h_sv)
    assert r_bv.status_code == 200 and r_bv.json()["cong_cu"] == "kiem_tra_dieu_kien_bao_ve"
