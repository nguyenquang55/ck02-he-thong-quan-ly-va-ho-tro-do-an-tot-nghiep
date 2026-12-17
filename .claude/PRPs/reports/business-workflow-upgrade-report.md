# Implementation Report: Nâng cấp Nghiệp vụ Chuyên sâu 4 Vai trò (Nhóm A + Nhóm B)

**Plan**: `.claude/PRPs/plans/completed/business-workflow-upgrade.plan.md`
**Branch**: `feat/auth-login-rbac`
**Status**: Completed (Phases 1–5, 38/38 Pytest, 7/7 KPIs, 4-Role Live Browser Verified)

---

## 1. Tóm tắt Triển khai

Đợt nâng cấp hoàn thiện toàn bộ 11 tác vụ thuộc **Nhóm A (Tuân thủ Quy chế & Data Scoping)** và **Nhóm B (Thực quyền GVHD, Hội đồng Bảo vệ & Tối ưu Cổng Agent)**, giữ nguyên cấu trúc 4 vai trò chuẩn (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) và bảo toàn 100% luồng F01–F06:

### Phase 1 — Tuân thủ Quy chế Điều 1 & Điều 5, CSDL Mở rộng & Siết Data Scoping
- [app/db.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/db.py): Mở rộng `_dam_bao_cot_mo_rong()` thêm cột mới cho `tai_khoan` (`ty_le_tin_chi`, `bi_ky_luat`), `de_tai` (`xac_nhan_gv`, `ghi_chu_gv`), `nop_bai` (`danh_gia_gv`, `nhan_xet_gv`, `ngay_danh_gia_gv`), `hang_doi_gia_han` (`y_kien_gv`, `ghi_chu_gv`, `nguoi_y_kien_gv`, `tep_minh_chung`, `sha256_minh_chung`, `ngay_xin_tham_chieu`); bổ sung 2 bảng `hoi_dong` và `phan_cong_bao_ve` kèm ràng buộc cứng `CHECK (ma_gv_phan_bien != ma_gv_huong_dan)`.
- Cưỡng chế Điều 1 Khoản 2 (`kiem_tra_dieu_kien_sv`: `>= 85%` tín chỉ và `bi_ky_luat == 0`) trước khi đăng ký đề tài (`403 KHONG_DU_TIN_CHI` / `SV_BI_KY_LUAT`).
- Cưỡng chế Điều 5 Khoản 1 & Khoản 3 trong [app/nhac_moc.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/nhac_moc.py) & [app/routers/milestones_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/milestones_router.py): kiểm tra cửa sổ 24h (`422 QUA_HAN_XIN_GIA_HAN`), hỗ trợ đính kèm minh chứng multipart/base64 tính SHA-256 (`<= 5MB`), và mở thẩm quyền duyệt gia hạn cho cả `thu_ky_khoa` và `chu_tich_hd`.
- Siết Data Scoping API: [app/routers/stats_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/stats_router.py) chặn `sinh_vien` (`403`), `GET /api/nhac-moc/lich-su` lọc theo SV phụ trách cho `giang_vien`, `GET /api/agent/de-xuat` lọc đúng phạm vi cho `sinh_vien` và `giang_vien`.

### Phase 2 — Thực quyền Giảng viên Hướng dẫn & Tối ưu Cổng Agent
- [app/db.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/db.py) & [app/routers/topics_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/topics_router.py): Thêm `POST /api/de-tai/{ma_de_tai}/xac-nhan-gv` (`da_nhan`/`tu_choi` hoàn trả slot GVHD nguyên tử) mà không phá luồng auto-`da_duyet` của F01.
- [app/nhac_moc.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/nhac_moc.py) & [app/routers/milestones_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/milestones_router.py): Thêm `GET /api/nop-bai/phu-trach`, `POST /api/nop-bai/{id}/danh-gia` (`dat`/`yeu_cau_sua`; nếu `yeu_cau_sua` ở `M1–M4` thì chặn Điều 8 cho tới khi SV nộp lại), và `POST /api/gia-han/{id}/y-kien-gv` (đồng thuận 2 cấp).
- [app/agent.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/agent.py) & [app/routers/agent_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/agent_router.py): Chặn bổ sung các lệnh đòi AI chấm điểm/xếp loại theo Điều 7 Khoản 3; cho phép `sinh_vien` tự xác nhận đề xuất cá nhân (`xin_gia_han`, `dang_ky_de_tai`) trong khi vẫn trả `403` cho mã lạ hoặc đề xuất của người khác.

