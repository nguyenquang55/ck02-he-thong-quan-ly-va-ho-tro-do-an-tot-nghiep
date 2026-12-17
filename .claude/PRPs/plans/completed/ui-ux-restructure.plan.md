# Plan: Tái cấu trúc Giao diện (UI/UX Information Architecture & Workspace Redesign) cho 4 Vai trò

## Summary
Kế hoạch này tái cấu trúc toàn diện tầng giao diện Frontend (`web/`) dựa trên kết quả kiểm toán UX thực tế (`web/index.html` 959 dòng với 8 tab quá tải chiều dọc và 9 form tạo mới phơi trần), **không thay đổi bất kỳ API backend hay lược đồ CSDL nào** (bảo toàn 100% 11 routers, 41/41 `pytest` và 7/7 KPI). Trọng tâm gồm 4 trụ cột: (1) **Trang chủ Hành động thích ứng theo vai trò (Role-Adaptive Home)** cho cả 4 vai trò (Sinh viên thấy *Đồ án của tôi + Timeline 5 mốc có nút nộp thẳng*; Giảng viên thấy *Bàn làm việc 4 nhóm việc tồn đọng*; Thư ký/Chủ tịch thấy *Dashboard KPI*); (2) **Tái tổ chức Sidebar 3 nhóm + Sub-tabs ngang (`ck-subtabs`)** chấm dứt cuộn dài, hợp nhất kiểm định `.docx` với tiến độ/nộp mốc, hợp nhất RAG + Agent thành trung tâm *Trợ lý AI*, tách sạch *Khiếu nại SLA 48h* và *Quản trị & Kiểm toán*; (3) **Progressive Disclosure qua Slide-over Form Drawers (`520px`)** cho toàn bộ 6 luồng tạo mới + **Modal Chấm điểm Hội đồng thông minh** tính thử điểm `20/30/50%` real-time (rút bảng Hội đồng từ 9 cột chật hẹp xuống 6 cột thoáng); và (4) **Global Term Pill** trên Header, bỏ `#role-banner` lặp lại trên từng tab và bỏ cuộn lồng nhau ở bảng có phân trang.

## User Story
As a sinh viên, giảng viên hướng dẫn, thư ký khoa, hoặc chủ tịch hội đồng,
I want đăng nhập vào thấy ngay màn hình việc cần làm của riêng vai trò mình, mỗi màn hình gọn gàng theo sub-tabs không phải cuộn qua nhiều biểu mẫu trống, và mọi thao tác tạo mới/chấm điểm mở trong Drawer/Modal tập trung,
So that tôi hoàn thành thao tác hàng ngày nhanh gấp đôi, không bị rối thông tin trên màn hình laptop `1280–1440px` và không bị đứt mạch giữa các bước nghiệp vụ.

## Problem → Solution
- **Trang chủ mặc định sai ngữ cảnh (SV & GV rơi vào form đăng ký):** 90% học kỳ SV đã có đề tài và GV cần thấy danh sách việc chờ chấm/duyệt → **Trang chủ thích ứng 4 vai trò (`web/js/views/home.js`)**: SV thấy *Đồ án của tôi + Timeline 5 mốc nộp trực tiếp*; GV thấy *4 thẻ việc tồn đọng bấm nhảy thẳng*; TK/CT thấy *Dashboard KPI*.
- **4 tab bị nhồi nhét 4–5 card & 9 form phơi trần (`tab-dang-ky`, `tab-nhac-moc`, `tab-van-hanh`, `tab-hoi-dong`):** Người dùng phải cuộn qua hàng loạt form trống và bị cuộn lồng nhau → **Sub-tabs ngang (`ck-subtabs`) + Slide-over Form Drawers (`ck-drawer--form`)** mở khi bấm nút Primary `+ Tạo mới...` góc phải.
- **Đứt mạch luồng việc & gộp sai miền:** `.docx` tách khỏi Tiến độ; RAG tách khỏi Agent; Nhật ký kiểm toán ghép chung AI; Khiếu nại ghép chung Học kỳ → **Sidebar 3 nhóm rõ nghĩa**: *Trang chủ* · (*Đề tài & Đăng ký*, *Tiến độ, .docx & Gia hạn*, *Hội đồng & Bảo vệ*) · (*Trợ lý AI*, *Khiếu nại SLA 48h*, *Quản trị & Kiểm toán*).
- **Bảng chấm điểm Hội đồng 9 cột nhồi input inline bị vỡ trên `1366px`:** Thiếu xem trước điểm tổng kết trước khi lưu/chốt → **Bảng 6 cột sạch + Modal Chấm điểm `#grading-modal`** tự tính thử `0.2*GVHD + 0.3*GVPB + 0.5*HD` và xếp loại theo thời gian thực.
- **Lặp `#role-banner` trên mọi trang & thiếu ngữ cảnh học kỳ hiện tại:** Mất ~60px mỗi màn hình và khó biết đang ở đợt nào → **Gỡ `#role-banner` lặp, gắn Global Term Pill (`Đợt: 2026-HK2`) ngay trên Header 64px**.

## Metadata
- **Complexity**: Large (100% Frontend `web/` + 1 dòng cập nhật test asset trong `tests/test_f05_thong_ke.py`)
- **Source PRD**: N/A (Trực tiếp từ bản Audit UI/UX vừa được người dùng phê duyệt)
- **PRD Phase**: Standalone — UI/UX Information Architecture & Workspace Restructure
- **Estimated Files**: 14 files (`1 CREATE`: `web/js/views/home.js`; `13 UPDATE`)

---

## UX Design

