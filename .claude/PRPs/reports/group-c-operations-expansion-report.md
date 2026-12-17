# Implementation Report: Mở rộng Nghiệp vụ Nhóm C & Đồng bộ Tài liệu Bàn giao

**Plan**: `.claude/PRPs/plans/completed/group-c-operations-expansion.plan.md`
**Branch**: `feat/auth-login-rbac`
**Status**: Completed (Phases 1–4, 41/41 Pytest, 7/7 KPIs, 4-Role Live Browser Verified, Handover Docs Synced)

---

## 1. Tóm tắt Triển khai

Đợt mở rộng Nhóm C hoàn thiện 10 tác vụ trên 4 giai đoạn, giữ đúng 4 vai trò chuẩn (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) và không phá vỡ bất kỳ test/KPI nào trước đó:

### Phase 1 & 2 — Schema CSDL, 3 Service Nghiệp vụ & 3 Router API mới
- [app/db.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/db.py): Thêm 3 bảng (`dot_do_an`, `khieu_nai`, `de_tai_goi_y`) + indexes, hàm `lay_dot_hien_tai()` thay cho hằng số tĩnh trong `db.py`, `nhac_moc.py`, `hoi_dong.py`, và tự khởi tạo đợt mặc định `2026-HK2` + 5 đề tài gợi ý mẫu `GY001–GY005` (không đụng `so_sv_hien_tai`).
- **Quản trị Học kỳ ([app/quan_tri_dot.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/quan_tri_dot.py), [app/routers/terms_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/terms_router.py)):** Tạo đợt mới, kích hoạt đợt hiện tại, chỉnh ngày hạn 5 mốc `M1–M5` có kiểm tra thứ tự nghiêm ngặt `M1 < ... < M5` (`422 THU_TU_MOC_KHONG_HOP_LE`), đóng học kỳ lưu trữ nguyên tử (`da_duyet → luu_tru`, `cho_duyet → tu_choi`, tính lại `giang_vien.so_sv_hien_tai` theo Điều 3 Khoản 3 mà vẫn giữ đề tài lưu trữ để chống trùng 3 kỳ), và bổ sung lọc `dot` vào `GET /api/de-tai` & `GET /api/thong-ke/tong-quan`.
- **Khiếu nại SLA 48 giờ làm việc ([app/khieu_nai.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/khieu_nai.py), [app/routers/appeals_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/appeals_router.py)):** Hàm `tinh_han_sla_48h()` loại trừ Thứ 7 & Chủ nhật, data scoping theo vai trò, xử lý & ghi nhật ký kiểm toán (`xu_ly_khieu_nai`) theo Điều 10 Khoản 2.
- **Ngân hàng Đề tài gợi ý ([app/ngan_hang_de_tai.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/ngan_hang_de_tai.py), [app/routers/topic_bank_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/topic_bank_router.py)):** GVHD đăng/đóng-mở đề tài gợi ý (`1–5` suất); SV chọn đăng ký qua giao dịch `BEGIN IMMEDIATE` kiểm tra đầy đủ Điều 1 (`>= 85%` tín chỉ), chống trùng ngữ nghĩa, khóa đồng thời `da_nhan_suat < so_suat` và `so_sv_hien_tai < han_muc`, tự gán `xac_nhan_gv = 'da_nhan'`.

### Phase 3 & 4 — Giao diện 4 Vai trò, Kiểm thử & Đồng bộ Tài liệu Bàn giao
- Tạo [web/js/views/operations.js](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/js/views/operations.js), cập nhật `web/index.html`, `web/app.js`, `web/js/icons.js`, `web/js/api.js`, `web/js/rbac.js`, `web/js/views/topics.js`, `web/js/views/dashboard.js`, `web/js/views/overlays.js` (tích hợp cảnh báo SLA 48h trong Notification Drawer).
- Tạo [tests/test_nhom_c_van_hanh.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/tests/test_nhom_c_van_hanh.py) (3 bộ kiểm thử chuyên sâu gồm cô lập `TemporaryDirectory` cho test đóng học kỳ) và cập nhật `tests/test_f05_thong_ke.py`.
- Đồng bộ toàn bộ tài liệu bàn giao: `README.md`, `docs/SRS.md`, `docs/danh_gia.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`.

---

## 2. Kết quả Kiểm chứng Sau Chỉnh sửa Cuối

1. **Static & Cú pháp:** `compileall` exit `0`, các ID HTML mới (`card-topic-bank`, `tab-hoi-dong`, `tab-van-hanh`, `kn-inbox-card`, `card-term-mgmt`) đều xuất hiện đúng `1` lần, `0` lệnh gọi `alert(` trong JS.
2. **Kiểm thử tự động (`.\.venv\Scripts\python.exe -m pytest -v`):** **41 passed, 2 warnings in 45.14s** (0 failures, 0 regressions).
3. **Đánh giá KPI (`.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py`):** **7/7 `dat=True`**.
4. **Kiểm chứng Trình duyệt Trực tiếp (`http://127.0.0.1:8000`, 1440×900):**
   - `SV22001`: thấy đủ `5` đề tài gợi ý (`GY001–GY005`) với nút `Chọn đăng ký`, ẩn form đăng gợi ý; gửi thành công khiếu nại `KN0001` (`HTTP 201`) với hạn SLA 48h làm việc bỏ cuối tuần (`2026-12-21T10:00:13Z`, `"Còn 96.0h làm việc"`).
   - `GV03`: thấy form đăng đề tài gợi ý (ẩn ô GV của Thư ký) và không thấy `KN0001` của SV22001 (đúng data scoping).
   - `thuky`: bộ lọc `#filter-dot-tk` hiển thị `2026-HK2 (Hiện tại)`; Notification Drawer hiển thị cảnh báo `KN0001`; `#kn-inbox-card` Master-Detail và `#card-term-mgmt` (5 ô chỉnh ngày `M1–M5`) hoạt động đầy đủ.
   - `chutich`: xử lý được `KN0001` trong Master-Detail; `#card-term-mgmt` ở chế độ chỉ đọc (`0` form tạo đợt, `0` nút đóng học kỳ, `0` ô sửa ngày mốc).
   - `0` lỗi console, `0` yêu cầu HTTP lỗi (`>= 400`).
