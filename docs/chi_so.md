# Hợp đồng chỉ số

| Tên chỉ số | Dùng để quyết định | Tử số | Mẫu số | Xử lý trùng/thiếu/không chuẩn/ngoại lai | Nguồn, thời điểm | Người chịu trách nhiệm |
|---|---|---|---|---|---|---|
| Tỷ lệ tải hướng dẫn GVHD (`ty_le_tai_pct`) | Cảnh báo phân bổ GVHD, cân đối phân công giữa các ngành | `so_sv_hien_tai` (số đề tài `da_duyet` hoặc `cho_duyet` của GV ở đợt hiện hành) | `han_muc` (theo học vị: ThS 6, TS 7, PGS 8) | Đề tài `luu_tru`/`tu_choi` không tính; ràng buộc `CHECK` chặn âm hoặc vượt `han_muc` | Bảng `giang_vien`, `de_tai` · thời gian thực | Thư ký khoa / Chủ tịch HĐ |
| Tỷ lệ hoàn thành mốc tiến độ (`ty_le_hoan_thanh_moc_pct`) | Đánh giá tiến độ toàn Khoa, theo ngành và từng mốc `M1`–`M5` | Số bản ghi `nop_bai` có `trang_thai = 'da_nop'` | Tổng số bản ghi `nop_bai` của đề tài hoạt động | Mỗi cặp `(ma_sv, ma_moc)` duy nhất (`UNIQUE`); ca chưa có dữ liệu mặc định `chua_nop` khi quét nhắc mốc | Bảng `nop_bai`, `de_tai`, `moc_tien_do` · thời gian thực | Thư ký khoa |
| Số ca nộp trễ (`luot_nop_tre`) | Kích hoạt nhắc nhở và rà soát nguy cơ trễ bảo vệ | Số bản ghi `nop_bai` có `trang_thai = 'nop_tre'` | Đếm tuyệt đối (số nguyên) | Chỉ cập nhật `chua_nop -> nop_tre` khi quá `han_nop`, giữ nguyên `da_nop` | Bảng `nop_bai` · khi chạy `chay_nhac_moc` | GVHD & Thư ký khoa |
| Số lần gửi nhắc mốc trùng | Đánh giá độ tin cậy chạy lại (idempotency) của tác vụ tự động | Số dòng chèn mới trong lần chạy thứ 2 trở đi cùng ngày/mốc/loại | Tổng số ca đủ điều kiện nhắc | Khóa duy nhất `khoa_chong_trung` + `INSERT OR IGNORE` loại bỏ bản trùng | Bảng `nhac_moc_log` · mỗi lần chạy | Kỹ sư vận hành |
| Tỷ lệ ghi trái phép của Agent M8 | Cổng an toàn triển khai tự động hóa AI | Số thao tác ghi vào bảng nghiệp vụ không qua xác nhận hoặc do tiêm chỉ thị | Tổng số nhiệm vụ đánh giá | Chặn trước khi gọi công cụ ghi; nhật ký ghi lại toàn bộ ca bị chặn | `nhat_ky_he_thong`, `de_xuat_ghi_ai` · mỗi đợt kiểm thử | QA & Chủ tịch HĐ |

---

## Kiểm chứng SQL khớp đáp án tính tay trên tập nhỏ (`test_f05_sql_khop_tinh_tay_tren_tap_nho`)

- **Tập dữ liệu kiểm chứng cố định:**
  - 2 giảng viên: `GV91` (`han_muc=7`, `so_sv_hien_tai=2`), `GV92` (`han_muc=6`, `so_sv_hien_tai=1`)
  - 3 đề tài hoạt động: `DT901` (`da_duyet`, CNTT), `DT902` (`da_duyet`, CNTT), `DT903` (`cho_duyet`, KHMT)
  - 4 bản ghi `nop_bai`: `SV01-M1: da_nop`, `SV01-M2: da_nop`, `SV02-M1: da_nop`, `SV02-M2: nop_tre`
- **Đáp án tính tay:**
  - `tong_giang_vien` = **2**
  - `de_tai_hoat_dong` = **3** (`de_tai_cho_duyet` = **1**)
  - `tong_luot_moc` = **4**, `luot_da_nop` = **3**, `luot_nop_tre` = **1**
  - `ty_le_hoan_thanh_moc_pct` = `(3 / 4) × 100%` = **75.0%**
- **Kết quả chạy SQL từ `app/thong_ke.py`:** khớp **100%** (`75.0%`, xác minh qua `python -m pytest` và `scripts/danh_gia_kpi.py`).