### Before
```
┌────────────────────────────────────────────────────────────────────────────┐
│ Header 64px (không có Đợt hiện tại) + #role-banner 58px lặp mọi trang      │
├──────────────────┬─────────────────────────────────────────────────────────┤
│ Sidebar 8 mục:   │ tab-dang-ky: [Inbox] + [Form ĐK] + [25 GV] + [200 ĐT]   │
│  Tổng quan       │              + [Form Gợi ý] + [Ngân hàng ĐT] (cuộn dài!)│
│  Đề tài          │ tab-nhac-moc: [Timeline] + [Inbox GH] + [Chấm GV] +     │
│  .docx (tách!)   │               [Form NM] + [Form GH] + 3 tables          │
│  Mốc & Gia hạn   │ tab-hoi-dong: Bảng 9 cột nhồi 4 input inline chật hẹp   │
│  Hội đồng        │ tab-van-hanh: Trộn Khiếu nại + Quản trị Học kỳ          │
│  Học kỳ & KN     │ tab-rag & tab-agent: Tách đôi AI, ghép Nhật ký vào AI   │
│  RAG / Agent     │                                                         │
└──────────────────┴─────────────────────────────────────────────────────────┘
```

### After
```
┌────────────────────────────────────────────────────────────────────────────┐
│ Header 64px: [Logo] [Breadcrumb] [Đợt: 2026-HK2]  [Ctrl+K] [Bell] [User]   │
├──────────────────┬─────────────────────────────────────────────────────────┤
│ 1. LÀM VIỆC      │ [Trang chủ theo vai trò — Action-First]                 │
│  • Trang chủ     │  - SV: Hero Đề tài + Stepper M1–M5 (bấm Nộp .docx ngay) │
│                  │  - GV: 4 Action Cards (nhảy thẳng việc tồn đọng)        │
│ 2. QUY TRÌNH     │  - TK/CT: Dashboard 4 KPI + Biểu đồ + CSV + Lọc Đợt     │
│  • Đề tài        │                                                         │
│  • Tiến độ &.docx│ [Mọi trang đa tác vụ dùng Sub-tabs ngang gọn 1 màn hình]│
│  • Hội đồng      │  Sub-tab 1 | Sub-tab 2 | Sub-tab 3      [+ Tạo mới...] ─┼─▶ Slide-over Drawer (520px)
│                  │                                                         │
│ 3. HỖ TRỢ & QT   │ [Hội đồng: Bảng 6 cột thoáng]                           │
│  • Trợ lý AI     │  Nút [Chấm điểm] ──▶ Modal Chấm điểm (preview 20/30/50%)│
│  • Khiếu nại 48h │                                                         │
│  • Quản trị & KT │ [Tài khoản nằm thẳng trong sub-tab Quản trị, hết chật]  │
└──────────────────┴─────────────────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Màn hình đầu sau login (SV) | Form đăng ký `tab-dang-ky` | **Trang chủ SV (`Đồ án của tôi`)**: Hero đề tài + Timeline 5 mốc có nút `Nộp .docx` trực tiếp | Nếu chưa có đề tài hiện CTA tới Ngân hàng Đề tài |
| Màn hình đầu sau login (GV) | Bảng đề tài `tab-dang-ky` | **Bàn làm việc GVHD**: 4 thẻ đếm hành động bấm nhảy thẳng tới từng sub-tab | Gom rõ việc tồn đọng của riêng GV |
| 6 biểu mẫu tạo mới | Phơi trần inline chiếm 50% trang | Nút Primary góc phải mở **Slide-over Form Drawer (`520px`)** | Đóng bằng `Esc`, click nền mờ, hoặc tự đóng sau submit thành công |
| Kiểm định & Nộp `.docx` | Tab riêng biệt `tab-bao-cao` | Sub-tab 1 của `Tiến độ, .docx & Gia hạn` (nối thẳng từ Timeline Trang chủ SV) | 1 chạm từ mốc `M3` → chọn file → nộp |
| Chấm điểm Hội đồng | 9 cột + 4 input inline trong `<tr>` | Bảng 6 cột gọn + **Modal Chấm điểm `#grading-modal`** tự tính điểm tổng kết real-time | Khóa đúng cột theo vai trò GVHD / GVPB / Chủ tịch |
| Trợ lý AI & Nhật ký | 2 tab AI rời nhau + Nhật ký trong AI | **Trợ lý AI** (Sub-tab *RAG* \| *Agent*) & **Quản trị & Kiểm toán** (*Học kỳ* \| *Nhật ký* \| *Tài khoản*) | Tách bạch AI khỏi quản trị hệ thống |
| Header & Banner | `#role-banner` lặp 8 trang, không có Đợt | **Global Term Pill** `#header-term-pill` trên Header, gỡ `#role-banner` lặp | Tiết kiệm ~60px chiều cao, rõ ngữ cảnh đợt |

---

## Mandatory Reading

Files that MUST be read before implementing:

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 (critical) | `web/index.html` | 117-959 | Toàn bộ DOM IDs đang được JS view binding sử dụng — tuyệt đối không bỏ sót ID nào |
| P0 (critical) | `web/js/rbac.js` | 1-175 | Ma trận 4 vai trò, `chonTab`, `apDungPhanQuyen`, `capNhatSoDemThongBao` |
| P0 (critical) | `web/js/ui.js` | 1-108 | Nơi thêm `openFormDrawer`, `closeAllDrawers` dùng chung |
| P0 (critical) | `web/app.js` | 1-170 | Thứ tự nạp dữ liệu sau login và bind tất cả views |
| P1 (important) | `web/js/views/defense.js` | 1-270 | Chuyển bảng 9 cột sang 6 cột + `#grading-modal` real-time preview |
| P1 (important) | `web/js/views/topics.js`, `extensionsAgent.js`, `operations.js`, `docxRag.js` | all | Đảm bảo đóng Drawer sau submit thành công và giữ đúng mọi selector `#...` |
| P1 (important) | `web/js/views/overlays.js` | 1-268 | Đồng bộ `notif-jump` & `quick-search` với tên `data-tab` + `data-sub` mới, chuyển `taiDanhSachTaiKhoan` dùng chung được cho sub-tab Quản trị |
| P2 (reference) | `web/styles/shell.css`, `web/styles/components.css` | all | Nơi thêm CSS `.ck-term-pill`, `.ck-subtabs`, `.ck-drawer--form`, `.ck-home-hero`, `.ck-action-grid` |
| P2 (reference) | `tests/test_f05_thong_ke.py` | 50-82 | Kiểm tra asset tĩnh `/static/js/views/home.js` & `auth-view` |

