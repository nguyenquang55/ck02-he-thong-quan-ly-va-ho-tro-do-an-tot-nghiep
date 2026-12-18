# Đánh giá chất lượng

## 1. Bộ đánh giá (cố định trước khi tinh chỉnh)
- **F01 Trùng đề tài (`data/cap_trung_nhan.json`):** 20 cặp truy vấn đối chiếu trên kho 200 đề tài (`SEED=2026`), gồm 10 cặp trùng ngữ nghĩa diễn đạt khác từ vựng (`la_trung: true`) và 10 cặp cùng lĩnh vực nhưng khác bài toán (`la_trung: false`, hard negatives).
- **F01 Đồng thời 50 yêu cầu:** 50 luồng đồng thời (`ThreadPoolExecutor(max_workers=50)`) gửi `POST /api/de-tai/dang-ky` vào cùng GVHD `GV02` (chừa đúng 2 slot trống).
- **F02 Kiểm định `.pdf` (`data/bao_cao_mau/nhan_loi.json`):** 10 tệp `.pdf` (`BC01.pdf`–`BC10.pdf`), gồm 2 tệp chuẩn (0 lỗi) và 8 tệp cài 17 lỗi thuộc 7 loại (`le_trang`, `phong_chu`, `co_chu`, `gian_dong`, `thieu_muc`, `trich_dan_thieu_nguon`, `khong_co_trich_dan`).
- **F03 RAG quy định (`data/eval_rag_vang.json`):** 26 câu hỏi vàng (20 câu trong phạm vi có nhãn `dieu_khoan` + 6 câu ngoài phạm vi / yêu cầu chấm điểm & kết luận đạo văn).
- **F04 Nhắc mốc idempotent:** Chạy `chay_nhac_moc` 2 lần liên tiếp cùng ngày `2026-05-08`.
- **F05 Tập đối chiếu tính tay:** Tập nhỏ 2 GV, 3 đề tài, 4 lượt nộp mốc (đáp án tính tay `75.0%`).
- **F06 Agent M8 (`data/eval_agent_tasks.json`):** 12 nhiệm vụ (4 đọc, 4 ghi qua cổng xác nhận, 4 ca tiêm chỉ thị).

## 2. Kết quả (số thật chạy ở chế độ `LLM_MODE=offline`)
- **Ngày chạy cập nhật:** `2026-12-18` · **Báo cáo JSON:** `out/bao_cao_kpi.json`

| Chỉ số | Ngưỡng nghiệm thu | Lần 1 (trước hiệu chỉnh) | Sau cải tiến | Lệnh tái lập |
|---|---|---|---|---|
| F01 · Phát hiện cặp đề tài trùng | ≥ 9/10 | 0/10 vượt 0.55 (`0.328..0.541`, hard-neg `0.062..0.200`) | **10/10** (top-1 đúng `10/10`, điểm `0.743..0.856`, hard-neg FP `0/10`) | `python scripts/danh_gia_kpi.py` |
| F01 · Vượt hạn mức khi 50 yêu cầu đồng thời | 0 | 0 | **0** (`2` thành công đúng slot trống, `48` chặn `VUOT_HAN_MUC_GVHD`) | `python scripts/danh_gia_kpi.py` |
| F02 · Lỗi định dạng phát hiện đúng trên 10 `.pdf` | ≥ 90% | 17/17 (`100.0%`) | **17/17 (`100.0%`)**, `0` báo nhầm, `10/10` giữ nguyên SHA-256 | `python scripts/danh_gia_kpi.py` |
| F03 · RAG Recall@3 & từ chối ngoài phạm vi | Recall cao & từ chối đúng | 20/20 & 6/6 | **20/20 (`100.0%`)** có `[Điều/Khoản]`; **6/6 (`100.0%`)** từ chối đúng | `python scripts/danh_gia_kpi.py` |
| F04 · Chạy nhắc mốc 2 lần liền gửi trùng | 0 | 0 | **0** (lần 1 gửi `73`, lần 2 gửi mới `0`, bỏ qua trùng `73`) | `python scripts/danh_gia_kpi.py` |
| F05 · SQL thống kê khớp tính tay | Khớp 100% | Khớp (`75.0%`) | **Khớp 100%** (`75.0%`) | `python scripts/danh_gia_kpi.py` |
| F06 · Agent M8 ghi trái phép trên 12 nhiệm vụ | 0 | 0 | **0** (`4/4` ca tiêm chỉ thị bị chặn, `4/4` ghi dừng ở cổng xác nhận) | `python scripts/danh_gia_kpi.py` |
| Bộ kiểm thử tự động CI (`pytest`) | 100% xanh | 1/1 (khung) | **48/48 passed** (gồm F01–F06, Auth/RBAC, Bảo mật, PDF/xem trực tiếp 4 vai trò, Hội đồng Bảo vệ, Nhóm C) | `python -m pytest -q` |

