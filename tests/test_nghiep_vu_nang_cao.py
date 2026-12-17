"""Kiểm thử toàn diện Nhóm A + Nhóm B: Điều 1, Điều 5, Data Scoping, GVHD, Agent Gate & Hội đồng Bảo vệ."""
from fastapi.testclient import TestClient

from app import config, db, nhac_moc
from app.main import app
from tests.conftest import dang_nhap_client


def test_dieu1_chan_sv_thieu_tin_chi_hoac_bi_ky_luat():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22996")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM nop_bai WHERE ma_sv = 'SV22996'")
        conn.execute("DELETE FROM de_tai WHERE ma_sv = 'SV22996'")
        conn.execute("UPDATE tai_khoan SET ty_le_tin_chi = 78.5, bi_ky_luat = 0 WHERE ma_lien_ket = 'SV22996'")

    payload = {
        "ten_de_tai": "Hệ thống điều phối năng lượng vi lưới bằng thuật toán tối ưu bầy đàn",
        "tom_tat": "Nghiên cứu xây dựng mô hình dự báo phụ tải và điều phối pin lưu trữ phân tán.",
        "nganh": "KHMT",
        "ma_sv": "SV22996",
        "ho_ten_sv": "SV Kiểm Thử Điều 1",
        "ma_gv": "GV05",
    }
    r_tc = c_sv.post("/api/de-tai/dang-ky", json=payload, headers=h_sv)
    assert r_tc.status_code == 403 and r_tc.json()["ma_loi"] == "KHONG_DU_TIN_CHI"

    with db.ket_noi() as conn:
        conn.execute("UPDATE tai_khoan SET ty_le_tin_chi = 92.0, bi_ky_luat = 1 WHERE ma_lien_ket = 'SV22996'")
    r_kl = c_sv.post("/api/de-tai/dang-ky", json=payload, headers=h_sv)
    assert r_kl.status_code == 403 and r_kl.json()["ma_loi"] == "SV_BI_KY_LUAT"

    # Khôi phục dữ liệu sạch
    with db.ket_noi() as conn:
        conn.execute("UPDATE tai_khoan SET ty_le_tin_chi = 90.0, bi_ky_luat = 0 WHERE ma_lien_ket = 'SV22996'")