## External Documentation

No external research needed — feature uses established internal patterns (Vanilla ES6 Modules, CSS custom properties in `tokens.css`, semantic design tokens Crimson `#82141A` + Slate `#F5F6F8`).

---

## Patterns to Mirror

### SUBTAB_NAVIGATION_PATTERN
```javascript
// Tái sử dụng mẫu data-roles sẵn có của rbac.js:
// Mỗi tab cha có thanh .ck-subtabs chứa các button[data-sub="..."] và các .ck-subpanel[data-subpanel="..."].
// Hàm chonSubTab(tabName, subName) tự chọn sub-tab hợp lệ đầu tiên không bị .hidden theo vai trò!
export function chonTab(tabName, subName = null) { ... }
```

### FORM_DRAWER_PATTERN
```javascript
// SOURCE: web/js/views/overlays.js:8-17 & web/js/ui.js:92-108
// Mở Slide-over Form Drawer rộng 520px phía phải:
export function openFormDrawer(drawerId) {
  closeAllFormDrawers();
  $("#overlay-backdrop")?.classList.remove("hidden");
  const el = $(`#${drawerId}`);
  if (el) el.classList.remove("hidden");
}
```

### ROLE_FILTERING_PATTERN
```html
<!-- SOURCE: web/js/rbac.js:93-104 -->
<!-- Mọi phần tử có data-roles="role1,role2" tự động ẩn/hiện khi apDungPhanQuyen(user) chạy -->
<button type="button" class="ck-subtab" data-sub="duyet" data-roles="giang_vien,thu_ky_khoa">Hộp thư Duyệt</button>
```

---

## Files to Change

| File | Action | Justification |
|---|---|---|
| `web/styles/shell.css` | UPDATE | Thêm `.ck-term-pill` trên Header 64px và tinh chỉnh khoảng cách nhóm Sidebar 3 nhóm |
| `web/styles/components.css` | UPDATE | Thêm `.ck-subtabs` / `.ck-subtab` / `.ck-subpanel`, `.ck-drawer--form` (`520px`), `.ck-home-hero`, `.ck-action-grid`, `.ck-action-card`, `.ck-score-preview`, và giảm cuộn lồng nhau ở bảng phân trang |
| `web/js/ui.js` | UPDATE | Thêm `openFormDrawer(id)` & `closeAllFormDrawers()` đồng bộ với `#overlay-backdrop` và phím `Escape` |
| `web/js/rbac.js` | UPDATE | Nâng cấp `chonTab(tabName, subName)` + `chonSubTab(tabName, subName)` theo 7 mục điều hướng mới (`tong-quan`, `dang-ky`, `tien-do`, `hoi-dong`, `tro-ly-ai`, `khieu-nai`, `quan-tri`), mặc định `chonTab("tong-quan")` cho **cả 4 vai trò**, cập nhật `capNhatSoDemThongBao()` |
| `web/js/views/home.js` | CREATE | Module **Trang chủ thích ứng 4 vai trò**: `taiTrangChuTheoVaiTro(onChanged)` render `#home-student` (Hero đề tài + Timeline 5 mốc có nút Nộp `.docx` trực tiếp + Điều 8) và `#home-advisor` (4 Action Cards nhảy thẳng tới từng hàng đợi GVHD + bảng tóm tắt SV phụ trách) |
| `web/index.html` | UPDATE | Tái cấu trúc gọn sạch: Header có `#header-term-pill`; gỡ `#role-banner` lặp; Sidebar 3 nhóm (7 mục); 7 `<section id="tab-...">` với thanh `.ck-subtabs`; đưa 6 form tạo mới vào `<aside class="ck-drawer ck-drawer--form">`; thêm `#grading-modal` cho chấm điểm Hội đồng; đưa quản lý tài khoản vào sub-tab của `#tab-quan-tri` |
| `web/app.js` | UPDATE | Import `home.js`, bind `.ck-subtab` & `[data-open-drawer]`, cập nhật `taiDuLieuSauDangNhap()` tải đúng dữ liệu cho 4 vai trò (kèm `taiTrangChuTheoVaiTro` và `taiDanhSachTaiKhoan` cho `thu_ky_khoa`) |
| `web/js/views/topics.js` | UPDATE | Tự đóng `#drawer-dang-ky` sau khi đăng ký thành công; giữ nguyên kiểm tra trùng trong Drawer & Master-Detail trong sub-tab Duyệt |
| `web/js/views/docxRag.js` | UPDATE | Hỗ trợ helper `moNopBaiChoMoc(maMoc)` chuyển sang `tien-do` / sub-tab `nop-bai` và tự chọn sẵn `#nop-moc-select` khi SV bấm từ Timeline Trang chủ |
| `web/js/views/extensionsAgent.js` | UPDATE | Tự đóng `#drawer-gia-han` sau khi gửi đơn; đồng bộ Timeline & bảng nộp bài GVHD trong `#tab-tien-do` |
| `web/js/views/defense.js` | UPDATE | Rút bảng Hội đồng từ 9 cột xuống **6 cột thoáng** + thêm **Modal Chấm điểm `#grading-modal`** có preview tính thử `0.2*GVHD + 0.3*GVPB + 0.5*HD` & xếp loại real-time; tự đóng `#drawer-hoi-dong` sau khi tạo HĐ / phân công |
| `web/js/views/operations.js` | UPDATE | Cập nhật `#header-term-pill` bằng `store.dotHienTai`; tự đóng `#drawer-tao-goi-y`, `#drawer-khieu-nai`, `#drawer-tao-dot` sau khi submit thành công |
| `web/js/views/overlays.js` | UPDATE | Cập nhật `notif-jump` & `quick-search` nhảy đúng `(tab, subTab)` mới (`dang-ky`, `tien-do`, `khieu-nai`, `tro-ly-ai`); export `taiDanhSachTaiKhoan()` để dùng chung cho sub-tab Tài khoản trong `#tab-quan-tri`; đồng bộ `closeAllOverlays()` đóng luôn các Form Drawer & `#grading-modal` |
| `tests/test_f05_thong_ke.py` | UPDATE | Bổ sung kiểm tra asset `/static/js/views/home.js` |

