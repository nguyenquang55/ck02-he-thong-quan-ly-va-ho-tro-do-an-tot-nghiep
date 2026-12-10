# Hướng dẫn sử dụng — CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp

Sau khi chạy `uvicorn app.main:app --reload`, mở trình duyệt tại `http://localhost:8000` (giao diện web) hoặc `http://localhost:8000/docs` (tài liệu API tương tác).

## 1. Thanh xác thực và trạng thái mô hình
- Nhập **Mã SV** (ví dụ `22020201` là SV chưa có đề tài trong bộ dữ liệu mẫu) để thực hiện các chức năng của sinh viên.
- Nhập **Admin Key** (khớp biến `ADMIN_KEY` trong `.env`) khi sử dụng các chức năng của Thư ký khoa ở Tab 5.
- Nhãn góc phải hiển thị rõ hệ thống đang dùng **Ollama cục bộ** hay **Chế độ Offline an toàn**.

## 2. Năm luồng chức năng chính
1. **Tab 1 — Đăng ký đề tài (F1 & Mở rộng Gợi ý GVHD):**
   - Nhập ngành, tên đề tài, tóm tắt (≥ 10 ký tự), từ khóa.
   - Bấm **Kiểm tra trùng ngữ nghĩa** để xem mức độ tương đồng với 200 đề tài hiện có (chỉ cảnh báo, không kết luận đạo văn).
   - Bấm **Gợi ý GVHD có giải thích** để nhận Top-3 giảng viên phù hợp chuyên môn và còn chỗ trống.
   - Chọn GVHD và bấm **Đăng ký đề tài**.
2. **Tab 2 — Kiểm tra `.docx` (F2):**
   - Chọn tệp `.docx` (có thể thử với `data/bao_cao_mau/BC01.docx` chuẩn hoặc `BC10.docx` nhiều lỗi) rồi bấm **Kiểm tra tệp báo cáo**.
   - Hệ thống liệt kê lỗi lề trang, phông/cỡ chữ, mục bắt buộc, trích dẫn kèm vị trí đoạn/section và **tuyệt đối không sửa tệp gốc**.
3. **Tab 3 — Hỏi đáp quy chế RAG (F3):**
   - Nhập câu hỏi bằng tiếng Việt tự nhiên (ví dụ: *"Báo cáo cần căn lề trái bao nhiêu cm?"*) → nhận câu trả lời có trích `[Điều n]`, hoặc thông báo từ chối chuẩn nếu ngoài phạm vi.
4. **Tab 4 — Trợ lý Agent có cổng xác nhận (M8):**
   - Nhắn yêu cầu tra cứu GVHD, kiểm tra trùng, xem tiến độ, hoặc đề xuất đăng ký/gia hạn.
   - Với thao tác ghi, Agent hiển thị khung vàng **Xác nhận thực hiện / Từ chối**; dữ liệu chỉ thay đổi sau khi bạn bấm xác nhận.
5. **Tab 5 — Thư ký Khoa & Hội đồng (F4, F5 & Mở rộng NĐ 30):**
   - **Nhắc mốc & Hàng đợi gia hạn:** Chọn ngày kiểm tra → bấm **Chạy nhắc mốc** (chạy lặp lại sẽ báo `gui_moi: 0`); xem và duyệt/từ chối đơn gia hạn của sinh viên.
   - **Thống kê & 4 kiểm tra hồ sơ:** Bấm **Tải chỉ số & hồ sơ** để xem các chỉ số theo hợp đồng và số lỗi hồ sơ dữ liệu; bấm **Xem biểu đồ tiến độ** để xem biểu đồ PNG trục từ 0.
   - **Xuất biên bản hội đồng:** Nhập mã đề tài (ví dụ `DT0001`), thành phần hội đồng, nhận xét/kết luận → bấm **Tải Biên bản (.docx)** theo thể thức Nghị định 30/2020/NĐ-CP.

## 3. Thông báo lỗi thường gặp và cách xử lý
| Mã lỗi | Chi tiết | Nguyên nhân & Cách xử lý |
|---|---|---|
| `401` | `CHUA_DANG_NHAP` | Chưa nhập Mã SV (`X-Ma-SV`) trên thanh đầu trang. |
| `403` | `KHONG_PHAI_SINH_VIEN` / `CAN_QUYEN_QUAN_TRI` | Mã SV không có trong `sinh_vien.csv` hoặc chưa nhập đúng `ADMIN_KEY` cho chức năng quản trị. |
| `409` | `DA_DANG_KY` | Sinh viên đã có đề tài đang hoạt động; cần hủy đề tài cũ trước khi đăng ký mới. |
| `409` | `DE_TAI_TRUNG` | Tên/tóm tắt đề tài có độ tương đồng vượt ngưỡng chặn với đề tài đã có; hãy điều chỉnh phạm vi hoặc trao đổi với GVHD. |
| `409` | `QUA_HAN_MUC` | GVHD được chọn đã đủ chỉ tiêu sinh viên; hãy chọn GVHD khác từ danh sách hoặc chức năng gợi ý. |
| `422` | `TEP_KHONG_HOP_LE` / lỗi Pydantic | Tệp tải lên không phải `.docx` hợp lệ hoặc thiếu trường bắt buộc / tóm tắt quá ngắn. |
