# Hợp đồng chỉ số — CK02

| Tên chỉ số | Dùng để quyết định | Tử số | Mẫu số | Xử lý trùng / thiếu / không chuẩn / ngoại lai | Nguồn, thời điểm | Người chịu trách nhiệm |
|---|---|---|---|---|---|---|
| `TL_SV_CO_DE_TAI` | Đánh giá mức độ bao phủ đăng ký đề tài toàn đợt | Số `ma_sv` duy nhất có đề tài `trang_thai != 'da_huy'` | Tổng sinh viên trong `sinh_vien` | Bỏ đề tài đã hủy (`da_huy`); khóa partial unique ngăn trùng SV | `de_tai.csv`, `sinh_vien.csv` | Kỹ sư AI/Dữ liệu |
| `TL_LAP_DAY_HAN_MUC` | Cân đối phân bổ chỉ tiêu giảng viên hướng dẫn | Tổng đề tài `trang_thai != 'da_huy'` | Tổng `han_muc` của 25 giảng viên trong `giang_vien` | Chỉ tính đề tài hoạt động; `han_muc > 0` bắt buộc bằng `CHECK` | `de_tai.csv`, `giang_vien.csv` | Thư ký khoa |
| `TL_NOP_DUNG_HAN_M2` | Theo dõi tiến độ nộp giữa kỳ thực chất theo ngành/khoa | Số `ma_sv` có đề tài hoạt động nộp `M2_TIEN_DO_GIUA_KY` với `ngay_nop <= han_nop` | Số đề tài đang hoạt động (`trang_thai != 'da_huy'`) | **Trùng:** `COUNT(DISTINCT ma_sv)`; **Không chuẩn:** `UPPER(TRIM(ma_moc))`; **Thiếu:** loại `ngay_nop` rỗng/khoảng trắng; **Ngoại lai:** `JOIN de_tai` loại người lạ | `nop_bai.csv`, `moc_nop.csv`, `de_tai.csv` | Kỹ sư AI/Dữ liệu |

## Kiểm chứng SQL trên tập nhỏ có đáp án tính tay (`scripts/kiem_tap_nho.py`)
Tập nhỏ gồm:
- `giang_vien`: `GV1` (hạn mức 2), `GV2` (hạn mức 3) → tổng hạn mức = `5`.
- `sinh_vien`: `S1, S2, S3, S4` → tổng SV = `4`.
- `de_tai`: `D1 (S1, GV1)`, `D2 (S2, GV1)`, `D3 (S3, GV2)` → `3` đề tài hoạt động.
- `nop_bai` (mốc `M2_TIEN_DO_GIUA_KY`, hạn `2026-11-20`):
  - `S1` nộp `2026-11-19` (đúng hạn) + `1` dòng trùng chữ thường `m2_tien_do_giua_ky`
  - `S2` nộp `2026-11-25` (nộp trễ)
  - `S3` có ô `ngay_nop` trống (`""`) → tính là chưa hợp lệ
  - `S_LA` không có đề tài (người lạ) → bị loại

**Đáp án tính tay:**
- `TL_SV_CO_DE_TAI` = `3 / 4 = 75.0%`
- `TL_LAP_DAY_HAN_MUC` = `3 / 5 = 60.0%`
- `TL_NOP_DUNG_HAN_M2` = `1 / 3 = 33.3%` (`S1` chỉ đếm 1 lần sau khử trùng).
