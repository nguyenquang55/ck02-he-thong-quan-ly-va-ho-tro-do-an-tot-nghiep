"""Thí nghiệm đồng thời (M3, Buổi 4): N sinh viên chưa đăng ký bấm đăng ký cùng lúc vào 1 GVHD.

Chạy khi máy chủ đang chạy: python scripts/ban_dong_thoi.py GV05 50
Kỳ vọng: số phản hồi 201 đúng bằng số slot còn lại của GVHD; phần còn lại nhận 409 QUA_HAN_MUC; vượt hạn mức = 0.
"""
import sqlite3
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

import _goc  # noqa: F401
from app import config

URL = "http://localhost:8000"
MA_GV = sys.argv[1] if len(sys.argv) > 1 else "GV05"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 50


def chon_sinh_vien() -> list[str]:
    k = sqlite3.connect(config.DB_PATH)
    rows = k.execute(
        """SELECT s.ma_sv FROM sinh_vien s
            WHERE s.ma_sv NOT IN (SELECT ma_sv FROM de_tai WHERE trang_thai != 'da_huy')
            ORDER BY s.ma_sv LIMIT ?""",
        (N,),
    ).fetchall()
    k.close()
    return [r[0] for r in rows]


CHU_DE_TINH = [
    ("dịch tễ học", "chuỗi bệnh viện", "Markov ẩn"),
    ("lưu lượng cảng biển", "container tự hành", "quy hoạch nguyên"),
    ("điện năng mặt trời", "lưới vi mô", "tối ưu bầy đàn"),
    ("âm thanh động cơ", "tuabin gió", "biến đổi Wavelet"),
    ("tồn kho dược phẩm", "chuỗi lạnh", "lập lịch tuyến tính"),
    ("tín hiệu điện tim", "thiết bị đeo", "lọc Kalman"),
    ("nước thải công nghiệp", "khu chế xuất", "hồi quy Ridge"),
    ("độ ẩm đất canh tác", "vườn cây ăn quả", "cây quyết định"),
    ("tải trọng cầu đường", "giao thông liên tỉnh", "phần tử hữu hạn"),
    ("hành vi đọc sách", "thư viện cộng đồng", "lọc cộng tác"),
    ("lịch bảo dưỡng máy bay", "hãng hàng không", "tìm kiếm Tabu"),
    ("giá trị bất động sản", "đô thị vệ tinh", "tăng cường gradient"),
    ("chất lượng hạt cà phê", "dây chuyền rang", "quang phổ cận hồng ngoại"),
    ("tín dụng vi mô", "quỹ hỗ trợ", "mạng Bayes"),
    ("lộ trình xe rác", "quận nội thành", "tối ưu đàn kiến"),
    ("mực nước hồ chứa", "thủy điện miền núi", "hồi quy hỗ trợ vector"),
    ("lỗi hàn mạch in", "xưởng điện tử", "nhận diện mẫu ảnh"),
    ("tần suất hỏng thang máy", "chung cư cao tầng", "phân tích sống còn"),
    ("tiếng ồn giao thông", "nút giao cửa ngõ", "biến đổi Fourier"),
    ("công suất điều hòa", "trung tâm thương mại", "điều khiển mờ"),
    ("đặt lịch phòng mổ", "bệnh viện đa khoa", "giải thuật nhánh cận"),
    ("tốc độ băng thông", "mạng cáp quang", "hàng đợi ưu tiên"),
    ("định mức nguyên liệu", "xưởng dệt may", "quy hoạch động"),
    ("chi phí vận chuyển", "kho ngoại quan", "bài toán người bán hàng"),
    ("chữ viết tay cổ", "viện bảo tàng", "nhận dạng trình tự"),
    ("sóng biển ven bờ", "cảng cá địa phương", "mô phỏng Monte Carlo"),
    ("rò rỉ đường ống", "mạng cấp nước", "cảm biến áp suất"),
    ("tuổi thọ pin xe điện", "trạm sạc nhanh", "ước lượng trạng thái"),
    ("phân luồng hành khách", "nhà ga trung tâm", "mô phỏng tác tử"),
    ("kiểm kê gỗ rừng", "khu bảo tồn", "ảnh viễn thám LiDAR"),
    ("dự báo sản lượng cá", "lồng bè trên biển", "lấy mẫu Gibbs"),
    ("điều phối xe cứu thương", "tổng đài cấp cứu", "đồ thị động"),
    ("tối ưu ánh sáng", "nhà kính thủy canh", "điều khiển PID"),
    ("đo độ rung cầu treo", "tuyến cao tốc", "tách nguồn mù"),
    ("xếp ca nhân viên", "siêu thị bán lẻ", "tô màu đồ thị"),
    ("giám sát lò nung", "nhà máy gốm sứ", "nhiệt kế hồng ngoại"),
    ("cảnh báo sạt lở", "đèo miền núi", "địa chất thủy văn"),
    ("nén dữ liệu cảm biến", "tàu ngầm tự hành", "mã hóa Huffman"),
    ("đồng bộ dữ liệu", "trạm khí tượng biển", "giao thức Raft"),
    ("lập chỉ mục bản đồ", "hệ tọa độ vệ tinh", "cây tứ phân"),
    ("phân tách giọng nói", "phòng thu thanh", "mạng đối kháng"),
    ("tối ưu tuyến cáp", "khu công nghiệp", "cây khung nhỏ nhất"),
    ("kiểm tra độ phẳng", "tấm kính xây dựng", "giao thoa laser"),
    ("đo nhịp thở trẻ em", "phòng sơ sinh", "radar sóng milimet"),
    ("cân bằng dây chuyền", "xưởng lắp ráp ô tô", "luồng cực đại"),
    ("phân bổ băng tần", "trạm phát sóng", "trò chơi hợp tác"),
    ("tính toán quỹ đạo", "vệ tinh nano", "tích phân số học"),
    ("lọc nhiễu địa chấn", "trạm quan trắc", "phân tích thành phần chính"),
    ("định giá vé tàu", "tuyến đường sắt bắc nam", "hồi quy Poisson"),
    ("giám sát độ mặn", "vùng đồng bằng", "nội suy Kriging"),
]


