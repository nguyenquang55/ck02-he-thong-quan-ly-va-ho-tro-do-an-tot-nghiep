"""Kiểm thử nâng cấp Phase A: Nộp bài .docx, điều kiện bảo vệ, nối hạn gia hạn, hủy trước M2, lock Agent."""
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app import config, db, nhac_moc
from app.main import app
from tests.conftest import dang_nhap_client


def test_nop_bai_moc_kem_docx_va_dieu_kien_bao_ve():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")

    bc_chuan = (config.lay_data_dir() / "bao_cao_mau" / "BC01.docx").read_bytes()
    bc_loi = (config.lay_data_dir() / "bao_cao_mau" / "BC03.docx").read_bytes()

    for moc in ("M2", "M3", "M4"):
        r = c_sv.post(
            "/api/nop-bai",
            data={"ma_moc": moc},
            files={"file": ("BC01.docx", bc_chuan, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=h_sv,
        )
        assert r.status_code == 200, r.text
        assert r.json()["dat_chuan_docx"] == 1

    r_dk = c_sv.get("/api/bao-ve/dieu-kien", headers=h_sv)
    assert r_dk.status_code == 200
    assert r_dk.json()["du_dieu_kien_bao_ve"] is True

    # Nộp file lỗi cho M4 -> không đủ điều kiện ra hội đồng
    r_bad = c_sv.post(
        "/api/nop-bai",
        data={"ma_moc": "M4"},
        files={"file": ("BC03.docx", bc_loi, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=h_sv,
    )
    assert r_bad.status_code == 200 and r_bad.json()["dat_chuan_docx"] == 0
    r_dk2 = c_sv.get("/api/bao-ve/dieu-kien", headers=h_sv)
    assert r_dk2.json()["du_dieu_kien_bao_ve"] is False


def test_duyet_gia_han_noi_han_nhac_moc_va_chan_trung():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22003")
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    # Đảm bảo SV22003 đang chua_nop M3 (hạn gốc 2026-05-10)
    with db.ket_noi() as conn:
        conn.execute("UPDATE nop_bai SET trang_thai = 'chua_nop', han_nop_hieu_luc = '' WHERE ma_sv = 'SV22003' AND ma_moc = 'M3'")

    r1 = c_sv.post(
        "/api/gia-han",
        json={"ma_sv": "SV22003", "ma_moc": "M3", "so_ngay_xin": 5, "ly_do": "Sự cố y tế có giấy viện"},
        headers=h_sv,
    )
    assert r1.status_code == 201
    gh_id = r1.json()["id"]

    # Gửi trùng đơn cho cùng mốc khi đang cho_duyet -> 409 GIA_HAN_DANG_CHO
    r_dup = c_sv.post(
        "/api/gia-han",
        json={"ma_sv": "SV22003", "ma_moc": "M3", "so_ngay_xin": 2, "ly_do": "Xin gửi lại lần nữa"},
        headers=h_sv,
    )
    assert r_dup.status_code == 409 and r_dup.json()["ma_loi"] == "GIA_HAN_DANG_CHO"

    # Thư ký duyệt -> hạn hiệu lực thành 2026-05-15
    r_duyet = c_tk.post(f"/api/gia-han/{gh_id}/duyet", json={"chap_nhan": True, "ghi_chu": "Hợp lệ"}, headers=h_tk)
    assert r_duyet.status_code == 200
    assert r_duyet.json()["han_nop_hieu_luc"] == "2026-05-15"

    # Chạy nhắc mốc ngày 2026-05-12 (sau hạn gốc 2026-05-10 nhưng trước hạn mới 2026-05-15) -> SV22003 KHÔNG bị đánh nop_tre M3
    kq_nm = nhac_moc.chay_nhac_moc(ngay_tham_chieu="2026-05-12", so_ngay_truoc=3, nguoi_thuc_hien="thuky")
    gui_sv3_m3 = [x for x in kq_nm["danh_sach_gui"] if x["ma_sv"] == "SV22003" and x["ma_moc"] == "M3"]
    assert len(gui_sv3_m3) == 1 and gui_sv3_m3[0]["loai_nhac"] == "sap_den_han"


def test_huy_de_tai_truoc_m2_tra_slot_gv():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22997")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM nop_bai WHERE ma_sv = 'SV22997'")
        conn.execute("DELETE FROM de_tai WHERE ma_sv = 'SV22997'")
        gv_truoc = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV05'").fetchone()[0]

    r_dk = c_sv.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Phân tích chuỗi thời gian điện năng tiêu thụ bằng Transformer lượng tử",
            "tom_tat": "Xây dựng mô hình dự báo tải phụ tải thông minh khu công nghiệp sạch.",
            "nganh": "KHMT",
            "ma_sv": "SV22997",
            "ho_ten_sv": "SV Thử Hủy",
            "ma_gv": "GV05",
        },
        headers=h_sv,
    )
    assert r_dk.status_code == 201
    ma_dt = r_dk.json()["ma_de_tai"]

    r_huy = c_sv.post(f"/api/de-tai/{ma_dt}/huy", json={"ly_do": "Đổi hướng nghiên cứu mới"}, headers=h_sv)
    assert r_huy.status_code == 200 and r_huy.json()["trang_thai"] == "tu_choi"

    with db.ket_noi() as conn:
        gv_sau = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV05'").fetchone()[0]
    assert gv_sau == gv_truoc


def test_agent_xac_nhan_dong_thoi_chi_chay_1_lan():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22004")
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    r_prop = c_sv.post(
        "/api/agent/nhiem-vu",
        json={
            "yeu_cau": "Đề xuất xin gia hạn mốc M4 thêm 2 ngày cho SV22004 vì lý do sức khỏe",
            "tham_so_goi_y": {"ma_sv": "SV22004", "ma_moc": "M4", "so_ngay_xin": 2, "ly_do": "Kiểm tra concurrency"},
        },
        headers=h_sv,
    )
    ma_xn = r_prop.json()["de_xuat"]["ma_xac_nhan"]

    def goi_xn(_i: int) -> int:
        r = c_tk.post(f"/api/agent/xac-nhan/{ma_xn}", json={"chap_nhan": True}, headers=h_tk)
        return r.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(goi_xn, range(10)))

    assert codes.count(200) == 1
    assert codes.count(409) == 9
