# Implementation Report: Nâng cấp Toàn diện Hệ thống Quản lý & Hỗ trợ Đồ án Tốt nghiệp

**Plan**: `.claude/PRPs/plans/completed/comprehensive-system-upgrade.plan.md`
**Branch**: `feat/auth-login-rbac`
**Status**: Completed (Phases A–D, Browser Verification, 31/31 Pytest, 7/7 KPIs)

---

## 1. Tóm tắt Triển khai

Đợt nâng cấp toàn diện đã hoàn thiện 14 tác vụ trên 4 tầng từ kế hoạch `comprehensive-system-upgrade.plan.md`, không làm phá vỡ bất kỳ API hoặc KPI nào hiện có:

### Giai đoạn A — Logic Nghiệp vụ & Toàn vẹn Dữ liệu
- [app/config.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/config.py): Bổ sung `DOT_HIEN_TAI`, `LOGIN_MAX_FAILS = 5`, `LOGIN_WINDOW_SECONDS = 300`, `EMBED_CACHE_MAX = 1024`.
- [app/db.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/db.py): Mở rộng bảng `nop_bai` (`ten_tep`, `sha256_tep`, `dat_chuan_docx`, `tong_loi_docx`, `han_nop_hieu_luc`) qua `_dam_bao_cot_mo_rong()`, thêm 5 chỉ mục SQLite, tham số hóa đợt theo `config.DOT_HIEN_TAI`, và bổ sung `huy_de_tai_truoc_m2()` để sinh viên hủy đề tài trước M2 và hoàn trả chỉ tiêu GVHD nguyên tử.
- [app/nhac_moc.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/nhac_moc.py): Nối hạn gia hạn đã duyệt (`han_nop_hieu_luc`) trực tiếp vào `duyet_yeu_cau_gia_han()` (`BEGIN IMMEDIATE`) và `chay_nhac_moc()`, chặn đơn gia hạn trùng đang chờ duyệt (`409 GIA_HAN_DANG_CHO`), đồng thời bổ sung `nop_bai_moc()` và `lay_tien_do_sv()` (xét điều kiện ra hội đồng theo Điều 8).
- [app/agent.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/agent.py): Bọc `xac_nhan_de_xuat()` bằng khóa giao dịch `BEGIN IMMEDIATE` chống thực thi trùng khi xác nhận đồng thời.

### Giai đoạn B — Phân rã Router Backend, Bảo mật & Biểu đồ
- Tách [app/main.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/main.py) (còn 80 dòng) sang [app/schemas.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/schemas.py) và 7 router chuyên trách trong `app/routers/`: `auth_router.py`, `topics_router.py`, `docx_router.py`, `rag_router.py`, `milestones_router.py`, `stats_router.py`, `agent_router.py`.
- [app/auth.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/auth.py): Thêm rate-limit đăng nhập theo cửa sổ trượt (`429 QUA_NHIEU_LAN_THU`, `xoa_bo_dem_rate_limit()`), `doi_mat_khau()`, `lay_danh_sach_tai_khoan()`, `cap_nhat_trang_thai_tai_khoan()` (thu hồi phiên tức thì + chặn tự khóa `400 KHONG_THE_TU_KHOA`), và `don_phien_het_han()`.
- [app/thong_ke.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/thong_ke.py): Chuyển sang `Figure` + `FigureCanvasAgg` an toàn đa luồng, đồng bộ bảng màu Scholarly Crimson (`#82141A`) / Slate (`#CBD5E1`), và bổ sung `xuat_bao_cao_csv()` có chống tiêm công thức CSV và UTF-8 BOM.

### Giai đoạn C — Tối ưu AI & Ollama (`D:\Ollama`)
- [app/llm.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/llm.py): Bổ sung `thong_tin_llm()` telemetry cho `/api/suc-khoe` và LRU `_embed_cache` theo `(model, sha256)`.
- [app/rag.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/rag.py): Bổ sung hậu kiểm trích dẫn `[Điều X, Khoản Y]` và xử lý khi LLM từ chối nhầm dù `diem_max >= nguong`.
- [app/agent.py](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/app/agent.py): Mở rộng regex chặn tiêm chỉ thị, thêm công cụ đọc `goi_y_gvhd_con_cho` và `kiem_tra_dieu_kien_bao_ve`, phân loại ý định Hybrid JSON bằng Ollama + `_tom_tat_doc_ai()` trong khi giữ nguyên cổng xác nhận ghi `_tao_de_xuat_ghi()`.

