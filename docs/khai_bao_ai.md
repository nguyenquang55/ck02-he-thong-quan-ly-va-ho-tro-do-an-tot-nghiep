# Khai báo sử dụng công cụ AI trong quá trình làm dự án

| Ngày | Thành viên | Công cụ (tên, phiên bản) | Dùng để làm gì | Phần kết quả được giữ lại | Người kiểm tra lại, cách kiểm |
|---|---|---|---|---|---|
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Phân tích tài liệu đề thi/sổ tay và khởi tạo cấu trúc dự án CK02 từ `khung_du_an` | Cấu hình ban đầu trong `README.md`, `app/main.py`, `docs/SRS.md` | Thành viên nhóm kiểm tra đối chiếu với Đề thi CK02 và chạy `pytest` |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Thiết kế kiến trúc, đặc tả `spec.md`, script sinh dữ liệu `SEED=2026` và thẻ dữ liệu (Phase 1) | `docs/kien_truc.md`, `spec.md`, `scripts/sinh_du_lieu.py`, `docs/data_card.md`, `data/*` | Kiểm chứng tính tái lập SHA-256 qua 2 lần chạy, đối chiếu số lượng mẫu theo đề CK02 và chạy `pytest` |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Cài đặt lõi CSDL WAL, phát hiện trùng ngữ nghĩa, đăng ký nguyên tử F1 và thí nghiệm 50 luồng đồng thời (Phase 2) | `app/config.py`, `app/db.py`, `app/trung_lap.py`, `app/dang_ky.py`, `app/main.py`, `tests/test_dang_ky.py`, `scripts/ban_dong_thoi.py`, `scripts/danh_gia_trung_de_tai.py` | Chạy `pytest` (9 passed), đo phát hiện trùng 10/10, chạy thí nghiệm 50 luồng đồng thời trước/sau sửa |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Cài đặt trình kiểm tra định dạng báo cáo `.docx` chỉ đọc F2 và script đánh giá 10 báo cáo mẫu (Phase 3) | `app/kiem_tra_docx.py`, `app/main.py`, `tests/test_kiem_tra_docx.py`, `scripts/danh_gia_docx.py` | Chạy `pytest` (13 passed), kiểm tra SHA-256 tệp không đổi, đo `danh_gia_docx.py` đạt 12/12 (100%) |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Cài đặt RAG hỏi đáp quy chế đồ án F3/M7 có trích dẫn Điều và từ chối 2 lớp (Phase 4) | `app/rag.py`, `app/main.py`, `tests/test_rag.py`, `scripts/nhung.py`, `scripts/danh_gia_rag.py` | Chạy `pytest` (19 passed), đo Recall@3 đạt 25/25 (100%) và từ chối ngoài phạm vi 9/10 (90%) |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Cài đặt nhắc mốc idempotent, phát hiện nộp trễ và hàng đợi duyệt gia hạn F4/M9 (Phase 5) | `app/tu_dong.py`, `app/main.py`, `tests/test_tu_dong.py`, `scripts/chay_nhac_moc.py` | Chạy `pytest` và `chay_nhac_moc.py` 2 lần liên tiếp cho `gui_moi=0` |

Cam kết: các thành viên hiểu và giải thích được mọi đoạn mã, nội dung được nộp.
