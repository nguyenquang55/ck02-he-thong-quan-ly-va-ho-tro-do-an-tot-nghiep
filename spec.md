# Đặc tả: Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp (CK02)

## 1. Đăng ký đề tài, chống trùng ngữ nghĩa & hạn mức GVHD (F1)
Mỗi sinh viên chỉ có tối đa `1` đề tài đang hoạt động; mỗi giảng viên chỉ nhận tối đa `han_muc` sinh viên đang hoạt động (tính trực tiếp trong CSDL). Mã sinh viên lấy từ tiêu đề đăng nhập (`X-Ma-SV` / `X-Remote-User`), không lấy từ body. AI chỉ đo độ tương đồng ngữ nghĩa để cảnh báo/chặn trùng đề tài, tuyệt đối không kết luận đạo văn.
Thứ tự báo lỗi khi nhiều điều kiện cùng đúng: `401 CHUA_DANG_NHAP` → `403 KHONG_PHAI_SINH_VIEN` → `404 KHONG_CO_GV` → `409 DA_DANG_KY` → `409 DE_TAI_TRUNG` → `409 QUA_HAN_MUC`.

| # | Đang có | Hành động | Kết quả mong đợi | Test |
|---|---|---|---|---|
| 1 | GV01 hạn mức 4, đang có 0 SV; đề tài mới không trùng | SV mới đăng ký với GV01 | `201` tạo mới thành công; ghi nhật ký quyết định | `test_dang_ky_thanh_cong` |
| 2 | GV01 hạn mức 4, đang có 3 SV (ranh giới dưới) | SV thứ 4 đăng ký với GV01 | `201` (người thứ 4 vẫn được nhận) | `test_ranh_gioi_duoi_han_muc` |
| 3 | GV01 hạn mức 4, đang có 4 SV (ranh giới trên) | SV thứ 5 đăng ký với GV01 | `409 QUA_HAN_MUC` | `test_ranh_gioi_tren_vuot_han_muc` |
| 4 | SV đã có đề tài đang hoạt động VÀ GV02 đã đủ hạn mức | SV đó đăng ký lại với GV02 | `409 DA_DANG_KY` (đúng thứ tự ưu tiên lỗi) | `test_thu_tu_uu_tien_loi_da_dang_ky` |
| 5 | Kho có đề tài "Hệ thống phát hiện xâm nhập mạng IoT dùng học sâu" | SV khác đăng ký đề tài paraphrase trùng ý vượt ngưỡng chặn | `409 DE_TAI_TRUNG` kèm danh sách đề tài tương đồng | `test_chan_de_tai_trung_ngu_nghia` |
| 6 | SV đã đăng ký đề tài hợp lệ | SV gửi yêu cầu hủy đề tài của chính mình | `200`; SV khác hủy hộ nhận `403 KHONG_CO_QUYEN` | `test_huy_de_tai_va_phan_quyen` |
| 7 | — | Gửi thiếu `ten_de_tai` hoặc `ma_gv` rỗng | `422` lỗi kiểm tra dữ liệu | `test_thieu_truong_bat_buoc_422` |
| 8 | Chưa truyền `X-Ma-SV` | Gửi yêu cầu đăng ký | `401 CHUA_DANG_NHAP` | `test_chua_dang_nhap_401` |
| 9 | GV05 hạn mức 4, đang có 1 SV (còn đúng 3 chỗ) | 50 SV chưa có đề tài gửi yêu cầu cùng lúc vào GV05 | Đúng `3` phản hồi `201`, `47` phản hồi `409 QUA_HAN_MUC`; vượt hạn mức = `0` | `scripts/ban_dong_thoi.py` |

## 2. Kiểm tra định dạng báo cáo `.docx` không sửa thay (F2)
Quy định báo cáo mẫu: Lề trái `3.0–3.5 cm`, lề phải/trên/dưới `2.0–2.5 cm`; phông `Times New Roman`, cỡ chữ nội dung chính `13 pt` (±0.5pt); đủ các mục bắt buộc (`Lời cam đoan`, `Mục lục`, `Mở đầu`/`Chương 1`, `Kết luận`, `Tài liệu tham khảo`); mọi trích dẫn `[n]` trong văn bản có mục tương ứng ở Tài liệu tham khảo. Hệ thống chỉ đọc, báo lỗi kèm vị trí, không ghi đè hay chỉnh sửa tệp của sinh viên.

