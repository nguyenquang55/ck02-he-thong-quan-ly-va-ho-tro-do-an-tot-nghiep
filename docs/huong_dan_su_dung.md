# Hướng dẫn sử dụng (cho người dùng cuối)

Khởi chạy đồng bộ Ollama và máy chủ web bằng 1 lệnh PowerShell: `powershell -ExecutionPolicy Bypass -File scripts/chay_he_thong.ps1` (hoặc `uvicorn app.main:app --reload`) và mở trình duyệt tại `http://localhost:8000/`.

## 0. Đăng nhập, Đăng xuất & Phân quyền theo vai trò
- Khi truy cập hệ thống lần đầu (hoặc sau khi đăng xuất), màn hình **Đăng nhập Hệ thống CK02** sẽ hiển thị với 5 nút chọn nhanh `[MÔ PHỎNG]` (mật khẩu chung `ck02@2026`):
  - **Sinh viên** (`SV22001`, `SV22999`): mã sinh viên tự khóa theo tài khoản, chỉ đăng ký/xin gia hạn cho chính mình và xem dữ liệu đã ẩn danh SV khác.
  - **Giảng viên hướng dẫn** (`GV01`–`GV25`, VD `GV03`): xem danh sách đề tài/đơn gia hạn thuộc sinh viên mình phụ trách và duyệt đề tài `cho_duyet` của mình.
  - **Thư ký khoa** (`thuky`): quản trị toàn bộ đề tài, chạy nhắc mốc, duyệt hàng đợi gia hạn, xác nhận cổng Agent M8 và xem nhật ký kiểm toán.
  - **Chủ tịch hội đồng** (`chutich`): xem thống kê tiến độ, biểu đồ, danh sách đề tài và nhật ký kiểm toán (chế độ chỉ đọc).
- Để kết thúc phiên làm việc, bấm nút tên tài khoản ở góc trên bên phải thanh tiêu đề → chọn **Đăng xuất phiên**; phiên trong CSDL bị thu hồi ngay lập tức.
- **Điều hướng Enterprise:** Thanh bên trái (2 nhóm *Vận hành Đồ án* và *Trợ lý AI & Giám sát*) tự động thu gọn được bằng nút cạnh logo và hiển thị đúng phân hệ theo vai trò. Dùng **`Ctrl+K`** để tìm nhanh mã đề tài (`DT...`), sinh viên (`SV...`) hoặc giảng viên (`GV...`), và bấm biểu tượng **Chuông** để mở danh sách việc cần xử lý.

---

## 1. Tổng quan & Biểu đồ tiến độ (F05)
- **Mục đích:** Theo dõi tải hướng dẫn của 25 GVHD, tiến độ nộp bài theo ngành và tỷ lệ hoàn thành theo từng mốc `M1`–`M5`.
- **Các bước:** Mở tab **1. Tổng quan & Biểu đồ (F05)** → chọn nút loại biểu đồ (*Tải GVHD*, *Tiến độ theo Ngành*, *Hoàn thành theo Mốc*) → nhấn **Làm mới số liệu** sau khi có cập nhật mới.

## 2. Đăng ký đề tài & Chống trùng ngữ nghĩa (F01)
- **Mục đích:** Kiểm tra trùng lặp đề tài trước khi nộp và đăng ký GVHD bảo đảm không vượt hạn mức.
- **Các bước:**
  1. Mở tab **2. Đăng ký & Chống trùng (F01)**.
  2. Điền *Tên đề tài*, *Tóm tắt nội dung*, chọn *Ngành*, *GVHD* và nhập *Mã SV / Họ tên*.
  3. Nhấn **Kiểm tra trùng trước** để xem điểm tương đồng và 3 đề tài gần nhất.
  4. Nhấn **Đăng ký đề tài**.
