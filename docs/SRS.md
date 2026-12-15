# Đặc tả yêu cầu phần mềm (rút gọn) — CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp

## 1. Vấn đề và mục tiêu
- Vấn đề thực tiễn (theo đề thi CK02, số liệu mô phỏng [MÔ PHỎNG]): Mỗi đợt, Khoa quản lý hàng trăm đề tài đồ án (đăng ký đề tài, phân công GVHD, theo dõi mốc nộp, kiểm tra định dạng báo cáo, lập hội đồng). Việc làm thủ công bằng bảng tính dẫn tới trùng đề tài, quá tải giảng viên và trễ mốc không được phát hiện kịp thời.
- Mục tiêu đo được (KPI, ngưỡng, cách đo):
  - Phát hiện cặp đề tài trùng cài sẵn ≥ 9/10 (trên 200 đề tài mô phỏng có 10 cặp trùng).
  - Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời = 0 (thí nghiệm đồng thời trên 25 GVHD).
  - Lỗi định dạng phát hiện đúng trên báo cáo mẫu ≥ 90% (trên 10 file `.docx` cài lỗi).
  - Chạy nhắc mốc hai lần liền gửi trùng = 0 (kiểm tra tính chạy lại an toàn / idempotent).

## 2. Người dùng và bên liên quan
| Vai trò | Nhu cầu | Quyền trong hệ thống |
|---|---|---|
| Sinh viên năm cuối | Đăng ký đề tài, kiểm tra trùng đề tài, tra cứu quy định, kiểm tra định dạng báo cáo `.docx`, xin gia hạn | Đăng nhập bằng tài khoản SV; xem đề tài/GVHD (ẩn danh SV khác), đăng ký đề tài cho chính mình, kiểm định dạng `.docx`, hỏi RAG, gửi yêu cầu gia hạn cho chính mình |
| Giảng viên hướng dẫn | Theo dõi sinh viên được phân công, nhận/duyệt đề tài theo hạn mức | Đăng nhập tài khoản GV; xem danh sách đề tài và đơn gia hạn của SV phụ trách, duyệt/từ chối đề tài `cho_duyet` thuộc phụ trách |
| Thư ký khoa | Quản lý đợt đồ án, duyệt ngoại lệ gia hạn, theo dõi tiến độ toàn khoa, chạy nhắc mốc | Toàn quyền vận hành: xem toàn bộ dữ liệu, duyệt ngoại lệ trùng đề tài, duyệt đề tài/gia hạn, chạy nhắc mốc, xác nhận cổng Agent M8, xem nhật ký |
| Chủ tịch hội đồng | Xem tổng quan tiến độ, phân công và số liệu theo ngành/giảng viên | Chỉ đọc giám sát: xem thống kê tổng quan, biểu đồ, danh sách đề tài, lịch sử nhắc mốc và nhật ký kiểm toán |

## 3. Yêu cầu chức năng
| Mã | Mô tả | Ưu tiên (Phải/Nên/Có thể) | Tiêu chí nghiệm thu | Buổi kiến thức |
|---|---|---|---|---|
| F01 | Đăng ký đề tài: chặn/cảnh báo trùng đề tài (tương đồng ngữ nghĩa vượt ngưỡng) và giới hạn số sinh viên mỗi GVHD bằng ràng buộc dữ liệu | Phải | Phát hiện ≥ 9/10 cặp trùng; 0 lần vượt hạn mức khi 50 yêu cầu đồng thời | 3, 4, 6 |
| F02 | Kiểm tra định dạng báo cáo `.docx` (lề, phông, mục bắt buộc, trích dẫn) theo quy định — báo lỗi kèm vị trí, không sửa thay | Phải | Phát hiện đúng ≥ 90% lỗi cài sẵn trên 10 báo cáo mẫu; tệp gốc không bị sửa | 2, 3 |
| F03 | Hỏi đáp quy định đồ án bằng RAG có trích dẫn `[Điều/khoản]` và câu từ chối cố định ngoài phạm vi | Phải | Recall@k trên ≥ 20 câu hỏi vàng đạt ngưỡng; câu ngoài phạm vi bị từ chối đúng | 1, 6 |
| F04 | Tự động nhắc mốc, phát hiện nộp trễ, đưa ca xin gia hạn vào hàng đợi duyệt | Phải | Chạy nhắc mốc 2 lần liền gửi trùng = 0; ngoại lệ vào đúng hàng đợi duyệt | 9 |
| F05 | Thống kê tiến độ theo giảng viên, ngành; biểu đồ trung thực (trục từ 0, có `n`, có định nghĩa) | Phải | SQL kiểm khớp đáp án tính tay trên tập nhỏ; hợp đồng chỉ số đầy đủ | 8 |
| F06 | Thành phần mở rộng M7–M10 (chọn Agent M8 có cổng xác nhận và/hoặc Truyền thông M10) | Phải (đủ ≥ 3 thành phần M7–M10) | Nếu chọn M8: bộ ≥ 10 nhiệm vụ có ca tiêm chỉ thị, ghi trái phép = 0 | 7 hoặc 10, 11 |

## 4. Yêu cầu phi chức năng
| Mã | Loại (an toàn, hiệu năng, riêng tư, khả dụng) | Yêu cầu đo được |
|---|---|---|
| NF01 | An toàn & Rủi ro cao | AI không chấm điểm, không kết luận đạo văn; mọi quyết định quan trọng có nhật ký và do người duyệt |
| NF02 | Khả dụng | Khi Ollama không sẵn sàng (`LLM_MODE=offline`), hệ thống tự chuyển chế độ an toàn và mọi test CI xanh |
| NF03 | Toàn vẹn đồng thời | Đăng ký và kiểm tra hạn mức GVHD thực hiện nguyên tử trong CSDL, không dùng đếm-rồi-ghi |
| NF04 | Bảo mật & Riêng tư | Xác thực phiên (`scrypt` + `HttpOnly` cookie/Bearer, thu hồi phiên khi logout), phân quyền RBAC 4 vai trò; không lưu mật khẩu thuần hay bí mật trong mã nguồn; CORS giới hạn đúng nguồn giao diện |
| NF05 | Khả năng kiểm toán & Khôi phục | Mọi thao tác đăng nhập/đăng xuất, duyệt đề tài/gia hạn và cổng Agent đều ghi `nhat_ky_he_thong` gắn `nguoi_thuc_hien` thật từ phiên |

## 5. Phạm vi và ngoài phạm vi
- Trong phạm vi: Các chức năng F01–F05 (cùng M8/M10 đã chọn), bộ dữ liệu mô phỏng có `SEED`, đánh giá KPI và hồ sơ quản trị + ROI.
- Ngoài phạm vi: Kết nối SSO thật của Nhà trường trong môi trường phát triển, AI tự động chấm điểm đồ án, tự động chỉnh sửa nội dung file `.docx` của sinh viên.

## 6. Giả định, ràng buộc, rủi ro
- Rủi ro cao do ảnh hưởng kết quả tốt nghiệp; cần cổng xác nhận cho mọi hành động ghi từ AI và giữ nguyên quyền quyết định cho con người.
