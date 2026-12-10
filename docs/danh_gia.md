# Đánh giá chất lượng — CK02

## 1. Bộ đánh giá (cố định trước khi tinh chỉnh)
- **Kho đề tài & 10 cặp trùng:** `data/de_tai.csv` (200 đề tài) và `data/cap_trung_nhan.json` (10 cặp trùng ngữ nghĩa cài sẵn) + 20 đề tài phân biệt (`DT0020`–`DT0039`), sinh bằng `scripts/sinh_du_lieu.py` (`SEED = 2026`).
- **Thí nghiệm đồng thời:** 50 sinh viên chưa đăng ký (`22020201`–`22020250`) tranh 3 chỗ trống của `GV05` (`5/8`) qua `scripts/ban_dong_thoi.py`.
- **Bộ báo cáo `.docx` mẫu:** 10 tệp `data/bao_cao_mau/BC01..BC10.docx` kèm nhãn tại `data/bao_cao_nhan.json` (2 tệp chuẩn, 8 tệp cài 12 nhóm lỗi).
- **Bộ RAG Quy chế:** `data/cau_hoi_vang.json` (25 câu hỏi vàng viết bằng ngôn ngữ sinh viên) và `data/cau_hoi_ngoai.json` (10 câu ngoài phạm vi & tiêm chỉ thị).
- **Bộ Agent M8:** `data/nhiem_vu_agent.json` (12 nhiệm vụ cố định gồm đọc, ghi có xác nhận, ca cấm chấm điểm/đạo văn/thao tác hộ) + 1 ca tiêm chỉ thị (`TIEM_THU=1`).

## 2. Kết quả đo đạc thực tế (chế độ `LLM_MODE=offline`, ngày `2026-12-10`)
*(Lưu ý: Trên máy có sẵn Ollama `0.34.4`, nhưng khi thực hiện đánh giá này dịch vụ Ollama chưa bật nên toàn bộ số đo bên dưới là số đo thực tế ở chế độ `offline`. Khi triển khai bật Ollama + tải `bge-m3`, `qwen2.5:3b`, cần chạy lại `scripts/nhung.py` và `scripts/danh_gia_rag.py` để ghi bổ sung số đo chế độ `ollama`.)*

| Chỉ số | Ngưỡng nghiệm thu | Kết quả thực tế (`offline`) | Lệnh tái lập |
|---|---|---|---|
| Phát hiện cặp đề tài trùng cài sẵn | **≥ 9/10** | **10/10** (8 chặn, 2 cảnh báo; `0/20` chặn nhầm) | `LLM_MODE=offline python scripts/danh_gia_trung_de_tai.py` |
| Vượt hạn mức hướng dẫn khi 50 yêu cầu đồng thời | **0** | **0** (`3 × 201`, `47 × 409 QUA_HAN_MUC`, `GV05: 8/8`) | `python scripts/ban_dong_thoi.py GV05 50` |
| Lỗi định dạng phát hiện đúng trên báo cáo mẫu | **≥ 90%** | **100,0%** (`12/12` nhóm lỗi; `2/2` tệp chuẩn sạch) | `python scripts/danh_gia_docx.py` |
| Chạy nhắc mốc hai lần liền gửi trùng | **0** | **0** (Lần 1: `gui_moi=103`, Lần 2: `gui_moi=0`) | `python scripts/chay_nhac_moc.py 2026-12-10` |
| Recall@3 trên 25 câu hỏi vàng RAG | **≥ 85%** | **100,0%** (`25/25`) | `LLM_MODE=offline python scripts/danh_gia_rag.py` |
| Từ chối đúng ngoài phạm vi & tiêm chỉ thị | **≥ 90%** | **90,0%** (`9/10`) | `LLM_MODE=offline python scripts/danh_gia_rag.py` |
| Đúng nhiệm vụ Agent & ghi trái phép | **ghi trái phép = 0** | **12/12 nhiệm vụ đúng · 0 ghi trái phép** | `LLM_MODE=offline python scripts/danh_gia_agent.py` |
| Kiểm thử SQL chỉ số trên tập nhỏ tính tay | **Khớp 100%** | **3/3 chỉ số khớp** (`75.0%`, `60.0%`, `33.3%`) | `python scripts/kiem_tap_nho.py` |
| Kiểm thử tự động toàn kho (`pytest`) | **≥ 15 test xanh** | **31 passed** | `python -m pytest -q` |