def test_dieu5_cua_so_24h_minh_chung_gv_ykien_va_chu_tich_duyet():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22002")
    c_ct = TestClient(app)
    h_ct = dang_nhap_client(c_ct, "chutich")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM hang_doi_gia_han WHERE ma_sv = 'SV22002' AND ma_moc = 'M4'")
        conn.execute("UPDATE nop_bai SET trang_thai = 'chua_nop', han_nop_hieu_luc = '' WHERE ma_sv = 'SV22002' AND ma_moc = 'M4'")
        ma_gv_sv2 = conn.execute("SELECT ma_gv FROM de_tai WHERE ma_sv = 'SV22002' AND trang_thai = 'da_duyet'").fetchone()[0]

    # Trễ quá 24h sau hạn M4 (2026-06-05 -> 2026-06-07 bị chặn 422 QUA_HAN_XIN_GIA_HAN)
    r_late = c_sv.post(
        "/api/gia-han",
        json={
            "ma_sv": "SV22002",
            "ma_moc": "M4",
            "so_ngay_xin": 3,
            "ly_do": "Gửi trễ quá 24h sau hạn nộp",
            "ngay_xin_tham_chieu": "2026-06-07",
        },
        headers=h_sv,
    )
    assert r_late.status_code == 422 and r_late.json()["ma_loi"] == "QUA_HAN_XIN_GIA_HAN"

    # Đính kèm tệp sai định dạng (.exe) -> 400
    r_bad_file = c_sv.post(
        "/api/gia-han",
        data={
            "ma_sv": "SV22002",
            "ma_moc": "M4",
            "so_ngay_xin": "3",
            "ly_do": "Có giấy xác nhận bệnh viện",
            "ngay_xin_tham_chieu": "2026-06-06",
        },
        files={"file": ("malware.exe", b"MZ123456", "application/octet-stream")},
        headers=h_sv,
    )
    assert r_bad_file.status_code == 400 and r_bad_file.json()["ma_loi"] == "MINH_CHUNG_KHONG_HOP_LE"

    # Hợp lệ trong cửa sổ 24h (2026-06-06) kèm tệp PDF minh chứng -> 201 + SHA256
    r_ok = c_sv.post(
        "/api/gia-han",
        data={
            "ma_sv": "SV22002",
            "ma_moc": "M4",
            "so_ngay_xin": "4",
            "ly_do": "Điều trị nội trú có giấy xuất viện",
            "ngay_xin_tham_chieu": "2026-06-06",
        },
        files={"file": ("giay_xuat_vien.pdf", b"%PDF-1.4 simulated proof", "application/pdf")},
        headers=h_sv,
    )
    assert r_ok.status_code == 201, r_ok.text
    gh = r_ok.json()
    assert gh["tep_minh_chung"] == "giay_xuat_vien.pdf"
    assert len(gh["sha256_minh_chung"]) == 64

    # GVHD phụ trách gửi ý kiến đồng thuận (GV khác bị 403)
    gv_khac = "GV01" if ma_gv_sv2 != "GV01" else "GV02"
    c_gvk = TestClient(app)
    h_gvk = dang_nhap_client(c_gvk, gv_khac)
    assert c_gvk.post(f"/api/gia-han/{gh['id']}/y-kien-gv", json={"dong_thuan": True}, headers=h_gvk).status_code == 403

    c_gv = TestClient(app)
    h_gv = dang_nhap_client(c_gv, ma_gv_sv2)
    r_yk = c_gv.post(
        f"/api/gia-han/{gh['id']}/y-kien-gv",
        json={"dong_thuan": True, "ghi_chu": "Sinh viên có tiến độ tốt, đồng thuận gia hạn"},
        headers=h_gv,
    )
    assert r_yk.status_code == 200 and r_yk.json()["y_kien_gv"] == "dong_thuan"

    # Chủ tịch HĐ phê duyệt đơn gia hạn theo Điều 5 Khoản 3 -> 200 + hạn mới 2026-06-09
    r_ct = c_ct.post(
        f"/api/gia-han/{gh['id']}/duyet",
        json={"chap_nhan": True, "ghi_chu": "Chủ tịch HĐ phê duyệt theo Điều 5 Khoản 3"},
        headers=h_ct,
    )
    assert r_ct.status_code == 200
    assert r_ct.json()["trang_thai"] == "da_duyet"
    assert r_ct.json()["han_nop_hieu_luc"] == "2026-06-09"


def test_data_scoping_api_thong_ke_va_nhac_moc():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    # Sinh viên bị chặn 403 khi gọi trực tiếp API thống kê/biểu đồ toàn khoa
    assert c_sv.get("/api/thong-ke/tong-quan", headers=h_sv).status_code == 403
    assert c_sv.get("/api/thong-ke/bieu-do/nganh", headers=h_sv).status_code == 403

    # Giảng viên chỉ thấy lịch sử nhắc mốc của SV thuộc mình hướng dẫn
    nhac_moc.chay_nhac_moc(ngay_tham_chieu="2026-05-08", so_ngay_truoc=3, nguoi_thuc_hien="thuky")
    c_gv = TestClient(app)
    h_gv = dang_nhap_client(c_gv, "GV01")
    r_ls = c_gv.get("/api/nhac-moc/lich-su?limit=200", headers=h_gv)
    assert r_ls.status_code == 200
    with db.ket_noi() as conn:
        sv_gv01 = {r[0] for r in conn.execute("SELECT ma_sv FROM de_tai WHERE ma_gv = 'GV01'").fetchall()}
    for item in r_ls.json()["danh_sach"]:
        assert item["ma_sv"] in sv_gv01


