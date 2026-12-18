# Hướng dẫn triển khai

## 1. Yêu cầu máy chủ
- **Chế độ chuẩn (không cần GPU, `LLM_MODE=offline` hoặc `auto` dự phòng):** 2 vCPU, 2 GB RAM, 5 GB ổ đĩa trống, Python 3.12+ (FE chạy Vanilla ES Modules + `web/vendor/pdfjs/` cục bộ, không cần Node.js hay bước build).
- **Chế độ có mô hình ngôn ngữ cục bộ (`LLM_MODE=ollama`):** 4–8 vCPU, 8–16 GB RAM (khuyến nghị GPU VRAM ≥ 6 GB nếu phục vụ nhiều người dùng đồng thời), thêm ~5 GB dung lượng lưu trữ cho mô hình sinh (`academic-advisor:latest`, `qwen2.5:3b` hoặc `llama3.2:latest`) và nhúng (`bge-m3`).

## 2. Cài đặt môi trường & Biến môi trường
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Chỉnh ADMIN_KEY và ALLOWED_ORIGINS
```
Các biến quan trọng trong `.env` (tuyệt đối **không commit `.env`**):
- `LLM_MODE=auto` (`auto` tự dùng Ollama nếu sẵn sàng, hạ cấp an toàn về `offline` khi Ollama tắt).
- `ADMIN_KEY=<chuoi-bi-mat-ngau-nhien-dai>`: bảo vệ các thao tác quản trị (`POST /api/nhac-moc/chay`, `POST /api/gia-han/{id}/duyet`, `POST /api/agent/xac-nhan/{ma}`, ngoại lệ duyệt trùng).
- `ALLOWED_ORIGINS=https://doan.khoa.edu.vn`: chỉ mở đúng tên miền giao diện web thực tế.

## 3. Nạp dữ liệu thật thay dữ liệu mô phỏng
1. Thay các tệp trong `data/` theo đúng lược đồ cột đã ghi trong `docs/data_card.md`: `giang_vien.csv`, `de_tai.csv`, `moc_tien_do.csv`, `nop_bai.csv` và `quy_dinh_do_an.md`.
2. Xóa tệp CSDL cũ (nếu đang dùng bản thử nghiệm `out/app.db`) và khởi động lại máy chủ để nạp tự động dữ liệu mới, hoặc chạy kịch bản kiểm tra trước khi mở cổng.
3. Chạy `python -m pytest -q` (môi trường test luôn cách ly trên CSDL tạm trong `tests/conftest.py`).

## 4. Tải mô hình Ollama & Đo lại ngưỡng
```bash
ollama pull qwen2.5:3b
ollama pull bge-m3
```
Sau khi nạp dữ liệu thật và bật Ollama, chạy lại `python scripts/danh_gia_kpi.py` (hoặc trên tập đối chứng của Khoa) để hiệu chỉnh `NGUONG_CANH_BAO_TRUNG`, `NGUONG_CHAN_TRUNG` và `NGUONG_RAG_LIEN_QUAN` trong `.env`.

## 5. Xác thực, HTTPS, Sao lưu & Tác vụ định kỳ
- Đặt Nginx / Caddy làm reverse proxy phía trước `uvicorn app.main:app --host 127.0.0.1 --port 8000` để cấp TLS/HTTPS và tích hợp SSO của Nhà trường (OIDC/OAuth2).
- Sao lưu nóng SQLite WAL định kỳ hằng ngày bằng lệnh `sqlite3 out/app.db ".backup out/backup_$(date +%F).db"`, đồng bộ sao lưu thư mục tệp báo cáo `.pdf` & minh chứng tại `out/uploads/`.
- Cấu hình cron mỗi sáng lúc 07:30 gọi `POST /api/nhac-moc/chay` kèm header `X-Admin-Key` (do thiết kế idempotent nên chạy lại nhiều lần không gửi trùng).

## 6. Theo dõi & Giám sát
- Kiểm tra sức khỏe định kỳ qua `GET /api/suc-khoe` (theo dõi trạng thái `ok: true` và `llm: ollama|offline`).
- Giám sát bảng `nhat_ky_he_thong` qua `GET /api/nhat-ky` để phát hiện kịp thời các lần từ chối tiêm chỉ thị (`agent_chan_tiem_chi_thi`) hoặc các lần ngoại lệ gia hạn/duyệt trùng.