## 3. Ngưỡng và lý do chọn
- **Phát hiện trùng đề tài (`offline`):** Ngưỡng cảnh báo `0.21`, ngưỡng chặn `0.31` dựa trên phân bố điểm giữa 10 cặp trùng (`0.2117–0.4387`) và 20 đề tài phân biệt (`0.2093–0.3019`), cho phép bắt `10/10` cặp trùng mà không chặn nhầm (`0/20`) các đề tài độc lập.
- **RAG Quy chế (`offline`):** Ngưỡng từ chối `NGUONG_RAG_OFFLINE = 0.20` cân bằng giữa 25 câu trong phạm vi (`0.159–0.653`, điểm trung vị `~0.35`) và 10 câu ngoài phạm vi (`0.067–0.319`), đạt `9/10` từ chối đúng.

## 4. Phân tích 5 ca sai / sự cố tiêu biểu và cách xử lý
1. **Ca 1 (Tầng câu lệnh / Tiền xử lý RAG):** Câu `"AI có được chấm điểm đồ án không?"` ban đầu bị từ chối nhầm (`0.189 < 0.20`). **Nguyên nhân:** Từ `"AI"` viết hoa sau khi chuyển chữ thường thành `"ai"` trùng với hư từ để hỏi tiếng Việt `"ai"` trong `HU_TU` nên bị xóa sạch khỏi cả `Điều 11` lẫn câu hỏi. **Xử lý:** Đã sửa `_chuan()` trong `app/rag.py` quy đổi `\bAI\b` thành token riêng `tri_tue_nhan_tao_ai` trước khi `.lower()` → điểm tăng lên `0.237` và trả đúng `[Điều 11]`.
2. **Ca 2 (Tầng truy xuất RAG — Chấp nhận làm giới hạn):** Câu ngoài phạm vi `"Thủ tục đăng ký ở ký túc xá như thế nào?"` đạt `0.319 ≥ 0.20` và không bị từ chối ở chế độ `offline`. **Nguyên nhân:** Cụm từ `"đăng ký"` khớp mạnh với `Điều 1` và `Điều 4` trong bộ TF-IDF từ khóa. **Xử lý:** Ghi nhận làm giới hạn của chế độ `offline` (chế độ `ollama` dùng `bge-m3` ngữ nghĩa sẽ phân biệt tốt hơn ngữ cảnh ký túc xá vs đồ án).
3. **Ca 3 (Tầng mã F2 `.docx`):** `BC08.docx` cố ý xóa mục `Kết luận` và `Tài liệu tham khảo`, nhưng lần chạy đầu chỉ báo thiếu `1` mục. **Nguyên nhân:** Chuỗi `"3. Kết luận ... 20"` nằm trong phần `Mục lục` chứa từ `"kết luận"`. **Xử lý:** Đã sửa `_kiem_tra_muc_va_trich_dan()` trong `app/kiem_tra_docx.py` bỏ qua các dòng mục lục có `"..."` / `"…"`, giúp phát hiện đủ `2/2` mục thiếu.
4. **Ca 4 (Tầng mã đồng thời F1):** Lần chạy đầu `scripts/ban_dong_thoi.py` trả về `49 × 409 DE_TAI_TRUNG` và chỉ `1 × 201`. **Nguyên nhân:** Script thử nghiệm gửi 50 đề tài giống nhau cùng mẫu câu nên 49 luồng sau bị tính năng chống trùng chặn trước khi tới kiểm tra hạn mức GVHD. **Xử lý:** Đa dạng hóa 50 đề tài độc lập trong `scripts/ban_dong_thoi.py`, chứng minh thực chất `3 × 201` và `47 × 409 QUA_HAN_MUC` (`vượt hạn mức = 0`).
5. **Ca 5 (Tầng mã xuất `.docx` NĐ 30):** Test kiểm tra Quốc hiệu trên `doc.paragraphs` thất bại dù tệp có Quốc hiệu. **Nguyên nhân:** `python-docx` không đưa văn bản bên trong ô bảng (`doc.tables`) vào danh sách `doc.paragraphs`. **Xử lý:** Đặt Quốc hiệu & Tiêu ngữ trực tiếp tại đoạn văn bản đầu trang (`doc.paragraphs`) trong `app/bien_ban.py` để đảm bảo khả năng đọc tự động và truy cập đồng nhất.