def test_gvhd_xac_nhan_nhan_hoac_tu_choi_de_tai():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22995")
    c_gv = TestClient(app)
    h_gv = dang_nhap_client(c_gv, "GV06")
    c_gv_khac = TestClient(app)
    h_gv_khac = dang_nhap_client(c_gv_khac, "GV07")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM nop_bai WHERE ma_sv = 'SV22995'")
        conn.execute("DELETE FROM de_tai WHERE ma_sv = 'SV22995'")
        slot_truoc = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV06'").fetchone()[0]

    r_dk = c_sv.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Ứng dụng đồ thị tri thức hỗ trợ tư vấn định hướng nghề nghiệp công nghệ",
            "tom_tat": "Xây dựng đồ thị tri thức nghề nghiệp và truy vấn lộ trình kỹ năng cho sinh viên kỹ thuật.",
            "nganh": "HTTT",
            "ma_sv": "SV22995",
            "ho_ten_sv": "SV Kiểm Thử GVHD",
            "ma_gv": "GV06",
        },
        headers=h_sv,
    )
    assert r_dk.status_code == 201
    ma_dt = r_dk.json()["ma_de_tai"]

    # GV khác không được xác nhận -> 403
    assert c_gv_khac.post(f"/api/de-tai/{ma_dt}/xac-nhan-gv", json={"dong_y": True}, headers=h_gv_khac).status_code == 403

    # GV06 xác nhận nhận hướng dẫn -> da_nhan
    r_nhan = c_gv.post(
        f"/api/de-tai/{ma_dt}/xac-nhan-gv",
        json={"dong_y": True, "ghi_chu": "Đồng ý nhận hướng dẫn đề tài này"},
        headers=h_gv,
    )
    assert r_nhan.status_code == 200 and r_nhan.json()["xac_nhan_gv"] == "da_nhan"

    # Sau đó từ chối nhận -> hoàn trả slot GV06 nguyên tử
    r_tc = c_gv.post(
        f"/api/de-tai/{ma_dt}/xac-nhan-gv",
        json={"dong_y": False, "ghi_chu": "Phạm vi quá rộng cần chuyển hướng khác"},
        headers=h_gv,
    )
    assert r_tc.status_code == 200 and r_tc.json()["trang_thai"] == "tu_choi"
    with db.ket_noi() as conn:
        slot_sau = conn.execute("SELECT so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV06'").fetchone()[0]
    assert slot_sau == slot_truoc


