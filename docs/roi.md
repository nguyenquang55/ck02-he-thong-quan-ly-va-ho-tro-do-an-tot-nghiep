# Đề xuất triển khai và ROI — CK02

*(Các số liệu hiệu quả kinh tế dưới đây là kịch bản **[MÔ PHỎNG]** phục vụ tính toán tài chính theo mẫu M6; cần kiểm chứng bằng thử bóng thực tế tại Khoa trước khi quyết định mở rộng.)*

| Khoản | Giá trị [MÔ PHỎNG] | Nguồn số liệu |
|---|---|---|
| Công tiết kiệm mỗi tháng (giờ × đơn giá) | `90 giờ/tháng × 100.000 đ = 9.000.000 đ/tháng` | Ước tính giảm thời gian rà soát trùng đề tài, kiểm lỗi định dạng `.docx` sơ bộ, trả lời quy chế và gửi nhắc mốc thủ công cho 200 đồ án/đợt |
| Chi phí xây dựng, vận hành mỗi tháng | `2.500.000 đ/tháng` | Khấu hao máy chủ nội bộ chạy FastAPI + Ollama (`bge-m3`, `qwen2.5:3b`) + nhân công giám sát vận hành |
| Tỷ lệ sai đo từ thử bóng (shadow) | `3%` (`30` ca sai / `1.000` lượt hỗ trợ trong 2 tuần thử bóng) | Dựa trên kết hợp: cảnh báo trùng nhầm/bỏ sót ở chế độ offline và câu ngoài phạm vi RAG (`10%` trên 10 câu ngoài phạm vi ở chế độ offline) |
| Giá trung bình của một câu trả lời / quyết định sai | `180.000 đ/ca` | Chi phí rà soát lại hồ sơ, xử lý khiếu nại đăng ký hoặc chỉnh sửa sai sót định dạng do hướng dẫn sai |
| Số lượt yêu cầu mỗi tháng | `1.500 lượt/tháng` | Mô phỏng lưu lượng cao điểm mùa đồ án |
| Giá của sai mỗi tháng | `1.500 × 3% × 180.000 đ = 8.100.000 đ/tháng` | Tính theo tỷ lệ sai thử bóng |
| **ROI chưa trừ giá của sai** | `(9.000.000 − 2.500.000) / 2.500.000 = +260%` | Công thức kinh tế truyền thống |
| **ROI đã trừ giá của sai** | `(9.000.000 − 2.500.000 − 8.100.000) / 2.500.000 = -64%` | **Bắt buộc không triển khai tự động hoàn toàn** khi tỷ lệ sai ≥ 3% |

## Quyết định bậc triển khai & Tiêu chí dừng
- **Thang triển khai 4 bậc:** `Thử bóng (Shadow)` → **`Hỗ trợ có người duyệt (Human-in-the-loop)`** → `Tự động một phần` → `Tự động`.
- **Quyết định hiện tại:** Do ROI đã trừ giá của sai âm (`-64%`) nếu để tự động hoàn toàn, hệ thống chỉ vận hành ở bậc **Hỗ trợ có người duyệt** (AI chỉ cảnh báo trùng, báo lỗi `.docx` không sửa thay, hỏi đáp trích `[Điều n]`, và mọi thao tác ghi qua Agent/gia hạn đều có cổng xác nhận của người dùng hoặc Thư ký khoa). Khi bật Ollama (`bge-m3`) giảm tỷ lệ sai thử bóng xuống `≤ 1%`, ROI đã trừ giá của sai chuyển dương `(9.000.000 - 2.500.000 - 2.700.000)/2.500.000 = +152%` mới xét lên bậc `Tự động một phần` cho tác vụ nhắc mốc.
- **Ba KPI theo dõi cùng lúc:** (1) Tỷ lệ sai thực tế từ nhật ký khiếu nại; (2) Số lần vượt hạn mức GVHD (`bắt buộc = 0`); (3) Thời gian xử lý trung bình một hồ sơ đăng ký/gia hạn của Thư ký khoa.
- **Tiêu chí dừng (viết trước khi chạy):** Dừng ngay tính năng gợi ý/cảnh báo tự động nếu: tỷ lệ khiếu nại hoặc sai sót vượt `2%` trong 2 tuần liên tiếp; phát hiện bất kỳ `1` ca ghi dữ liệu trái phép nào của Agent; hoặc phát hiện `1` ca vượt hạn mức GVHD.
