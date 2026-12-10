# Hướng dẫn triển khai — CK02

## 1. Yêu cầu máy chủ
- **Chạy chế độ cơ bản / CI (`LLM_MODE=offline`):** Python 3.11+ (khuyến nghị 3.12), RAM ≥ 2 GB, ổ đĩa trống ≥ 2 GB.
- **Chạy kèm LLM cục bộ qua Ollama (`LLM_MODE=ollama` hoặc `auto`):** RAM ≥ 8 GB (tốt nhất 16 GB hoặc GPU VRAM ≥ 4 GB) để chạy `qwen2.5:3b` (hoặc `qwen2.5:1.5b` / `llama3.2` trên máy cấu hình vừa) và `bge-m3`.

## 2. Cài đặt và chạy nhanh trên máy sạch (`≤ 5 lệnh`)
```bash
python -m venv .venv && .venv\Scripts\activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python scripts/sinh_du_lieu.py
python -m pytest -q
uvicorn app.main:app --reload                     # Mở http://localhost:8000 và /docs
```

## 3. Triển khai bằng Docker Compose (nội bộ Khoa/Trường)
1. Tạo `.env` từ `.env.example`, đổi `ADMIN_KEY` thành khóa bí mật mạnh và cấu hình `ALLOWED_ORIGINS` đúng tên miền giao diện.
2. Khởi chạy ứng dụng và dịch vụ Ollama cục bộ (dữ liệu không gửi ra đám mây ngoài):
```bash
docker compose up -d
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull bge-m3
docker compose exec app python scripts/nhung.py
```

## 4. Nạp dữ liệu thật thay dữ liệu mô phỏng
Thay các tệp CSV trong `data/` theo đúng cấu trúc cột (giữ nguyên tên cột):
- `giang_vien.csv`: `ma_gv,ho_ten,hoc_vi,nganh,linh_vuc,han_muc`
- `sinh_vien.csv`: `ma_sv,ho_ten,lop,nganh`
- `de_tai.csv`: `ma_dt,ma_sv,ma_gv,ten_de_tai,tom_tat,tu_khoa,nganh,trang_thai`
- `moc_nop.csv`: `ma_moc,ten_moc,han_nop,bat_buoc`
- `quy_che_do_an.md`: Quy chế thật định dạng Markdown chia mục `## Điều 1.`, `## Điều 2.`...
Sau khi thay dữ liệu và đổi sang mô hình Ollama `bge-m3`, **bắt buộc** chạy lại `python scripts/nhung.py`, `python scripts/danh_gia_rag.py`, `python scripts/danh_gia_trung_de_tai.py` để đo lại ngưỡng `NGUONG_RAG_OLLAMA` và `NGUONG_CHAN_OLLAMA`.

## 5. Xác thực SSO, sao lưu và tác vụ theo lịch
- **SSO / Reverse proxy:** Khi đặt sau cổng đăng nhập (Nginx/Caddy có HTTPS), cấu hình `AUTH_MODE=header`, cổng proxy điền `X-Remote-User` (mã SV) và `X-Remote-Groups` chứa `ADMIN_GROUP=thu_ky_khoa`.
- **Sao lưu:** Sao lưu định kỳ tệp SQLite (`OUT_DIR/app.db`) bằng `sqlite3 app.db ".backup backup.db"` cùng thư mục `out/nhat_ky_agent.jsonl`.
- **Lịch nhắc mốc tự động:** Chạy `scripts/chay_nhac_moc.py` bằng **đường dẫn tuyệt đối** qua Task Scheduler (Windows) hoặc Cron (Linux) hằng ngày lúc 08:00:
  `0 8 * * * /opt/ck02/.venv/bin/python /opt/ck02/scripts/chay_nhac_moc.py >> /opt/ck02/out/cron.log 2>&1`
