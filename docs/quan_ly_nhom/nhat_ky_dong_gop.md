# Nhật ký đóng góp hàng tuần (03 tuần) — Dự án CK02

---

## Nhật ký đóng góp Tuần 1 (07/12/2026 – 13/12/2026)

| Thành viên | Việc đã làm (liên kết commit / phạm vi) | Giờ | Việc tuần sau | Vướng mắc |
|---|---|---|---|---|
| **Nguyễn Thế Quang** | Khởi tạo repo GitHub & CI; phân tích đề CK02; thiết kế SQLite WAL & khóa nguyên tử `BEGIN IMMEDIATE` + Trigger (`app/db.py`); xây dựng bộ phát hiện trùng ngữ nghĩa F01 (`app/trung_de_tai.py`), RAG quy chế 2 lớp từ chối F03 (`app/rag.py`), Agent cổng xác nhận F06 (`app/agent.py`); viết `spec.md`, `docs/SRS.md`, `docs/kien_truc.md`. | 22 giờ | Xây dựng xác thực phiên Login/Logout (`scrypt` + cookie `HttpOnly`) & phân quyền RBAC 4 vai trò; tích hợp Ollama cục bộ. | Thành viên Phạm Văn Quang không liên lạc được từ buổi họp khởi động, phải bố trí lại nhân sự gánh phần FE/Tài liệu. |
| **Bùi Quang Vinh** | Xây dựng script sinh dữ liệu mô phỏng tái lập `SEED=2026` (`scripts/sinh_du_lieu_mau.py`); xây dựng kiểm định báo cáo Điều 6 (`app/kiem_tra_docx.py`), nhắc mốc idempotent & gia hạn (`app/nhac_moc.py`), thống kê biểu đồ trục từ 0 (`app/thong_ke.py`); viết bộ kiểm thử `tests/test_f01..f06` & `scripts/danh_gia_kpi.py`. | 20 giờ | Tiếp nhận thêm phần thiết kế lại giao diện `web/` và mở rộng API các router nghiệp vụ. | Khối lượng tăng do phải gánh phần giao diện vốn phân công cho Phạm Văn Quang. |
| **Phạm Văn Quang** | Không có đóng góp (không liên lạc được, vắng họp buổi 1 & 2, 0 commit/PR). | **0 giờ** | Không phản hồi. | Mất liên lạc hoàn toàn dù nhóm đã nhắc qua kênh chung và riêng. |

---

## Nhật ký đóng góp Tuần 2 (14/12/2026 – 16/12/2026)

| Thành viên | Việc đã làm (liên kết commit / phạm vi) | Giờ | Việc tuần sau | Vướng mắc |
|---|---|---|---|---|
| **Nguyễn Thế Quang** | Triển khai xác thực phiên & RBAC 4 vai trò (`app/auth.py`, bảng `tai_khoan`, `phien_dang_nhap`, `tests/test_auth_rbac.py`); tích hợp Hybrid Ollama (`academic-advisor:latest`, commit `f7dbe61`); hoàn thiện cơ chế chống tiêm chỉ thị & rate-limit; rà soát kiến trúc giao diện không dùng mã định danh dự án (`ab94602`). | 20 giờ | Tách 11 router FastAPI, chuẩn hóa cô lập phiên RAG theo tài khoản, chuẩn bị slide & video demo bảo vệ. | Cần kiểm soát chặt cách cô lập phiên khi chuyển nhanh qua lại giữa 4 vai trò trên cùng trình duyệt. |
| **Bùi Quang Vinh** | Thiết kế lại toàn bộ giao diện Web 4 vai trò (`web/index.html`, `web/styles/*`, `web/js/views/*`); xây dựng luồng duyệt đề tài Master-Detail, trang chủ thích ứng theo vai trò và khung kiểm thử bảo mật/hiệu năng (`tests/test_bao_mat_va_hieu_nang.py`). | 21 giờ | Mở rộng Hội đồng bảo vệ Điều 8, Ngân hàng đề tài, Khiếu nại SLA 48h, Quản trị học kỳ và trình xem PDF.js. | Cần bảo đảm 100% tiếng Việt có dấu và không lệch bố cục khi dữ liệu bảng thay đổi. |
| **Phạm Văn Quang** | Không có đóng góp (tiếp tục mất liên lạc, vắng họp buổi 3, 0 commit/PR). | **0 giờ** | Không phản hồi. | Nhóm chốt ghi nhận 0 điểm đóng góp và báo cáo giảng viên. |

---

## Nhật ký đóng góp Tuần 3 (17/12/2026 – 18/12/2026)

| Thành viên | Việc đã làm (liên kết commit / phạm vi) | Giờ | Việc tuần sau | Vướng mắc |
|---|---|---|---|---|
| **Nguyễn Thế Quang** | Tách 11 router & nâng cấp toàn diện (`2f1f0dd`, `f48125f`); triển khai cô lập phiên từng tab & lịch sử RAG theo user (`8f835b5`); xây dựng kịch bản tạo bộ 10 slide tối giản (`038e731`, `c6c336f`, `eea8a78`), kịch bản quay video demo 3:02 có phụ đề (`57a4fa0`), đồng bộ toàn bộ tài liệu `.md`/`.docx` (`dc8a019`) & đóng gói release `v1.0`. | 24 giờ | Ôn luyện thuyết trình 10 phút và kiểm tra chạy lại demo trên máy bảo vệ. | Không còn vướng mắc kỹ thuật. |
| **Bùi Quang Vinh** | Triển khai Nhóm C: Hội đồng bảo vệ Điều 8, Ngân hàng đề tài gợi ý, Khiếu nại SLA 48h, Quản trị học kỳ (`357aa1e`); chuẩn hóa bắt buộc `.pdf` (PyMuPDF) + lưu đĩa `out/uploads/` + trình xem PDF.js Canvas 4 vai trò (`90fa7f7`, `6b26fe5`); cố định layout chống xô lệch (`bce4186`), tiếng Việt 100% (`02bd878`), phân trang 15 bảng (`f1f7201`), badge sub-tab tự điều hướng (`55e8beb`, `7daa720`); xác minh **48/48 pytest** & **7/7 KPI**. | 24 giờ | Ôn luyện phần trả lời kỹ thuật API, PyMuPDF & kiểm thử cho buổi bảo vệ. | Không còn vướng mắc kỹ thuật. |
| **Phạm Văn Quang** | Không có đóng góp (mất liên lạc toàn bộ 3 tuần, vắng cả 4 buổi họp, 0 commit/PR, 0 tài liệu). | **0 giờ** | — | Đề xuất đánh giá **0 điểm**. |

### Tổng hợp số giờ đóng góp toàn dự án
- **Nguyễn Thế Quang:** `66 giờ` (`50.4%`)
- **Bùi Quang Vinh:** `65 giờ` (`49.6%`)
- **Phạm Văn Quang:** `0 giờ` (`0.0%` — không liên lạc được để thực hiện dự án)
