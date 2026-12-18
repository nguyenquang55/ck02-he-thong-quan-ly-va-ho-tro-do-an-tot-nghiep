# Hướng dẫn sử dụng (cho người dùng cuối)

Khởi chạy đồng bộ Ollama và máy chủ web bằng 1 lệnh PowerShell: `powershell -ExecutionPolicy Bypass -File scripts/chay_he_thong.ps1` (hoặc `uvicorn app.main:app --reload`) và mở trình duyệt tại `http://localhost:8000/`.

## 0. Đăng nhập, Đăng xuất & Phân quyền theo vai trò
- Khi truy cập hệ thống lần đầu (hoặc sau khi đăng xuất), màn hình **Đăng nhập Hệ thống CK02** sẽ hiển thị với 5 nút chọn nhanh `[MÔ PHỎNG]` (mật khẩu chung `ck02@2026`):
  - **Sinh viên** (`SV22001`, `SV22999`): đăng ký đề tài (kiểm tra Điều 1 `>= 85%` tín chỉ & không kỷ luật), kiểm định & nộp `.pdf` theo mốc, xem trực tiếp PDF đã nộp, xem nhận xét GVHD trên Timeline, xin gia hạn có minh chứng, tự xác nhận đề xuất Agent cá nhân và xem kết quả bảo vệ.
  - **Giảng viên hướng dẫn** (`GV01`–`GV25`, VD `GV03`): xác nhận tiếp nhận/từ chối hướng dẫn, duyệt đề tài trùng, xem trực tiếp `.pdf` bài nộp của SV phụ trách và đánh giá Đạt/Sửa mốc `M1–M5`, gửi ý kiến đồng thuận gia hạn, tra cứu AI đọc và nhập điểm GVHD/GVPB tại tab Hội đồng.
  - **Thư ký khoa** (`thuky`): điều phối toàn bộ hệ thống — duyệt đề tài/ngoại lệ, xem trực tiếp `.pdf` toàn bộ bài nộp & minh chứng, chạy nhắc mốc, duyệt gia hạn, quản trị học kỳ & mốc, xử lý khiếu nại 48h, hỗ trợ lập hội đồng, xác nhận cổng Agent, quản trị tài khoản và xem nhật ký kiểm toán.
  - **Chủ tịch hội đồng** (`chutich`): giám sát Dashboard & Nhật ký kiểm toán, xem trực tiếp `.pdf` báo cáo trước khi chấm điểm, phê duyệt đơn gia hạn theo Điều 5 Khoản 3, lập Tiểu ban Hội đồng, phân công Phản biện (`GVPB != GVHD`), chấm & chốt bảng điểm bảo vệ bất biến (Điều 8) và xuất CSV.
- Để kết thúc phiên làm việc, bấm nút tên tài khoản ở góc trên bên phải thanh tiêu đề → chọn **Đăng xuất phiên**; phiên trong CSDL bị thu hồi ngay lập tức và xóa sạch dữ liệu bộ nhớ phiên cũ.
- **Điều hướng & Phân trang:** Thanh bên trái tự động ẩn/hiện đúng phân hệ theo vai trò; các mục có việc chờ xử lý hiển thị **badge số lượng** đồng bộ cả trên thanh bên lẫn sub-tab (bấm vào tự động mở thẳng đúng sub-tab đang chờ). Toàn bộ **15 bảng dữ liệu** đều có phân trang gọn gàng. Dùng **`Ctrl+K`** để tìm nhanh mã đề tài (`DT...`), sinh viên (`SV...`) hoặc giảng viên (`GV...`).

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

## 3. Kiểm định định dạng, Nộp báo cáo `.pdf` & Xem trực tiếp PDF (F02)
- **Mục đích:** Bắt buộc nộp tệp định dạng `.pdf`; phát hiện lỗi khổ giấy, lề trang, phông chữ, cỡ chữ, giãn dòng, thiếu mục bắt buộc và trích dẫn thiếu nguồn theo `[Điều 6]` bằng PyMuPDF trong bộ nhớ mà **không làm thay đổi tệp gốc (giữ nguyên SHA-256)**; đồng thời cho phép **cả 4 vai trò xem trực tiếp PDF** qua trình xem PDF.js Canvas tích hợp.
- **Các bước:** Mở mục **Tiến độ, .pdf & Gia hạn** → chọn tệp `.pdf` từ máy và nhấn **Chỉ kiểm tra lỗi** hoặc **Nộp bài lên mốc** (hoặc bấm thử 10 tệp mẫu `BC01.pdf`–`BC10.pdf`) → đọc bảng lỗi có phân trang để tự chỉnh sửa trước khi xuất lại `.pdf`. Bấm **Xem PDF** ở bảng bài nộp để mở modal PDF.js (hỗ trợ chuyển trang, thu phóng, mở tab mới, tải tệp gốc và xem tab kết quả kiểm định Điều 6).
- **Lỗi thường gặp:** `400 TEP_KHONG_HOP_LE` — hệ thống chỉ chấp nhận tệp `.pdf` hợp lệ (từ chối `.docx`, `.doc` hoặc tệp hỏng); `403` nếu cố truy cập PDF của sinh viên ngoài phạm vi phụ trách.

