"""Kiểm thử lưu trữ tệp gốc (.pdf & minh chứng gia hạn), xem nội dung trực tiếp và phân quyền RBAC 4 vai trò."""
import hashlib

import fitz
from fastapi.testclient import TestClient

from app import config, db, hoi_dong, nhac_moc
from app.main import app
from tests.conftest import dang_nhap_client


def _tao_pdf_mau_dong(tieu_de: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 90), tieu_de, fontsize=14)
    page.insert_text((72, 120), "Don xin gia han nop bao cao moc M3 co xac nhan benh vien.", fontsize=12)
    return doc.tobytes()


def test_luu_tru_xem_va_tai_ve_docx_phan_quyen_4_vai_tro():
    db.nap_du_lieu_mau_neu_trong()
    c_sv1 = TestClient(app)
    c_sv2 = TestClient(app)
    c_gv3 = TestClient(app)
    c_gv4 = TestClient(app)
    c_tk = TestClient(app)
    c_ct = TestClient(app)

    h_sv1 = dang_nhap_client(c_sv1, "SV22001")
    h_sv2 = dang_nhap_client(c_sv2, "SV22999")
    h_gv3 = dang_nhap_client(c_gv3, "GV03")  # GVHD của SV22001 (DT0001)
    h_gv4 = dang_nhap_client(c_gv4, "GV04")  # GV khác không liên quan
    h_tk = dang_nhap_client(c_tk, "thuky")
    h_ct = dang_nhap_client(c_ct, "chutich")

    raw_bytes = (config.lay_data_dir() / "bao_cao_mau" / "BC01.pdf").read_bytes()
    sha_goc = hashlib.sha256(raw_bytes).hexdigest()

    # Từ chối tệp không phải .pdf khi nộp bài
    r_bad_docx = c_sv1.post(
        "/api/nop-bai",
        data={"ma_moc": "M4"},
        files={"file": ("bao_cao_M4.docx", b"PK\x03\x04dummy-docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=h_sv1,
    )
    assert r_bad_docx.status_code == 400

    # SV22001 nộp bài mốc M4 bằng PDF
    r_sub = c_sv1.post(
        "/api/nop-bai",
        data={"ma_moc": "M4"},
        files={"file": ("bao_cao_M4.pdf", raw_bytes, "application/pdf")},
        headers=h_sv1,
    )
    assert r_sub.status_code == 200
    nb = r_sub.json()
    nb_id = nb["id"]
    assert nb["sha256_tep"] == sha_goc
    assert nb["duong_dan_tep"].startswith("submissions/")
    assert nb["duong_dan_tep"].endswith(".pdf")
    stored_path = config.lay_uploads_dir() / nb["duong_dan_tep"]
    assert stored_path.is_file()
    assert hashlib.sha256(stored_path.read_bytes()).hexdigest() == sha_goc

    # 1. Chính SV22001 xem metadata & tải về (attachment + inline PDF)
    r_xem_sv1 = c_sv1.get(f"/api/nop-bai/{nb_id}/xem", headers=h_sv1)
    assert r_xem_sv1.status_code == 200
    preview = r_xem_sv1.json()
    assert preview["ten_tep"] == "bao_cao_M4.pdf"
    assert preview["loai_tep"] == "pdf"
    assert preview["sha256"] == sha_goc
    assert preview["tong_trang"] >= 1
    assert preview["kiem_dinh_docx"]["dat_chuan"] is True

    r_dl_sv1 = c_sv1.get(f"/api/nop-bai/{nb_id}/tai-ve", headers=h_sv1)
    assert r_dl_sv1.status_code == 200
    assert r_dl_sv1.headers.get("content-type", "").startswith("application/pdf")
    assert r_dl_sv1.content == raw_bytes

    r_inline = c_sv1.get(f"/api/nop-bai/{nb_id}/tai-ve?inline=true", headers=h_sv1)
    assert r_inline.status_code == 200
    assert r_inline.headers.get("content-type", "").startswith("application/pdf")
    assert "inline;" in r_inline.headers.get("content-disposition", "")
    assert r_inline.content == raw_bytes

    # 2. SV khác (SV22999) bị chặn 403
    assert c_sv2.get(f"/api/nop-bai/{nb_id}/xem", headers=h_sv2).status_code == 403
    assert c_sv2.get(f"/api/nop-bai/{nb_id}/tai-ve", headers=h_sv2).status_code == 403

    # 3. GVHD phụ trách (GV03) xem & tải về -> 200; GV không liên quan (GV04) -> 403
    assert c_gv3.get(f"/api/nop-bai/{nb_id}/xem", headers=h_gv3).status_code == 200
    assert c_gv3.get(f"/api/nop-bai/{nb_id}/tai-ve", headers=h_gv3).status_code == 200
    assert c_gv4.get(f"/api/nop-bai/{nb_id}/xem", headers=h_gv4).status_code == 403

    # 4. Thư ký khoa & Chủ tịch Hội đồng đều xem & tải về được -> 200
    assert c_tk.get(f"/api/nop-bai/{nb_id}/xem", headers=h_tk).status_code == 200
    assert c_tk.get(f"/api/nop-bai/{nb_id}/tai-ve", headers=h_tk).status_code == 200
    assert c_ct.get(f"/api/nop-bai/{nb_id}/xem", headers=h_ct).status_code == 200
    assert c_ct.get(f"/api/nop-bai/{nb_id}/tai-ve", headers=h_ct).status_code == 200

    # 5. Nếu GV04 được phân công làm Giảng viên phản biện (GVPB), GV04 xem được bài của SV22001 -> 200
    with db.ket_noi() as conn:
        conn.execute("UPDATE nop_bai SET trang_thai = 'da_nop' WHERE ma_sv = 'SV22001' AND ma_moc IN ('M1','M2','M3','M4')")
        conn.execute("DELETE FROM phan_cong_bao_ve WHERE ma_de_tai = 'DT0001'")
    hd = hoi_dong.tao_hoi_dong("Hội đồng Test Xem Bài", "CNTT", "2026-06-28", "B1-101", "chutich", "thuky", ["GV05"], "chutich")
    hoi_dong.phan_cong_bao_ve(hd["ma_hd"], "DT0001", "GV04", "chutich")
    assert c_gv4.get(f"/api/nop-bai/{nb_id}/xem", headers=h_gv4).status_code == 200

    # Dọn dữ liệu test để không ảnh hưởng các test chạy sau
    with db.ket_noi() as conn:
        conn.execute("DELETE FROM phan_cong_bao_ve WHERE ma_hd = ?", (hd["ma_hd"],))
        conn.execute("DELETE FROM hoi_dong WHERE ma_hd = ?", (hd["ma_hd"],))


def test_luu_tru_va_xem_minh_chung_gia_han_4_vai_tro():
    db.nap_du_lieu_mau_neu_trong()
    c_sv1 = TestClient(app)
    c_sv2 = TestClient(app)
    c_gv3 = TestClient(app)
    c_gv4 = TestClient(app)
    c_ct = TestClient(app)

    h_sv1 = dang_nhap_client(c_sv1, "SV22001")
    h_sv2 = dang_nhap_client(c_sv2, "SV22999")
    h_gv3 = dang_nhap_client(c_gv3, "GV03")
    h_gv4 = dang_nhap_client(c_gv4, "GV04")
    h_ct = dang_nhap_client(c_ct, "chutich")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM hang_doi_gia_han WHERE ma_sv = 'SV22001' AND trang_thai = 'cho_duyet'")

    pdf_mc = _tao_pdf_mau_dong("Don xin gia han kem xac nhan benh vien")
    r_gh = c_sv1.post(
        "/api/gia-han",
        data={"ma_moc": "M3", "so_ngay_xin": "3", "ly_do": "Nhập viện điều trị có giấy xác nhận y tế"},
        files={"file": ("xac_nhan_y_te.pdf", pdf_mc, "application/pdf")},
        headers=h_sv1,
    )
    assert r_gh.status_code == 201
    gh = r_gh.json()
    gh_id = gh["id"]
    assert gh["duong_dan_minh_chung"].startswith("evidence/")

    try:
        # Xem JSON metadata & inline PDF đối với minh chứng .pdf
        r_pv = c_ct.get(f"/api/gia-han/{gh_id}/minh-chung?preview=true", headers=h_ct)
        assert r_pv.status_code == 200
        assert r_pv.json()["loai_tep"] == "pdf"
        assert r_pv.json()["tong_trang"] >= 1

        r_inline = c_ct.get(f"/api/gia-han/{gh_id}/minh-chung", headers=h_ct)
        assert r_inline.status_code == 200
        assert r_inline.headers.get("content-type", "").startswith("application/pdf")
        assert "inline;" in r_inline.headers.get("content-disposition", "")

        # Phân quyền tải về
        assert c_sv1.get(f"/api/gia-han/{gh_id}/minh-chung?download=true", headers=h_sv1).content == pdf_mc
        assert c_gv3.get(f"/api/gia-han/{gh_id}/minh-chung?download=true", headers=h_gv3).status_code == 200
        assert c_sv2.get(f"/api/gia-han/{gh_id}/minh-chung?download=true", headers=h_sv2).status_code == 403
        assert c_gv4.get(f"/api/gia-han/{gh_id}/minh-chung?download=true", headers=h_gv4).status_code == 403
    finally:
        # Dọn đơn gia hạn cho_duyet để không gây xung đột 409 với test_f04 / test_f06
        with db.ket_noi() as conn:
            conn.execute("DELETE FROM hang_doi_gia_han WHERE id = ?", (gh_id,))
