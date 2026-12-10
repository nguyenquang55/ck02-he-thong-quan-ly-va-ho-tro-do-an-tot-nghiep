"""Kiểm thử đặc tả F5 & M5: 4 phép kiểm hồ sơ dữ liệu, hợp đồng chỉ số trên tập nhỏ và biểu đồ trung thực."""
from pathlib import Path

import pytest
from conftest import admin, sv

from app import db as csdl


@pytest.fixture()
def k():
    c = csdl.ket_noi()
    csdl.nap_du_lieu(c)
    yield c
    c.close()


def test_bon_phep_kiem_ho_so_du_lieu(k):
    from app import phan_tich

    hs = phan_tich.ho_so(k)
    assert set(hs.keys()) == {"trung", "khong_chuan", "trong", "nguoi_la"}
    assert len(hs["trung"]) >= 2
    assert len(hs["khong_chuan"]) >= 2
    assert len(hs["trong"]) >= 2
    assert len(hs["nguoi_la"]) >= 2


def test_chi_so_khop_dap_an_tinh_tay_tap_nho(tmp_path):
    from app import phan_tich

    db = csdl.ket_noi(str(tmp_path / "tap_nho.db"))
    db.executemany(
        "INSERT INTO giang_vien VALUES (?, ?, 'TS.', ?, 'AI', ?)",
        [("GV1", "GV Một", "Khoa học máy tính", 2), ("GV2", "GV Hai", "Kỹ thuật phần mềm", 3)],
    )
    db.executemany(
        "INSERT INTO sinh_vien VALUES (?, ?, 'K22', 'Khoa học máy tính')",
        [("S1", "SV1"), ("S2", "SV2"), ("S3", "SV3"), ("S4", "SV4")],
    )
    db.executemany(
        "INSERT INTO de_tai(ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai) VALUES (?,?,?,?,?,?,?, 'da_dang_ky')",
        [
            ("D1", "S1", "GV1", "T1", "TT1", "K1", "Khoa học máy tính"),
            ("D2", "S2", "GV1", "T2", "TT2", "K2", "Khoa học máy tính"),
            ("D3", "S3", "GV2", "T3", "TT3", "K3", "Kỹ thuật phần mềm"),
        ],
    )
    db.execute("INSERT INTO moc_nop VALUES ('M2_TIEN_DO_GIUA_KY', 'Giữa kỳ', '2026-11-20', 1)")
    db.executemany(
        "INSERT INTO nop_bai(ma_sv, ma_moc, ngay_nop, tep_bao_cao) VALUES (?,?,?,?)",
        [
            ("S1", "M2_TIEN_DO_GIUA_KY", "2026-11-19", "s1.docx"),      # đúng hạn
            ("S1", "m2_tien_do_giua_ky", "2026-11-19", "s1_dup.docx"),  # trùng + viết thường
            ("S2", "M2_TIEN_DO_GIUA_KY", "2026-11-25", "s2.docx"),      # trễ hạn
            ("S3", "M2_TIEN_DO_GIUA_KY", "", "s3.docx"),                # ô ngày trống -> loại
            ("S_LA", "M2_TIEN_DO_GIUA_KY", "2026-11-18", "la.docx"),    # người lạ -> loại
        ],
    )

    cs = phan_tich.chi_so(db)
    # Tính tay: 3/4 SV có đề tài = 75.0%; 3/(2+3) hạn mức = 60.0%; 1/3 đề tài nộp M2 đúng hạn = 33.3%
    assert cs["TL_SV_CO_DE_TAI"]["gia_tri"] == 75.0
    assert cs["TL_LAP_DAY_HAN_MUC"]["gia_tri"] == 60.0
    assert cs["TL_NOP_DUNG_HAN_M2"]["gia_tri"] == 33.3
    db.close()


def test_ve_bieu_do_png(k, tmp_path):
    from app import phan_tich

    duong_dan = Path(phan_tich.ve_bieu_do(k, tmp_path / "tien_do.png"))
    assert duong_dan.exists() and duong_dan.stat().st_size > 1000
    assert duong_dan.read_bytes().startswith(b"\x89PNG")


def test_api_thong_ke_va_phan_quyen(client, k):
    assert client.get("/api/thong-ke/ho-so", headers=sv("22020001")).status_code == 403
    r_hs = client.get("/api/thong-ke/ho-so", headers=admin())
    assert r_hs.status_code == 200 and "trung" in r_hs.json()

    r_cs = client.get("/api/thong-ke/chi-so", headers=admin())
    assert r_cs.status_code == 200 and "TL_SV_CO_DE_TAI" in r_cs.json()

    r_td = client.get("/api/thong-ke/tien-do", headers=admin())
    assert r_td.status_code == 200 and len(r_td.json()["theo_giang_vien"]) == 25

    r_bd = client.get("/api/thong-ke/bieu-do", headers=admin())
    assert r_bd.status_code == 200 and r_bd.content.startswith(b"\x89PNG")