## NOT Building
- **KHÔNG** thay đổi bất kỳ file Python nào trong `app/` (100% Backend API, DB, Auth, Ollama giữ nguyên ổn định).
- **KHÔNG** bỏ bất kỳ tính năng hay quyền nào của 4 vai trò — mọi thao tác đã có (F01–F06, Điều 1/5/8/10, Hội đồng, Ngân hàng đề tài, Khiếu nại, Quản trị Học kỳ, Tài khoản, Đổi mật khẩu, `Ctrl+K`, Notification Drawer) phải giữ nguyên 100%, chỉ sắp xếp lại thông minh và dễ dùng hơn.
- **KHÔNG** đưa mã nội bộ (`CK02`, `F01`, `M8`) vào nhãn giao diện hiển thị.

---

## Step-by-Step Tasks

### Phase 1 — Design System Extensions & Core Navigation (`CSS`, `ui.js`, `rbac.js`)

#### Task 1: Mở rộng CSS cho Header Term Pill, Sub-tabs, Form Drawers, Role Home & Grading Modal (`web/styles/shell.css`, `web/styles/components.css`)
- **ACTION**: Thêm các class CSS chuẩn design system Crimson/Slate cho toàn bộ thành phần bố cục mới.
- **IMPLEMENT**:
  1. `web/styles/shell.css`: thêm `.ck-term-pill` (nền `#fff1f0`, viền `#ffccc7`, chữ `#82141a`, mono font `11.5px`, ẩn gọn trên `< 768px`), tăng nhẹ khoảng cách `.ck-sider-group` để 3 nhóm Sidebar tách bạch rõ ràng.
  2. `web/styles/components.css`:
     - `.ck-subtabs` (flex row có border-bottom `#e2e8f0`, gap `4px`, margin-bottom `16px`, overflow-x auto trên mobile), `.ck-subtab` (padding `9px 14px`, border-bottom `2px solid transparent`, chữ `13px font-weight 600`), `.ck-subtab.is-active` (`color: var(--ck-primary); border-bottom-color: var(--ck-primary)`), `.ck-subpanel` (`display: none`), `.ck-subpanel.is-active` (`display: block`).
     - `.ck-drawer--form` (kế thừa `.ck-drawer`, `width: 520px; max-width: 96vw`), `.ck-drawer__foot` (sticky bottom actions).
     - `.ck-home-hero` (card nổi bật có viền trái `4px solid var(--ck-primary)`, hiển thị trạng thái đề tài hoặc lời chào vai trò gọn gàng), `.ck-action-grid` (4 cột trên desktop, 2 cột `<= 1100px`, 1 cột `<= 640px`), `.ck-action-card` (button-card có hover border Crimson, số đếm lớn `26px`, mũi tên điều hướng).
     - `.ck-score-preview` (hộp hiển thị kết quả tính thử `20% / 30% / 50%` và badge xếp loại trong `#grading-modal`).
     - Bỏ giới hạn `.ck-scroll-md` trên bảng đã có phân trang (`.ck-table-wrap--flow` không `max-height`) để triệt tiêu nested scroll trap.
- **MIRROR**: `web/styles/components.css:53-115` & `313-334`.
- **VALIDATE**: Kiểm tra CSS hợp lệ không lỗi ngoặc nhọn.

