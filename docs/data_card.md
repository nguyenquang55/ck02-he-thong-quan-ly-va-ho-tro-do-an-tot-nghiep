# Thẻ dữ liệu (Data card) — CK02

| Mục | Nội dung |
|---|---|
| Tên bộ dữ liệu, phiên bản | Bộ dữ liệu mô phỏng Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp CK02, v1.0 |
| Nguồn | **[MÔ PHỎNG]** Tái lập hoàn toàn bằng `python scripts/sinh_du_lieu.py` với `SEED = 2026` (không dùng dữ liệu thật) |
| Kích thước, các bảng, các cột | • `giang_vien.csv`: 25 dòng (`ma_gv, ho_ten, hoc_vi, nganh, linh_vuc, han_muc`)<br>• `sinh_vien.csv`: 260 dòng (`ma_sv, ho_ten, lop, nganh`)<br>• `de_tai.csv`: 200 dòng (`ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai`)<br>• `cap_trung_nhan.json`: 10 cặp đề tài trùng ngữ nghĩa có nhãn<br>• `moc_nop.csv`: 4 mốc (`ma_moc, ten_moc, han_nop, bat_buoc`)<br>• `nop_bai.csv`: 504 dòng (`ma_sv, ma_moc, ngay_nop, tep_bao_cao, trang_thai`)<br>• `bao_cao_mau/BC01..BC10.docx` + `bao_cao_nhan.json`: 10 tệp báo cáo mẫu<br>• `quy_che_do_an.md` (12 Điều), `cau_hoi_vang.json` (25 câu), `cau_hoi_ngoai.json` (10 câu), `dong_nghia.json`, `nhiem_vu_agent.json` (12 nhiệm vụ) |
| Lỗi/ca đặc biệt cài sẵn và nhãn | • 10 cặp đề tài trùng ngữ nghĩa (diễn đạt lại khác từ khóa trong `de_tai.csv` & `cap_trung_nhan.json`)<br>• `nop_bai.csv` cài 4 lỗi hồ sơ dữ liệu: trùng dòng (2 cặp, 1 cặp khác chữ hoa/thường), `ma_moc` viết thường không chuẩn (2 dòng), trống `ngay_nop` (2 dòng), sinh viên lạ `22029998`, `22029999` (2 dòng)<br>• `bao_cao_mau/`: 2 tệp chuẩn (`BC01`, `BC02`), 8 tệp cài lỗi lề trang, phông chữ, cỡ chữ, thiếu mục, trích dẫn mồ côi (`bao_cao_nhan.json`)<br>• `GV05` để sẵn `5/8` chỗ (còn 3 chỗ trống) + 60 SV chưa đăng ký để kiểm thử 50 yêu cầu đồng thời |
| Cách chia train/kiểm | Bộ đề tài và câu hỏi vàng dùng cho đánh giá cố định trước khi tinh chỉnh ngưỡng; tách riêng tập ngưỡng và tập kiểm khi tối ưu (ghi rõ trong `docs/danh_gia.md`) |
| Dữ liệu cá nhân? Biện pháp ẩn danh | 100% họ tên, mã SV, mã GV sinh ngẫu nhiên từ danh sách họ/đệm/tên phổ biến [MÔ PHỎNG]; không thu thập hay lưu dữ liệu cá nhân thật |
| Thời hạn lưu, người được xem | Dữ liệu mô phỏng lưu phục vụ học phần CSE3051; thiết kế triển khai thật lưu nhật ký 2 năm học, chỉ SV/GVHD/Thư ký khoa/Chủ tịch HĐ được xem đúng phạm vi vai trò |
| Hạn chế, thiên lệch đã biết | Tên đề tài và báo cáo `.docx` là văn bản tổng hợp mô phỏng ngắn hơn đồ án thật; tập 10 cặp trùng không đại diện cho mọi biến thể đạo văn ngoài thực tế |