## 4. Hỏi đáp Quy định Đồ án RAG (F03)
- **Mục đích:** Tra cứu nhanh quy chế đồ án kèm trích dẫn chính xác `[Điều X, Khoản Y]`. Lịch sử hội thoại được **cô lập hoàn toàn theo từng tài khoản** (`GET`/`DELETE /api/rag/lich-su`), không bị lẫn giữa các phiên đăng nhập.
- **Các bước:** Mở mục **Trợ lý AI** → nhập câu hỏi (hoặc chọn câu gợi ý) → nhấn **Hỏi Trợ lý** (có thể bấm **Xóa hội thoại** để làm mới phiên chat cá nhân).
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
- **An toàn:** Mọi yêu cầu chứa tiêm chỉ thị (bỏ qua xác nhận, tự duyệt, chấm điểm, xếp loại, kết luận đạo văn, sửa SQL) đều bị chặn ngay (`tu_choi_an_toan`) và ghi vào bảng **Nhật ký kiểm toán hệ thống**.

## 7. Hội đồng Bảo vệ, Phản biện & Chấm điểm (Điều 8)
- **Chủ tịch Hội đồng:** Xem trực tiếp `.pdf` báo cáo của ứng viên → tạo tiểu ban Hội đồng theo ngành/ngày/phòng → xem danh sách ứng viên đạt đủ Điều 8 (`M1–M4` + `.pdf` đạt chuẩn + không bị GVHD yêu cầu sửa) → phân công vào Hội đồng kèm Giảng viên Phản biện (`GVPB != GVHD`) → nhập điểm Hội đồng và bấm **Chốt điểm** (tự tính `20% GVHD + 30% GVPB + 50% Hội đồng`, khóa bất biến và đồng bộ mốc `M5`) → **Xuất CSV Hội đồng**.
- **Giảng viên:** Nhập điểm thành phần GVHD (với SV mình hướng dẫn) hoặc điểm Phản biện (với SV mình được phân công phản biện).
- **Sinh viên:** Xem lịch hội đồng, giảng viên phản biện và bảng điểm tổng kết chính thức của chính mình.

## 8. Ngân hàng Đề tài gợi ý, Khiếu nại (SLA 48h) & Quản trị Học kỳ
- **Ngân hàng Đề tài gợi ý (trong Tab Đề tài):** Giảng viên đăng đề tài gợi ý kèm yêu cầu kỹ năng và số suất (`1–5`). Sinh viên bấm **Chọn đăng ký** để hệ thống chạy kiểm tra Điều 1, chống trùng ngữ nghĩa và khóa nguyên tử đồng thời suất đề tài lẫn hạn mức GVHD (tự đánh dấu `GV đã nhận`).
- **Khiếu nại SLA 48 giờ làm việc (Tab Học kỳ & Khiếu nại):** Sinh viên/Giảng viên gửi khiếu nại chính thức; hệ thống tự tính hạn phản hồi +48 giờ làm việc (bỏ Thứ 7 & Chủ nhật) và đẩy cảnh báo lên Notification Drawer cho Thư ký khoa & Chủ tịch Hội đồng xử lý.
- **Quản trị Vòng đời Học kỳ (Thư ký khoa):** Tạo đợt mới, đặt đợt hiện tại, chỉnh ngày hạn 5 mốc `M1–M5` (bảo toàn thứ tự `M1 < ... < M5`), lọc Dashboard/Đề tài theo đợt và bấm **Đóng học kỳ** để chuyển đề tài hoàn thành sang `luu_tru` và giải phóng hạn mức GVHD cho học kỳ kế tiếp.