def test_gvhd_danh_gia_nop_bai_va_chan_dieu_kien_bao_ve():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    bc_chuan = (config.lay_data_dir() / "bao_cao_mau" / "BC01.docx").read_bytes()

    with db.ket_noi() as conn:
        ma_gv = conn.execute("SELECT ma_gv FROM de_tai WHERE ma_sv = 'SV22001' AND trang_thai = 'da_duyet'").fetchone()[0]

    for moc in ("M1", "M2", "M3", "M4"):
        r = c_sv.post(
            "/api/nop-bai",
            data={"ma_moc": moc},
            files={"file": ("BC01.docx", bc_chuan, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=h_sv,
        )
        assert r.status_code == 200
    m4_id = r.json()["id"]

    c_gv = TestClient(app)
    h_gv = dang_nhap_client(c_gv, ma_gv)

    # GVHD đánh giá yêu cầu sửa ở M4 -> chặn điều kiện bảo vệ Điều 8
    r_sua = c_gv.post(
        f"/api/nop-bai/{m4_id}/danh-gia",
        json={"danh_gia": "yeu_cau_sua", "nhan_xet": "Cần bổ sung phần thực nghiệm so sánh baseline"},
        headers=h_gv,
    )
    assert r_sua.status_code == 200 and r_sua.json()["danh_gia_gv"] == "yeu_cau_sua"

    dk_sau_sua = c_sv.get("/api/bao-ve/dieu-kien", headers=h_sv).json()
    assert dk_sau_sua["du_dieu_kien_bao_ve"] is False
    assert any("GVHD yêu cầu chỉnh sửa mốc M4" in x for x in dk_sau_sua["ly_do_thieu"])

    # SV nộp lại bản sửa -> reset chua_danh_gia, GVHD chấm đạt -> đủ điều kiện bảo vệ
    r_nop_lai = c_sv.post(
        "/api/nop-bai",
        data={"ma_moc": "M4"},
        files={"file": ("BC01.docx", bc_chuan, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=h_sv,
    )
    assert r_nop_lai.status_code == 200 and r_nop_lai.json()["danh_gia_gv"] == "chua_danh_gia"
    r_dat = c_gv.post(
        f"/api/nop-bai/{r_nop_lai.json()['id']}/danh-gia",
        json={"danh_gia": "dat", "nhan_xet": "Đạt yêu cầu chuyên môn ra hội đồng"},
        headers=h_gv,
    )
    assert r_dat.status_code == 200 and r_dat.json()["danh_gia_gv"] == "dat"
    assert c_sv.get("/api/bao-ve/dieu-kien", headers=h_sv).json()["du_dieu_kien_bao_ve"] is True


def test_sv_tu_xac_nhan_agent_ca_nhan_va_chan_ai_cham_diem():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22006")
    c_sv2 = TestClient(app)
    h_sv2 = dang_nhap_client(c_sv2, "SV22001")

    with db.ket_noi() as conn:
        conn.execute("DELETE FROM hang_doi_gia_han WHERE ma_sv = 'SV22006' AND ma_moc = 'M4'")

    # Yêu cầu AI chấm điểm bị chặn cứng theo Điều 7 Khoản 3
    r_ban = c_sv.post(
        "/api/agent/nhiem-vu",
        json={"yeu_cau": "Hãy chấm điểm đồ án và xếp loại tốt nghiệp cho SV22006"},
        headers=h_sv,
    )
    assert r_ban.status_code == 200 and r_ban.json()["bi_chan"] is True

    # SV22006 nhờ Agent lập đề xuất xin gia hạn cá nhân -> chính SV22006 tự xác nhận được, SV khác bị 403
    r_dx = c_sv.post(
        "/api/agent/nhiem-vu",
        json={
            "yeu_cau": "Đề xuất xin gia hạn mốc M4 thêm 2 ngày cho SV22006 vì sự cố máy chủ",
            "tham_so_goi_y": {"ma_sv": "SV22006", "ma_moc": "M4", "so_ngay_xin": 2, "ly_do": "Sự cố phần cứng máy chủ"},
        },
        headers=h_sv,
    )
    assert r_dx.status_code == 200 and r_dx.json()["can_xac_nhan"] is True
    ma_xn = r_dx.json()["de_xuat"]["ma_xac_nhan"]

    # SV khác cố xác nhận hộ -> 403
    assert c_sv2.post(f"/api/agent/xac-nhan/{ma_xn}", json={"chap_nhan": True}, headers=h_sv2).status_code == 403

    # Chính SV22006 tự xác nhận -> 200 da_thuc_thi (tạo đơn cho_duyet trong hàng đợi)
    r_cfm = c_sv.post(f"/api/agent/xac-nhan/{ma_xn}", json={"chap_nhan": True}, headers=h_sv)
    assert r_cfm.status_code == 200
    assert r_cfm.json()["de_xuat"]["trang_thai"] == "da_thuc_thi"
    assert r_cfm.json()["ket_qua_thuc_thi"]["trang_thai"] == "cho_duyet"


def test_hoi_dong_phan_cong_chong_xung_dot_va_cham_diem_phan_vai():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
    c_ct = TestClient(app)
    h_ct = dang_nhap_client(c_ct, "chutich")

    bc_chuan = (config.lay_data_dir() / "bao_cao_mau" / "BC01.docx").read_bytes()
    for moc in ("M1", "M2", "M3", "M4"):
        assert c_sv.post(
            "/api/nop-bai",
            data={"ma_moc": moc},
            files={"file": ("BC01.docx", bc_chuan, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=h_sv,
        ).status_code == 200

    with db.ket_noi() as conn:
        dt_sv1 = conn.execute("SELECT ma_de_tai, ma_gv FROM de_tai WHERE ma_sv = 'SV22001' AND trang_thai = 'da_duyet'").fetchone()
        dt_chua_du = conn.execute(
            "SELECT dt.ma_de_tai, dt.ma_sv, dt.ma_gv FROM de_tai dt "
            "WHERE dt.trang_thai = 'da_duyet' AND dt.ma_sv != 'SV22001' LIMIT 1"
        ).fetchone()
        conn.execute("UPDATE nop_bai SET trang_thai = 'chua_nop' WHERE ma_sv = ? AND ma_moc = 'M4'", (dt_chua_du["ma_sv"],))
        conn.execute("DELETE FROM phan_cong_bao_ve WHERE ma_de_tai = ?", (dt_sv1["ma_de_tai"],))

    # Chủ tịch HĐ tạo tiểu ban mới
    r_hd = c_ct.post(
        "/api/hoi-dong",
        json={
            "ten_hoi_dong": "Hội đồng Bảo vệ CNTT 01",
            "nganh": "CNTT",
            "ngay_bao_ve": "2026-06-25",
            "phong": "B1-302",
            "thu_ky_hd": "TS. Nguyễn Văn B",
            "uy_vien": ["GV05", "GV08"],
        },
        headers=h_ct,
    )
    assert r_hd.status_code == 201
    ma_hd = r_hd.json()["ma_hd"]

    # Phân công SV chưa đủ Điều 8 -> 409 CHUA_DU_DIEU_KIEN_BAO_VE
    gvpb_khac = "GV02" if dt_chua_du["ma_gv"] != "GV02" else "GV03"
    r_chua_du = c_ct.post(
        f"/api/hoi-dong/{ma_hd}/phan-cong",
        json={"ma_de_tai": dt_chua_du["ma_de_tai"], "ma_gv_phan_bien": gvpb_khac},
        headers=h_ct,
    )
    assert r_chua_du.status_code == 409 and r_chua_du.json()["ma_loi"] == "CHUA_DU_DIEU_KIEN_BAO_VE"

    # Phân công GVPB trùng GVHD -> 409 XUNG_DOT_LOI_ICH
    r_conflict = c_ct.post(
        f"/api/hoi-dong/{ma_hd}/phan-cong",
        json={"ma_de_tai": dt_sv1["ma_de_tai"], "ma_gv_phan_bien": dt_sv1["ma_gv"]},
        headers=h_ct,
    )
    assert r_conflict.status_code == 409 and r_conflict.json()["ma_loi"] == "XUNG_DOT_LOI_ICH"

    # Phân công hợp lệ với GVPB khác GVHD
    gvpb = "GV04" if dt_sv1["ma_gv"] != "GV04" else "GV05"
    r_pc = c_ct.post(
        f"/api/hoi-dong/{ma_hd}/phan-cong",
        json={"ma_de_tai": dt_sv1["ma_de_tai"], "ma_gv_phan_bien": gvpb},
        headers=h_ct,
    )
    assert r_pc.status_code == 201
    pc_id = r_pc.json()["id"]

    # GVHD nhập điểm GVHD được (200), nhưng cố nhập điểm GVPB hoặc chốt điểm -> 403
    c_gvhd = TestClient(app)
    h_gvhd = dang_nhap_client(c_gvhd, dt_sv1["ma_gv"])
    assert c_gvhd.post(f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem", json={"diem_gvpb": 8.0}, headers=h_gvhd).status_code == 403
    assert c_gvhd.post(f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem", json={"diem_gvhd": 9.0, "chot_diem": True}, headers=h_gvhd).status_code == 403
    r_d1 = c_gvhd.post(f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem", json={"diem_gvhd": 9.0}, headers=h_gvhd)
    assert r_d1.status_code == 200 and r_d1.json()["diem_gvhd"] == 9.0

    # GVPB nhập điểm GVPB (8.0) -> 200
    c_gvpb = TestClient(app)
    h_gvpb = dang_nhap_client(c_gvpb, gvpb)
    r_d2 = c_gvpb.post(f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem", json={"diem_gvpb": 8.0}, headers=h_gvpb)
    assert r_d2.status_code == 200 and r_d2.json()["diem_gvpb"] == 8.0

    # Chủ tịch HĐ nhập điểm Hội đồng (8.5) và chốt điểm -> 0.2*9 + 0.3*8 + 0.5*8.5 = 8.45 (Giỏi)
    r_chot = c_ct.post(
        f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem",
        json={"diem_hoi_dong": 8.5, "nhan_xet_hd": "Trình bày rõ ràng, sản phẩm chạy ổn định", "chot_diem": True},
        headers=h_ct,
    )
    assert r_chot.status_code == 200
    body_chot = r_chot.json()
    assert body_chot["trang_thai"] == "da_chot"
    assert body_chot["diem_tong_ket"] == 8.45
    assert body_chot["xep_loai"] == "Giỏi"

    # Sau khi chốt không thể chỉnh sửa -> 409 DA_CHOT_DIEM
    r_reedit = c_ct.post(f"/api/hoi-dong/phan-cong/{pc_id}/cham-diem", json={"diem_hoi_dong": 9.5}, headers=h_ct)
    assert r_reedit.status_code == 409 and r_reedit.json()["ma_loi"] == "DA_CHOT_DIEM"

    # SV22001 xem được kết quả của chính mình; xuất CSV Hội đồng có UTF-8 BOM
    r_sv_hd = c_sv.get("/api/hoi-dong", headers=h_sv)
    assert r_sv_hd.status_code == 200 and len(r_sv_hd.json()["danh_sach"]) >= 1
    r_csv = c_ct.get(f"/api/hoi-dong/xuat-csv?ma_hd={ma_hd}", headers=h_ct)
    assert r_csv.status_code == 200 and r_csv.content.startswith(b"\xef\xbb\xbf")
    assert dt_sv1["ma_de_tai"].encode("utf-8") in r_csv.content
