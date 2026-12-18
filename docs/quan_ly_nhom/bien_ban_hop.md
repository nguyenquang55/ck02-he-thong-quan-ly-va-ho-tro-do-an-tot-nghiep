# Tổng hợp Biên bản họp nhóm (04 buổi) — Dự án CK02

---

## Biên bản họp nhóm số 1 — Ngày 10/12/2026, 20h00–21h15, hình thức Trực tuyến
- **Thành phần:**
  - Có mặt: Nguyễn Thế Quang (Trưởng nhóm), Bùi Quang Vinh.
  - Vắng mặt: Phạm Văn Quang (không liên lạc được, không báo lý do).

| # | Nội dung | Kết luận | Người phụ trách | Hạn |
|---|---|---|---|---|
| 1 | Phân tích Đề thi cuối kỳ CK02 & Sổ tay triển khai | Thống nhất triển khai đủ 6 nhóm tính năng F01–F06 + RBAC 4 vai trò trên nền FastAPI + SQLite WAL + Ollama cục bộ (fallback `offline`). | Nguyễn Thế Quang, Bùi Quang Vinh | 11/12/2026 |
| 2 | Khởi tạo kho GitHub & khung dự án | Tạo repo `ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep`, thiết lập `spec.md`, `docs/SRS.md`, bộ sinh dữ liệu `SEED=2026`. | Nguyễn Thế Quang | 11/12/2026 |
| 3 | Phân công công việc ban đầu | Nguyễn Thế Quang (Lead, Back-end lõi & AI), Bùi Quang Vinh (Back-end API & Front-end), Phạm Văn Quang (Front-end & Tài liệu). | Cả nhóm | 11/12/2026 |
| 4 | Liên lạc thành viên vắng mặt | Trưởng nhóm nhắn nhắc lần 1 cho Phạm Văn Quang qua kênh liên lạc chung và tin nhắn cá nhân. | Nguyễn Thế Quang | 11/12/2026 |

- **Rủi ro/vướng mắc cần giảng viên hỗ trợ:** Thành viên Phạm Văn Quang chưa phản hồi liên lạc từ buổi khởi động; nhóm sẽ theo dõi thêm 48 giờ theo cam kết nhóm.
- **Thư ký:** Bùi Quang Vinh · **Trưởng nhóm:** Nguyễn Thế Quang

---

## Biên bản họp nhóm số 2 — Ngày 12/12/2026, 20h00–21h30, hình thức Trực tuyến
- **Thành phần:**
  - Có mặt: Nguyễn Thế Quang (Trưởng nhóm), Bùi Quang Vinh.
  - Vắng mặt: Phạm Văn Quang (tiếp tục không liên lạc được sau khi nhắc lần 1 & trao đổi riêng).

| # | Nội dung | Kết luận | Người phụ trách | Hạn |
|---|---|---|---|---|
| 1 | Nghiệm thu lõi MVP F01–F06 & bộ sinh dữ liệu | Đã hoàn thiện `app/db.py` (`BEGIN IMMEDIATE` + Trigger), `app/trung_de_tai.py`, `app/rag.py`, `app/nhac_moc.py`, `app/thong_ke.py`, `app/agent.py` và chạy `scripts/danh_gia_kpi.py` đạt 7/7 KPI. | Nguyễn Thế Quang, Bùi Quang Vinh | 13/12/2026 |
| 2 | Hiệu chỉnh ngưỡng trùng đề tài F01 | Chốt ngưỡng cảnh báo `0.55` và chặn `0.72` dựa trên hàm chi phí `5×FN + 1×FP` (`10/10` TP, `0/10` hard-negative FP). | Nguyễn Thế Quang | 13/12/2026 |
| 3 | Phân bổ lại khối lượng Front-end & Tài liệu | Do Phạm Văn Quang tiếp tục mất liên lạc, Bùi Quang Vinh tiếp nhận phần giao diện Web & kiểm thử tích hợp; Nguyễn Thế Quang đồng phụ trách kiến trúc UI, tài liệu kỹ thuật và điều phối. | Nguyễn Thế Quang, Bùi Quang Vinh | 15/12/2026 |

- **Rủi ro/vướng mắc cần giảng viên hỗ trợ:** Ghi nhận lần thứ 2 Phạm Văn Quang vắng họp không lý do và không có đóng góp mã nguồn/tài liệu; nhóm giữ phương án 2 thành viên hoàn thành toàn bộ dự án đúng hạn.
- **Thư ký:** Bùi Quang Vinh · **Trưởng nhóm:** Nguyễn Thế Quang

---

## Biên bản họp nhóm số 3 — Ngày 15/12/2026, 20h00–21h45, hình thức Trực tuyến
- **Thành phần:**
  - Có mặt: Nguyễn Thế Quang (Trưởng nhóm), Bùi Quang Vinh.
  - Vắng mặt: Phạm Văn Quang (vẫn hoàn toàn mất liên lạc).