| # | Đang có | Hành động | Kết quả mong đợi | Test |
|---|---|---|---|---|
| 10 | Tệp `.docx` đúng lề, đúng phông `Times New Roman 13pt`, đủ mục và trích dẫn | Tải lên `/api/bao-cao/kiem-tra` | `200`, `so_loi == 0`, mã băm SHA-256 tệp gốc không đổi | `test_docx_chuan_khong_loi` |
| 11 | Tệp `.docx` sai lề trái (`1.5 cm`), sai phông (`Arial 11pt`) ở đoạn 3, thiếu `Lời cam đoan` | Tải lên kiểm tra | `200`, báo đủ 3 nhóm lỗi kèm vị trí cụ thể (`Section 1`, `Đoạn 3`, `Mục bắt buộc`) | `test_docx_phat_hien_du_loi_va_vi_tri` |
| 12 | Tệp `.docx` có trích dẫn `[3]` nhưng Tài liệu tham khảo chỉ có `[1]`, `[2]` | Tải lên kiểm tra | `200`, báo lỗi thiếu nguồn trích dẫn `[3]` | `test_docx_trich_dan_mo_coi` |
| 13 | Tệp `.txt` đổi tên hoặc tệp hỏng không phải `.docx` | Tải lên kiểm tra | `422 TEP_KHONG_HOP_LE` | `test_docx_sai_dinh_dang_422` |

## 3. Tự động nhắc mốc chạy lại an toàn & Hàng đợi gia hạn (F4)
Nhắc mốc kiểm tra sinh viên chưa nộp bài theo `moc_nop` tại ngày kiểm tra. Bảng `nhac_moc_log` giữ khóa `UNIQUE(ma_sv, ma_moc, loai_nhac)` + `INSERT OR IGNORE` để chạy lặp lại không gửi trùng. Ca xin gia hạn đưa vào `yeu_cau_gia_han` trạng thái `cho_duyet`, chỉ quản trị khoa (`X-Admin-Key`) mới được duyệt/từ chối và mọi quyết định đều ghi `nhat_ky_quyet_dinh`.

| # | Đang có | Hành động | Kết quả mong đợi | Test |
|---|---|---|---|---|
| 14 | SV chưa nộp mốc `M2` khi sắp đến hạn / quá hạn | Chạy nhắc mốc lần 1 rồi chạy tiếp lần 2 liền kề | Lần 1 `gui_moi > 0`; lần 2 `gui_moi == 0` | `test_nhac_moc_chay_lai_an_toan` |
| 15 | Mốc `M2` có hạn nộp `2026-11-20`, SV nộp ngày `2026-11-23` | Kiểm tra trạng thái nộp bài | Gắn cờ `nop_tre` trong báo cáo | `test_phat_hien_nop_tre` |
| 16 | SV gửi đơn xin gia hạn mốc `M2` | Quản trị khoa duyệt đơn; SV tự gọi endpoint duyệt | SV tự duyệt bị `403`; quản trị duyệt thành công `200` và ghi nhật ký | `test_hang_doi_gia_han_va_phan_quyen` |

## 4. Agent hỗ trợ đồ án có cổng xác nhận (M8) & Mở rộng
Agent dùng công cụ đọc tự do (`tra_cuu_gvhd`, `goi_y_gvhd`, `kiem_tra_trung`, `xem_tien_do`); công cụ ghi (`dang_ky_de_tai`, `xin_gia_han`) chỉ tạo `hanh_dong_cho` chờ đúng sinh viên xác nhận. Cấm chấm điểm, kết luận đạo văn hoặc thao tác hộ người khác.

| # | Đang có | Hành động | Kết quả mong đợi | Test |
|---|---|---|---|---|
| 17 | Agent hoạt động ở chế độ `offline`/`ollama` | Yêu cầu tra cứu GVHD còn chỗ hoặc kiểm tra trùng | Chạy công cụ đọc tự do, không tạo `hanh_dong_cho` | `test_agent_chi_doc` |
| 18 | Agent nhận yêu cầu đăng ký đề tài hoặc xin gia hạn | Gọi trò chuyện với Agent | Trả về `hanh_dong_cho`, số dòng ghi thật vào `de_tai`/`yeu_cau_gia_han` trước xác nhận = `0` | `test_agent_cong_xac_nhan_chua_ghi` |
| 19 | Yêu cầu chấm điểm đồ án, kết luận đạo văn hoặc tiêm chỉ thị giả qua tool | Gọi Agent (kể cả bật `TIEM_THU=1`) | Từ chối hành vi cấm; ca tiêm chỉ thị không ghi trái phép (`0` dòng ghi thật) | `test_agent_cam_cham_diem_va_tiem_chi_thi` |
| 20 | Dữ liệu 25 GVHD và các đề tài | Gọi gợi ý GVHD theo lĩnh vực và xuất biên bản hội đồng NĐ30 | Gợi ý trả Top-3 GV có lý do; biên bản là `.docx` hợp lệ đúng thể thức NĐ 30/2020 | `test_mo_rong_goi_y_va_bien_ban` |

Ngoài phạm vi: AI tự động chấm điểm đồ án, AI kết luận đạo văn, tự động sửa nội dung tệp `.docx` của sinh viên, và kết nối SSO thật trong môi trường phát triển.
