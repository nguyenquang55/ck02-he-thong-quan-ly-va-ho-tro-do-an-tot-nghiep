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
python scripts/sinh_du_lieu_mau.py
python -m pytest -q
uvicorn app.main:app --reload                         # http://localhost:8000/docs
```

## Bằng chứng nghiệm thu (điền số thật, mỗi dòng trỏ tới tệp mở được)
| KPI (theo đề) | Ngưỡng | Kết quả của nhóm | Tệp bằng chứng |
|---|---|---|---|
| Phát hiện cặp đề tài trùng cài sẵn | ≥ 9/10 | [Chưa đo] | docs/danh_gia.md |
| Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời | 0 | [Chưa đo] | docs/danh_gia.md |
| Lỗi định dạng phát hiện đúng trên báo cáo mẫu | ≥ 90% | [Chưa đo] | docs/danh_gia.md |
| Chạy nhắc mốc hai lần liền gửi trùng | 0 | [Chưa đo] | docs/danh_gia.md |

## Tài liệu
docs/SRS.md · spec.md · docs/kien_truc.md · docs/data_card.md · docs/chi_so.md · docs/danh_gia.md ·
docs/ho_so_quan_tri.md · docs/roi.md · docs/huong_dan_trien_khai.md · docs/huong_dan_su_dung.md · docs/khai_bao_ai.md

## Giới hạn đã biết
- 
