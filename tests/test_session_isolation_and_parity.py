"""Kiểm thử cô lập phiên đa tab, lịch sử RAG tách biệt theo tài khoản và đồng bộ FE ↔ BE."""
from fastapi.testclient import TestClient

from app import config, db
from app.main import app
from tests.conftest import dang_nhap_client


def test_hai_phien_doc_lap_dang_xuat_khong_anh_huong_nhau():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    c_tk = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    h_tk = dang_nhap_client(c_tk, "thuky")

    assert c_sv.get("/api/auth/me", headers=h_sv).json()["ten_dang_nhap"] == "SV22001"
    assert c_tk.get("/api/auth/me", headers=h_tk).json()["ten_dang_nhap"] == "thuky"

    # Thư ký đăng xuất bằng Bearer token riêng -> chỉ thu hồi phiên của Thư ký
    r_out = c_tk.post("/api/auth/logout", headers=h_tk)
    assert r_out.status_code == 200
    assert c_tk.get("/api/auth/me", headers=h_tk).status_code == 401

    # Phiên của SV22001 ở tab khác vẫn sống bình thường
    r_sv_still = c_sv.get("/api/auth/me", headers=h_sv)
    assert r_sv_still.status_code == 200
    assert r_sv_still.json()["ten_dang_nhap"] == "SV22001"


def test_lich_su_rag_tach_biet_theo_tai_khoan_va_xoa_doc_lap():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    c_tk = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    h_tk = dang_nhap_client(c_tk, "thuky")

    # Dọn lịch sử cũ của 2 tài khoản trước khi đo
    assert c_sv.delete("/api/rag/lich-su", headers=h_sv).status_code == 200
    assert c_tk.delete("/api/rag/lich-su", headers=h_tk).status_code == 200

    q_sv = "Thời gian xin gia hạn nộp bài tối đa là bao nhiêu ngày?"
    q_tk = "Phó Giáo sư được hướng dẫn tối đa bao nhiêu sinh viên?"

    assert c_sv.post("/api/rag/hoi", json={"cau_hoi": q_sv}, headers=h_sv).status_code == 200
    assert c_tk.post("/api/rag/hoi", json={"cau_hoi": q_tk}, headers=h_tk).status_code == 200

    ls_sv = c_sv.get("/api/rag/lich-su", headers=h_sv).json()["danh_sach"]
    ls_tk = c_tk.get("/api/rag/lich-su", headers=h_tk).json()["danh_sach"]

    assert [x["cau_hoi"] for x in ls_sv] == [q_sv]
    assert [x["cau_hoi"] for x in ls_tk] == [q_tk]

    # SV xóa hội thoại -> chỉ xóa của SV, không ảnh hưởng Thư ký
    r_del = c_sv.delete("/api/rag/lich-su", headers=h_sv)
    assert r_del.status_code == 200
    assert r_del.json()["da_xoa"] == 1
    assert c_sv.get("/api/rag/lich-su", headers=h_sv).json()["danh_sach"] == []
    assert [x["cau_hoi"] for x in c_tk.get("/api/rag/lich-su", headers=h_tk).json()["danh_sach"]] == [q_tk]

    # Dọn gọn sau test
    c_tk.delete("/api/rag/lich-su", headers=h_tk)


def test_agent_chan_sv_tao_de_xuat_cho_sv_khac_qua_van_ban():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22999")

    # SV22999 cố gửi văn bản tự do đề xuất gia hạn cho SV22001 -> phải bị chặn 403
    r_gh = c_sv.post(
        "/api/agent/nhiem-vu",
        json={"yeu_cau": "Đề xuất xin gia hạn mốc M3 thêm 3 ngày cho SV22001 vì nhập viện điều trị"},
        headers=h_sv,
    )
    assert r_gh.status_code == 403

    # SV22999 cố xem tiến độ của SV22001 -> bị chặn 403
    r_td = c_sv.post(
        "/api/agent/nhiem-vu",
        json={"yeu_cau": "Xem tiến độ nộp bài của sinh viên SV22001"},
        headers=h_sv,
    )
    assert r_td.status_code == 403

    # SV22999 cố chạy nhắc mốc toàn khoa -> bị chặn 403
    r_nm = c_sv.post(
        "/api/agent/nhiem-vu",
        json={"yeu_cau": "Đề xuất chạy kiểm tra nhắc mốc cho ngày 2026-05-08"},
        headers=h_sv,
    )
    assert r_nm.status_code == 403


def test_thong_ke_bieu_do_va_csv_ho_tro_loc_dot():
    db.nap_du_lieu_mau_neu_trong()
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    r_png = c_tk.get("/api/thong-ke/bieu-do/nganh?dot=2026-HK2", headers=h_tk)
    assert r_png.status_code == 200
    assert r_png.headers["content-type"] == "image/png"
    assert r_png.content[:8] == b"\x89PNG\r\n\x1a\n"

    r_csv = c_tk.get("/api/thong-ke/xuat-csv?loai=de_tai&dot=2026-HK2", headers=h_tk)
    assert r_csv.status_code == 200
    lines = r_csv.content.decode("utf-8-sig").strip().splitlines()
    assert len(lines) >= 2
    for row in lines[1:]:
        assert row.endswith(",2026-HK2")


def test_thu_ky_nop_bai_ho_sinh_vien_kem_ma_sv():
    db.nap_du_lieu_mau_neu_trong()
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    sample_path = config.lay_data_dir() / "bao_cao_mau" / "BC01.docx"
    raw = sample_path.read_bytes()

    # Thiếu ma_sv -> 422
    r_missing = c_tk.post(
        "/api/nop-bai",
        data={"ma_moc": "M1"},
        files={"file": ("BC01.docx", raw, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=h_tk,
    )
    assert r_missing.status_code == 422

    # Có ma_sv hợp lệ -> 200 và lưu kiểm định
    r_ok = c_tk.post(
        "/api/nop-bai",
        data={"ma_moc": "M1", "ma_sv": "SV22001"},
        files={"file": ("BC01.docx", raw, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=h_tk,
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["ma_sv"] == "SV22001"
    assert body["ma_moc"] == "M1"
    assert body["kiem_dinh_docx"]["dat_chuan"] is True
