"""Kiểm thử Nhóm C: Quản trị Học kỳ & Đóng đợt lưu trữ, Khiếu nại SLA 48h làm việc, Ngân hàng Đề tài GVHD."""
from datetime import datetime, timezone
import os
import tempfile

from fastapi.testclient import TestClient

from app import db, khieu_nai, quan_tri_dot, thong_ke
from app.main import app
from tests.conftest import dang_nhap_client


def test_quan_tri_dot_tao_sua_moc_va_dong_hoc_ky_luu_tru():
    """Chạy trên CSDL tạm cô lập để kiểm chứng đóng học kỳ lưu trữ & giải phóng hạn mức GVHD không ảnh hưởng DB chung."""
    with tempfile.TemporaryDirectory() as tmp:
        db_rieng = os.path.join(tmp, "term_lifecycle.db")
        db.khoi_tao_csdl(db_rieng)
        with db.ket_noi(db_rieng) as conn:
            conn.execute(
                "INSERT INTO giang_vien (ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email) "
                "VALUES ('GV81', 'TS. Kiểm Thử', 'TS', 'CNTT', 'AI', 7, 2, 'gv81@m.vn')"
            )
            conn.execute(
                "INSERT INTO moc_tien_do (ma_moc, ten_moc, han_nop, thu_tu) VALUES "
                "('M1', 'Đề cương', '2026-03-15', 1), ('M2', 'Đợt 1', '2026-04-15', 2), ('M3', 'Đợt 2', '2026-05-10', 3)"
            )
            conn.execute(
                "INSERT INTO de_tai (ma_de_tai, ten_de_tai, tom_tat, nganh, ma_sv, ho_ten_sv, ma_gv, trang_thai, ngay_dang_ky, dot) VALUES "
                "('DT801', 'Đề tài A', 'Tóm tắt A', 'CNTT', 'SV81', 'SV 81', 'GV81', 'da_duyet', '2026-03-01', '2026-HK2'), "
                "('DT802', 'Đề tài B', 'Tóm tắt B', 'CNTT', 'SV82', 'SV 82', 'GV81', 'cho_duyet', '2026-03-02', '2026-HK2')"
            )

        # Tạo đợt mới 2026-HK3 (chưa đặt làm hiện tại để đóng 2026-HK2)
        dot_moi = quan_tri_dot.tao_dot_moi(
            ma_dot="2026-HK3",
            ten_dot="Đợt ĐATN HK3-2026",
            ngay_bat_dau="2026-09-01",
            ngay_ket_thuc="2026-12-25",
            dat_lam_hien_tai=False,
            nguoi_thuc_hien="thuky",
            db_path=db_rieng,
        )
        assert dot_moi["ma_dot"] == "2026-HK3"

        # Sửa hạn mốc M2 vi phạm thứ tự (>= M3) -> 422 THU_TU_MOC_KHONG_HOP_LE
        try:
            quan_tri_dot.cap_nhat_moc_tien_do("M2", "2026-05-12", nguoi_thuc_hien="thuky", db_path=db_rieng)
            assert False, "Phải chặn hạn mốc sai thứ tự"
        except db.LoiNghiepVu as exc:
            assert exc.status_code == 422 and exc.ma_loi == "THU_TU_MOC_KHONG_HOP_LE"

        # Sửa hạn mốc M2 hợp lệ
        m2_ok = quan_tri_dot.cap_nhat_moc_tien_do("M2", "2026-04-18", nguoi_thuc_hien="thuky", db_path=db_rieng)
        assert m2_ok["han_nop"] == "2026-04-18"

        # Đóng học kỳ 2026-HK2 -> chuyển da_duyet sang luu_tru, cho_duyet sang tu_choi, giải phóng so_sv_hien_tai về 0
        kq_dong = quan_tri_dot.dong_hoc_ky_luu_tru("2026-HK2", nguoi_thuc_hien="thuky", ghi_chu="Tổng kết kỳ", db_path=db_rieng)
        assert kq_dong["so_de_tai_luu_tru"] == 1
        assert kq_dong["so_cho_duyet_da_huy"] == 1
        assert kq_dong["dot_hien_tai_moi"] == "2026-HK3"

        with db.ket_noi(db_rieng) as conn:
            slot_gv = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV81'").fetchone()[0]
            tt_dt1 = conn.execute("SELECT trang_thai FROM de_tai WHERE ma_de_tai = 'DT801'").fetchone()[0]
        assert slot_gv == 0
        assert tt_dt1 == "luu_tru"

        # Đề tài lưu trữ vẫn nằm trong kho đối chiếu trùng 3 học kỳ (Điều 2 Khoản 1)
        kho_ss = db.lay_danh_sach_de_tai_de_so_sanh(db_rieng)
        assert any(d["ma_de_tai"] == "DT801" and d["trang_thai"] == "luu_tru" for d in kho_ss)

        # Thống kê lọc theo dot 2026-HK2 hoạt động bình thường
        tk_dot = thong_ke.thong_ke_tong_quan(db_rieng, dot="2026-HK2")
        assert tk_dot["tong_quan"]["tong_de_tai_kho"] == 2
        assert tk_dot["tong_quan"]["de_tai_hoat_dong"] == 0