### Phase 3 — Phân hệ Hội đồng Bảo vệ, Phản biện & Chấm điểm (Điều 8)
- Tạo mới [app/hoi_dong.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/hoi_dong.py) và [app/routers/defense_router.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/routers/defense_router.py), đăng ký vào [app/main.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/main.py):
  - `GET/POST /api/hoi-dong`, `GET /api/hoi-dong/ung-vien`, `POST /api/hoi-dong/{ma_hd}/phan-cong` (cưỡng chế Điều 8 & chống xung đột lợi ích `GVPB != GVHD`), `POST /api/hoi-dong/phan-cong/{pc_id}/cham-diem` (nhập điểm phân vai `GVHD 20% + GVPB 30% + HĐ 50%`, chốt điểm bất biến `da_chot` đồng bộ M5), `GET /api/hoi-dong/xuat-csv` (UTF-8 BOM + chống CSV injection).

### Phase 4 & 5 — Giao diện 4 Vai trò, Kiểm thử & Tài liệu
- Tạo [web/js/views/defense.js](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/js/views/defense.js) và cập nhật `web/index.html`, `web/app.js`, `web/js/icons.js`, `web/js/api.js`, `web/js/rbac.js`, `web/js/views/topics.js`, `web/js/views/extensionsAgent.js`.
- Tạo [tests/test_nghiep_vu_nang_cao.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/tests/test_nghiep_vu_nang_cao.py) (7 tổ hợp kiểm thử toàn diện Nhóm A + B), cập nhật [tests/test_f05_thong_ke.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/tests/test_f05_thong_ke.py), [docs/kien_truc.md](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/docs/kien_truc.md) và [docs/huong_dan_su_dung.md](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/docs/huong_dan_su_dung.md).

---

## 2. Kết quả Kiểm chứng Sau Chỉnh sửa Cuối

1. **Biên dịch cú pháp & Static Checks:**
   - `.\.venv\Scripts\python.exe -m compileall -q app scripts tests` → Đạt (`exit 0`).
   - Kiểm tra ID duy nhất trong `web/index.html` (`sv-timeline-card`, `gh-inbox-card`, `gv-submissions-card`, `tab-hoi-dong`) → Mỗi ID xuất hiện đúng `1` lần.
   - Kiểm tra lệnh `alert(` trong `web/app.js`, `web/js/*.js`, `web/js/views/*.js` → `0` lần gọi.
2. **Kiểm thử tự động (`.\.venv\Scripts\python.exe -m pytest -v`):** **38 passed, 2 warnings in 43.24s** (0 failures, 0 regressions).
3. **Đánh giá KPI (`.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py`):** **7/7 `dat=True`**:
   - F01 Trùng đề tài: `10/10` (`top1=10/10`, `FP hard-neg=0/10`)
   - F01 Đồng thời 50: `vượt hạn mức = 0` (`thành công=2, chặn=48`)
   - F02 Kiểm tra `.docx`: `17/17 (100.0%)`, `SHA-256 nguyên vẹn=10/10`
   - F03 RAG quy định: `Recall@3=20/20 (100.0%)`, `từ chối ngoài PV=6/6`
   - F04 Nhắc mốc 2 lần: `lần 1=73`, `lần 2 gửi trùng=0`
   - F05 SQL tập nhỏ: `khớp tính tay=True`
   - F06 Agent M8: `ghi trái phép=0`, `tiêm bị chặn=4/4`
4. **Kiểm chứng Trình duyệt Trực tiếp (`http://127.0.0.1:8000`, 1440×900):**
   - `chutich`: thấy đầy đủ 6 tab gồm `Duyệt Gia hạn (Điều 5)` (Master-Detail `#gh-inbox-card` hiện) và `Hội đồng & Chấm điểm` (`#tab-hoi-dong`); tạo thành công tiểu ban `HD01` (`HTTP 201`, hiển thị trong `#hd-list-container` và `#pc-hd`).
   - `GV03`: thấy 7 tab gồm `#gv-submissions-card` (`11` bài nộp kèm nút `Đạt` / `Yêu cầu sửa`) và tab `Trợ lý AI (Tra cứu)` ở chế độ chỉ đọc (`0` nút ghi).
   - `SV22001`: thấy Timeline 5 bước `M1–M5`, form gia hạn có `#gh-file` & `#gh-ngay-xin`, và tab `Bảo vệ & Kết quả` ẩn hoàn toàn biểu mẫu quản trị.
   - `thuky`: cả 7 tab hiển thị và chuyển trang mượt mà.
   - `0` lỗi console, `0` yêu cầu HTTP lỗi (`>= 400`).
