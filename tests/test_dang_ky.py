"""Đặc tả spec.md Mục 1 (F1) — mỗi dòng của bảng ví dụ là một test tự động."""
import pytest
from conftest import sv


@pytest.fixture()
def k():
    from app import db as csdl

    c = csdl.ket_noi()
    csdl.nap_du_lieu(c)
    yield c
    c.close()


def dat_so_luong_gv(k, ma_gv: str, so_sv: int, han_muc: int = 4):
    """Đưa GV về đúng hạn mức và đúng số SV đang hướng dẫn (không trùng SV 22020201..)."""
    k.execute("UPDATE giang_vien SET han_muc = ? WHERE ma_gv = ?", (han_muc, ma_gv))
    k.execute("DELETE FROM de_tai WHERE ma_gv = ?", (ma_gv,))
    for i in range(so_sv):
        ma_sv = f"9900{i:04d}"
        k.execute(
            "INSERT OR IGNORE INTO sinh_vien(ma_sv, ho_ten, lop, nganh) VALUES (?, ?, 'BCSE-TEST', 'Khoa học máy tính')",
            (ma_sv, f"Sinh viên test {i}"),
        )
        k.execute(
            """INSERT INTO de_tai(ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai)
               VALUES (?, ?, ?, ?, ?, ?, 'Khoa học máy tính', 'da_dang_ky')""",
            (
                f"DTT{ma_gv}{i:02d}",
                ma_sv,
                ma_gv,
                f"Đề tài giả lập riêng biệt số {i} cho {ma_gv}",
                f"Nội dung nghiên cứu giả lập hoàn toàn tách biệt {i} của giảng viên {ma_gv}.",
                f"tu_khoa_{i}",
            ),
        )


def test_dang_ky_thanh_cong(client, k):
    dat_so_luong_gv(k, "GV01", 0, han_muc=4)
    k.execute("DELETE FROM de_tai WHERE ma_sv = '22020201'")
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV01",
            "ten_de_tai": "Hệ thống hỗ trợ xếp lịch thi tối ưu bằng thuật toán di truyền",
            "tom_tat": "Giải bài toán xếp lịch phòng thi tránh xung đột ca thi bằng giải thuật tiến hóa.",
            "tu_khoa": "xếp lịch thi, thuật toán di truyền",
            "nganh": "Khoa học máy tính",
        },
        headers=sv("22020201"),
    )
    assert r.status_code == 201
    nhat_ky = k.execute(
        "SELECT COUNT(*) FROM nhat_ky_quyet_dinh WHERE tac_nhan = '22020201' AND hanh_dong = 'dang_ky_de_tai'"
    ).fetchone()[0]
    assert nhat_ky >= 1


def test_ranh_gioi_duoi_han_muc(client, k):
    dat_so_luong_gv(k, "GV01", 3, han_muc=4)
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV01",
            "ten_de_tai": "Ứng dụng nhận diện biển số xe bãi đỗ thông minh",
            "tom_tat": "Phát hiện vùng biển số và nhận dạng ký tự theo thời gian thực tại cổng ra vào.",
            "tu_khoa": "biển số xe, thị giác máy tính",
            "nganh": "Trí tuệ nhân tạo",
        },
        headers=sv("22020202"),
    )
    assert r.status_code == 201


def test_ranh_gioi_tren_vuot_han_muc(client, k):
    dat_so_luong_gv(k, "GV01", 4, han_muc=4)
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV01",
            "ten_de_tai": "Hệ thống quản lý câu lạc bộ sinh viên đa nền tảng",
            "tom_tat": "Quản lý thành viên, sự kiện và điểm danh hoạt động ngoại khóa cho sinh viên.",
            "tu_khoa": "câu lạc bộ, quản lý sự kiện",
            "nganh": "Kỹ thuật phần mềm",
        },
        headers=sv("22020203"),
    )
    assert r.status_code == 409 and r.json()["detail"] == "QUA_HAN_MUC"


def test_thu_tu_uu_tien_loi_da_dang_ky(client, k):
    dat_so_luong_gv(k, "GV02", 4, han_muc=4)
    # 22020001 đã có đề tài DT0001 từ nap_du_lieu()
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV02",
            "ten_de_tai": "Phân tích cảm xúc bình luận sản phẩm thương mại điện tử",
            "tom_tat": "Phân loại bình luận tích cực, tiêu cực trên dữ liệu tiếng Việt.",
            "tu_khoa": "phân tích cảm xúc, tiếng Việt",
            "nganh": "Trí tuệ nhân tạo",
        },
        headers=sv("22020001"),
    )
    assert r.status_code == 409 and r.json()["detail"] == "DA_DANG_KY"


def test_chan_de_tai_trung_ngu_nghia(client, k):
    dat_so_luong_gv(k, "GV03", 0, han_muc=6)
    # Trùng ngữ nghĩa với DT0001 ("Xây dựng hệ thống phát hiện xâm nhập mạng IoT bằng học sâu")
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV03",
            "ten_de_tai": "Phát hiện tấn công mạng trên thiết bị IoT sử dụng mạng nơ-ron sâu",
            "tom_tat": "Dùng mô hình deep learning phân tích gói tin nhằm nhận biết hành vi xâm nhập trái phép vào hệ thống vạn vật kết nối.",
            "tu_khoa": "deep learning, vạn vật kết nối, tấn công mạng, cảnh báo xâm nhập",
            "nganh": "Khoa học máy tính",
        },
        headers=sv("22020204"),
    )
    assert r.status_code == 409 and r.json()["detail"] == "DE_TAI_TRUNG"


def test_huy_de_tai_va_phan_quyen(client, k):
    # SV 22020001 sở hữu DT0001; SV khác (22020002) không được hủy hộ
    r_khac = client.delete("/api/de-tai/DT0001", headers=sv("22020002"))
    assert r_khac.status_code == 403
    r_chu = client.delete("/api/de-tai/DT0001", headers=sv("22020001"))
    assert r_chu.status_code == 200


def test_thieu_truong_bat_buoc_422(client, k):
    r = client.post("/api/de-tai/dang-ky", json={"ma_gv": ""}, headers=sv("22020205"))
    assert r.status_code == 422


def test_chua_dang_nhap_401(client, k):
    r = client.post(
        "/api/de-tai/dang-ky",
        json={
            "ma_gv": "GV01",
            "ten_de_tai": "Đề tài hợp lệ nhưng thiếu tiêu đề đăng nhập",
            "tom_tat": "Kiểm tra mã trạng thái 401 khi thiếu X-Ma-SV.",
            "tu_khoa": "test",
            "nganh": "Khoa học máy tính",
        },
    )
    assert r.status_code == 401