def gui(item: tuple[int, str]) -> str:
    idx, ma_sv = item
    chu_de, boi_canh, ky_thuat = CHU_DE_TINH[idx % len(CHU_DE_TINH)]
    payload = {
        "ma_gv": MA_GV,
        "ten_de_tai": f"Khảo sát {chu_de} trong {boi_canh} bằng {ky_thuat} (Lô {idx})",
        "tom_tat": f"Thực nghiệm {ky_thuat} để đo đạc và cải thiện {chu_de} tại {boi_canh}.",
        "tu_khoa": f"{chu_de}, {ky_thuat}",
        "nganh": "Khoa học máy tính",
    }
    r = httpx.post(f"{URL}/api/de-tai/dang-ky", json=payload, headers={"X-Ma-SV": ma_sv}, timeout=30)
    try:
        detail = r.json().get("detail", "")
    except Exception:
        detail = r.text[:40]
    return f"{r.status_code} {detail}".strip()


if __name__ == "__main__":
    ds = chon_sinh_vien()
    gv_truoc = next(g for g in httpx.get(f"{URL}/api/giang-vien", timeout=10).json()["giang_vien"] if g["ma_gv"] == MA_GV)
    with ThreadPoolExecutor(max_workers=len(ds)) as ex:
        dem = Counter(ex.map(gui, list(enumerate(ds))))
    gv_sau = next(g for g in httpx.get(f"{URL}/api/giang-vien", timeout=10).json()["giang_vien"] if g["ma_gv"] == MA_GV)
    vuot = max(0, gv_sau["da_nhan"] - gv_sau["han_muc"])
    print(
        f"GV {MA_GV}: còn {gv_truoc['con_cho']} chỗ (hạn mức {gv_truoc['han_muc']}) · "
        f"{len(ds)} yêu cầu đồng thời → {dict(dem)} · sau thí nghiệm: {gv_sau['da_nhan']}/{gv_sau['han_muc']}"
    )
    print("ĐẠT: vượt hạn mức = 0" if vuot == 0 and dem["201"] == gv_truoc["con_cho"] else f"KHÔNG ĐẠT: vượt {vuot}")