#### Task 2: Nâng cấp `web/js/ui.js` & `web/js/rbac.js` (Form Drawers + Sub-tab Engine + 7-Tab 3-Group RBAC)
- **ACTION**: Bổ sung bộ điều khiển Drawer/Modal vào `ui.js` và nâng cấp bộ định tuyến tab + sub-tab theo vai trò vào `rbac.js`.
- **IMPLEMENT**:
  1. `web/js/ui.js`:
     - Export `closeAllFormDrawers()`: ẩn tất cả `.ck-drawer--form` và `#grading-modal`.
     - Export `openFormDrawer(drawerId)`: gọi `closeAllFormDrawers()`, ẩn `#notif-drawer`/`#quick-search-modal`, hiện `#overlay-backdrop` và `#${drawerId}`, focus ô input đầu tiên trong drawer.
  2. `web/js/rbac.js`:
     - Cập nhật `ROLE_TAB_TITLES` cho 7 tab mới (`tong-quan`, `dang-ky`, `tien-do`, `hoi-dong`, `tro-ly-ai`, `khieu-nai`, `quan-tri`):
       - `sinh_vien`: `tong-quan` → `"Đồ án của tôi"`, `dang-ky` → `"Đề tài & Ngân hàng"`, `tien-do` → `"Tiến độ, .docx & Gia hạn"`, `hoi-dong` → `"Bảo vệ & Kết quả"`, `tro-ly-ai` → `"Trợ lý AI"`, `khieu-nai` → `"Khiếu nại (48h)"`.
       - `giang_vien`: `tong-quan` → `"Bàn làm việc GVHD"`, `dang-ky` → `"Đề tài & Gợi ý"`, `tien-do` → `"Chấm mốc & Gia hạn"`, `hoi-dong` → `"Chấm điểm & Phản biện"`, `tro-ly-ai` → `"Trợ lý AI"`, `khieu-nai` → `"Khiếu nại (48h)"`.
       - `thu_ky_khoa`: `tong-quan` → `"Dashboard Điều hành"`, `dang-ky` → `"Đề tài & Duyệt trùng"`, `tien-do` → `"Tiến độ, .docx & Gia hạn"`, `hoi-dong` → `"Hội đồng & Bảo vệ"`, `tro-ly-ai` → `"Trợ lý AI & Cổng ghi"`, `khieu-nai` → `"Khiếu nại (SLA 48h)"`, `quan-tri` → `"Quản trị & Kiểm toán"`.
       - `chu_tich_hd`: `tong-quan` → `"Dashboard Giám sát"`, `dang-ky` → `"Kho Đề tài (Chỉ đọc)"`, `tien-do` → `"Duyệt Gia hạn (Điều 5)"`, `hoi-dong` → `"Hội đồng & Chấm điểm"`, `tro-ly-ai` → `"Hỏi đáp Quy chế AI"`, `khieu-nai` → `"Khiếu nại (SLA 48h)"`, `quan-tri` → `"Học kỳ & Nhật ký"`.
     - Nâng cấp `chonSubTab(tabName, subName = null)`: tìm các `.ck-subtab` hiển thị (không `.hidden`) trong `#tab-${tabName}`; nếu `subName` hợp lệ và đang hiện thì chọn, ngược lại chọn `.ck-subtab` hiển thị đầu tiên; bật `.is-active` đồng bộ cho `.ck-subtab` và `.ck-subpanel[data-subpanel="..."]`.
     - Nâng cấp `chonTab(tabName, subName = null)`: kích hoạt `#tab-${tabName}`, cập nhật breadcrumb `#bc-current`, và tự động gọi `chonSubTab(tabName, subName)` nếu tab đó có thanh `.ck-subtabs`.
     - Trong `apDungPhanQuyen(user)`: mở **`chonTab("tong-quan")`** làm trang chủ mặc định cho **tất cả 4 vai trò**! Cập nhật `capNhatSoDemThongBao()` gắn đếm cho `#nav-count-dt`, `#nav-count-td`, `#nav-count-kn`, `#nav-count-ai`, và `#notif-badge`.
- **GOTCHA**: Khi `apDungPhanQuyen(user)` chạy ẩn/hiện `[data-roles]`, cần chạy `chonSubTab` cho từng tab để không bao giờ rơi vào tình trạng một sub-tab bị ẩn vẫn giữ class `.is-active` khiến nội dung trắng!
- **VALIDATE**: Kiểm tra chuyển đổi đủ 4 vai trò không còn tab nào rỗng.

---

### Phase 2 — Role-Adaptive Home & Clean HTML Shell (`home.js`, `index.html`, `app.js`)

#### Task 3: Tạo Module Trang chủ Thích ứng theo Vai trò (`web/js/views/home.js`)
- **ACTION**: Tạo mới `web/js/views/home.js` phụ trách trang chủ riêng cho `sinh_vien` và `giang_vien` (trong khi `thu_ky_khoa`/`chu_tich_hd` dùng `#home-executive` do `dashboard.js` render).
- **IMPLEMENT**:
  1. `taiTrangChuSinhVien()`:
     - Gọi `GET /api/bao-ve/dieu-kien` (để lấy đề tài hiện tại, 5 mốc `M1–M5` kèm nhận xét GVHD, và trạng thái Điều 8).
     - Render `#sv-home-hero`:
       - Nếu đã có đề tài: hiển thị Mã ĐT, Tên đề tài, Ngành, GVHD, Trạng thái duyệt & Xác nhận GVHD, Huy hiệu Điều 8 (`Đủ điều kiện` / `Chưa đủ - X mục`), kèm 2 nút nhanh: **Nộp bài .docx ngay** (nhảy thẳng sang `tien-do` / `nop-bai`) và **Xin gia hạn** (mở `#drawer-gia-han`).
       - Nếu chưa có đề tài: hiển thị lời chào thân thiện + 2 nút CTA rõ ràng: **Xem Ngân hàng Đề tài gợi ý** (`chonTab("dang-ky", "goi-y")`) và **Tự đăng ký đề tài mới** (`openFormDrawer("drawer-dang-ky")`).
     - Render `#sv-home-timeline`: Stepper 5 mốc `M1–M5` có thêm nút gọn **`Nộp .docx`** ngay trên từng mốc chưa xong (hoặc bị `yeu_cau_sua`), bấm vào sẽ nhảy sang `chonTab("tien-do", "nop-bai")` và tự chọn sẵn mốc đó trên `#nop-moc-select`!
     - Render tóm tắt 3 ô nhanh dưới Timeline: *Nhắc mốc gần nhất*, *Đơn gia hạn của tôi*, *Kết quả Hội đồng bảo vệ* (từ `store`).
  2. `taiTrangChuGiangVien()`:
     - Tính từ `store` (chỉ trong phạm vi `ma_lien_ket` của GV):
       - Số đề tài chờ duyệt trùng / chờ GV xác nhận nhận hướng dẫn → bấm nhảy `chonTab("dang-ky", "duyet")` (hoặc `kho`).
       - Số bài nộp `M1–M5` đang `chua_danh_gia` → bấm nhảy `chonTab("tien-do", "nop-bai")`.
       - Số đơn gia hạn `cho_duyet` chưa có ý kiến GVHD → bấm nhảy `chonTab("tien-do", "gia-han")`.
       - Số phân công bảo vệ (GVHD hoặc GVPB) chưa chốt điểm → bấm nhảy `chonTab("hoi-dong", "lich")`.
     - Render 4 thẻ `.ck-action-card` vào `#gv-action-grid` + bảng tóm tắt nhanh danh sách đề tài mình đang hướng dẫn + nút nhanh `+ Đăng đề tài gợi ý` (mở `#drawer-tao-goi-y`).
  3. Export `taiTrangChuTheoVaiTro()` gọi đúng nhánh theo `store.user.vai_tro`.
