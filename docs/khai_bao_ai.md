# Khai báo sử dụng công cụ AI trong quá trình làm dự án

| Ngày | Thành viên | Công cụ (tên, phiên bản) | Dùng để làm gì | Phần kết quả được giữ lại | Người kiểm tra lại, cách kiểm |
|---|---|---|---|---|---|
| 2026-12-10 | Nhóm CK02 | Antigravity AI Assistant | Phân tích tài liệu đề thi/sổ tay và khởi tạo cấu trúc dự án CK02 từ `khung_du_an` | Cấu hình ban đầu trong `README.md`, `app/main.py`, `docs/SRS.md` | Thành viên nhóm kiểm tra đối chiếu với Đề thi CK02 và chạy `pytest` |
| 2026-12-11 | Nhóm CK02 | Antigravity AI Assistant (Gemini 4 Neon) | Hoàn thiện sinh dữ liệu mô phỏng `SEED=2026`, CSDL nguyên tử `app/db.py`, các mô-đun F01–F06, giao diện `web/`, bộ kiểm thử `tests/`, kịch bản đo KPI và hệ thống tài liệu `docs/` | Toàn bộ mã nguồn `app/`, `web/`, `scripts/`, `tests/` và bộ tài liệu sau khi kiểm chứng | Đối chiếu thủ công mọi ràng buộc SQL, chạy `python scripts/sinh_du_lieu_mau.py`, `python -m pytest -v` và `python scripts/danh_gia_kpi.py` |
| 2026-12-15 | Nhóm CK02 | Antigravity AI Assistant | Thiết kế và triển khai xác thực Login/Logout (`app/auth.py`, bảng `tai_khoan`/`phien_dang_nhap`, `scrypt` + cookie `HttpOnly`) và phân quyền RBAC 4 vai trò trên toàn bộ API F01–F06, giao diện `web/` và bộ kiểm thử `tests/test_auth_rbac.py` | Hệ thống đăng nhập/đăng xuất, thu hồi phiên, ép quyền theo vai trò tại API & UI, `data/tai_khoan.csv` và kiểm thử phân quyền | Chạy `pytest -v` (21/21 pass), `scripts/danh_gia_kpi.py` (7/7 KPI đạt), kiểm tra trực tiếp trên trình duyệt qua `uvicorn` |

Cam kết: các thành viên hiểu và giải thích được mọi đoạn mã, nội dung được nộp.
