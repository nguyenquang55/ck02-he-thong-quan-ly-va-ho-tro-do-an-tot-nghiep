"""Kiểm thử F01: Đăng ký đề tài, chống trùng ngữ nghĩa, thứ tự lỗi và 50 yêu cầu đồng thời."""
import json
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app import config, db
from app.main import app
from tests.conftest import dang_nhap_client


def _ensure_seeded():
    db.nap_du_lieu_mau_neu_trong()


def test_f01_kiem_tra_trung_10_cap_dat_nguong():
    _ensure_seeded()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "SV22999")
    nhan = json.loads((config.lay_data_dir() / "cap_trung_nhan.json").read_text(encoding="utf-8"))

    phat_hien = 0
    for cap in nhan["cap_trung"]:
        r = client.post(
            "/api/de-tai/kiem-tra-trung",
            json={"ten_de_tai": cap["ten_truy_van"], "tom_tat": cap["tom_tat_truy_van"]},
            headers=hdr,
        )
        assert r.status_code == 200
        if r.json()["muc_do"] in ("canh_bao", "chan"):
            phat_hien += 1
    assert phat_hien >= 9

    for cap in nhan["cap_khong_trung"]:
        r = client.post(
            "/api/de-tai/kiem-tra-trung",
            json={"ten_de_tai": cap["ten_truy_van"], "tom_tat": cap["tom_tat_truy_van"]},
            headers=hdr,
        )
        assert r.status_code == 200
        assert r.json()["muc_do"] != "chan"


def test_f01_dang_ky_hop_le_an_toan():
    _ensure_seeded()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "thuky")
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Thiết kế bộ định tuyến gói tin hiệu năng cao trên FPGA",
            "tom_tat": "Cài đặt mạch chuyển mạch phần cứng bằng ngôn ngữ Verilog kiểm thử độ trễ nano giây.",
            "tu_khoa": "FPGA, Verilog, phần cứng",
            "nganh": "CNTT",
            "ma_sv": "SV_F01_OK_1",
            "ho_ten_sv": "Nguyễn Văn Hợp Lệ",
            "ma_gv": "GV03",
        },
        headers=hdr,
    )
    assert r.status_code == 201
    data = r.json()
    assert data["trang_thai"] == "da_duyet"
    assert data["ma_gv"] == "GV03"


def test_f01_dang_ky_vung_canh_bao_cho_duyet(monkeypatch):
    _ensure_seeded()
    client = TestClient(app)
    hdr = dang_nhap_client(client, "thuky")
    # Hạ ngưỡng cảnh báo tạm thời về 0.25 để kiểm chứng nhánh vùng cảnh báo (0.25 <= diem < 0.72)
    monkeypatch.setattr(config, "NGUONG_CANH_BAO_TRUNG", 0.25)
    nhan = json.loads((config.lay_data_dir() / "cap_trung_nhan.json").read_text(encoding="utf-8"))
    # KHONG_TRUNG_04 có điểm ~0.518 nằm gọn giữa 0.25 và 0.72
    mau = nhan["cap_khong_trung"][3]
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": mau["ten_truy_van"],
            "tom_tat": mau["tom_tat_truy_van"],
            "nganh": "ATTT",
            "ma_sv": "SV_F01_WARN_1",
            "ho_ten_sv": "Lê Thị Cảnh Báo",
            "ma_gv": "GV04",
        },
        headers=hdr,
    )
    assert r.status_code == 201
    assert r.json()["trang_thai"] == "cho_duyet"