| # | Nội dung | Kết luận | Người phụ trách | Hạn |
|---|---|---|---|---|
| 1 | Nghiệm thu Auth/RBAC 4 vai trò (`app/auth.py`) | Hoàn thiện đăng nhập/đăng xuất thu hồi phiên SQLite (`scrypt` + cookie `HttpOnly`), tách quyền 4 vai trò (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) và kiểm thử RBAC. | Nguyễn Thế Quang | 16/12/2026 |
| 2 | Thiết kế lại giao diện Web 4 vai trò & kết nối Ollama | Tách CSS tokens & Vanilla ES Modules (`web/js/views/*`), bỏ mã dự án khỏi text hiển thị, tích hợp Ollama cục bộ (`academic-advisor:latest`) kèm fallback `offline`. | Bùi Quang Vinh, Nguyễn Thế Quang | 17/12/2026 |
| 3 | Mở rộng nghiệp vụ vòng đời đầy đủ | Lập kế hoạch nâng cấp: Hội đồng bảo vệ Điều 8 (`GVPB != GVHD`, trọng số `20/30/50%`), Ngân hàng đề tài gợi ý, Khiếu nại SLA 48h, Quản trị học kỳ và tách 11 router FastAPI. | Bùi Quang Vinh, Nguyễn Thế Quang | 17/12/2026 |
| 4 | Chốt xử lý thành viên mất liên lạc | Thống nhất báo cáo giảng viên và ghi nhận **0 điểm đóng góp** cho Phạm Văn Quang trong phiếu đánh giá chéo cuối kỳ. | Nguyễn Thế Quang, Bùi Quang Vinh | 18/12/2026 |

- **Rủi ro/vướng mắc cần giảng viên hỗ trợ:** Đề nghị giảng viên ghi nhận tình trạng không tham gia của thành viên Phạm Văn Quang để bảo vệ quyền lợi điểm số của 2 thành viên thực hiện trực tiếp.
- **Thư ký:** Bùi Quang Vinh · **Trưởng nhóm:** Nguyễn Thế Quang

---

## Biên bản họp nhóm số 4 — Ngày 18/12/2026, 09h00–11h30, hình thức Trực tuyến
- **Thành phần:**
  - Có mặt: Nguyễn Thế Quang (Trưởng nhóm), Bùi Quang Vinh.
  - Vắng mặt: Phạm Văn Quang (mất liên lạc xuyên suốt toàn bộ dự án).

| # | Nội dung | Kết luận | Người phụ trách | Hạn |
|---|---|---|---|---|
| 1 | Nghiệm thu nâng cấp `.pdf` / PDF.js & cô lập phiên | Hoàn thành chuẩn nộp bắt buộc `.pdf` (PyMuPDF giữ SHA-256), trình xem PDF.js Canvas cả 4 vai trò (chặn `403` tài khoản lạ), cô lập lịch sử RAG (`rag_lich_su`), phân trang 15 bảng và badge sub-tab tự điều hướng. | Bùi Quang Vinh, Nguyễn Thế Quang | 18/12/2026 |
| 2 | Nghiệm thu kiểm thử tự động & đo KPI cuối | `pytest -q` đạt **48/48 passed**; `scripts/danh_gia_kpi.py` đạt **7/7 KPI** vượt ngưỡng đề bài. | Bùi Quang Vinh | 18/12/2026 |
| 3 | Chốt bộ 10 Slide bảo vệ, 10 Q&A & Video Demo | Hoàn thiện `docs/slide_bao_ve_ck02.pptx` (10 slide tối giản, nhúng video trên Slide 7), `docs/bo_cau_hoi_bao_ve.md` và `docs/assets/demo_ck02.mp4` (`3:02`, kèm `demo_ck02.srt`). | Nguyễn Thế Quang, Bùi Quang Vinh | 18/12/2026 |
| 4 | Đồng bộ tài liệu `.md`/`.docx` & phát hành `v1.0` | Rà soát đồng bộ toàn bộ hồ sơ bàn giao (xuất bản `.docx` cho hồ sơ quản lý nhóm & tài liệu), lập phiếu đánh giá chéo nộp riêng (Phạm Văn Quang **0 điểm**), gắn thẻ `v1.0` và đóng gói tệp `.zip` sạch. | Nguyễn Thế Quang, Bùi Quang Vinh | 18/12/2026 |

- **Rủi ro/vướng mắc cần giảng viên hỗ trợ:** Không còn vướng mắc kỹ thuật; kính đề nghị giảng viên xem xét phiếu đánh giá chéo riêng của Nguyễn Thế Quang và Bùi Quang Vinh về trường hợp Phạm Văn Quang (0 điểm).
- **Thư ký:** Bùi Quang Vinh · **Trưởng nhóm:** Nguyễn Thế Quang