- **MIRROR**: `web/js/views/dashboard.js` & `web/js/views/extensionsAgent.js`.
- **VALIDATE**: Kiểm tra `SV22001`, `SV22999`, `GV03` mở lên thấy ngay không gian hành động trực quan.

#### Task 4: Tái cấu trúc Toàn bộ `web/index.html` & Cập nhật `web/app.js`
- **ACTION**: Viết lại gọn gàng phần `#app-shell` trong `web/index.html` (giữ nguyên 100% `#auth-view` Login Canvas SVG!) theo kiến trúc 3 nhóm Sidebar + 7 tab có Sub-tabs + 6 Slide-over Form Drawers + `#grading-modal`, và cập nhật `web/app.js`.
- **IMPLEMENT**:
  1. **Header (`64px`):** Thêm `<span id="header-term-pill" class="ck-term-pill">Đợt: ...</span>` bên cạnh Breadcrumb; bỏ `#role-banner` lặp trên đầu `<main>`.
  2. **Sidebar 3 nhóm (7 mục):**
     - `KHÔNG GIAN LÀM VIỆC`: `tong-quan` (`sinh_vien,giang_vien,thu_ky_khoa,chu_tich_hd`).
     - `QUY TRÌNH ĐỒ ÁN`: `dang-ky` (`#nav-count-dt`), `tien-do` (`#nav-count-td`), `hoi-dong`.
     - `HỖ TRỢ & QUẢN TRỊ`: `tro-ly-ai` (`#nav-count-ai`), `khieu-nai` (`#nav-count-kn`), `quan-tri` (`thu_ky_khoa,chu_tich_hd`).
  3. **7 `<section>` sạch sẽ với Sub-tabs ngang:**
     - `#tab-tong-quan`: chứa `#home-student` (`sinh_vien`), `#home-advisor` (`giang_vien`), `#home-executive` (`thu_ky_khoa,chu_tich_hd`).
     - `#tab-dang-ky`: Sub-tabs `goi-y` (*Ngân hàng Đề tài gợi ý* + nút `+ Đăng đề tài gợi ý`), `kho` (*Kho Đề tài & Hạn mức GVHD* + nút `+ Đăng ký đề tài mới`), `duyet` (*Hộp thư Duyệt Đề tài*, `giang_vien,thu_ky_khoa`).
     - `#tab-tien-do`: Sub-tabs `nop-bai` (*Kiểm định & Nộp `.docx`* cho SV/TK + *Đánh giá bài nộp M1–M5* cho GV/TK), `gia-han` (*Hộp thư Master-Detail Gia hạn* cho TK/CT + nút `+ Xin gia hạn` cho SV/TK + bảng đơn gia hạn), `nhac-moc` (*Quét & Lịch sử Nhắc mốc*).
     - `#tab-hoi-dong`: Sub-tabs `lich` (*Lịch Hội đồng & Bảng điểm 6 cột* + nút `+ Tạo Hội đồng`, `Xuất CSV`), `ung-vien` (*Ứng viên Điều 8 & Phân công GVPB*, `chu_tich_hd,thu_ky_khoa` + nút `+ Phân công GVPB`).
     - `#tab-tro-ly-ai`: Sub-tabs `rag` (*Hỏi đáp Quy chế RAG*), `agent` (*Tác vụ AI & Cổng xác nhận*, `sinh_vien,giang_vien,thu_ky_khoa`).
     - `#tab-khieu-nai`: Master-Detail `#kn-inbox-card` (`thu_ky_khoa,chu_tich_hd`), bảng `#tbl-khieu-nai`, nút `+ Gửi khiếu nại` (`sinh_vien,giang_vien`).
     - `#tab-quan-tri` (`thu_ky_khoa,chu_tich_hd`): Sub-tabs `hoc-ky` (*Đợt ĐATN & 5 Mốc M1–M5* + nút `+ Tạo đợt mới`), `nhat-ky` (*Nhật ký Kiểm toán* phân trang không nested scroll), `tai-khoan` (*Quản trị Tài khoản*, `thu_ky_khoa` — dùng luôn `#tbl-accounts` / `#acc-search` trong trang, đồng thời giữ nút mở nhanh ở User Dropdown nhảy thẳng tới `chonTab("quan-tri", "tai-khoan")`!).
  4. **6 Slide-over Form Drawers (`.ck-drawer.ck-drawer--form.hidden`) + `#grading-modal`:**
     - `#drawer-dang-ky` (chứa `#form-dang-ky` + nút kiểm tra trùng + `#dk-result`)
     - `#drawer-tao-goi-y` (chứa `#form-tao-goi-y`)
     - `#drawer-gia-han` (chứa `#form-gia-han` kèm `#gh-ngay-xin` & `#gh-file`)
     - `#drawer-khieu-nai` (chứa `#form-khieu-nai`)
     - `#drawer-hoi-dong` (chứa `#form-tao-hd` và `#form-phan-cong` chuyển linh hoạt hoặc tách `#drawer-tao-hd` & `#drawer-phan-cong` siêu rõ ràng!)
     - `#drawer-tao-dot` (chứa `#form-tao-dot`)
     - `#grading-modal` (Modal chấm điểm Hội đồng với thông tin ngữ cảnh + 3 ô điểm khóa theo vai trò + `#grade-preview-box` tính thử `20/30/50%` & xếp loại tức thì + nút `Lưu điểm` & `Chốt điểm chính thức`).
  5. `web/app.js`:
     - Bind click toàn bộ `.ck-subtab` → gọi `chonSubTab(tab, sub)`.
     - Bind click toàn bộ `[data-open-drawer]` → gọi `openFormDrawer(id)` và `[data-close-drawer]` → gọi `closeAllFormDrawers()`.
     - Gọi `taiTrangChuTheoVaiTro()` sau khi nạp dữ liệu, và gọi `taiDanhSachTaiKhoan()` khi `vai_tro === "thu_ky_khoa"`.
