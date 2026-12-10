# Khai báo sử dụng công cụ AI trong quá trình làm dự án

| Ngày | Thành viên | Công cụ (tên, phiên bản) | Dùng để làm gì | Phần kết quả được giữ lại | Người kiểm tra lại, cách kiểm |
|---|---|---|---|---|---|
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Phân tích tài liệu đề thi/sổ tay và khởi tạo cấu trúc dự án CK02 từ `khung_du_an` | Cấu hình ban đầu trong `README.md`, `app/main.py`, `docs/SRS.md` | Thành viên nhóm kiểm tra đối chiếu với Đề thi CK02 và chạy `pytest` |
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Thiết kế kiến trúc, đặc tả `spec.md`, script sinh dữ liệu `SEED=2026` và thẻ dữ liệu (Phase 1) | `docs/kien_truc.md`, `spec.md`, `scripts/sinh_du_lieu.py`, `docs/data_card.md`, `data/*` | Kiểm chứng tính tái lập SHA-256 qua 2 lần chạy, đối chiếu số lượng mẫu theo đề CK02 và chạy `pytest` |

Cam kết: các thành viên hiểu và giải thích được mọi đoạn mã, nội dung được nộp.