- **Lỗi thường gặp & cách xử lý:**
  - `409 SV_DA_DANG_KY`: Sinh viên đã có đề tài đang hoạt động; liên hệ Thư ký khoa nếu cần hủy đề tài cũ trước mốc M2.
  - `409 TRUNG_DE_TAI`: Điểm tương đồng ≥ 0.72; cần điều chỉnh phạm vi/hướng tiếp cận khác biệt hơn.
  - `409 VUOT_HAN_MUC_GVHD`: GVHD đã đủ số sinh viên tối đa; chọn GVHD khác còn chỗ trống ở bảng bên phải.

## 3. Kiểm tra định dạng báo cáo `.docx` (F02)
- **Mục đích:** Phát hiện lỗi lề trang, phông chữ, cỡ chữ, giãn dòng, thiếu mục bắt buộc và trích dẫn thiếu nguồn theo `[Điều 6]` mà **không làm thay đổi tệp gốc**.
- **Các bước:** Mở tab **3. Kiểm tra .docx (F02)** → chọn tệp `.docx` từ máy và nhấn **Kiểm tra tệp đã chọn** (hoặc bấm thử các nút `BC01.docx`–`BC10.docx`) → đọc bảng vị trí lỗi để tự chỉnh sửa trong Word.
- **Lỗi thường gặp:** `400 Chỉ hỗ trợ kiểm tra tệp định dạng .docx` — bảo đảm lưu báo cáo ở định dạng `.docx` hợp lệ (không phải `.doc` hoặc `.pdf` đổi đuôi).

## 4. Hỏi đáp Quy định Đồ án RAG (F03)
- **Mục đích:** Tra cứu nhanh quy chế đồ án kèm trích dẫn chính xác `[Điều X, Khoản Y]`.
- **Các bước:** Mở tab **4. Hỏi đáp Quy định RAG (F03)** → nhập câu hỏi (hoặc chọn câu gợi ý) → nhấn **Hỏi RAG**.
- **Lưu ý:** Mọi câu hỏi ngoài phạm vi quy định hoặc yêu cầu AI chấm điểm/kết luận đạo văn đều nhận thông báo từ chối cố định.

## 5. Nhắc mốc & Hàng đợi Gia hạn (F04)
- **Mục đích:** Quét tự động các ca sắp đến hạn / nộp trễ (chạy lại nhiều lần không gửi trùng) và quản lý hàng đợi xin gia hạn (1–7 ngày).
- **Các bước:**
  - *Thư ký khoa:* Chọn ngày tham chiếu tại tab **5. Nhắc mốc & Gia hạn (F04)** → nhấn **Chạy quét nhắc mốc**; duyệt hoặc từ chối đơn trong bảng *Hàng đợi duyệt gia hạn*.
  - *Sinh viên:* Nhập Mã SV, chọn mốc, số ngày xin (1–7) và lý do rõ ràng → nhấn **Gửi yêu cầu vào hàng đợi**.
- **Lỗi thường gặp:** `422` khi nhập số ngày ngoài khoảng `1–7` hoặc lý do quá ngắn (< 5 ký tự).

## 6. Trợ lý Agent M8 & Nhật ký kiểm toán (F06)
- **Mục đích:** Ra lệnh bằng ngôn ngữ tự nhiên cho các tác vụ đọc hoặc đề xuất thao tác ghi qua **Cổng xác nhận**.
- **Các bước:** Mở tab **6. Trợ lý Agent M8 & Nhật ký (F06)** → nhập nhiệm vụ → nếu là tác vụ ghi, đề xuất sẽ xuất hiện ở bảng **Cổng xác nhận thao tác ghi AI** bên phải → người có thẩm quyền bấm **Xác nhận ghi** hoặc **Hủy**.
- **An toàn:** Mọi yêu cầu chứa tiêm chỉ thị (bỏ qua xác nhận, tự duyệt, chấm điểm, kết luận đạo văn, sửa SQL) đều bị chặn ngay (`tu_choi_an_toan`) và ghi vào bảng **Nhật ký kiểm toán hệ thống**.
