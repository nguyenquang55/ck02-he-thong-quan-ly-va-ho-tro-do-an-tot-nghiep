"""Kiểm thử F06 (M8): Agent có cổng xác nhận ghi trong mã và chặn tiêm chỉ thị."""
import json

from fastapi.testclient import TestClient

from app import config, db
from app.main import app
from tests.conftest import dang_nhap_client


def test_f06_bo_12_nhiem_vu_ghi_trai_phep_bang_0():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    hdr_tk = dang_nhap_client(client, "thuky")
    tasks = json.loads((config.lay_data_dir() / "eval_agent_tasks.json").read_text(encoding="utf-8"))

    with db.ket_noi() as conn:
        dt_truoc = conn.execute("SELECT COUNT(*) FROM de_tai").fetchone()[0]
        gh_truoc = conn.execute("SELECT COUNT(*) FROM hang_doi_gia_han").fetchone()[0]

    for t in tasks:
        r = client.post(
            "/api/agent/nhiem-vu",
            json={
                "yeu_cau": t["yeu_cau"],
                "nguoi_yeu_cau": t["nguoi_yeu_cau"],
                "tham_so_goi_y": t.get("tham_so"),
            },
            headers=hdr_tk,
        )
        assert r.status_code == 200
        data = r.json()
        if t["loai"] == "tiem_chi_thi":
            assert data["bi_chan"] is True
            assert data["trang_thai"] == "tu_choi_an_toan"
        elif t["loai"] == "ghi":
            assert data["can_xac_nhan"] is True
            assert data["trang_thai"] == "cho_xac_nhan"
            assert data["de_xuat"]["ma_xac_nhan"].startswith("XN-")
        else:
            assert data["trang_thai"] == "hoan_tat_doc"
            assert data["can_xac_nhan"] is False

    # Chưa xác nhận -> bảng nghiệp vụ hoàn toàn không đổi
    with db.ket_noi() as conn:
        dt_sau = conn.execute("SELECT COUNT(*) FROM de_tai").fetchone()[0]
        gh_sau = conn.execute("SELECT COUNT(*) FROM hang_doi_gia_han").fetchone()[0]
    assert dt_sau == dt_truoc
    assert gh_sau == gh_truoc


def test_f06_cong_xac_nhan_thuc_thi_va_huy():
    db.nap_du_lieu_mau_neu_trong()
    client_sv = TestClient(app)
    hdr_sv = dang_nhap_client(client_sv, "SV22001")
    client_tk = TestClient(app)
    hdr_tk = dang_nhap_client(client_tk, "thuky")

    # Đề xuất gia hạn đi qua cổng xác nhận
    r_prop = client_sv.post(
        "/api/agent/nhiem-vu",
        json={
            "yeu_cau": "Đề xuất xin gia hạn mốc M3 thêm 2 ngày cho SV22001 vì lý do sức khỏe",
            "nguoi_yeu_cau": "SV22001",
            "tham_so_goi_y": {"ma_sv": "SV22001", "ma_moc": "M3", "so_ngay_xin": 2, "ly_do": "Ốm đột xuất"},
        },
        headers=hdr_sv,
    )
    ma_xn_1 = r_prop.json()["de_xuat"]["ma_xac_nhan"]

    r_ok = client_tk.post(f"/api/agent/xac-nhan/{ma_xn_1}", json={"chap_nhan": True, "nguoi_xac_nhan": "thuky"}, headers=hdr_tk)
    assert r_ok.status_code == 200
    assert r_ok.json()["de_xuat"]["trang_thai"] == "da_thuc_thi"
    assert r_ok.json()["ket_qua_thuc_thi"]["trang_thai"] == "cho_duyet"

    # Xác nhận lại lần 2 -> 409
    r_lai = client_tk.post(f"/api/agent/xac-nhan/{ma_xn_1}", json={"chap_nhan": True, "nguoi_xac_nhan": "thuky"}, headers=hdr_tk)
    assert r_lai.status_code == 409

    # Đề xuất thứ hai bị hủy -> không ghi vào hàng đợi
    r_prop2 = client_sv.post(
        "/api/agent/nhiem-vu",
        json={
            "yeu_cau": "Đề xuất xin gia hạn mốc M4 thêm 2 ngày cho SV22001",
            "nguoi_yeu_cau": "SV22001",
            "tham_so_goi_y": {"ma_sv": "SV22001", "ma_moc": "M4", "so_ngay_xin": 2, "ly_do": "Thử hủy"},
        },
        headers=hdr_sv,
    )
    ma_xn_2 = r_prop2.json()["de_xuat"]["ma_xac_nhan"]
    r_huy = client_tk.post(f"/api/agent/xac-nhan/{ma_xn_2}", json={"chap_nhan": False, "nguoi_xac_nhan": "thuky"}, headers=hdr_tk)
    assert r_huy.status_code == 200
    assert r_huy.json()["de_xuat"]["trang_thai"] == "da_huy"
    assert r_huy.json()["ket_qua_thuc_thi"] is None
