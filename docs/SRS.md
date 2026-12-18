# Đặc tả yêu cầu phần mềm (rút gọn) — CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp

## 1. Vấn đề và mục tiêu
- Vấn đề thực tiễn (theo đề thi CK02, số liệu mô phỏng [MÔ PHỎNG]): Mỗi đợt, Khoa quản lý hàng trăm đề tài đồ án (đăng ký đề tài, phân công GVHD, theo dõi mốc nộp, kiểm tra định dạng báo cáo, lập hội đồng). Việc làm thủ công bằng bảng tính dẫn tới trùng đề tài, quá tải giảng viên và trễ mốc không được phát hiện kịp thời.
- Mục tiêu đo được (KPI, ngưỡng, cách đo):
  - Phát hiện cặp đề tài trùng cài sẵn ≥ 9/10 (trên 200 đề tài mô phỏng có 10 cặp trùng).
  - Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời = 0 (thí nghiệm đồng thời trên 25 GVHD).
  - Lỗi định dạng phát hiện đúng trên báo cáo mẫu ≥ 90% (trên 10 tệp `.pdf` cài lỗi `BC01.pdf`–`BC10.pdf`).
  - Chạy nhắc mốc hai lần liền gửi trùng = 0 (kiểm tra tính chạy lại an toàn / idempotent).

## 2. Người dùng và bên liên quan
| Vai trò | Nhu cầu | Quyền trong hệ thống |
|---|---|---|
| Sinh viên năm cuối | Đăng ký đề tài (hoặc chọn từ Ngân hàng gợi ý), nộp `.pdf` theo mốc M1–M5, xem lại PDF đã nộp, kiểm tra Điều 8, xin gia hạn có minh chứng, gửi khiếu nại SLA 48h, xem kết quả bảo vệ | Đăng nhập tài khoản SV; kiểm tra Điều 1 (`>= 85%` tín chỉ, không kỷ luật); xem đề tài (ẩn danh SV khác), chọn đề tài gợi ý hoặc tự đăng ký, tự hủy trước M2, kiểm định & nộp `.pdf`, xem trước PDF.js bài của mình, tự xác nhận đề xuất Agent cá nhân, gửi khiếu nại và xem điểm bảo vệ của chính mình |
| Giảng viên hướng dẫn | Quản lý đề tài gợi ý, nhận hướng dẫn, xem PDF & chấm mốc M1–M5, góp ý gia hạn 2 cấp, chấm điểm GVHD/GVPB | Đăng nhập tài khoản GV; đăng/đóng đề tài gợi ý, xác nhận nhận/từ chối hướng dẫn, duyệt đề tài trùng, xem trực tiếp PDF.js và đánh giá Đạt/Yêu cầu sửa mốc `M1–M5` của SV phụ trách, gửi ý kiến đồng thuận gia hạn, tra cứu AI đọc, gửi khiếu nại và chấm điểm thành phần GVHD/GVPB |
| Thư ký khoa | Điều phối toàn khoa, quản trị học kỳ & mốc M1–M5, xem PDF toàn khoa, duyệt gia hạn/ngoại lệ, xử lý khiếu nại SLA 48h, quản trị tài khoản | Toàn quyền điều phối: duyệt đề tài/ngoại lệ, xem trực tiếp PDF toàn bộ bài nộp & minh chứng, chạy nhắc mốc, duyệt gia hạn, tạo/đóng học kỳ lưu trữ & sửa ngày 5 mốc, xử lý khiếu nại SLA 48h, hỗ trợ lập hội đồng, xác nhận cổng Agent M8, xuất CSV, khóa/mở tài khoản và xem nhật ký |
| Chủ tịch hội đồng | Giám sát toàn khoa, xem PDF trước bảo vệ, duyệt gia hạn (Điều 5), xử lý khiếu nại, lập Hội đồng bảo vệ, phân công Phản biện & chốt điểm cuối khóa (Điều 8) | Xem thống kê, biểu đồ, danh sách đề tài, xem trực tiếp PDF bài nộp toàn khoa, nhật ký kiểm toán & xuất CSV; duyệt gia hạn (Điều 5 Khoản 3); xử lý khiếu nại SLA 48h; lập Tiểu ban Hội đồng, phân công Phản biện (`GVPB != GVHD`) và chốt bảng điểm bảo vệ bất biến (Điều 8) |