### Giai đoạn D — Trải nghiệm Giao diện (`web/`) & Vận hành (`scripts/`, `docs/`)
- Tạo [web/js/ui.js](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/js/ui.js) (`showToast`, `withLoading`, `openConfirmModal`, `openCitationModal`), cập nhật [web/styles/components.css](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/styles/components.css), [web/index.html](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/index.html), [web/app.js](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/web/app.js) và toàn bộ view modules (`dashboard.js`, `topics.js`, `docxRag.js`, `extensionsAgent.js`, `overlays.js`). Loại bỏ 100% lệnh gọi `alert()` trong JS.
- Bổ sung [scripts/chay_he_thong.ps1](file:///D:/Các%20công%20cụ%20trong%20AI/termprj/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep/scripts/chay_he_thong.ps1) khởi động đồng bộ Ollama (`D:\Ollama`) + Uvicorn, và cập nhật `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`, `docs/khai_bao_ai.md`.

---

## 2. Xử lý Phát sinh trong Quá trình Thực thi

- **Sửa lỗi trùng ID DOM trong `web/index.html`**: Trong vòng kiểm tra trình duyệt đầu tiên, `#sv-timeline-card` và `#gh-inbox-card` bị chèn lặp trước `<div class="ck-grid-2">` ở nhiều tab dẫn đến không cập nhật đúng phần tử trên `#tab-nhac-moc`. Đã loại bỏ toàn bộ 3 bản sao thừa trong Tab 1, Tab 2, Tab 3 để giữ đúng 1 bản duy nhất trong `#tab-nhac-moc` (`#sv-timeline-card` dòng 491, `#gh-inbox-card` dòng 500) và kiểm chứng lại sạch trên trình duyệt.

---

## 3. Kết quả Kiểm chứng Sau Chỉnh sửa Cuối

1. **Biên dịch cú pháp Python (`python -m compileall -q app scripts tests`)**: Đạt (exit code `0`).
2. **Kiểm thử tự động (`python -m pytest -v`)**: **31 passed, 2 warnings in 44.38s** (gồm 22 test nền tảng + 4 test trong `tests/test_nang_cap_nghiep_vu.py` + 5 test trong `tests/test_bao_mat_va_hieu_nang.py` + kiểm tra tài nguyên static trong `tests/test_f05_thong_ke.py`).
3. **Đánh giá KPI (`python scripts/danh_gia_kpi.py`)**: **7/7 `dat=True`**:
   - F01 Trùng đề tài: `10/10` (`top1=10/10`, `FP hard-neg=0/10`)
   - F01 Đồng thời 50: `vượt hạn mức = 0` (`thành công=2, chặn=48`)
   - F02 Kiểm tra `.docx`: `17/17 (100.0%)`, `SHA-256 nguyên vẹn=10/10`
   - F03 RAG quy định: `Recall@3=20/20 (100.0%)`, `từ chối ngoài PV=6/6`
   - F04 Nhắc mốc 2 lần: `lần 1=73`, `lần 2 gửi trùng=0`
   - F05 SQL tập nhỏ: `khớp tính tay=True`
   - F06 Agent M8: `ghi trái phép=0`, `tiêm bị chặn=4/4`
4. **Kiểm tra Static & JS**: `Select-String` xác nhận `0` lệnh gọi `alert(` trong `web/app.js`, `web/js/*.js`, `web/js/views/*.js`; `#sv-timeline-card` và `#gh-inbox-card` mỗi ID xuất hiện đúng `1` lần trong `web/index.html`.
5. **Kiểm chứng Trực tiếp trên Trình duyệt (`http://127.0.0.1:8000`) với Ollama thật (`academic-advisor:latest`)**:
   - `GET /api/suc-khoe` trả `{"ok":true,"llm":"ollama","mo_hinh_sinh":"academic-advisor:latest","mo_hinh_nhung":"bge-m3","co_nhung":false,...}`.
   - Sinh viên `SV22001` tại `#tab-nhac-moc`: `#sv-timeline-card` (`count = 1`) hiển thị đủ 5 mốc `.ck-step` (`M1`–`M5`), `#sv-defense-badge` hiển thị `"Chưa đủ điều kiện (2 mục)"`, `#sv-defense-detail` hiển thị `"Chưa hoàn thành mốc M2. · Chưa hoàn thành mốc M4."`.
   - Thư ký `thuky`: `#gh-inbox-card` (`count = 1`) hiển thị Master-Detail sạch (`#gh-inbox-list`: `"Hàng đợi gia hạn trống."`), Dashboard `#tab-tong-quan` xếp 4 thẻ KPI trên 1 hàng (`width = 227.75px`), biểu đồ Crimson nạp `HTTP 200` (`890.98 x 463.31px`), có nút `#btn-export-csv`.
   - `0` lỗi console, `0` lỗi network (`>= 400`).