def test_khieu_nai_sla_48h_bo_cuoi_tuan_va_xu_ly():
    db.nap_du_lieu_mau_neu_trong()

    # Thứ 6 09:00 UTC + 48 giờ làm việc (bỏ Thứ 7 & Chủ nhật) = Thứ 3 09:00 UTC (+96h lịch)
    fri = datetime(2026, 5, 8, 9, 0, tzinfo=timezone.utc)
    han = khieu_nai.tinh_han_sla_48h(fri)
    assert han == datetime(2026, 5, 12, 9, 0, tzinfo=timezone.utc)

    c_sv1 = TestClient(app)
    h_sv1 = dang_nhap_client(c_sv1, "SV22001")
    c_sv2 = TestClient(app)
    h_sv2 = dang_nhap_client(c_sv2, "SV22002")
    c_tk = TestClient(app)
    h_tk = dang_nhap_client(c_tk, "thuky")

    r_kn = c_sv1.post(
        "/api/khieu-nai",
        json={
            "loai_khieu_nai": "trung_de_tai",
            "doi_tuong": "DT0001",
            "tieu_de": "Giải trình phạm vi khác biệt với đề tài lưu trữ",
            "noi_dung": "Đề tài tập trung vào cảm biến y tế thời gian thực khác với bài toán kho hàng trước đó.",
        },
        headers=h_sv1,
    )
    assert r_kn.status_code == 201, r_kn.text
    kn = r_kn.json()
    ma_kn = kn["ma_khieu_nai"]
    assert kn["trang_thai"] == "moi_tiep_nhan"
    assert kn["qua_han_sla"] is False

    # SV khác không thấy khiếu nại của SV22001 (data scoping)
    ds_sv2 = c_sv2.get("/api/khieu-nai", headers=h_sv2).json()["danh_sach"]
    assert all(x["ma_khieu_nai"] != ma_kn for x in ds_sv2)

    # Thư ký thấy và xử lý khiếu nại; phản hồi < 5 ký tự bị 422
    assert c_tk.post(f"/api/khieu-nai/{ma_kn}/xu-ly", json={"trang_thai": "da_giai_quyet", "phan_hoi": "ok"}, headers=h_tk).status_code == 422
    r_xl = c_tk.post(
        f"/api/khieu-nai/{ma_kn}/xu-ly",
        json={"trang_thai": "da_giai_quyet", "phan_hoi": "Đã đối chiếu cùng GVHD, chấp nhận giải trình phạm vi."},
        headers=h_tk,
    )
    assert r_xl.status_code == 200 and r_xl.json()["trang_thai"] == "da_giai_quyet"

    # Xử lý lại khi đã đóng -> 409 DA_XU_LY
    assert c_tk.post(
        f"/api/khieu-nai/{ma_kn}/xu-ly",
        json={"trang_thai": "tu_choi", "phan_hoi": "Thử ghi đè sau khi đã giải quyết"},
        headers=h_tk,
    ).status_code == 409