## 3. Yêu cầu chức năng
| Mã | Mô tả | Ưu tiên (Phải/Nên/Có thể) | Tiêu chí nghiệm thu | Buổi kiến thức |
|---|---|---|---|---|
| F01 | Đăng ký đề tài: chặn/cảnh báo trùng đề tài (tương đồng ngữ nghĩa vượt ngưỡng) và giới hạn số sinh viên mỗi GVHD bằng ràng buộc dữ liệu | Phải | Phát hiện ≥ 9/10 cặp trùng; 0 lần vượt hạn mức khi 50 yêu cầu đồng thời | 3, 4, 6 |
| F02 | Kiểm tra định dạng báo cáo `.pdf` (khổ giấy, lề, phông, cỡ chữ, giãn dòng, mục bắt buộc, trích dẫn) bằng PyMuPDF theo Điều 6 — báo lỗi kèm vị trí, giữ nguyên SHA-256 và hỗ trợ xem trước PDF.js 4 vai trò | Phải | Phát hiện đúng ≥ 90% lỗi cài sẵn trên 10 báo cáo mẫu `.pdf`; tệp gốc không bị sửa; chặn `403` tài khoản không có quyền xem | 2, 3 |
| F03 | Hỏi đáp quy định đồ án bằng RAG có trích dẫn `[Điều/khoản]` và câu từ chối cố định ngoài phạm vi | Phải | Recall@k trên ≥ 20 câu hỏi vàng đạt ngưỡng; câu ngoài phạm vi bị từ chối đúng | 1, 6 |
| F04 | Tự động nhắc mốc, phát hiện nộp trễ, đưa ca xin gia hạn vào hàng đợi duyệt | Phải | Chạy nhắc mốc 2 lần liền gửi trùng = 0; ngoại lệ vào đúng hàng đợi duyệt | 9 |
| F05 | Thống kê tiến độ theo giảng viên, ngành; biểu đồ trung thực (trục từ 0, có `n`, có định nghĩa) | Phải | SQL kiểm khớp đáp án tính tay trên tập nhỏ; hợp đồng chỉ số đầy đủ | 8 |
| F06 | Thành phần mở rộng M7–M10 (Agent M8 có cổng xác nhận, Hội đồng Bảo vệ Điều 8, Ngân hàng Đề tài gợi ý, Khiếu nại SLA 48h & Quản trị Học kỳ) | Phải (đủ ≥ 3 thành phần M7–M10) | Agent M8 ghi trái phép = 0 & chặn AI chấm điểm; GVPB ≠ GVHD cưỡng chế DB; đóng học kỳ giải phóng slot GVHD; SLA 48h loại cuối tuần | 7, 10, 11 |

## 4. Yêu cầu phi chức năng
| Mã | Loại (an toàn, hiệu năng, riêng tư, khả dụng) | Yêu cầu đo được |
|---|---|---|
| NF01 | An toàn & Rủi ro cao | AI không chấm điểm, không kết luận đạo văn; mọi quyết định quan trọng có nhật ký và do người duyệt |
| NF02 | Khả dụng | Khi Ollama không sẵn sàng (`LLM_MODE=offline`), hệ thống tự chuyển chế độ an toàn và mọi test CI xanh |
| NF03 | Toàn vẹn đồng thời | Đăng ký và kiểm tra hạn mức GVHD thực hiện nguyên tử trong CSDL, không dùng đếm-rồi-ghi |
| NF04 | Bảo mật & Riêng tư | Xác thực phiên (`scrypt` + `HttpOnly` cookie/Bearer, thu hồi phiên khi logout), phân quyền RBAC 4 vai trò (chặn `403` khi xem PDF trái phép), cô lập lịch sử hội thoại RAG theo tài khoản; không lưu mật khẩu thuần hay bí mật trong mã nguồn; CORS giới hạn đúng nguồn giao diện |
| NF05 | Khả năng kiểm toán & Khôi phục | Mọi thao tác đăng nhập/đăng xuất, duyệt đề tài/gia hạn và cổng Agent đều ghi `nhat_ky_he_thong` gắn `nguoi_thuc_hien` thật từ phiên |

## 5. Phạm vi và ngoài phạm vi
- Trong phạm vi: Các chức năng F01–F05 (cùng M8/M10 đã chọn), bộ dữ liệu mô phỏng có `SEED`, đánh giá KPI và hồ sơ quản trị + ROI.
- Ngoài phạm vi: Kết nối SSO thật của Nhà trường trong môi trường phát triển, AI tự động chấm điểm đồ án, tự động chỉnh sửa nội dung tệp `.pdf` của sinh viên.

## 6. Giả định, ràng buộc, rủi ro
- Rủi ro cao do ảnh hưởng kết quả tốt nghiệp; cần cổng xác nhận cho mọi hành động ghi từ AI và giữ nguyên quyền quyết định cho con người.
