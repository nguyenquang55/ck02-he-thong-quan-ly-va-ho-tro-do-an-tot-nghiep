# Plan: Mở rộng Nghiệp vụ Nhóm C (Quản trị Học kỳ, Khiếu nại SLA 48h, Ngân hàng Đề tài GVHD) & Đồng bộ Tài liệu Bàn giao

## Summary
Kế hoạch này triển khai trọn vẹn **Nhóm C — Vận hành Dài hạn & Học vụ Khép kín** trên nền tảng nhánh `feat/auth-login-rbac` (commit `f48125f`, `38/38 pytest`, `7/7 KPI` đang xanh), giữ đúng 4 vai trò chuẩn (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`). Kế hoạch bổ sung 3 phân hệ thực tế: (1) **Quản trị Vòng đời Học kỳ (Term Lifecycle)** cho phép tạo đợt mới, tùy chỉnh ngày hạn 5 mốc `M1–M5` trên UI, lọc đề tài/thống kê theo `dot` và **"Đóng học kỳ"** chuyển đề tài hoàn thành sang `luu_tru` đồng thời giải phóng `so_sv_hien_tai` của GVHD đúng Điều 3 Khoản 3; (2) **Phân hệ Khiếu nại & Bộ đếm SLA 48 giờ làm việc** thực thi đầy đủ Điều 10 Khoản 2 và tích hợp cảnh báo trực tiếp vào Notification Drawer; (3) **Ngân hàng Đề tài gợi ý của GVHD (Topic Bank)** có quản lý suất (`so_suat`/`da_nhan_suat`) và luồng SV chọn đăng ký đi qua đầy đủ kiểm tra Điều 1, chống trùng ngữ nghĩa và khóa nguyên tử hạn mức GVHD; kèm (4) **Đồng bộ toàn bộ tài liệu bàn giao** (`README.md`, `docs/SRS.md`, `docs/danh_gia.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`).

## User Story
As a thư ký khoa, giảng viên hướng dẫn, chủ tịch hội đồng, hoặc sinh viên,
I want quản trị được chu kỳ mở/đóng học kỳ (kèm cấu hình 5 mốc M1–M5), gửi và theo dõi khiếu nại có SLA 48 giờ làm việc, và chọn/đăng đề tài gợi ý có theo dõi suất từ Ngân hàng đề tài GVHD,
So that hệ thống vận hành bền vững qua nhiều học kỳ liên tiếp, bảo đảm minh bạch khiếu nại theo Điều 10 và giảm tỷ lệ trùng đề tài ngay từ đầu đợt.

## Problem → Solution
- **Cấu hình đợt & 5 mốc bị đóng cứng:** `DOT_HIEN_TAI` đọc tĩnh từ `.env`, chưa có UI sửa hạn `M1–M5` hay quy trình đóng học kỳ chuyển `da_duyet → luu_tru` để nhả slot GVHD cho kỳ mới → **Bảng `dot_do_an` + `app/quan_tri_dot.py` + `terms_router.py`** (tạo đợt, đặt đợt hiện tại, chỉnh ngày `M1–M5`, đóng học kỳ nguyên tử + lọc theo `dot`).
- **Thiếu kênh Khiếu nại & SLA 48h (Điều 10 Khoản 2):** Quy chế cam kết tiếp nhận khiếu nại và phản hồi trong 48 giờ làm việc nhưng hệ thống chưa có quy trình theo dõi → **Bảng `khieu_nai` + `app/khieu_nai.py` + `appeals_router.py`** tự tính hạn SLA 48 giờ làm việc (bỏ Thứ 7/Chủ nhật) và đẩy cảnh báo SLA vào Notification Drawer.
- **SV phải tự nghĩ đề tài từ đầu dễ trùng:** GVHD chưa có nơi công bố đề tài gợi ý có giới hạn suất → **Bảng `de_tai_goi_y` + `app/ngan_hang_de_tai.py` + `topic_bank_router.py`** cho GVHD đăng đề tài gợi ý (`1–5` suất) và SV bấm "Chọn đăng ký" đi qua kiểm tra Điều 1 + chống trùng + khóa nguyên tử slot GVHD + giảm suất gợi ý (và tự đánh dấu `xac_nhan_gv = 'da_nhan'`).
- **Tài liệu bàn giao lệch số liệu thực tế:** `README.md` và `docs/danh_gia.md` vẫn ghi số liệu cũ (`17/17 passed`, `6 phân hệ`) → **Đồng bộ toàn bộ tài liệu bàn giao** khớp 100% số test, KPI và kiến trúc thực tế sau khi chạy kiểm chứng cuối cùng.

## Metadata
- **Complexity**: XL (4 Phases backend + frontend + tests + docs, 11 Tasks độc lập)
- **Source PRD**: N/A (Chốt từ 3 lựa chọn mở rộng Nhóm C của người dùng)
- **PRD Phase**: Standalone — Group C Operations Expansion + Handover Docs Sync
- **Estimated Files**: 22 files (8 CREATE, 14 UPDATE)

---

## UX Design

### Before
```
┌────────────────────────────────────────────────────────────────────────────┐
│ Tab Đề tài: SV phải tự gõ tay tên + tóm tắt từ đầu, không có danh sách     │
│   đề tài gợi ý từ GVHD; không lọc được dữ liệu theo học kỳ (dot).         │
│ Khiếu nại (Điều 10): Chỉ ghi chú email tĩnh trong văn bản, không có biểu   │
│   mẫu gửi khiếu nại hay bộ đếm SLA 48 giờ làm việc.                        │
│ Học kỳ & Mốc M1–M5: Muốn mở kỳ mới hay đổi ngày mốc phải sửa .env/CSV thủ  │
│   công; chưa có nút Đóng học kỳ lưu trữ đề tài & trả slot GVHD.            │
└────────────────────────────────────────────────────────────────────────────┘
```

### After
```
┌────────────────────────────────────────────────────────────────────────────┐
│ Tab Đề tài & Chống trùng (#tab-dang-ky):                                   │
│  + Card "Ngân hàng Đề tài gợi ý của GVHD":                                 │
│    - GVHD/Thư ký: đăng đề tài gợi ý (tên, tóm tắt, kỹ năng, 1–5 suất)      │
│    - SV: lọc ngành -> bấm [Chọn đăng ký ngay] (đi qua Điều 1 + chống trùng │
│      + khóa nguyên tử slot GV & suất gợi ý, tự gán xac_nhan_gv='da_nhan')  │
│  + Bộ lọc Đợt (#filter-dot-dt) trên bảng Đề tài & Dashboard (#filter-dot)  │
├────────────────────────────────────────────────────────────────────────────┤
│ Tab Khiếu nại & Đợt ĐATN (#tab-van-hanh — MỚI):                            │
│  1) Khiếu nại & SLA 48 giờ làm việc (Điều 10 Khoản 2):                     │
│     - SV/GV: gửi khiếu nại (trùng đề tài, gia hạn, đánh giá mốc, hội đồng) │
│     - Thư ký/Chủ tịch HĐ: Master-Detail xử lý + badge [Còn Xh / Quá hạn]   │
│     - Notification Drawer tự cảnh báo các khiếu nại sắp/đã quá SLA 48h     │
│  2) Quản trị Vòng đời Học kỳ (Thư ký điều hành, Chủ tịch xem):             │
│     - Tạo đợt mới (VD: 2026-HK3), đặt đợt hiện tại, sửa ngày 5 mốc M1–M5   │
│     - Nút [Đóng học kỳ & Lưu trữ] (Confirm Modal) -> chuyển da_duyet sang  │
│       luu_tru và tính lại so_sv_hien_tai thực tế cho toàn bộ 25 GVHD       │
└────────────────────────────────────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Ngân hàng Đề tài gợi ý | Không tồn tại | Card trong `#tab-dang-ky`: GV đăng gợi ý, SV chọn đăng ký nguyên tử | Đi qua Điều 1 + chống trùng + khóa slot GVHD |
| Bộ lọc học kỳ (`dot`) | Không có | Dropdown `#filter-dot-dt` (Tab Đề tài) & `#filter-dot-tk` (Dashboard) | Mặc định `"Tất cả"` / giữ tương thích 100% API cũ |
| Quản trị Đợt & Mốc `M1–M5` | Hardcode `.env` + `moc_tien_do.csv` | Form tạo đợt, sửa ngày `M1–M5` có kiểm tra thứ tự `M1 < ... < M5`, nút Đóng học kỳ | Đóng đợt chuyển `da_duyet → luu_tru` & nhả slot GV |
| Khiếu nại SLA 48h | Không có | Form gửi khiếu nại cho SV/GV; Master-Detail xử lý + đồng hồ SLA 48h làm việc cho TK/CT | Tích hợp vào chuông thông báo (`overlays.js`) |
| Tài liệu bàn giao | Số liệu cũ (`17/17`, 6 tab) | `README.md`, `SRS.md`, `danh_gia.md`, `kien_truc.md`, `huong_dan_su_dung.md` cập nhật khớp 100% | Khớp số lượng test & KPI thật sau khi chạy xong |

---

## Mandatory Reading

Files that MUST be read before implementing:

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 (critical) | `app/db.py` | 20-265, 360-570 | `LUOC_DO_SQL`, `_dam_bao_cot_mo_rong()`, `nap_du_lieu_mau_neu_trong()`, `dang_ky_de_tai_nguyen_tu()` |
| P0 (critical) | `app/nhac_moc.py` | 22-48 | Nơi đọc `config.DOT_HIEN_TAI` cần đổi sang `db.lay_dot_hien_tai()` |
| P0 (critical) | `app/hoi_dong.py` | 55-120 | Nơi đọc `config.DOT_HIEN_TAI` cần đổi sang `db.lay_dot_hien_tai()` |
| P0 (critical) | `app/thong_ke.py` | 12-105 | Thêm tham số tùy chọn `dot: str | None = None` giữ nguyên 100% đáp án khi `dot=None` |
| P1 (important) | `app/routers/topics_router.py` | 31-80 | Thêm tham số query `dot: str | None = None` vào `GET /api/de-tai` |
| P1 (important) | `app/routers/stats_router.py` | 1-33 | Truyền `dot: str | None = None` vào `GET /api/thong-ke/tong-quan` |
| P1 (important) | `app/schemas.py`, `app/main.py` | all | Thêm Pydantic schemas và đăng ký 3 router mới (`terms_router`, `appeals_router`, `topic_bank_router`) |
| P2 (reference) | `web/js/views/overlays.js`, `web/js/rbac.js` | all | Tích hợp badge & Notification Drawer cho Khiếu nại SLA 48h + tab `#tab-van-hanh` |
| P2 (reference) | `README.md`, `docs/SRS.md`, `docs/danh_gia.md` | all | Đồng bộ số liệu, bảng API, kiến trúc và kết quả kiểm chứng mới nhất |

## External Documentation

No external research needed — feature uses established internal patterns (SQLite `BEGIN IMMEDIATE` + `CHECK`, Python `datetime`/`timedelta`, FastAPI `APIRouter`, Vanilla ES6 Modules).

---

## Patterns to Mirror

### NAMING_CONVENTION
```python
# SOURCE: app/hoi_dong.py:21-46 & app/schemas.py:70-120
# Tiếng Việt không dấu snake_case; mã lỗi UPPER_SNAKE_CASE; Pydantic *In.
def tao_hoi_dong(..., db_path: str | None = None) -> dict:
class TaoDotMoiIn(BaseModel):
```

### ERROR_HANDLING
```python
# SOURCE: app/db.py:162-171 & app/hoi_dong.py:175-182
raise db.LoiNghiepVu(
    409,
    "HET_SUAT_DE_TAI_GOI_Y",
    f"Đề tài gợi ý {ma_gy} đã nhận đủ {row['so_suat']} sinh viên.",
)
```

### ATOMIC_TRANSACTION_PATTERN
```python
# SOURCE: app/db.py:560-627
# Dùng _mo_ket_noi(db_path, autocommit=True) + BEGIN IMMEDIATE + retry OperationalError locked + ghi_nhat_ky(..., conn=conn).
```

### SLA_WORKING_HOURS_PATTERN
```python
# Cộng đúng 48 giờ làm việc, bỏ qua Thứ 7 (weekday == 5) và Chủ nhật (weekday == 6):
def tinh_han_sla_48h(bat_dau: datetime) -> datetime:
    cur = bat_dau
    gio_da_cong = 0
    while gio_da_cong < 48:
        cur = cur + timedelta(hours=1)
        if cur.weekday() < 5:
            gio_da_cong += 1
    return cur
```

### FRONTEND_VIEW_PATTERN
```javascript
// SOURCE: web/js/views/defense.js & web/js/views/extensionsAgent.js
// Import từ ../api.js và ../ui.js; dùng openConfirmModal, showToast, withLoading; tuyệt đối 0 alert().
```

---

## Files to Change

| File | Action | Justification |
|---|---|---|
| `app/db.py` | UPDATE | Thêm 3 bảng (`dot_do_an`, `khieu_nai`, `de_tai_goi_y`) + indexes vào `LUOC_DO_SQL`; seed mặc định `dot_do_an` (`2026-HK2`) & 5 mẫu `de_tai_goi_y` trong `nap_du_lieu_mau_neu_trong()`; thêm `lay_dot_hien_tai()` |
| `app/quan_tri_dot.py` | CREATE | Nghiệp vụ Quản trị Học kỳ: danh sách đợt, tạo đợt mới, đặt đợt hiện tại, cập nhật ngày 5 mốc `M1–M5` (ràng buộc thứ tự ngày), đóng học kỳ lưu trữ nguyên tử & tính lại `so_sv_hien_tai` |
| `app/khieu_nai.py` | CREATE | Nghiệp vụ Khiếu nại SLA 48 giờ làm việc (Điều 10 Khoản 2): gửi khiếu nại, tính hạn SLA bỏ cuối tuần, lọc theo vai trò kèm `con_lai_gio` & `qua_han_sla`, xử lý & ghi nhật ký |
| `app/ngan_hang_de_tai.py` | CREATE | Nghiệp vụ Ngân hàng Đề tài gợi ý: liệt kê/lọc, GVHD tạo/đóng-mở đề tài gợi ý (`1–5` suất), SV chọn đăng ký nguyên tử đi qua Điều 1 + chống trùng + khóa slot GVHD + tăng `da_nhan_suat` + gán `xac_nhan_gv = 'da_nhan'` |
| `app/nhac_moc.py`, `app/hoi_dong.py` | UPDATE | Đọc đợt hiện tại động qua `db.lay_dot_hien_tai()` thay vì hằng số tĩnh `config.DOT_HIEN_TAI` |
| `app/thong_ke.py` | UPDATE | Hỗ trợ tham số tùy chọn `dot: str | None = None` trong `thong_ke_tong_quan()` (mặc định `None` giữ nguyên hành vi cũ 100%) |
| `app/schemas.py` | UPDATE | Thêm schemas: `TaoDotMoiIn`, `CapNhatMocIn`, `DongHocKyIn`, `TaoKhieuNaiIn`, `XuLyKhieuNaiIn`, `TaoDeTaiGoiYIn`, `CapNhatTrangThaiGoiYIn` |
| `app/routers/terms_router.py` | CREATE | Router `/api/dot-do-an*` và `/api/moc-tien-do/{ma_moc}` |
| `app/routers/appeals_router.py` | CREATE | Router `/api/khieu-nai*` |
| `app/routers/topic_bank_router.py` | CREATE | Router `/api/ngan-hang-de-tai*` |
| `app/routers/topics_router.py`, `stats_router.py` | UPDATE | Thêm query param tùy chọn `dot: str | None = None` cho `GET /api/de-tai` và `GET /api/thong-ke/tong-quan` |
| `app/main.py` | UPDATE | Đăng ký 3 router mới (`terms_router`, `appeals_router`, `topic_bank_router`) |
| `web/js/api.js`, `web/js/rbac.js`, `web/js/icons.js` | UPDATE | Thêm `store.dotDoAn`, `store.khieuNai`, `store.nganHangDeTai`, nhãn `statusTag`, cấu hình tab `#tab-van-hanh` (`Khiếu nại & Học kỳ`) và bộ đếm SLA |
| `web/index.html`, `web/app.js` | UPDATE | Thêm khối Ngân hàng Đề tài trong `#tab-dang-ky`, bộ lọc `dot`, tab `#tab-van-hanh` (Khiếu nại SLA 48h + Quản trị Học kỳ), và bind module mới |
| `web/js/views/topics.js`, `dashboard.js`, `overlays.js` | UPDATE | Nối bộ lọc `dot` cho Đề tài & Dashboard; đẩy cảnh báo Khiếu nại SLA 48h vào Notification Drawer |
| `web/js/views/operations.js` | CREATE | Module view cho Ngân hàng Đề tài gợi ý (card trong `#tab-dang-ky`), Khiếu nại SLA 48h (Master-Detail) và Quản trị Vòng đời Học kỳ (`#tab-van-hanh`) |
| `tests/test_nhom_c_van_hanh.py` | CREATE | Bộ kiểm thử toàn diện cho cả 3 phân hệ Nhóm C (Học kỳ & Đóng đợt, Khiếu nại SLA 48h, Ngân hàng Đề tài gợi ý nguyên tử) |
| `tests/test_f05_thong_ke.py` | UPDATE | Bổ sung kiểm tra asset `/static/js/views/operations.js` |
| `README.md`, `docs/SRS.md`, `docs/danh_gia.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md` | UPDATE | Đồng bộ số liệu, kiến trúc 11 router, 8 phân hệ web, tổng số test và kết quả KPI thật mới nhất |

## NOT Building
- **KHÔNG** thêm vai trò thứ 5 (`admin`) — giữ đúng 4 vai trò chuẩn theo quyết định đã thống nhất.
- **KHÔNG** thay đổi 200 đề tài mẫu gốc trong `data/de_tai.csv` hay tác động đến `so_sv_hien_tai` khởi tạo (5 mẫu `de_tai_goi_y` là bảng độc lập không chiếm slot cho tới khi SV chọn đăng ký).
- **KHÔNG** gửi email SMTP thực hay kết nối dịch vụ bên ngoài (giữ 100% offline-safe & tái lập).

---

## Step-by-Step Tasks

### Phase 1 — Schema CSDL & 3 Service Nghiệp vụ Nhóm C (`app/`)

#### Task 1: Mở rộng Schema `dot_do_an`, `khieu_nai`, `de_tai_goi_y` & `lay_dot_hien_tai()` (`app/db.py`)
- **ACTION**: Bổ sung 3 bảng mới + indexes vào `LUOC_DO_SQL`, thêm seed đợt mặc định & 5 đề tài gợi ý mẫu (không ảnh hưởng dữ liệu cũ), và thêm helper `lay_dot_hien_tai()`.
- **IMPLEMENT**:
  1. Thêm `CREATE TABLE IF NOT EXISTS dot_do_an`, `khieu_nai`, `de_tai_goi_y` + index `idx_khieu_nai_tt`, `idx_goi_y_nganh_tt` vào `LUOC_DO_SQL`.
  2. Trong `khoi_tao_csdl()` / `_dam_bao_cot_mo_rong(conn)`: tự chèn đợt mặc định `config.DOT_HIEN_TAI` (`'2026-HK2'`, `dang_mo`, `la_dot_hien_tai = 1`) nếu bảng `dot_do_an` đang trống.
  3. Thêm `lay_dot_hien_tai(conn: sqlite3.Connection | None = None, db_path: str | None = None) -> str`: truy vấn `SELECT ma_dot FROM dot_do_an WHERE la_dot_hien_tai = 1 ORDER BY ngay_tao DESC LIMIT 1`, fallback về `config.DOT_HIEN_TAI`.
  4. Trong `nap_du_lieu_mau_neu_trong()`: nếu `de_tai_goi_y` đang trống và `giang_vien` có dữ liệu, chèn sẵn 5 đề tài gợi ý mẫu thuộc 5 ngành (`CNTT`, `KHMT`, `HTTT`, `KTPM`, `ATTT`) gắn với các GVHD còn chỗ trống (`so_sv_hien_tai < han_muc`) để giao diện sẵn sàng trải nghiệm ngay.
  5. Cập nhật `dang_ky_de_tai_nguyen_tu()` trong `app/db.py`, `chay_nhac_moc()` trong `app/nhac_moc.py`, và `tao_hoi_dong()`/`lay_ung_vien_bao_ve()` trong `app/hoi_dong.py` dùng `db.lay_dot_hien_tai(...)` thay cho `config.DOT_HIEN_TAI` tĩnh.
- **MIRROR**: `app/db.py:20-260`.
- **GOTCHA**: Không được động tới `giang_vien.so_sv_hien_tai` khi seed `de_tai_goi_y` để bảo toàn 100% trạng thái slot cho stress test 50 luồng F01!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f01_dang_ky_va_trung.py tests/test_f05_thong_ke.py -q`

#### Task 2: Tạo Service Quản trị Vòng đời Học kỳ (`app/quan_tri_dot.py`) & Lọc theo `dot` (`app/thong_ke.py`)
- **ACTION**: Tạo `app/quan_tri_dot.py` và bổ sung tham số tùy chọn `dot: str | None = None` vào `app/thong_ke.py`.
- **IMPLEMENT**:
  1. `lay_danh_sach_dot(db_path=None) -> list[dict]`: trả danh sách đợt kèm thống kê số đề tài hoạt động (`da_duyet`/`cho_duyet`) và lưu trữ (`luu_tru`) của từng đợt.
  2. `tao_dot_moi(ma_dot, ten_dot, ngay_bat_dau, ngay_ket_thuc, dat_lam_hien_tai, nguoi_thuc_hien, db_path=None) -> dict`: kiểm tra `ngay_bat_dau < ngay_ket_thuc` (`422`), `ma_dot` không trùng (`409 DOT_DA_TON_TAI`); nếu `dat_lam_hien_tai=True` thì reset `la_dot_hien_tai = 0` trên các đợt cũ và đặt `1` cho đợt mới trong `BEGIN IMMEDIATE`, ghi nhật ký `tao_dot_do_an`.
  3. `dat_dot_hien_tai(ma_dot, nguoi_thuc_hien, db_path=None) -> dict`: chỉ cho đặt đợt đang `dang_mo` làm đợt hiện tại (`409 DOT_DA_DONG` nếu đã đóng).
  4. `cap_nhat_moc_tien_do(ma_moc, han_nop, ten_moc, mo_ta, nguoi_thuc_hien, db_path=None) -> dict`: kiểm tra định dạng `YYYY-MM-DD`, kiểm tra thứ tự thời gian nghiêm ngặt (`moc_truoc.han_nop < han_nop < moc_sau.han_nop` → nếu vi phạm ném `422 THU_TU_MOC_KHONG_HOP_LE`), cập nhật `moc_tien_do`, ghi nhật ký `cap_nhat_moc_tien_do`.
  5. `dong_hoc_ky_luu_tru(ma_dot, nguoi_thuc_hien, ghi_chu="", db_path=None) -> dict`: trong `BEGIN IMMEDIATE`:
     - Kiểm tra `dot_do_an` tồn tại (`404`) và đang `dang_mo` (`409 DOT_DA_DONG`).
     - Chuyển toàn bộ `de_tai` thuộc `ma_dot` có `trang_thai = 'da_duyet'` sang `'luu_tru'` (đếm `so_luu_tru`), và chuyển `trang_thai = 'cho_duyet'` sang `'tu_choi'` (đếm `so_huy_cho_duyet`).
     - Đồng bộ tính lại `giang_vien.so_sv_hien_tai = (SELECT COUNT(*) FROM de_tai WHERE de_tai.ma_gv = giang_vien.ma_gv AND de_tai.trang_thai IN ('da_duyet', 'cho_duyet'))` (Điều 3 Khoản 3).
     - Đặt `dot_do_an.trang_thai = 'da_dong'`, `ngay_dong = _now_iso()`, ghi nhật ký `dong_hoc_ky`.
  6. Trong `app/thong_ke.py`: thêm `dot: str | None = None` vào `thong_ke_tong_quan(db_path=None, dot=None)`: khi `dot` được truyền thì lọc bảng `de_tai` & `nop_bai` (JOIN `de_tai`) theo `dt.dot = ?`; khi `dot is None` giữ nguyên 100% SQL hiện tại để đảm bảo `test_f05_sql_khop_tinh_tay_tren_tap_nho` xanh tuyệt đối.
- **MIRROR**: `app/hoi_dong.py` (`BEGIN IMMEDIATE` retry loop).
- **GOTCHA**: Trong `dong_hoc_ky_luu_tru`, KHÔNG xóa `de_tai` mà đổi sang `'luu_tru'` để `lay_danh_sach_de_tai_de_so_sanh()` vẫn đối chiếu chống trùng ngữ nghĩa trong 3 học kỳ gần nhất (Điều 2 Khoản 1).
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app/quan_tri_dot.py app/thong_ke.py`

#### Task 3: Tạo Service Khiếu nại SLA 48 giờ làm việc (`app/khieu_nai.py`)
- **ACTION**: Tạo `app/khieu_nai.py` thực thi đầy đủ Điều 10 Khoản 2 với hàm tính SLA 48h bỏ cuối tuần.
- **IMPLEMENT**:
  1. `tinh_han_sla_48h(bat_dau: datetime) -> datetime`: cộng đúng 48 giờ chỉ tính ngày Thứ 2–Thứ 6 (`weekday() < 5`).
  2. `bo_sung_trang_thai_sla(row_dict: dict, now_dt: datetime | None = None) -> dict`: tính `con_lai_gio` (làm tròn 1 chữ số thập phân) và `qua_han_sla: bool` (chỉ `True` khi `trang_thai in ('moi_tiep_nhan', 'dang_xu_ly')` và `now_dt > han_phan_hoi_dt`).
  3. `tao_khieu_nai(nguoi_gui, vai_tro_gui, loai_khieu_nai, doi_tuong, tieu_de, noi_dung, thoi_diem_tao: datetime | None = None, db_path=None) -> dict`: sinh mã `KN0001`, tính `han_phan_hoi`, chèn `khieu_nai`, ghi nhật ký `tao_khieu_nai`.
  4. `lay_danh_sach_khieu_nai(user: dict, trang_thai: str | None = None, now_dt: datetime | None = None, db_path=None) -> list[dict]`: `sinh_vien` và `giang_vien` chỉ thấy `nguoi_gui == user["ma_lien_ket"]`; `thu_ky_khoa` và `chu_tich_hd` thấy toàn bộ, ưu tiên xếp các ca `qua_han_sla` / đang mở lên đầu.
  5. `xu_ly_khieu_nai(ma_khieu_nai, trang_thai_moi, phan_hoi, nguoi_xu_ly, db_path=None) -> dict`: kiểm tra `trang_thai_moi in ('dang_xu_ly', 'da_giai_quyet', 'tu_choi')`, yêu cầu `len(phan_hoi.strip()) >= 5` (`422 THIEU_PHAN_HOI`), chặn sửa lại nếu đã `da_giai_quyet`/`tu_choi` (`409 DA_XU_LY`), cập nhật và ghi nhật ký `xu_ly_khieu_nai`.
- **MIRROR**: `SLA_WORKING_HOURS_PATTERN` & `app/nhac_moc.py`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app/khieu_nai.py`

#### Task 4: Tạo Service Ngân hàng Đề tài gợi ý (`app/ngan_hang_de_tai.py`)
- **ACTION**: Tạo `app/ngan_hang_de_tai.py` quản lý danh mục đề tài gợi ý và luồng SV chọn đăng ký nguyên tử.
- **IMPLEMENT**:
  1. `lay_danh_sach_goi_y(nganh=None, trang_thai=None, q=None, db_path=None) -> list[dict]`: JOIN `giang_vien` trả thêm `ten_gv`, `hoc_vi`, `han_muc`, `so_sv_hien_tai` để SV nhìn rõ cả suất đề tài gợi ý lẫn chỗ trống của GVHD.
  2. `tao_de_tai_goi_y(ten_de_tai, tom_tat, tu_khoa, nganh, yeu_cau_ky_nang, ma_gv, so_suat, nguoi_tao, db_path=None) -> dict`: kiểm tra GV tồn tại (`404`), sinh mã `GY001`, chèn `de_tai_goi_y` gắn `dot = db.lay_dot_hien_tai()`, ghi nhật ký `tao_de_tai_goi_y`.
  3. `cap_nhat_trang_thai_goi_y(ma_goi_y, trang_thai, nguoi_thuc_hien, ma_gv_kiem_tra=None, db_path=None) -> dict`: kiểm tra sở hữu `ma_gv`, cho phép đóng (`dong`) hoặc mở lại (`mo`, nếu `da_nhan_suat < so_suat`).
  4. `chon_dang_ky_goi_y(ma_goi_y, ma_sv, ho_ten_sv, nguoi_thuc_hien, db_path=None) -> dict`:
     - Đọc đề tài gợi ý (`404`), kiểm tra `trang_thai == 'mo'` và `da_nhan_suat < so_suat` (`409 HET_SUAT_DE_TAI_GOI_Y`).
     - Kiểm tra Điều 1 (`db.kiem_tra_dieu_kien_sv`) và SV chưa có đề tài hoạt động (`409 SV_DA_DANG_KY`).
     - Chạy `trung_de_tai.kiem_tra_tuong_dong(gy["ten_de_tai"], gy["tom_tat"], kho, tu_khoa=gy["tu_khoa"])` (nếu `muc_do == "chan"` trả `409 TRUNG_DE_TAI`, nếu `"canh_bao"` thì `trang_thai = "cho_duyet"`, ngược lại `"da_duyet"`).
     - Trong **1 giao dịch nguyên tử duy nhất `BEGIN IMMEDIATE`**:
       - Kiểm tra lại `da_nhan_suat < so_suat AND trang_thai = 'mo'` và `UPDATE de_tai_goi_y SET da_nhan_suat = da_nhan_suat + 1, trang_thai = CASE WHEN da_nhan_suat + 1 >= so_suat THEN 'da_du' ELSE 'mo' END WHERE ma_goi_y = ? AND trang_thai = 'mo' AND da_nhan_suat < so_suat`.
       - `UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 WHERE ma_gv = ? AND so_sv_hien_tai < han_muc` (`409 VUOT_HAN_MUC_GVHD` nếu đầy).
       - `INSERT INTO de_tai (..., xac_nhan_gv = 'da_nhan', ghi_chu_gv = 'Chọn từ Ngân hàng đề tài gợi ý GVHD')` + khởi tạo 5 mốc `nop_bai` + `ghi_nhat_ky('chon_de_tai_goi_y', ...)`.
- **MIRROR**: `app/db.py:355-491` (`dang_ky_de_tai_nguyen_tu`).
- **GOTCHA**: Phải cập nhật `de_tai_goi_y.da_nhan_suat` và `giang_vien.so_sv_hien_tai` trong CÙNG một giao dịch `BEGIN IMMEDIATE` để nếu 2 SV bấm chọn suất cuối cùng cùng mili-giây thì đúng 1 người thành công và người kia nhận `409 HET_SUAT_DE_TAI_GOI_Y`!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app/ngan_hang_de_tai.py`

---

### Phase 2 — Routers FastAPI & Schemas (`app/schemas.py`, `app/routers/*`, `app/main.py`)

#### Task 5: Bổ sung Schemas & Tạo 3 Router mới (`terms_router.py`, `appeals_router.py`, `topic_bank_router.py`) + Nối `dot` vào `topics_router`/`stats_router`
- **ACTION**: Cập nhật `app/schemas.py`, tạo 3 router mới, thêm bộ lọc `dot` và đăng ký vào `app/main.py`.
- **IMPLEMENT**:
  1. `app/schemas.py`: thêm `TaoDotMoiIn`, `CapNhatMocIn`, `DongHocKyIn`, `TaoKhieuNaiIn`, `XuLyKhieuNaiIn`, `TaoDeTaiGoiYIn`, `CapNhatTrangThaiGoiYIn`.
  2. `app/routers/terms_router.py`:
     - `GET /api/dot-do-an` (`nguoi_dung_hien_tai`)
     - `POST /api/dot-do-an` (`yeu_cau_vai_tro("thu_ky_khoa")`, `status_code=201`)
     - `POST /api/dot-do-an/{ma_dot}/kich-hoat` (`yeu_cau_vai_tro("thu_ky_khoa")`)
     - `POST /api/dot-do-an/{ma_dot}/dong` (`yeu_cau_vai_tro("thu_ky_khoa")`)
     - `POST /api/moc-tien-do/{ma_moc}` (`yeu_cau_vai_tro("thu_ky_khoa")`)
  3. `app/routers/appeals_router.py`:
     - `GET /api/khieu-nai` (`nguoi_dung_hien_tai`)
     - `POST /api/khieu-nai` (`yeu_cau_vai_tro("sinh_vien", "giang_vien")`, `status_code=201`)
     - `POST /api/khieu-nai/{ma_khieu_nai}/xu-ly` (`yeu_cau_vai_tro("thu_ky_khoa", "chu_tich_hd")`)
  4. `app/routers/topic_bank_router.py`:
     - `GET /api/ngan-hang-de-tai` (`nguoi_dung_hien_tai`)
     - `POST /api/ngan-hang-de-tai` (`yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")`, `status_code=201`)
     - `POST /api/ngan-hang-de-tai/{ma_goi_y}/trang-thai` (`yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")`)
     - `POST /api/ngan-hang-de-tai/{ma_goi_y}/chon` (`yeu_cau_vai_tro("sinh_vien")`, `status_code=201`)
  5. `app/routers/topics_router.py`: thêm `dot: str | None = None` vào `GET /api/de-tai`.
  6. `app/routers/stats_router.py`: thêm `dot: str | None = None` vào `GET /api/thong-ke/tong-quan`.
  7. `app/main.py`: import và include `terms_router.router`, `appeals_router.router`, `topic_bank_router.router`.
- **MIRROR**: `app/routers/defense_router.py`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app && .\.venv\Scripts\python.exe -m pytest tests/test_auth_rbac.py tests/test_f05_thong_ke.py -q`

---

### Phase 3 — Giao diện Frontend 4 Vai trò (`web/`)

#### Task 6: Cập nhật Icons, Store, RBAC, App Shell & Tab `#tab-van-hanh` (`web/js/icons.js`, `api.js`, `rbac.js`, `index.html`, `app.js`)
- **ACTION**: Bổ sung icon, state store, cấu hình RBAC cho tab mới `#tab-van-hanh` (`Khiếu nại & Học kỳ`), khối Ngân hàng Đề tài gợi ý trong `#tab-dang-ky`, và dropdown lọc Đợt (`dot`).
- **IMPLEMENT**:
  1. `web/js/icons.js`: thêm icon `layers` (hoặc `inbox`) cho tab Khiếu nại & Học kỳ.
  2. `web/js/api.js`: thêm `store.dotDoAn = []`, `store.khieuNai = []`, `store.nganHangDeTai = []`, `store.selectedKhieuNaiMa = null`; bổ sung `statusTag` cho `dang_mo`, `da_dong`, `moi_tiep_nhan`, `dang_xu_ly`, `da_giai_quyet`, `mo`, `da_du`, `dong`, `luu_tru`.
  3. `web/js/rbac.js`: thêm `ROLE_TAB_TITLES` cho tab `van-hanh` (`sinh_vien`: `"Khiếu nại (SLA 48h)"`, `giang_vien`: `"Khiếu nại (SLA 48h)"`, `thu_ky_khoa`: `"Học kỳ & Khiếu nại"`, `chu_tich_hd`: `"Giám sát Khiếu nại & Đợt"`); cập nhật `capNhatSoDemThongBao()` tính thêm số khiếu nại mở (`#nav-count-vh` + `#notif-badge`).
  4. `web/index.html`:
     - Thêm nút Sidebar `data-tab="van-hanh" data-roles="sinh_vien,giang_vien,thu_ky_khoa,chu_tich_hd"` + `#nav-count-vh`.
     - Thêm bộ lọc `#filter-dot-tk` trên `#tab-tong-quan` và `#filter-dot-dt` trên `#tab-dang-ky`.
     - Thêm card `#card-topic-bank` trong `#tab-dang-ky` (form đăng đề tài gợi ý cho `giang_vien,thu_ky_khoa` + bảng lọc & nút `Chọn đăng ký` cho `sinh_vien`).
     - Thêm section `#tab-van-hanh`:
       - Khối **Khiếu nại & SLA 48 giờ làm việc (Điều 10 Khoản 2)**: form gửi khiếu nại (`data-roles="sinh_vien,giang_vien"`), Master-Detail xử lý khiếu nại (`#kn-inbox-card`, `data-roles="thu_ky_khoa,chu_tich_hd"`), và bảng lịch sử khiếu nại (`#tbl-khieu-nai`).
       - Khối **Quản trị Vòng đời Học kỳ & Mốc M1–M5** (`#card-term-mgmt`, `data-roles="thu_ky_khoa,chu_tich_hd"`): bảng danh sách đợt (nút `Kích hoạt` / `Đóng học kỳ` cho `thu_ky_khoa`), form tạo đợt mới (`data-roles="thu_ky_khoa"`), và bảng chỉnh ngày 5 mốc `M1–M5` (`data-roles="thu_ky_khoa"`).
  5. `web/app.js`: import `bindOperationEvents`, `taiVanHanhVaNganHang` từ `./js/views/operations.js`, gọi trong `taiDuLieuSauDangNhap()`.
- **GOTCHA**: Kiểm tra `Select-String` đảm bảo 100% ID mới xuất hiện duy nhất 1 lần trong `web/index.html`.
- **VALIDATE**: `Select-String -Path web\index.html -Pattern 'id="(tab-van-hanh|card-topic-bank|kn-inbox-card|card-term-mgmt)"'`

#### Task 7: Tạo `web/js/views/operations.js` & Cập nhật `topics.js`, `dashboard.js`, `overlays.js`
- **ACTION**: Xây dựng toàn bộ logic UI cho 3 phân hệ Nhóm C và tích hợp lọc `dot` + cảnh báo SLA 48h trong Notification Drawer.
- **IMPLEMENT**:
  1. `web/js/views/operations.js`:
     - `taiNganHangDeTai(onChanged)`: tải `GET /api/ngan-hang-de-tai`, render bảng `#tbl-topic-bank` với suất (`da_nhan_suat/so_suat`), trạng thái chỗ GVHD, nút **Chọn đăng ký** (`sinh_vien`, qua `openConfirmModal`) và nút **Đóng / Mở lại** (`giang_vien` chủ sở hữu / `thu_ky_khoa`); xử lý form `#form-tao-goi-y`.
     - `taiKhieuNai(onChanged)`: tải `GET /api/khieu-nai`, hiển thị badge SLA (`Còn X.Xh` / `Quá hạn SLA 48h` màu đỏ), Master-Detail `#kn-inbox-card` cho `thu_ky_khoa` / `chu_tich_hd` với ô nhập phản hồi & nút `Đang xử lý`, `Đã giải quyết`, `Từ chối`; xử lý form `#form-khieu-nai`.
     - `taiQuanTriDot(onChanged)`: tải `GET /api/dot-do-an` + `GET /api/moc-tien-do`, điền dropdown `#filter-dot-dt` và `#filter-dot-tk`, render bảng đợt với nút `Đặt hiện tại` và `Đóng học kỳ & Lưu trữ` (qua `openConfirmModal` cảnh báo `danger: true`), render bảng chỉnh hạn 5 mốc `M1–M5` kèm nút `Lưu hạn`, xử lý form `#form-tao-dot`.
  2. `web/js/views/topics.js`: gửi `dot` từ `#filter-dot-dt` khi gọi `/api/de-tai`, bind sự kiện `change` cho `#filter-dot-dt`.
  3. `web/js/views/dashboard.js`: gửi `dot` từ `#filter-dot-tk` khi gọi `/api/thong-ke/tong-quan`, bind sự kiện `change` cho `#filter-dot-tk`.
  4. `web/js/views/overlays.js`: trong `renderNotifDrawer()`, bổ sung hiển thị các khiếu nại mở (`moi_tiep_nhan`, `dang_xu_ly`) kèm cảnh báo `SLA 48h` cho `thu_ky_khoa` và `chu_tich_hd` (và cho `chu_tich_hd` thấy luôn đơn gia hạn `cho_duyet` trong Notification Drawer!).
- **MIRROR**: `web/js/views/defense.js` & `web/js/views/extensionsAgent.js`.
- **VALIDATE**: `Select-String -Path web\app.js,web\js\*.js,web\js\views\*.js -Pattern '\balert\s*\('` → `0` kết quả.

---

### Phase 4 — Kiểm thử Nhóm C, Kiểm chứng Trình duyệt & Đồng bộ Tài liệu Bàn giao

#### Task 8: Viết Bộ Test Nhóm C (`tests/test_nhom_c_van_hanh.py`) & Cập nhật `tests/test_f05_thong_ke.py`
- **ACTION**: Tạo `tests/test_nhom_c_van_hanh.py` kiểm thử toàn diện 3 phân hệ (chú ý cô lập dữ liệu hoặc dùng `TemporaryDirectory` riêng cho bài test `dong_hoc_ky_luu_tru` để không đóng đợt trên DB chung của các test khác!).
- **IMPLEMENT**:
  1. `test_quan_tri_dot_tao_sua_moc_va_dong_hoc_ky_luu_tru` *(dùng DB tạm riêng trong `TemporaryDirectory`)*:
     - Tạo đợt mới `2026-HK3`, kích hoạt đợt hiện tại; kiểm tra sửa ngày mốc `M2` vi phạm thứ tự (`>= M3`) bị `422 THU_TU_MOC_KHONG_HOP_LE`; sửa hợp lệ `2026-04-16` thành công (`200`).
     - Chạy `dong_hoc_ky_luu_tru('2026-HK2')` → toàn bộ đề tài `da_duyet` của `2026-HK2` chuyển thành `'luu_tru'`, `giang_vien.so_sv_hien_tai` được giải phóng về `0` (cho đợt cũ), nhưng `lay_danh_sach_de_tai_de_so_sanh()` vẫn giữ nguyên các đề tài `'luu_tru'` để chống trùng 3 học kỳ!
     - Kiểm tra lọc `GET /api/de-tai?dot=2026-HK2` và `GET /api/thong-ke/tong-quan?dot=2026-HK2`.
  2. `test_khieu_nai_sla_48h_bo_cuoi_tuan_va_xu_ly`:
     - Kiểm tra `tinh_han_sla_48h(datetime(2026, 5, 8, 9, 0, tzinfo=UTC))` (Thứ 6 09:00 → nhảy qua Thứ 7 & CN → Thứ 3 09:00, tức đúng +96h lịch = +48h làm việc!).
     - SV gửi khiếu nại (`201 KN0001`), SV khác không thấy khiếu nại này (`data scoping`), `thu_ky_khoa` thấy kèm cờ `qua_han_sla=False`, gửi phản hồi ngắn `< 5` ký tự bị `422`, xử lý `da_giai_quyet` thành công (`200`), xử lý lại lần 2 bị `409 DA_XU_LY`.
  3. `test_ngan_hang_de_tai_tao_chon_nguyen_tu_va_het_suat`:
     - `GV05` đăng đề tài gợi ý (`so_suat=1`), `GV06` không được đóng đề tài của `GV05` (`403`).
     - `SV22994` bấm chọn đăng ký (`POST /api/ngan-hang-de-tai/{ma}/chon`) → `201`, tạo đề tài mới với `xac_nhan_gv == 'da_nhan'`, `da_nhan_suat == 1`, `trang_thai == 'da_du'`, `so_sv_hien_tai` của `GV05` tăng 1.
     - `SV22993` cố chọn lại đề tài đã hết suất → `409 HET_SUAT_DE_TAI_GOI_Y`.
     - Dọn dữ liệu thử nghiệm sau test để không ảnh hưởng slot test khác.
  4. Cập nhật `tests/test_f05_thong_ke.py` thêm `"/static/js/views/operations.js"`.
- **GOTCHA**: BẮT BUỘC dùng DB tạm riêng (`TemporaryDirectory`) cho test `dong_hoc_ky_luu_tru` để không làm thay đổi trạng thái `2026-HK2` trên DB chung của các test F01–F06 khác!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest -v` và `.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py`.

#### Task 9: Kiểm chứng Trực tiếp trên Trình duyệt cho 4 Vai trò
- **ACTION**: Khởi động lại Uvicorn trên `http://127.0.0.1:8000` (cùng Ollama `academic-advisor:latest`) và chạy `browser` subagent xác minh toàn bộ giao diện Nhóm C:
  - `GV03`: Đăng 1 đề tài gợi ý vào Ngân hàng Đề tài trên `#tab-dang-ky`; gửi 1 khiếu nại/phản ánh trên `#tab-van-hanh`.
  - `SV22001`: Thấy Ngân hàng Đề tài gợi ý trong `#tab-dang-ky`; gửi khiếu nại trên `#tab-van-hanh` có hiển thị hạn SLA 48h.
  - `thuky`: Thấy `#kn-inbox-card` Master-Detail Khiếu nại + cảnh báo trong Notification Drawer; thấy `#card-term-mgmt` danh sách đợt, form tạo đợt mới và bảng chỉnh ngày 5 mốc `M1–M5`; kiểm tra bộ lọc Đợt trên Dashboard và bảng Đề tài.
  - `chutich`: Thấy Master-Detail Khiếu nại & danh sách Đợt (chỉ đọc phần quản trị đợt), `0` lỗi console & `0` lỗi HTTP `>= 400`.

#### Task 10: Đồng bộ Toàn bộ Tài liệu Bàn giao (`README.md`, `docs/SRS.md`, `docs/danh_gia.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`)
- **ACTION**: Cập nhật số liệu thực tế mới nhất sau khi chạy thành công toàn bộ kiểm thử và KPI:
  - `README.md`: cập nhật số phân hệ (8 phân hệ web), 11 router FastAPI, lệnh chạy 1 chạm `scripts/chay_he_thong.ps1`, tích hợp Ollama cục bộ, bảng bằng chứng nghiệm thu mới nhất (cập nhật tổng số `pytest` thật).
  - `docs/danh_gia.md`: cập nhật bảng kết quả ngày chạy mới nhất & tổng số kiểm thử tự động (`41/41+ passed`), giữ nguyên lịch sử so sánh trước/sau hiệu chỉnh.
  - `docs/SRS.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`: bổ sung đầy đủ 3 phân hệ Nhóm C (`dot_do_an`, `khieu_nai`, `de_tai_goi_y`) và hướng dẫn thao tác cho 4 vai trò.
- **VALIDATE**: Đọc kiểm tra lại từng file docs đảm bảo mọi con số khớp 100% kết quả chạy thực tế.

---

## Validation Commands

### Static Analysis
```powershell
.\.venv\Scripts\python.exe -m compileall -q app scripts tests
Select-String -Path web\index.html -Pattern 'id="(tab-van-hanh|card-topic-bank|kn-inbox-card|card-term-mgmt)"'
Select-String -Path web\app.js,web\js\*.js,web\js\views\*.js -Pattern '\balert\s*\('
```
EXPECT: `compileall` exit `0`, mỗi ID xuất hiện đúng `1` lần, `0` lệnh gọi `alert(`.

### Full Test Suite & KPI Gate
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py
```
EXPECT: Toàn bộ `41/41 pytest` passed (0 failures, 0 regressions) và `7/7 KPI dat=True`.

---

## Acceptance Criteria
- [ ] Hoàn thành đủ 10 tasks across Phases 1–4
- [ ] Toàn bộ `pytest -v` (41 tests) xanh 100%, không phá 38 test cũ
- [ ] Toàn bộ `7/7 KPI` đạt `dat=True`
- [ ] Kiểm chứng trình duyệt đủ 4 vai trò (`GV03`, `SV22001`, `thuky`, `chutich`) với `0` lỗi console và `0` lỗi HTTP `>= 400`
- [ ] Toàn bộ tài liệu bàn giao (`README.md`, `docs/SRS.md`, `docs/danh_gia.md`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`) đồng bộ 100% số liệu thật

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Test `dong_hoc_ky_luu_tru` làm đóng `2026-HK2` trên DB test chung gây gãy test F01–F06 khác | High | High | Cô lập hoàn toàn test đóng học kỳ trong `tempfile.TemporaryDirectory()` riêng |
| 2 SV đồng thời chọn suất cuối của `de_tai_goi_y` gây vượt suất hoặc lệch slot GVHD | Medium | High | Khóa cả `de_tai_goi_y` và `giang_vien` trong cùng 1 giao dịch `BEGIN IMMEDIATE` + `CHECK (da_nhan_suat <= so_suat)` |
| Sửa ngày 5 mốc `M1–M5` gây mất thứ tự thời gian (`M3 < M2`) | Low | Medium | Kiểm tra ràng buộc thứ tự nghiêm ngặt `han_truoc < han_moi < han_sau` ngay trong `cap_nhat_moc_tien_do()` |
| Số liệu trong `README.md` / `docs/danh_gia.md` không khớp kết quả chạy cuối | Low | Low | Chỉ điền số liệu vào docs SAU khi đã chạy xong lần cuối `pytest -v` và `danh_gia_kpi.py` |