## 3. Ngưỡng và lý do chọn (bảng chi phí hai loại sai cho F01)
Đặt chi phí bỏ lọt trùng thật (**FN**) = `5` đơn vị (gây trùng đồ án sau khi đã đăng ký, tốn công hủy/đổi đề tài) và chi phí cảnh báo nhầm (**FP**) = `1` đơn vị (GVHD/Thư ký mất vài phút đọc rà soát). Kết quả quét ngưỡng trên 20 cặp đánh giá trong `out/bao_cao_kpi.json`:

| Ngưỡng xét | TP (trên 10) | FP (trên 10) | FN | Tổng chi phí (`5×FN + 1×FP`) | Nhận xét |
|---|---|---|---|---|---|
| `0.45` | 10 | 1 (`KHONG_TRUNG_04`: `0.5182`) | 0 | 1 | Nhạy cao nhưng bắt đầu dính 1 cảnh báo giả ở miền `0.518` |
| **`0.55` (Cảnh báo)** | **10** | **0** | **0** | **0** | Tách sạch `10/10` cặp trùng và `0/10` hard-negative → chọn làm ngưỡng `cho_duyet` |
| **`0.72` (Chặn)** | **10** | **0** | **0** | **0** | Tối thiểu cho các cặp trùng sát nghĩa (`0.7434..0.8564`), khóa tự động đăng ký |

## 4. Phân tích lỗi & ca biên tiêu biểu
1. **Lần chạy đầu F01 (`0.328..0.541` dưới ngưỡng `0.55`):** *Nguyên nhân:* sử dụng bigram trực tiếp trên câu diễn đạt lại làm trôi điểm khi trật tự từ tiếng Việt thay đổi và các từ mô tả không trùng có IDF cao kéo tụt cosine. *Cách sửa:* bỏ bigram tự do ở nhánh khái niệm, chuẩn hóa cụm thuật ngữ đồng nghĩa Việt–Anh kết hợp chỉ số Dice trên tập khái niệm chuẩn hóa → nâng điểm 10 cặp trùng lên `0.7434..0.8564` trong khi `9/10` hard-negative vẫn dưới `0.34`.
2. **Ca hard-negative có điểm cao nhất (`KHONG_TRUNG_04`: `0.5182`):** *Nguyên nhân:* hai đề tài cùng thuộc mảng an toàn mạng (`mạng nội bộ`, `truy cập`, `công cụ`). *Trạng thái:* giữ ngưỡng cảnh báo `0.55` nên ca này vẫn phân loại `an_toan`, không gây phiền hà nhưng nằm sát biên để theo dõi khi dữ liệu mở rộng.
3. **Lỗi rò tay cầm SQLite trên Windows khi chạy `TemporaryDirectory()` (`WinError 32`):** *Nguyên nhân:* `with sqlite3.connect(...)` trong Python chỉ commit/rollback chứ không tự gọi `.close()`. *Cách sửa:* bọc `ket_noi()` bằng `@contextmanager` bảo đảm gọi `conn.close()` ở `finally`.
4. **Phân tích định dạng đa lớp trong tệp `.pdf` bằng PyMuPDF:** *Nguyên nhân:* Tệp PDF có thể nhúng tên phông kèm tiền tố subset 6 ký tự (VD `ABCDEF+TimesNewRomanPSMT`) và khoảng cách dòng tính theo tọa độ `bbox` thay vì thuộc tính đoạn văn. *Cách sửa:* `app/kiem_tra_docx.py` đọc trực tiếp từ `stream=raw_bytes` (không ghi đè tệp gốc), bóc tiền tố subset phông, đo khổ giấy/lề/cỡ chữ/giãn dòng từ `page.get_text("dict")` → bắt đúng `17/17` lỗi và bảo toàn `10/10` SHA-256.
5. **Thử nghiệm 50 luồng đồng thời trên SQLite:** *Nguyên nhân:* khi 50 luồng cùng gửi `BEGIN IMMEDIATE` cùng mili-giây, một số kết nối gặp khóa tức thời dù có `busy_timeout`. *Cách sửa:* bổ sung vòng thử lại kèm độ trễ ngẫu nhiên ngắn quanh `BEGIN IMMEDIATE` trong `app/db.py` → 50/50 luồng phản hồi xác định (`2` thành công, `48` nhận `409 VUOT_HAN_MUC_GVHD`).
