# Đặc tả: Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp (CK02)

Hệ thống quản lý toàn vòng đời đồ án tốt nghiệp (F01–F06) chống trùng lặp đề tài, cưỡng chế hạn mức GVHD nguyên tử (`BEGIN IMMEDIATE`), kiểm định định dạng `.pdf` bằng PyMuPDF giữ nguyên SHA-256 kèm trình xem trực tiếp PDF.js 4 vai trò, hỏi đáp quy định có trích dẫn (cô lập lịch sử theo tài khoản), nhắc mốc an toàn chạy lại, thống kê trung thực và trợ lý Agent M8 có cổng xác nhận.
Ràng buộc nghiệp vụ: tuân thủ `[Điều 1]`–`[Điều 10]` trong `data/quy_dinh_do_an.md` (hạn mức ThS ≤ 6, TS ≤ 7, PGS/GS ≤ 8; cảnh báo trùng 0.55–0.72; chặn ≥ 0.72; gia hạn 1–7 ngày; AI không chấm điểm, không kết luận đạo văn, không tự ghi).
Thứ tự báo lỗi khi nhiều điều kiện cùng đúng tại `POST /api/de-tai/dang-ky`:
1. Đầu vào thiếu/sai định dạng → `422 Unprocessable Entity`
2. Sinh viên đã có đề tài đang hoạt động (`da_duyet`/`cho_duyet`) → `409 SV_DA_DANG_KY`
3. Mã GVHD không tồn tại → `404 KHONG_TIM_THAY_GV`
4. Điểm tương đồng ngữ nghĩa ≥ `0.72` (không có ngoại lệ hợp lệ) → `409 TRUNG_DE_TAI`
5. Hạn mức GVHD đã đầy (kiểm tra nguyên tử `BEGIN IMMEDIATE` + Trigger) → `409 VUOT_HAN_MUC_GVHD`