- **GOTCHA**: Chạy `Select-String` ngay sau khi viết `web/index.html` để xác nhận 100% ID là duy nhất (0 trùng ID) và giữ nguyên `id="auth-view"` (được `tests/test_f05_thong_ke.py:63` kiểm tra!).
- **VALIDATE**: Script Python đo lại mật độ giao diện cho thấy mọi sub-tab chỉ còn 1–2 card, 0 form phơi trần ở danh sách chính, 0 trùng ID.

---

### Phase 3 — View Modules Upgrade (`defense.js`, `topics.js`, `docxRag.js`, `extensionsAgent.js`, `operations.js`, `overlays.js`)

#### Task 5: Nâng cấp `web/js/views/defense.js` (Bảng 6 cột + Modal Chấm điểm Real-time) & Đồng bộ Drawer Close trên các Views
- **ACTION**: Tinh gọn bảng Hội đồng xuống 6 cột, triển khai `#grading-modal` có live calculation `0.2 / 0.3 / 0.5`, và nối `closeAllFormDrawers()` sau khi submit thành công trên tất cả 6 Form Drawers.
- **IMPLEMENT**:
  1. `web/js/views/defense.js`:
     - Rút bảng phân công trong từng Hội đồng xuống **6 cột sạch sẽ**: `Đề tài & SV`, `GVHD / Phản biện`, `Điểm thành phần (HD · PB · HĐ)`, `Tổng kết & Xếp loại`, `Trạng thái`, `Thao tác`.
     - Bấm nút **`Chấm điểm`** mở `#grading-modal`:
       - Hiển thị rõ Đề tài, SV, GVHD, GVPB, nhận xét hiện có.
       - Mở khóa chính xác các trường theo vai trò (`giang_vien` là GVHD → mở `#gm-gvhd`; là GVPB → mở `#gm-gvpb`; `chu_tich_hd` → mở cả 3 + nút `#gm-btn-chot`).
       - Lắng nghe sự kiện `input` trên 3 ô số để cập nhật `#grade-preview-box` ngay lập tức: tính `tong = 0.2*d1 + 0.3*d2 + 0.5*d3` và hiển thị xếp loại (`Xuất sắc` / `Giỏi` / `Khá` / `Trung bình` / `Không đạt`).
     - Sau khi tạo Hội đồng hoặc Phân công thành công → gọi `closeAllFormDrawers()`.
  2. `web/js/views/topics.js`: Sau submit `#form-dang-ky` thành công → đóng `#drawer-dang-ky` (nếu muốn giữ `#dk-result` thấy khi có lỗi/cảnh báo trùng thì chỉ đóng khi `res` thành công hoặc hiển thị toast rõ ràng + đóng sau thành công!).
  3. `web/js/views/docxRag.js`: Export `moNopBaiChoMoc(maMoc)` chuyển tới `chonTab("tien-do", "nop-bai")` và gán `$("#nop-moc-select").value = maMoc`.
  4. `web/js/views/extensionsAgent.js`: Đóng `#drawer-gia-han` sau submit thành công; bỏ gọi `taiTienDoSinhVien` cũ (đã chuyển gọn vào `home.js` + hiển thị tóm tắt trong `tien-do`).
  5. `web/js/views/operations.js`: Cập nhật `#header-term-pill` (`Đợt: ${store.dotHienTai}`) ngay khi `taiQuanTriDot()` chạy; đóng `#drawer-tao-goi-y`, `#drawer-khieu-nai`, `#drawer-tao-dot` sau submit thành công.
  6. `web/js/views/overlays.js`:
     - Export `taiDanhSachTaiKhoan()` để `app.js` tự nạp sẵn cho sub-tab Tài khoản trong `#tab-quan-tri`, và bấm nút "Quản lý tài khoản" trong User Dropdown sẽ chuyển mượt sang `chonTab("quan-tri", "tai-khoan")`!
     - Cập nhật `notif-jump` hỗ trợ cả `data-tab` lẫn `data-sub` (ví dụ bấm Khiếu nại nhảy thẳng `khieu-nai`, bấm Gia hạn nhảy thẳng `chonTab("tien-do", "gia-han")`, bấm Cổng AI nhảy thẳng `chonTab("tro-ly-ai", "agent")`, bấm Đề tài chờ duyệt nhảy thẳng `chonTab("dang-ky", "duyet")`).
     - Đồng bộ `closeAllOverlays()` đóng luôn `.ck-drawer--form` và `#grading-modal`.
- **MIRROR**: `web/js/ui.js` & `web/js/views/overlays.js`.
- **VALIDATE**: `Select-String` kiểm tra `0` lệnh gọi `alert(` trong toàn bộ `web/`.