def test_ngan_hang_de_tai_tao_chon_nguyen_tu_va_het_suat():
    db.nap_du_lieu_mau_neu_trong()
    c_gv5 = TestClient(app)
    h_gv5 = dang_nhap_client(c_gv5, "GV05")
    c_gv6 = TestClient(app)
    h_gv6 = dang_nhap_client(c_gv6, "GV06")
    c_sv1 = TestClient(app)
    h_sv1 = dang_nhap_client(c_sv1, "SV22994")
    c_sv2 = TestClient(app)
    h_sv2 = dang_nhap_client(c_sv2, "SV22993")

    with db.ket_noi() as conn:
        for sv in ("SV22994", "SV22993"):
            conn.execute("DELETE FROM nop_bai WHERE ma_sv = ?", (sv,))
            conn.execute("DELETE FROM de_tai WHERE ma_sv = ?", (sv,))
        slot_truoc = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV05'").fetchone()[0]

    # GV05 đăng đề tài gợi ý 1 suất
    r_gy = c_gv5.post(
        "/api/ngan-hang-de-tai",
        json={
            "ten_de_tai": "Hệ thống tối ưu hóa đường bay thiết bị không người lái cứu hộ miền núi",
            "tom_tat": "Xây dựng thuật toán lập lịch đường bay né vật cản địa hình phức tạp và truyền ảnh cứu nạn.",
            "tu_khoa": "UAV, cứu hộ, tối ưu đường bay",
            "nganh": "KHMT",
            "yeu_cau_ky_nang": "Python, ROS2, SLAM",
            "so_suat": 1,
        },
        headers=h_gv5,
    )
    assert r_gy.status_code == 201, r_gy.text
    ma_gy = r_gy.json()["ma_goi_y"]

    # GV06 không được đóng đề tài gợi ý của GV05 -> 403
    assert c_gv6.post(f"/api/ngan-hang-de-tai/{ma_gy}/trang-thai", json={"trang_thai": "dong"}, headers=h_gv6).status_code == 403

    # SV22994 chọn đăng ký -> 201, tự gán xac_nhan_gv='da_nhan', da_nhan_suat=1, trang_thai='da_du', slot GV05 tăng 1
    r_pick = c_sv1.post(f"/api/ngan-hang-de-tai/{ma_gy}/chon", headers=h_sv1)
    assert r_pick.status_code == 201, r_pick.text
    body = r_pick.json()
    assert body["xac_nhan_gv"] == "da_nhan"
    assert body["goi_y_da_nhan_suat"] == 1
    assert body["goi_y_trang_thai"] == "da_du"
    assert body["gv_so_sv_hien_tai"] == slot_truoc + 1

    # SV22993 cố chọn suất đã hết -> 409 HET_SUAT_DE_TAI_GOI_Y
    r_full = c_sv2.post(f"/api/ngan-hang-de-tai/{ma_gy}/chon", headers=h_sv2)
    assert r_full.status_code == 409 and r_full.json()["ma_loi"] == "HET_SUAT_DE_TAI_GOI_Y"

    # Dọn lại đề tài thử nghiệm để trả slot GV05 sạch cho các test khác
    with db.ket_noi() as conn:
        conn.execute("DELETE FROM nop_bai WHERE ma_de_tai = ?", (body["ma_de_tai"],))
        conn.execute("DELETE FROM de_tai WHERE ma_de_tai = ?", (body["ma_de_tai"],))
        conn.execute("UPDATE giang_vien SET so_sv_hien_tai = ? WHERE ma_gv = 'GV05'", (slot_truoc,))
