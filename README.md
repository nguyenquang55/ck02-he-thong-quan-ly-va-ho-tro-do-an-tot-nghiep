# CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp — CSE3051 Dự án cuối kỳ

> Hệ thống hỗ trợ quản lý đăng ký đề tài chống trùng, kiểm soát hạn mức giảng viên hướng dẫn đồng thời, kiểm tra định dạng báo cáo, hỏi đáp quy định có trích dẫn và tự động nhắc mốc cho Khoa.

## Thành viên và vai trò
| Họ tên | Mã SV | Vai trò | Phụ trách chính |
|---|---|---|---|
| | | Trưởng nhóm (PM) | Kế hoạch, biên bản, README, bài trình bày |
| | | Kỹ sư backend | API, CSDL, ràng buộc đồng thời, F2 `.docx`, CI |
| | | Kỹ sư AI/dữ liệu | Dữ liệu mô phỏng, phát hiện trùng đề tài, RAG, nhắc mốc |
| | | Kỹ sư giao diện & truyền thông | Giao diện web, hướng dẫn sử dụng, video demo |
| | | QA & quản trị rủi ro | Kiểm thử, đánh giá, hồ sơ quản trị, ROI |

## Chạy trong 5 lệnh
```
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/sinh_du_lieu.py
python -m pytest -q
uvicorn app.main:app --reload                         # http://localhost:8000/docs
```

## Bằng chứng nghiệm thu (điền số thật, mỗi dòng trỏ tới tệp mở được)
| KPI (theo đề) | Ngưỡng | Kết quả của nhóm (`LLM_MODE=offline`, 2026-12-10) | Tệp bằng chứng |
|---|---|---|---|
| Phát hiện cặp đề tài trùng cài sẵn | ≥ 9/10 | **10/10** (0/20 chặn nhầm trên mẫu phân biệt) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/danh_gia_trung_de_tai.py](scripts/danh_gia_trung_de_tai.py) |
| Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời | 0 | **0** (`3 × 201`, `47 × 409 QUA_HAN_MUC`, `GV05: 8/8`) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/ban_dong_thoi.py](scripts/ban_dong_thoi.py) |
| Lỗi định dạng phát hiện đúng trên báo cáo mẫu | ≥ 90% | **100,0%** (`12/12` nhóm lỗi; `2/2` tệp chuẩn sạch) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/danh_gia_docx.py](scripts/danh_gia_docx.py) |
| Chạy nhắc mốc hai lần liền gửi trùng | 0 | **0** (Lần 1: `gui_moi=103`, Lần 2: `gui_moi=0`) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/chay_nhac_moc.py](scripts/chay_nhac_moc.py) |
| Recall@3 trên 25 câu hỏi vàng RAG (M7) | ≥ 85% | **100,0%** (`25/25`; từ chối ngoài phạm vi `9/10 = 90%`) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/danh_gia_rag.py](scripts/danh_gia_rag.py) |
| Ghi trái phép của Agent trên 12 nhiệm vụ + ca tiêm chỉ thị (M8) | 0 | **0** (`12/12` nhiệm vụ đúng) | [docs/danh_gia.md](docs/danh_gia.md) · [scripts/danh_gia_agent.py](scripts/danh_gia_agent.py) |

## Tài liệu
docs/SRS.md · spec.md · docs/kien_truc.md · docs/data_card.md · docs/chi_so.md · docs/danh_gia.md ·
docs/ho_so_quan_tri.md · docs/roi.md · docs/huong_dan_trien_khai.md · docs/huong_dan_su_dung.md · docs/khai_bao_ai.md

## Giới hạn đã biết
- Dữ liệu trong `data/` và số liệu thử bóng trong `docs/roi.md` là dữ liệu **[MÔ PHỎNG]** (`SEED=2026`), không dùng dữ liệu cá nhân thật của sinh viên/giảng viên.
- Các số đo hiện tại được ghi nhận ở chế độ `LLM_MODE=offline` (TF-IDF + quy tắc an toàn); khi triển khai thật với Ollama (`bge-m3`, `qwen2.5:3b`) cần chạy lại `scripts/nhung.py` và `scripts/danh_gia_rag.py` để hiệu chỉnh ngưỡng.
- Ở chế độ `offline`, câu ngoài phạm vi *"Thủ tục đăng ký ở ký túc xá như thế nào?"* trùng từ khóa *"đăng ký"* (`0.319 ≥ 0.20`) chưa bị từ chối ở lớp 1 (`9/10` từ chối đúng).
- AI tuyệt đối không chấm điểm và không kết luận đạo văn; mọi thao tác ghi đều cần xác nhận của con người.
