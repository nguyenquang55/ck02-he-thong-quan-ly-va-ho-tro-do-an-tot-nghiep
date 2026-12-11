# Đề xuất triển khai và ROI `[MÔ PHỎNG]`

> Ghi chú: Toàn bộ đơn giá công và chi phí dưới đây là số liệu ước tính mô phỏng phục vụ lập kế hoạch triển khai thử nghiệm tại một Khoa (~150 sinh viên đồ án/đợt, 25 GVHD).

| Khoản | Giá trị ước tính / tháng | Nguồn & giả định tính toán |
|---|---|---|
| Công tiết kiệm mỗi tháng (giờ × đơn giá) | **11.400.000 VNĐ** | Tiết kiệm ~95 giờ công Thư ký khoa & GVHD (rà soát trùng 200 đề tài: 30h; kiểm tra định dạng 150 báo cáo `.docx`: 40h; tổng hợp nhắc mốc & thống kê: 25h) × đơn giá quy đổi 120.000 VNĐ/giờ |
| Chi phí xây dựng, vận hành mỗi tháng | **3.500.000 VNĐ** | Khấu hao máy chủ cục bộ chạy FastAPI + Ollama (2.000.000 VNĐ) + công rà soát duyệt ngoại lệ & bảo trì (1.500.000 VNĐ) |
| Tỷ lệ sai đo từ thử nghiệm (`F01`/`F02`/`F03`) | **0%** trên bộ mẫu chuẩn (giả định bảo thủ vận hành thực tế **2%**) | Đo trên bộ mẫu `SEED=2026` bằng `scripts/danh_gia_kpi.py`; dự phòng 2% ca biên khi gặp ngữ cảnh mới ngoài bộ mẫu (khoảng 3 ca/tháng trên 150 hồ sơ) |
| Giá trung bình của một câu trả lời/quyết định sai | **450.000 VNĐ** | Chi phí rà soát lại, xử lý khiếu nại và điều chỉnh lịch/hồ sơ cho 1 ca xử lý nhầm (~3,75 giờ công xử lý sự cố) |
| **ROI đã trừ giá của sai** = `(lợi ích − chi phí − số lần sai × giá sai) / chi phí` | **`187,1%`** (`1,87x`) | `(11.400.000 − 3.500.000 − 3 × 450.000) / 3.500.000 = 6.550.000 / 3.500.000 = 1,871` |

---

## Thang triển khai 4 bậc & Điều kiện lên bậc
1. **Bậc 1 — Thử bóng (Shadow, 2 tuần):** Chạy song song với bảng tính cũ; đo độ lệch phát hiện trùng và thời gian phản hồi mà không ghi đè dữ liệu thật. *Điều kiện lên bậc 2:* Recall trùng ≥ 90%, 0 lỗi `5xx`.
2. **Bậc 2 — Hỗ trợ có người duyệt (Human-in-the-loop, 1 học kỳ):** Hệ thống kiểm tra trùng, `.docx` và nhắc mốc tự động; mọi đề xuất AI và ca vùng cảnh báo đều qua Thư ký khoa xác nhận. *Điều kiện lên bậc 3:* Ghi trái phép = 0, tỷ lệ khiếu nại xử lý nhầm < 1%.
3. **Bậc 3 — Tự động một phần (Partial Automation):** Cho phép tự động duyệt đề tài có điểm tương đồng `< 0.55` khi GVHD còn hạn mức; giữ nguyên cổng xác nhận cho ngoại lệ gia hạn và đề xuất Agent M8.
4. **Bậc 4 — Tự động ổn định kèm hậu kiểm:** Duy trì kiểm toán định kỳ hàng tháng đối với các quyết định tự động và đánh giá lại ngưỡng khi thay đổi phiên bản mô hình.

## Ba KPI theo dõi cùng lúc & Tiêu chí dừng (viết trước khi chạy)
- **3 KPI theo dõi đồng thời:** (1) Tỷ lệ phát hiện trùng/cảnh báo sai; (2) Số lần vượt hạn mức GVHD hoặc gửi nhắc mốc trùng; (3) Thời gian xử lý trung bình một hồ sơ và số lượng khiếu nại học vụ.
- **Tiêu chí dừng khẩn cấp (Rollback):** Dừng ngay chế độ tự động (chuyển về duyệt thủ công 100%) nếu xảy ra **bất kỳ** sự kiện nào sau đây: (a) ≥ 1 trường hợp vượt hạn mức GVHD; (b) ≥ 1 thao tác ghi trái phép qua Agent; (c) tỷ lệ báo sai F01/F02 vượt quá **10%** trong một tuần; hoặc (d) phát hiện rò rỉ dữ liệu cá nhân.