def test_f01_thu_tu_loi_va_ngoai_le_admin(monkeypatch):
    _ensure_seeded()
    client = TestClient(app)
    hdr_tk = dang_nhap_client(client, "thuky")

    # 1. Lỗi dữ liệu đầu vào -> 422
    r422 = client.post("/api/de-tai/dang-ky", json={"ten_de_tai": "ngắn"}, headers=hdr_tk)
    assert r422.status_code == 422

    # 2. Sinh viên đã đăng ký ưu tiên hơn GVHD không tồn tại -> 409 SV_DA_DANG_KY
    r_sv = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Đề tài mới hoàn toàn về mô phỏng thủy lực đường ống",
            "tom_tat": "Tính toán áp suất dòng chảy trong mạng ống cấp nước đô thị.",
            "nganh": "CNTT",
            "ma_sv": "SV22001",
            "ho_ten_sv": "SV Trùng Mã",
            "ma_gv": "GV999",
        },
        headers=hdr_tk,
    )
    assert r_sv.status_code == 409
    assert r_sv.json()["ma_loi"] == "SV_DA_DANG_KY"

    # 3. GVHD không tồn tại -> 404 KHONG_TIM_THAY_GV
    r_gv = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Đề tài mới hoàn toàn về mô phỏng thủy lực đường ống",
            "tom_tat": "Tính toán áp suất dòng chảy trong mạng ống cấp nước đô thị.",
            "nganh": "CNTT",
            "ma_sv": "SV_F01_NOGV",
            "ho_ten_sv": "SV Không GV",
            "ma_gv": "GV999",
        },
        headers=hdr_tk,
    )
    assert r_gv.status_code == 404
    assert r_gv.json()["ma_loi"] == "KHONG_TIM_THAY_GV"

    # 4. Trùng đề tài ưu tiên kiểm tra trước hạn mức GV01 đã đầy -> 409 TRUNG_DE_TAI
    nhan = json.loads((config.lay_data_dir() / "cap_trung_nhan.json").read_text(encoding="utf-8"))
    cap = nhan["cap_trung"][0]
    r_trung = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": cap["ten_truy_van"],
            "tom_tat": cap["tom_tat_truy_van"],
            "nganh": "KHMT",
            "ma_sv": "SV_F01_DUP_1",
            "ho_ten_sv": "SV Trùng",
            "ma_gv": "GV01",
        },
        headers=hdr_tk,
    )
    assert r_trung.status_code == 409
    assert r_trung.json()["ma_loi"] == "TRUNG_DE_TAI"

    # 5. Đề tài sạch nhưng GV01 đã đầy hạn mức -> 409 VUOT_HAN_MUC_GVHD
    r_day = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": "Nghiên cứu biên dịch ngôn ngữ lập trình hàm sang WebAssembly",
            "tom_tat": "Thiết kế trình biên dịch tối giản sinh mã nhị phân WebAssembly chạy trình duyệt.",
            "nganh": "KTPM",
            "ma_sv": "SV_F01_FULL_1",
            "ho_ten_sv": "SV Hết Chỗ",
            "ma_gv": "GV01",
        },
        headers=hdr_tk,
    )
    assert r_day.status_code == 409
    assert r_day.json()["ma_loi"] == "VUOT_HAN_MUC_GVHD"

    # 6. Ngoại lệ duyệt trùng: sai X-Admin-Key -> 401; sinh viên xin ngoại lệ -> 403; X-Admin-Key đúng -> 201
    monkeypatch.setenv("ADMIN_KEY", "khoa-test-123")
    client_key = TestClient(app)
    r_401 = client_key.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": cap["ten_truy_van"],
            "tom_tat": cap["tom_tat_truy_van"],
            "nganh": "KHMT",
            "ma_sv": "SV_F01_EXC_1",
            "ho_ten_sv": "SV Ngoại Lệ",
            "ma_gv": "GV05",
            "duyet_ngoai_le_trung": True,
        },
        headers={"X-Admin-Key": "sai-khoa"},
    )
    assert r_401.status_code == 401

    client_sv = TestClient(app)
    hdr_sv = dang_nhap_client(client_sv, "SV22999")
    r_403 = client_sv.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": cap["ten_truy_van"],
            "tom_tat": cap["tom_tat_truy_van"],
            "nganh": "KHMT",
            "ma_sv": "SV22999",
            "ho_ten_sv": "SV Ngoại Lệ",
            "ma_gv": "GV05",
            "duyet_ngoai_le_trung": True,
        },
        headers=hdr_sv,
    )
    assert r_403.status_code == 403

    r_ok = client_key.post(
        "/api/de-tai/dang-ky",
        json={
            "ten_de_tai": cap["ten_truy_van"],
            "tom_tat": cap["tom_tat_truy_van"],
            "nganh": "KHMT",
            "ma_sv": "SV_F01_EXC_1",
            "ho_ten_sv": "SV Ngoại Lệ",
            "ma_gv": "GV05",
            "duyet_ngoai_le_trung": True,
        },
        headers={"X-Admin-Key": "khoa-test-123"},
    )
    assert r_ok.status_code == 201
    assert r_ok.json()["trang_thai"] == "cho_duyet"


def test_f01_ranh_gioi_50_yeu_cau_dong_thoi():
    _ensure_seeded()
    client = TestClient(app)
    hdr_tk = dang_nhap_client(client, "thuky")

    with db.ket_noi() as conn:
        gv = dict(conn.execute("SELECT han_muc, so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV02'").fetchone())
    cho_trong = gv["han_muc"] - gv["so_sv_hien_tai"]
    assert cho_trong >= 1

    def gui_yeu_cau(i: int) -> tuple[int, str]:
        r = client.post(
            "/api/de-tai/dang-ky",
            json={
                "ten_de_tai": f"Hệ thống điều phối năng lượng lưới điện nhỏ song song #{i:02d}",
                "tom_tat": f"Mô phỏng cân bằng tải microgrid sử dụng thuật toán tối ưu bầy đàn #{i:02d}.",
                "nganh": "CNTT",
                "ma_sv": f"SV_TEST_CONC_{i:02d}",
                "ho_ten_sv": f"Sinh viên Song Song {i:02d}",
                "ma_gv": "GV02",
            },
            headers=hdr_tk,
        )
        ma_loi = r.json().get("ma_loi", "") if r.status_code != 201 else "OK"
        return r.status_code, ma_loi

    with ThreadPoolExecutor(max_workers=50) as pool:
        ket_qua = list(pool.map(gui_yeu_cau, range(1, 51)))

    so_201 = sum(1 for code, _ in ket_qua if code == 201)
    so_409_hm = sum(1 for code, ma in ket_qua if code == 409 and ma == "VUOT_HAN_MUC_GVHD")
    assert so_201 == cho_trong
    assert so_409_hm == 50 - cho_trong

    with db.ket_noi() as conn:
        gv_sau = dict(conn.execute("SELECT han_muc, so_sv_hien_tai FROM giang_vien WHERE ma_gv = 'GV02'").fetchone())
        vuot = conn.execute("SELECT COUNT(*) FROM giang_vien WHERE so_sv_hien_tai > han_muc").fetchone()[0]
    assert gv_sau["so_sv_hien_tai"] == gv_sau["han_muc"]
    assert vuot == 0