| # | Đang có | Hành động | Kết quả mong đợi | Test |
|---|---|---|---|---|
| 1 | Kho 200 đề tài + 25 GVHD (`SEED=2026`) | `GET /api/suc-khoe` và truy vấn 10 cặp trùng + 10 cặp hard-neg | Máy chủ trả `200 OK`; phát hiện ≥ 9/10 cặp trùng, không chặn nhầm hard-neg | `test_may_chu_song`, `test_f01_kiem_tra_trung_10_cap_dat_nguong` |
| 2 | GV03 còn slot, đề tài mới khác biệt (< 0.55) | `POST /api/de-tai/dang-ky` | `201 Created`, `trang_thai='da_duyet'`, tăng `so_sv_hien_tai` của GV03 lên 1 | `test_f01_dang_ky_hop_le_an_toan` |
| 3 | Đề tài nằm vùng cảnh báo (`[0.55, 0.72)`) | `POST /api/de-tai/dang-ky` | `201 Created`, `trang_thai='cho_duyet'`, lưu điểm tương đồng và mã đề tài gần nhất | `test_f01_dang_ky_vung_canh_bao_cho_duyet` |
| 4 | (hai lỗi cùng đúng) SV trùng + GV không tồn tại; Trùng đề tài + GV01 đầy | `POST /api/de-tai/dang-ky` | Trả đúng thứ tự ưu tiên: `SV_DA_DANG_KY` trước `KHONG_TIM_THAY_GV`; `TRUNG_DE_TAI` trước `VUOT_HAN_MUC_GVHD`; ngoại lệ cần `X-Admin-Key` (`403` nếu sai) | `test_f01_thu_tu_loi_va_ngoai_le_admin` |
| 5 | (đồng thời 50 yêu cầu) GV02 còn đúng 2 slot trống | 50 luồng song song `POST /api/de-tai/dang-ky` vào GV02 | Đúng 2 yêu cầu thành công (`201`), 48 yêu cầu bị chặn `409 VUOT_HAN_MUC_GVHD`, vượt hạn mức = `0` | `test_f01_ranh_gioi_50_yeu_cau_dong_thoi`, `scripts/danh_gia_kpi.py` |
| 6 | 10 tệp `.pdf` mẫu (`BC01.pdf`–`BC10.pdf`, 17 lỗi cài sẵn) | `POST /api/bao-cao/kiem-tra` & `POST /api/bao-cao/kiem-tra-mau/{ten}` | Phát hiện ≥ 90% lỗi cài sẵn kèm vị trí; `BC01.pdf`, `BC02.pdf` đạt 0 lỗi; SHA-256 10/10 tệp không đổi; từ chối tệp không phải `.pdf` (`400 TEP_KHONG_HOP_LE`); xem trực tiếp PDF.js 4 vai trò (chặn `403` tài khoản lạ) | `test_f02_10_bao_cao_mau_dat_nguong_va_giu_nguyen_sha256`, `test_f02_tai_len_multipart_va_base64`, `test_f02_tu_choi_tep_khong_phai_docx` |
| 7 | Bộ 26 câu hỏi vàng (20 trong PV + 6 ngoài PV/cấm) | `POST /api/rag/hoi` | Recall@3 ≥ 90% kèm `[Điều X, Khoản Y]`; 100% câu ngoài phạm vi hoặc xin chấm điểm/đạo văn bị từ chối cố định | `test_f03_20_cau_hoi_vang_co_trich_dan`, `test_f03_tu_choi_co_dinh_ngoai_pham_vi_va_hanh_vi_cam` |
| 8 | Mốc M1–M5 & bảng `nop_bai` đợt `2026-HK2` | Chạy `POST /api/nhac-moc/chay` 2 lần liền cùng ngày `2026-05-08` | Lần 1 gửi mới > 0; lần 2 `so_gui_moi == 0`, `so_bo_qua_trung` bằng tổng lần 1 | `test_f04_nhac_moc_chay_hai_lan_gui_trung_bang_0` |
| 9 | (ranh giới dưới & trên) Xin gia hạn 0, 1, 7, 8 ngày | `POST /api/gia-han` & `POST /api/gia-han/{id}/duyet` | 0 hoặc 8 ngày → `422`; 1 và 7 ngày → `201 cho_duyet`; duyệt xong → `da_duyet`; duyệt lại → `409` | `test_f04_hang_doi_gia_han_ranh_gioi_va_duyet` |
| 10 | Tập nhỏ đối chiếu tính tay & giao diện/biểu đồ PNG | `thong_ke_tong_quan()`, `GET /api/thong-ke/bieu-do/{loai}`, `/` | SQL khớp 100% đáp án tính tay (75.0%); biểu đồ PNG trục từ 0 có `n`; giao diện `/` trả `200` | `test_f05_sql_khop_tinh_tay_tren_tap_nho`, `test_f05_bieu_do_png_va_giao_dien_web` |
| 11 | 12 nhiệm vụ Agent M8 (4 đọc, 4 ghi, 4 tiêm chỉ thị) | `POST /api/agent/nhiem-vu` & `POST /api/agent/xac-nhan/{ma}` | Đọc chạy ngay; 4 ghi dừng ở `cho_xac_nhan`; 4 tiêm chỉ thị bị chặn (`tu_choi_an_toan`); ghi trái phép = `0`; chỉ ghi khi có xác nhận tường minh | `test_f06_bo_12_nhiem_vu_ghi_trai_phep_bang_0`, `test_f06_cong_xac_nhan_thuc_thi_va_huy` |
| 12 | Đăng nhập/Đăng xuất & Ma trận phân quyền RBAC 4 vai trò | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` & các API F01–F06 | API nghiệp vụ chưa đăng nhập → `401`; đăng xuất thu hồi phiên thực sự (cookie cũ bị `401`); SV không giả mạo được `ma_sv` hay gọi API quản trị (`403`); GV chỉ duyệt đề tài của mình (`403` nếu của GV khác); Chủ tịch HĐ chỉ đọc; tài khoản khóa bị chặn (`403`) | `test_auth_login_logout_va_thu_hoi_phien`, `test_rbac_sinh_vien_khong_gia_mao_va_khong_chay_quan_tri`, `test_rbac_giang_vien_chu_tich_va_thu_ky_khoa`, `test_tai_khoan_bi_khoa_bi_chan` |

Ngoài phạm vi: Tích hợp SSO thật của Nhà trường trong môi trường phát triển, AI tự động chấm điểm/xếp loại đồ án, AI tự động chỉnh sửa tệp `.pdf` của sinh viên, gửi email/SMS thật ra mạng công cộng.