---

### Phase 4 — Validation, Tests & 4-Role Browser Verification

#### Task 6: Cập nhật `tests/test_f05_thong_ke.py`, Chạy Toàn bộ Kiểm thử + KPI & Kiểm chứng Trình duyệt 4 Vai trò
- **ACTION**: Bổ sung `/static/js/views/home.js` vào `tests/test_f05_thong_ke.py`, chạy full validation và kiểm chứng live trên trình duyệt cả 2 kích thước `1440x900` và `1280x800` cho đủ 4 vai trò.
- **IMPLEMENT**:
  1. Cập nhật `tests/test_f05_thong_ke.py` thêm `"/static/js/views/home.js"`.
  2. Chạy:
     - `.\.venv\Scripts\python.exe -m compileall -q app scripts tests`
     - Script đo lại mật độ HTML + kiểm tra 0 trùng ID + `0` lệnh gọi `alert(`.
     - `.\.venv\Scripts\python.exe -m pytest -v` (kỳ vọng **41/41 passed**).
     - `.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py` (kỳ vọng **7/7 `dat=True`**).
  3. Kiểm chứng trực tiếp qua `browser` subagent trên `http://127.0.0.1:8000`:
     - **`SV22001`:** Login rơi thẳng vào **Trang chủ SV (`Đồ án của tôi`)** thấy Hero đề tài + Timeline 5 mốc có nút `Nộp .docx`; bấm nút `Nộp .docx` trên mốc `M2` nhảy đúng sang `Tiến độ, .docx & Gia hạn` với `#nop-moc-select = M2`; bấm `+ Gửi đơn gia hạn` mở Slide-over Drawer; kiểm tra `#header-term-pill` hiển thị `Đợt: 2026-HK2`.
     - **`GV03`:** Login rơi thẳng vào **Bàn làm việc GVHD** thấy 4 thẻ Action Card đếm số việc tồn đọng; bấm thẻ Bài nộp chờ chấm nhảy thẳng sang sub-tab Chấm mốc; mở Drawer `+ Đăng đề tài gợi ý`.
     - **`chutich`:** Login vào Dashboard Giám sát; mở `Hội đồng & Bảo vệ` thấy bảng 6 cột sạch (không còn input chen chúc), bấm `Chấm điểm` mở `#grading-modal` (hoặc tạo Hội đồng qua Drawer `#drawer-tao-hd`), kiểm tra sub-tabs của `Quản trị & Kiểm toán` (Học kỳ chỉ đọc + Nhật ký Kiểm toán).
     - **`thuky`:** Kiểm tra đủ 7 mục Sidebar 3 nhóm, sub-tabs chuyển mượt, `Quản trị & Kiểm toán` có đủ 3 sub-tabs (*Học kỳ & 5 Mốc*, *Nhật ký Kiểm toán*, *Quản trị Tài khoản*), Notification Drawer nhảy đúng `(tab, subTab)`, `0` lỗi console và `0` lỗi HTTP `>= 400`.

---

## Validation Commands

### Static Analysis & Density Check
```powershell
.\.venv\Scripts\python.exe -m compileall -q app scripts tests
Select-String -Path web\app.js,web\js\*.js,web\js\views\*.js -Pattern '\balert\s*\('
```
EXPECT: `compileall` exit `0`, `0` lệnh gọi `alert(`, `0` trùng ID HTML, giảm mạnh số card/form phơi trần trên mỗi màn hình.

### Full Test Suite & KPI Gate
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py
```
EXPECT: `41/41 pytest passed`, `7/7 KPI dat=True`.

---

## Acceptance Criteria
- [ ] Cả 4 vai trò có Trang chủ hành động đúng ngữ cảnh ngay sau đăng nhập (`SV`: Đồ án của tôi; `GV`: Bàn làm việc 4 thẻ việc; `TK/CT`: Dashboard KPI)
- [ ] Header có Global Term Pill (`Đợt: 2026-HK2`), gỡ bỏ `#role-banner` lặp lại trên mọi trang
- [ ] Sidebar tổ chức 3 nhóm (tối đa 7 mục), mọi trang đa nhiệm dùng Sub-tabs ngang (`ck-subtabs`) không còn cuộn dài chồng chéo
- [ ] Toàn bộ 6 form tạo mới chuyển sang Slide-over Form Drawers (`520px`) đóng mở mượt bằng nút / `Esc` / backdrop
- [ ] Bảng Hội đồng rút gọn còn 6 cột thoáng + Modal Chấm điểm `#grading-modal` tự tính điểm `20/30/50%` & xếp loại real-time
- [ ] Toàn bộ `41/41 pytest` và `7/7 KPI` xanh 100%, kiểm chứng trình duyệt đủ 4 vai trò đạt `0` console errors & `0` HTTP `>= 400`

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Đổi tên `data-tab` làm hỏng liên kết từ Notification Drawer hoặc Quick Search `Ctrl+K` | Medium | Medium | Cập nhật đồng bộ `overlays.js`, `rbac.js`, `home.js` và test click trực tiếp trên trình duyệt |
| Sub-tab bị ẩn theo `data-roles` vẫn giữ `.is-active` khiến màn hình trắng | Medium | High | `chonSubTab()` luôn lọc các `.ck-subtab:not(.hidden)` và tự fallback về sub-tab hợp lệ đầu tiên |
| Mất sự kiện hoặc thiếu ID DOM khi di chuyển 6 form vào Slide-over Drawers | Medium | High | Giữ nguyên 100% ID của các `<form>` & `<input>` cũ bên trong Drawer, chỉ bọc vỏ `<aside class="ck-drawer ck-drawer--form">` |
