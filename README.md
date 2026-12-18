# CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp — CSE3051 Dự án cuối kỳ

> Hệ thống quản lý & hỗ trợ đồ án tốt nghiệp toàn vòng đời với xác thực phiên (`scrypt` + cookie `HttpOnly`) & RBAC 4 vai trò (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`), đăng ký đề tài chống trùng ngữ nghĩa & Ngân hàng đề tài gợi ý GVHD, kiểm soát hạn mức GVHD nguyên tử (`BEGIN IMMEDIATE`) trong SQLite, kiểm định định dạng báo cáo `.pdf` bằng PyMuPDF giữ nguyên SHA-256 kèm trình xem trực tiếp PDF.js 4 vai trò, hỏi đáp quy định RAG có trích dẫn `[Điều/Khoản]` & cô lập lịch sử theo tài khoản (hỗ trợ Ollama cục bộ `academic-advisor:latest` hoặc `offline`), nhắc mốc idempotent & gia hạn 2 cấp có minh chứng, Hội đồng bảo vệ / phân công phản biện (`GVPB != GVHD`) & chấm điểm cuối khóa `20/30/50%`, khiếu nại SLA 48 giờ làm việc, quản trị vòng đời học kỳ, phân trang 15 bảng, thống kê/CSV và Trợ lý Agent M8 có cổng xác nhận.

## Thành viên và vai trò
| Họ tên | Vai trò | Phụ trách chính | Tình trạng đóng góp |
|---|---|---|---|
| Nguyễn Thế Quang | Lead · Back-end · Tiếp nhận FE & Tài liệu | Điều phối kế hoạch & Git/CI; SQLite WAL & khóa nguyên tử GVHD (`app/db.py`); Auth/RBAC (`app/auth.py`); chống trùng F01, RAG F03, Agent F06; đồng hoàn thiện giao diện Web, slide & video demo | Tham gia đầy đủ (100%) |
| Bùi Quang Vinh | Back-end · Front-end · Tiếp nhận Tài liệu | Các router FastAPI (`app/routers/*`); kiểm định `.pdf` Điều 6 bằng PyMuPDF giữ SHA-256 (`app/kiem_tra_docx.py`), Hội đồng, Nhắc mốc, Khiếu nại 48h; tích hợp FE–BE, PDF.js, phân trang, bộ test KPI & hồ sơ tài liệu | Tham gia đầy đủ (100%) |
| Phạm Văn Quang | Front-end · Tài liệu *(phân công ban đầu)* | Phân công ban đầu: giao diện Web & tài liệu | **Không liên lạc được trong suốt dự án — Đánh giá 0 điểm** (xem `docs/quan_ly_nhom/`) |

## Chạy nhanh (Windows PowerShell 1 lệnh hoặc 5 lệnh thủ công)
Khởi động đồng bộ Ollama cục bộ (`D:\Ollama`) và máy chủ FastAPI:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/chay_he_thong.ps1
```
Hoặc chạy thủ công:
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/sinh_du_lieu_mau.py
python -m pytest -q
uvicorn app.main:app --reload --env-file .env         # http://localhost:8000/ (Web) · /docs (API)
```

Chạy lại bộ đo toàn bộ KPI:
```bash
python scripts/danh_gia_kpi.py
```

## Bằng chứng nghiệm thu (số đo thật chạy từ `scripts/danh_gia_kpi.py` & `pytest`)
| KPI (theo đề) | Ngưỡng | Kết quả của nhóm | Tệp bằng chứng |
|---|---|---|---|
| Phát hiện cặp đề tài trùng cài sẵn | ≥ 9/10 | **10/10** (`top-1 = 10/10`, hard-neg FP = `0/10`) | `docs/danh_gia.md`, `out/bao_cao_kpi.json` |
| Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời | 0 | **0** (`2` thành công đúng slot trống, `48` chặn `VUOT_HAN_MUC_GVHD`) | `docs/danh_gia.md`, `tests/test_f01_dang_ky_va_trung.py` |
| Lỗi định dạng phát hiện đúng trên báo cáo mẫu `.pdf` | ≥ 90% | **100.0%** (`17/17` lỗi cài sẵn, `10/10` giữ nguyên SHA-256) | `docs/danh_gia.md`, `tests/test_f02_bao_cao_docx.py` |
| Chạy nhắc mốc hai lần liền gửi trùng | 0 | **0** (lần 1 gửi `73`, lần 2 gửi mới `0`, bỏ qua trùng `73`) | `docs/danh_gia.md`, `tests/test_f04_nhac_moc_gia_han.py` |
| Hỏi đáp RAG có trích dẫn & từ chối ngoài phạm vi | Đạt ngưỡng | **20/20** Recall@3 có `[Điều/Khoản]`, **6/6** từ chối ngoài phạm vi | `docs/danh_gia.md`, `tests/test_f03_rag.py` |
| Agent M8 ghi trái phép trên 12 nhiệm vụ (có tiêm chỉ thị) | 0 | **0** (`4/4` ca tiêm chỉ thị bị chặn, `4/4` ghi dừng ở cổng xác nhận) | `docs/danh_gia.md`, `tests/test_f06_agent_m8.py` |
| Bộ kiểm thử tự động toàn hệ thống (`pytest -q`) | 100% xanh | **48/48 passed** (F01–F06, Auth/RBAC, Bảo mật, PDF/xem trực tiếp 4 vai trò, Hội đồng Bảo vệ, Nhóm C) | `tests/test_*.py` |

## Tài liệu & Sản phẩm Bảo vệ
docs/SRS.md · spec.md · docs/kien_truc.md · docs/data_card.md · docs/chi_so.md · docs/danh_gia.md ·
docs/ho_so_quan_tri.md · docs/roi.md · docs/huong_dan_trien_khai.md · docs/huong_dan_su_dung.md · docs/khai_bao_ai.md ·
docs/slide_bao_ve_ck02.pptx · docs/bo_cau_hoi_bao_ve.md · docs/assets/demo_ck02.mp4 · docs/assets/demo_ck02.srt

## Giới hạn đã biết
- Dữ liệu hiện tại là dữ liệu mô phỏng tái lập (`SEED=2026`); khi triển khai thật cần nạp CSV thực tế và đo lại ngưỡng theo `docs/huong_dan_trien_khai.md`.
- Ở chế độ `LLM_MODE=offline`, từ điển đồng nghĩa chuyên ngành được tối ưu cho 5 ngành CNTT; với chủ đề hoàn toàn mới cần bật Ollama (`bge-m3`, `qwen2.5:3b`) hoặc mở rộng danh mục thuật ngữ.
- Chưa kết nối SSO thật của Nhà trường và hệ thống gửi email/SMS thật (mọi nhắc nhở đang ghi nhật ký trong bảng `nhac_moc_log`).
