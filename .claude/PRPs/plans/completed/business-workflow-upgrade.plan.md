# Plan: Nâng cấp Nghiệp vụ Chuyên sâu 4 Vai trò (Tuân thủ Quy chế, Thực quyền GVHD, Hội đồng Bảo vệ & Tối ưu Cổng Agent)

## Summary
Kế hoạch này nâng cấp toàn diện lớp nghiệp vụ (Nhóm A + Nhóm B) trên nhánh `feat/auth-login-rbac` (nền tảng commit `2f1f0dd`, `31/31 pytest` và `7/7 KPI` đang xanh), giữ nguyên cấu trúc **4 vai trò chuẩn** (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`). Cụ thể: (1) vá toàn bộ điểm lệch giữa quy chế (`data/quy_dinh_do_an.md`) và mã nguồn (điều kiện `>= 85%` tín chỉ & kỷ luật ở Điều 1, cửa sổ 24h + tệp minh chứng + thẩm quyền duyệt gia hạn của `chu_tich_hd` ở Điều 5, siết chặt data scoping API); (2) mở rộng thực quyền chuyên môn cho **Giảng viên hướng dẫn** (xác nhận nhận hướng dẫn không phá luồng tự duyệt `< 0.55` của F01, đánh giá Đạt/Cần sửa từng mốc `M1–M4`, cho ý kiến đồng thuận gia hạn 2 cấp); (3) xây dựng hoàn chỉnh phân hệ **Hội đồng Bảo vệ, Phân công Phản biện (`GVPB != GVHD`) & Chấm điểm cuối khóa** cho `chu_tich_hd` và `giang_vien` (Điều 8, không để AI chấm điểm theo Điều 7 Khoản 3); và (4) tối ưu cổng xác nhận Agent cho phép sinh viên tự xác nhận đề xuất thuộc thẩm quyền cá nhân.

## User Story
As a sinh viên, giảng viên hướng dẫn, thư ký khoa, hoặc chủ tịch hội đồng,
I want các quy tắc học vụ từ đầu vào (85% tín chỉ), nhận hướng dẫn, nhận xét tiến độ M1–M4, gia hạn có minh chứng & ý kiến GVHD, cổng Agent đúng thẩm quyền, đến lập hội đồng phản biện và chấm điểm bảo vệ vận hành khép kín đúng vai trò,
So that toàn bộ quy trình 1 học kỳ đồ án tốt nghiệp phản ánh sát thực tế đại học, tuân thủ 100% Điều 1–Điều 10 của quy chế và không rò rỉ dữ liệu giữa các vai trò.

## Problem → Solution
- **Lệch quy chế & hở phạm vi API (Nhóm A):** `chu_tich_hd` chưa duyệt được gia hạn (trái Điều 5 Khoản 3); chưa kiểm tra `>= 85%` tín chỉ & kỷ luật (Điều 1 Khoản 2); chưa có kiểm tra cửa sổ 24h & đính kèm minh chứng gia hạn (Điều 5 Khoản 1); API `/api/thong-ke/*` chưa chặn `sinh_vien` và `/api/nhac-moc/lich-su` chưa lọc theo SV phụ trách cho `giang_vien` → **Cưỡng chế đầy đủ ở tầng DB + Service + Router** mà vẫn giữ 100% tương thích ngược với 31 test và 7 KPI hiện có.
- **GVHD thiếu quyền chuyên môn thực tế (Nhóm B.1):** GVHD chỉ duyệt được đề tài cảnh báo trùng (`0.55–0.72`), không có chỗ xác nhận nhận hướng dẫn, không đánh giá được bài nộp `M1–M4` và không có tiếng nói trong đơn gia hạn của SV mình → **Thêm xác nhận GVHD (`xac_nhan_gv`), luồng đánh giá bài nộp `M1–M4` (`dat`/`yeu_cau_sua` + nhận xét), và ý kiến đồng thuận gia hạn 2 cấp** (giữ nguyên auto-`da_duyet` cho đề tài `< 0.55` để không phá KPI F01).
- **Chủ tịch Hội đồng chỉ đọc & thiếu phân hệ Bảo vệ (Nhóm B.2):** Vòng đời bị đứt sau khi xét đủ Điều 8, `chu_tich_hd` không thể lập hội đồng, phân công phản biện hay chốt điểm → **Xây dựng module `app/hoi_dong.py` + `app/routers/defense_router.py` + tab `Hội đồng & Bảo vệ`** với ràng buộc cứng `CHECK (ma_gv_phan_bien != ma_gv_huong_dan)` trong SQLite, chấm điểm phân vai (GVHD 20% + GVPB 30% + Hội đồng 50%), chốt điểm bất biến và xuất CSV.
- **Trải nghiệm "duyệt 2 lần" ở Cổng Agent:** SV nhờ Agent lập đơn gia hạn nhưng phải đợi Thư ký xác nhận Agent rồi Thư ký lại duyệt đơn gia hạn lần nữa → **Cho phép SV tự xác nhận đề xuất ghi thuộc quyền cá nhân (`xin_gia_han`, `dang_ky_de_tai` của chính mình)**, vẫn trả `403` cho mã lạ/không sở hữu hoặc hành động quản trị.

## Metadata
- **Complexity**: XL (4 tầng Backend + DB + Frontend + Tests, chia 5 Phase / 11 Tasks độc lập)
- **Source PRD**: N/A (Chốt trực tiếp từ phiên phân tích 4 vai trò & xác nhận 4 quyết định nghiệp vụ của người dùng)
- **PRD Phase**: Standalone — Business Workflow Upgrade (Nhóm A + Nhóm B, giữ 4 vai trò chuẩn)
- **Estimated Files**: 22 files (4 CREATE, 18 UPDATE)

---

## UX Design

### Before
```
┌────────────────────────────────────────────────────────────────────────────┐
│ SV: Đăng ký <0.55 -> da_duyet luôn, GVHD không nhận xét được M1-M4        │
│ SV: Xin gia hạn -> chỉ nhập text, không minh chứng, Agent phải nhờ TK xác │
│     nhận rồi TK lại duyệt đơn gia hạn lần 2                                │
│ GVHD: Chỉ thấy bảng đề tài & đơn gia hạn đọc-only (trừ đề tài trùng)      │
│ Chủ tịch HĐ: Chỉ xem Dashboard + Nhật ký, không duyệt gia hạn, không có   │
│              Hội đồng bảo vệ / Phân công phản biện / Bảng điểm cuối khóa   │
└────────────────────────────────────────────────────────────────────────────┘
```

### After
```
┌────────────────────────────────────────────────────────────────────────────┐
│ Sidebar (7 phân hệ, ẩn/hiện chuẩn 4 vai trò):                              │
│  [1] Tổng quan  [2] Đề tài  [3] .docx  [4] Mốc & Gia hạn                   │
│  [5] Hội đồng & Bảo vệ (MỚI)  [6] Hỏi đáp RAG  [7] Trợ lý AI & Nhật ký    │
├────────────────────────────────────────────────────────────────────────────┤
│ SV:                                                                        │
│  - Timeline M1–M5 hiện thêm huy hiệu đánh giá của GVHD & nhận xét cụ thể   │
│  - Form Gia hạn cho đính kèm minh chứng (.pdf/.png/.jpg) + ngày tham chiếu │
│  - Tab Agent: tự bấm [Xác nhận tạo đơn] cho đề xuất cá nhân của mình       │
│  - Tab Hội đồng: xem lịch bảo vệ, GVPB được phân công & điểm tổng kết      │
├────────────────────────────────────────────────────────────────────────────┤
│ GVHD:                                                                      │
│  - Tab Đề tài: xác nhận tiếp nhận hướng dẫn (da_nhan / tu_choi)            │
│  - Tab Mốc & Gia hạn: chấm Đạt / Yêu cầu sửa cho bài nộp M1–M4 của SV +    │
│    bấm Đồng thuận / Không đồng thuận cho đơn gia hạn của SV phụ trách      │
│  - Tab Hội đồng: nhập điểm GVHD (SV hướng dẫn) & điểm GVPB (SV phản biện)  │
│  - Tab Trợ lý AI: mở chế độ tra cứu đọc (đồng nhất UI với Backend)         │
├────────────────────────────────────────────────────────────────────────────┤
│ Chủ tịch HĐ & Thư ký khoa:                                                 │
│  - Cả 2 cùng duyệt Master-Detail Gia hạn (thấy ý kiến GVHD + minh chứng)   │
│  - Tab Hội đồng (Chủ tịch HĐ điều hành chính):                             │
│    Lập Tiểu ban HĐ -> Chọn SV đủ Điều 8 -> Gán GVPB (tự lọc bỏ GVHD) ->    │
│    Nhập điểm Hội đồng -> Chốt bảng điểm bất biến -> Xuất CSV Hội đồng      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Đăng ký đề tài SV | Mọi tài khoản SV đều đăng ký được | Kiểm tra `ty_le_tin_chi >= 85` & `bi_ky_luat == 0` | Điều 1 Khoản 2; dữ liệu cũ default `90.0` / `0` |
| Xác nhận GVHD trên đề tài | Không có | GVHD thấy nút `Xác nhận nhận HD` / `Từ chối nhận` trên đề tài của mình | Giữ nguyên `trang_thai='da_duyet'` cho `<0.55` (không phá KPI F01) |
| Bài nộp mốc `M1–M4` | Chỉ lưu kết quả `.docx` | GVHD chấm `Đạt` / `Yêu cầu sửa` + nhận xét; `Yêu cầu sửa` chặn Điều 8 | Hiển thị ngay trên Timeline của SV |
| Đơn xin gia hạn | Chỉ có `ly_do` text; chỉ `thu_ky_khoa` duyệt | Thêm file minh chứng + cửa sổ 24h; GVHD cho ý kiến; `thu_ky_khoa` & `chu_tich_hd` đều duyệt được | Khớp Điều 5 Khoản 1 & 3 |
| Cổng xác nhận Agent | Chỉ `thu_ky_khoa` xác nhận | SV tự xác nhận đề xuất cá nhân (`xin_gia_han`, `dang_ky_de_tai`); TK xác nhận tất cả | Vẫn trả `403` cho mã lạ (`XN-TEST`) hoặc `chay_nhac_moc` |
| Tab Hội đồng & Bảo vệ | Không tồn tại | Quản lý Hội đồng, phân công `GVPB != GVHD`, nhập điểm phân vai, chốt điểm, xuất CSV | Khớp Điều 8 & Điều 7 Khoản 3 (0% AI chấm điểm) |

---

## Mandatory Reading

Files that MUST be read before implementing:

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 (critical) | `app/db.py` | 20-245, 355-628 | Lược đồ SQLite, `_dam_bao_cot_mo_rong()`, `LoiNghiepVu`, mẫu `BEGIN IMMEDIATE` & `ghi_nhat_ky` |
| P0 (critical) | `app/nhac_moc.py` | 129-411 | `tao_yeu_cau_gia_han`, `duyet_yeu_cau_gia_han`, `nop_bai_moc`, `lay_tien_do_sv` |
| P0 (critical) | `app/routers/milestones_router.py` | 1-186 | Data scoping lịch sử nhắc mốc, nộp bài multipart, duyệt gia hạn |
| P0 (critical) | `app/routers/agent_router.py` | 1-86 | Quyền gọi Agent & cổng xác nhận `xac_nhan_de_xuat` |
| P0 (critical) | `app/routers/topics_router.py` | 31-188 | Đăng ký đề tài, duyệt đề tài, hủy đề tài |
| P1 (important) | `app/routers/stats_router.py` | 1-33 | Chặn `sinh_vien` truy cập trực tiếp thống kê/biểu đồ |
| P1 (important) | `app/schemas.py` | 1-85 | Mẫu Pydantic schema đặt tên `*In` |
| P1 (important) | `app/main.py` | 1-80 | Nơi đăng ký `defense_router.router` |
| P1 (important) | `app/thong_ke.py` | 160-240 | Mẫu xuất CSV có UTF-8 BOM & `_chong_tiem_csv` để tái sử dụng cho bảng điểm Hội đồng |
| P2 (reference) | `web/js/rbac.js` | 1-162 | Ma trận `ROLE_TAB_TITLES`, `ROLE_BANNERS`, `apDungPhanQuyen`, `capNhatSoDemThongBao` |
| P2 (reference) | `web/js/views/topics.js`, `extensionsAgent.js` | all | Mẫu Master-Detail, `openConfirmModal`, `showToast`, `withLoading` |
| P2 (reference) | `tests/test_auth_rbac.py`, `tests/test_f04_nhac_moc_gia_han.py`, `tests/test_nang_cap_nghiep_vu.py` | all | Các assertion bắt buộc giữ xanh (đặc biệt `test_auth_rbac.py:52` và `test_f04:40-41`) |

## External Documentation

No external research needed — feature uses established internal patterns (FastAPI `APIRouter`, SQLite `BEGIN IMMEDIATE` + `CHECK` constraints, standard library `csv`/`hashlib`/`email.parser`, Vanilla ES6 Modules).

---

## Patterns to Mirror

### NAMING_CONVENTION
```python
# SOURCE: app/db.py:355-370 & app/schemas.py:26-44
# Tiếng Việt không dấu snake_case cho hàm, biến, bảng CSDL, cột; mã lỗi UPPER_SNAKE_CASE.
# Schema Pydantic dùng PascalCase kết thúc bằng In.
def dang_ky_de_tai_nguyen_tu(..., db_path: str | None = None) -> dict:
class DuyetDeTaiIn(BaseModel):
    chap_nhan: bool
    ghi_chu: str = Field(default="", max_length=500)
```

### ERROR_HANDLING
```python
# SOURCE: app/db.py:162-171 & app/main.py:54-59
# Nghiệp vụ ném db.LoiNghiepVu(status_code, ma_loi, thong_bao, chi_tiet).
# Phân quyền/đầu vào router ném HTTPException(status_code=403/400/422, detail=...).
raise db.LoiNghiepVu(
    409,
    "GIA_HAN_DANG_CHO",
    f"Sinh viên {ma_sv} đã có yêu cầu gia hạn mốc {ma_moc} đang chờ duyệt.",
)
```

### LOGGING_PATTERN
```python
# SOURCE: app/db.py:223-244
# Mọi quyết định quan trọng phải ghi nhat_ky_he_thong trong cùng transaction conn=conn.
db.ghi_nhat_ky(
    nguoi_thuc_hien,
    "chot_diem_bao_ve",
    ma_de_tai,
    {"ma_hd": ma_hd, "diem_tong_ket": diem_tong_ket, "xep_loai": xep_loai},
    conn=conn,
)
```

### REPOSITORY_PATTERN
```python
# SOURCE: app/db.py:201-214 & 560-627
# 100% SQL parameterized `?`. Migration an toàn bằng PRAGMA table_info + ALTER TABLE.
# Thao tác ghi quan trọng dùng _mo_ket_noi(db_path, autocommit=True) + BEGIN IMMEDIATE + retry locked.
def _dam_bao_cot_mo_rong(conn: sqlite3.Connection) -> None:
    cot_hien_co = {r[1] for r in conn.execute("PRAGMA table_info(nop_bai)").fetchall()}
    for ten_cot, kieu in cac_cot:
        if ten_cot not in cot_hien_co:
            conn.execute(f"ALTER TABLE nop_bai ADD COLUMN {ten_cot} {kieu}")
```

### RBAC_ROUTER_PATTERN
```python
# SOURCE: app/routers/topics_router.py:157-171
@router.post("/api/de-tai/{ma_de_tai}/duyet")
def api_duyet_de_tai(
    ma_de_tai: str,
    body: DuyetDeTaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
```

### TEST_STRUCTURE
```python
# SOURCE: tests/test_nang_cap_nghiep_vu.py:11-28
def test_nop_bai_moc_kem_docx_va_dieu_kien_bao_ve():
    db.nap_du_lieu_mau_neu_trong()
    c_sv = TestClient(app)
    h_sv = dang_nhap_client(c_sv, "SV22001")
```

---

## Files to Change

| File | Action | Justification |
|---|---|---|
| `app/db.py` | UPDATE | Mở rộng schema + `_dam_bao_cot_mo_rong` (`tai_khoan`, `de_tai`, `nop_bai`, `hang_doi_gia_han`), thêm 2 bảng `hoi_dong` & `phan_cong_bao_ve`, thêm kiểm tra Điều 1 (85% tín chỉ/kỷ luật) và `xac_nhan_gv_de_tai()` |
| `app/nhac_moc.py` | UPDATE | Thêm cửa sổ 24h & minh chứng gia hạn (Điều 5), `y_kien_gv_gia_han()`, `danh_gia_nop_bai_gv()`, `lay_nop_bai_theo_gv()`, cập nhật `lay_tien_do_sv()` phản ánh đánh giá GVHD |
| `app/hoi_dong.py` | CREATE | Nghiệp vụ Hội đồng Bảo vệ (Điều 8): tạo hội đồng, lọc ứng viên đủ Điều 8, phân công GVPB (`!= GVHD`), chấm điểm theo vai trò, chốt điểm bất biến, xuất CSV |
| `app/schemas.py` | UPDATE | Thêm Pydantic schemas cho xác nhận GVHD, đánh giá bài nộp, ý kiến gia hạn GVHD, tạo hội đồng, phân công phản biện, chấm điểm bảo vệ |
| `app/agent.py` | UPDATE | Bổ sung tường lửa chống yêu cầu AI chấm điểm/xếp loại (`cham_diem`, `xep_loai` → chặn theo Điều 7 Khoản 3) và giữ nguyên cổng xác nhận an toàn |
| `app/routers/topics_router.py` | UPDATE | Thêm `POST /api/de-tai/{ma_de_tai}/xac-nhan-gv`, kiểm tra Điều 1 đầu vào SV, trả thêm cột `xac_nhan_gv`, `ghi_chu_gv` |
| `app/routers/milestones_router.py` | UPDATE | Mở duyệt gia hạn cho `chu_tich_hd` (Điều 5 Khoản 3), thêm `POST /api/gia-han/{id}/y-kien-gv`, hỗ trợ multipart/base64 minh chứng ở `POST /api/gia-han`, thêm `GET /api/nop-bai/phu-trach` & `POST /api/nop-bai/{id}/danh-gia`, lọc `nhac-moc/lich-su` cho `giang_vien` |
| `app/routers/stats_router.py` | UPDATE | Chặn `sinh_vien` khỏi `/api/thong-ke/tong-quan` và `/api/thong-ke/bieu-do/{loai}` (chỉ cho `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) |
| `app/routers/agent_router.py` | UPDATE | Cho `sinh_vien` tự xác nhận đề xuất ghi cá nhân (`xin_gia_han`/`dang_ky_de_tai`), trả `403` cho mã lạ/ngoài quyền; siết lọc `GET /api/agent/de-xuat` cho `giang_vien`/`chu_tich_hd` |
| `app/routers/defense_router.py` | CREATE | Router `/api/hoi-dong*` cho lập hội đồng, danh sách ứng viên Điều 8, phân công phản biện, nhập điểm theo vai trò, chốt điểm và xuất CSV |
| `app/main.py` | UPDATE | Đăng ký `defense_router.router` |
| `web/js/icons.js` | UPDATE | Thêm icon `gavel` / `award` cho tab Hội đồng & Bảo vệ |
| `web/js/api.js` | UPDATE | Thêm `store.hoiDong`, `store.ungVienBaoVe`, `store.nopBaiGv` và nhãn `statusTag` cho trạng thái mới (`da_nhan`, `dat`, `yeu_cau_sua`, `dong_thuan`, `khong_dong_thuan`, `da_phan_cong`, `da_cham`, `da_chot`) |
| `web/js/rbac.js` | UPDATE | Cập nhật tiêu đề, banner, `capNhatSoDemThongBao` cho 4 vai trò (mở tab `hoi-dong` cho cả 4 vai trò, mở `nhac-moc` cho `chu_tich_hd` duyệt gia hạn, mở `agent` đọc cho `giang_vien`) |
| `web/index.html` | UPDATE | Thêm tab `#tab-hoi-dong`, mở `#gh-inbox-card` cho `thu_ky_khoa,chu_tich_hd`, thêm card đánh giá bài nộp cho `giang_vien`, thêm ô tệp minh chứng gia hạn cho `sinh_vien`, mở khu vực tra cứu Agent cho `giang_vien` |
| `web/app.js` | UPDATE | Import & bind `defense.js`, cập nhật `taiDuLieuSauDangNhap()` tải dữ liệu đúng phạm vi từng role |
| `web/js/views/topics.js` | UPDATE | Thêm cột `Xác nhận GVHD` + nút `Xác nhận nhận HD` / `Từ chối` cho `giang_vien` |
| `web/js/views/extensionsAgent.js` | UPDATE | Hiển thị đánh giá GVHD trên Timeline SV; thêm bảng chấm bài nộp M1–M4 & nút ý kiến gia hạn cho GVHD; mở Master-Detail Gia hạn cho `chu_tich_hd` kèm hiển thị ý kiến GVHD + tên/SHA-256 minh chứng; cho SV tự bấm Xác nhận đề xuất Agent của mình |
| `web/js/views/defense.js` | CREATE | Giao diện hoàn chỉnh tab **Hội đồng & Bảo vệ** phân tách 4 vai trò (`chu_tich_hd`, `thu_ky_khoa`, `giang_vien`, `sinh_vien`) |
| `tests/test_nghiep_vu_nang_cao.py` | CREATE | Bộ kiểm thử toàn diện Nhóm A + Nhóm B (~10 test cases) |
| `tests/test_f05_thong_ke.py` | UPDATE | Bổ sung kiểm tra asset `/static/js/views/defense.js` |
| `docs/kien_truc.md`, `docs/huong_dan_su_dung.md` | UPDATE | Cập nhật sơ đồ 8 router, bảng `hoi_dong`/`phan_cong_bao_ve`, và hướng dẫn vận hành mới cho 4 vai trò |

## NOT Building
- **KHÔNG** tách thêm vai trò thứ 5 (`admin`) — giữ đúng 4 vai trò chuẩn (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`).
- **KHÔNG** phá luồng tự động duyệt `da_duyet` cho đề tài an toàn (`< 0.55`) — mọi test F01 & KPI 10/10 + 50 concurrency phải giữ nguyên 100%.
- **KHÔNG** xây dựng phân hệ Quản trị Học kỳ (Term lifecycle UI), Khiếu nại SLA 48h, hay Ngân hàng Đề tài gợi ý (thuộc Nhóm C, để dành cho đợt sau).
- **KHÔNG** lưu tệp nhị phân minh chứng ra ổ đĩa tùy tiện — kiểm định dung lượng/phần mở rộng và lưu metadata (`tep_minh_chung`, `sha256_minh_chung`) an toàn tương tự triết lý `.docx` hiện tại (hoặc chỉ giữ trong bộ nhớ khi kiểm tra).
- **KHÔNG** để AI/Ollama tính điểm, gợi ý điểm hay xếp loại bảo vệ (cấm tuyệt đối theo Điều 7 Khoản 3).

---

## Step-by-Step Tasks

### Phase 1 — Nhóm A: Quy chế Điều 1 & Điều 5, CSDL Mở rộng & Siết Data Scoping

#### Task 1: Mở rộng Schema SQLite & Migration an toàn (`app/db.py`)
- **ACTION**: Cập nhật `LUOC_DO_SQL` và `_dam_bao_cot_mo_rong()` trong `app/db.py` để thêm cột nghiệp vụ mới trên 4 bảng hiện có và tạo 2 bảng mới cho Hội đồng Bảo vệ.
- **IMPLEMENT**:
  1. Trên `tai_khoan`: thêm `ty_le_tin_chi REAL NOT NULL DEFAULT 90.0` và `bi_ky_luat INTEGER NOT NULL DEFAULT 0 CHECK (bi_ky_luat IN (0, 1))`.
  2. Trên `de_tai`: thêm `xac_nhan_gv TEXT NOT NULL DEFAULT 'da_nhan'` (`CHECK` logic ở tầng app: `'cho_xac_nhan' | 'da_nhan' | 'tu_choi'`) và `ghi_chu_gv TEXT NOT NULL DEFAULT ''`. Lưu ý: dữ liệu mẫu `da_duyet` giữ default `'da_nhan'`; đề tài mới đăng ký qua `dang_ky_de_tai_nguyen_tu` ghi `xac_nhan_gv = 'cho_xac_nhan'` (khi `trang_thai == 'da_duyet'` hoặc `'cho_duyet'`) để GVHD có danh sách xác nhận tiếp nhận mà không thay đổi cột `trang_thai` của F01.
  3. Trên `nop_bai`: thêm `danh_gia_gv TEXT NOT NULL DEFAULT 'chua_danh_gia'` (`'chua_danh_gia' | 'dat' | 'yeu_cau_sua'`), `nhan_xet_gv TEXT NOT NULL DEFAULT ''`, `ngay_danh_gia_gv TEXT NOT NULL DEFAULT ''`.
  4. Trên `hang_doi_gia_han`: thêm `y_kien_gv TEXT NOT NULL DEFAULT 'chua_co_y_kien'` (`'chua_co_y_kien' | 'dong_thuan' | 'khong_dong_thuan'`), `ghi_chu_gv TEXT NOT NULL DEFAULT ''`, `nguoi_y_kien_gv TEXT NOT NULL DEFAULT ''`, `tep_minh_chung TEXT NOT NULL DEFAULT ''`, `sha256_minh_chung TEXT NOT NULL DEFAULT ''`, `ngay_xin_tham_chieu TEXT NOT NULL DEFAULT ''`.
  5. Tạo 2 bảng mới trong `LUOC_DO_SQL`:
     - `hoi_dong (ma_hd PK, ten_hoi_dong, nganh, ngay_bao_ve, phong, chu_tich, thu_ky_hd, uy_vien_json, trang_thai CHECK IN ('du_kien','dang_dien_ra','da_chot'), dot, ngay_tao)`
     - `phan_cong_bao_ve (id PK AUTOINCREMENT, ma_hd FK, ma_de_tai UNIQUE FK, ma_sv, ma_gv_huong_dan FK, ma_gv_phan_bien FK, diem_gvhd, diem_gvpb, diem_hoi_dong, diem_tong_ket, xep_loai, nhan_xet_hd, trang_thai CHECK IN ('da_phan_cong','da_cham','da_chot'), nguoi_phan_cong, ngay_tao, ngay_chot, CHECK (ma_gv_phan_bien != ma_gv_huong_dan))`
     - Thêm index `idx_pcbv_hd ON phan_cong_bao_ve(ma_hd)` và `idx_pcbv_gvpb ON phan_cong_bao_ve(ma_gv_phan_bien)`.
  6. Nâng cấp `_dam_bao_cot_mo_rong(conn)` để tự động `ALTER TABLE` kiểm tra cả 4 bảng (`tai_khoan`, `de_tai`, `nop_bai`, `hang_doi_gia_han`) trên các file SQLite cũ.
- **MIRROR**: `REPOSITORY_PATTERN` (`app/db.py:201-214`).
- **IMPORTS**: Giữ nguyên imports hiện có của `app/db.py`.
- **GOTCHA**: SQLite không hỗ trợ thêm `CHECK (...)` trong câu lệnh `ALTER TABLE ADD COLUMN` có xung đột trên một số phiên bản — chỉ đặt `DEFAULT` đơn giản trong `_dam_bao_cot_mo_rong()` và kiểm tra tập giá trị ở tầng hàm Python + `LUOC_DO_SQL` khi tạo bảng mới.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f01_dang_ky_va_trung.py tests/test_f05_thong_ke.py -q`

#### Task 2: Cưỡng chế Điều 1 Khoản 2 (85% tín chỉ & kỷ luật) và Điều 5 Khoản 1 (Cửa sổ 24h & Minh chứng gia hạn)
- **ACTION**: Bổ sung kiểm tra điều kiện học vụ đầu vào khi đăng ký đề tài (`app/db.py` + `app/routers/topics_router.py`) và kiểm tra cửa sổ thời gian 24h + minh chứng đính kèm khi tạo đơn gia hạn (`app/nhac_moc.py` + `app/routers/milestones_router.py` + `app/schemas.py`).
- **IMPLEMENT**:
  1. Trong `app/db.py` → thêm helper `kiem_tra_dieu_kien_sv(conn, ma_sv)` được gọi trong `dang_ky_de_tai_nguyen_tu()` (và trước bước check trùng trong `topics_router.py`): nếu tìm thấy bản ghi `tai_khoan` có `ma_lien_ket = ma_sv`:
     - Nếu `bi_ky_luat == 1` → `raise LoiNghiepVu(403, "SV_BI_KY_LUAT", "Sinh viên đang trong thời gian bị kỷ luật đình chỉ học tập ([Điều 1, Khoản 2]).")`
     - Nếu `ty_le_tin_chi < 85.0` → `raise LoiNghiepVu(403, "KHONG_DU_TIN_CHI", f"Sinh viên mới tích lũy {ty_le_tin_chi:.1f}% tín chỉ (yêu cầu tối thiểu 85% theo [Điều 1, Khoản 2]).")`
     - Lưu ý: nếu `ma_sv` là mã thử nghiệm không có trong `tai_khoan` (như trong stress test 50 luồng `SV_RACE_00..49`), mặc định hợp lệ để không làm hỏng test concurrency F01!
  2. Trong `app/nhac_moc.py` → cập nhật `tao_yeu_cau_gia_han(..., ngay_xin_tham_chieu: str | None = None, tep_minh_chung: str = "", raw_minh_chung: bytes | None = None, bo_qua_cua_so: bool = False)`:
     - Nếu `raw_minh_chung` có dữ liệu: kiểm tra đuôi tệp thuộc `(".pdf", ".png", ".jpg", ".jpeg", ".docx")`, kích thước `<= 5 * 1024 * 1024` (5MB), tính `sha256_minh_chung = hashlib.sha256(raw_minh_chung).hexdigest()`. Nếu sai định dạng hoặc quá lớn → `LoiNghiepVu(400, "MINH_CHUNG_KHONG_HOP_LE", ...)`.
     - Nếu `ngay_xin_tham_chieu` được truyền (và `not bo_qua_cua_so`): lấy hạn hiệu lực hiện tại `COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop)`. Kiểm tra `_parse_date(ngay_xin_tham_chieu) <= _parse_date(han_hieu_luc) + timedelta(days=1)`. Nếu trễ hơn 24h sau hạn mốc → `raise db.LoiNghiepVu(422, "QUA_HAN_XIN_GIA_HAN", f"Đã quá thời hạn gửi đơn xin gia hạn (chỉ chấp nhận trước hoặc trong vòng 24 giờ sau hạn mốc {han_hieu_luc} theo [Điều 5, Khoản 1]).")`.
  3. Trong `app/routers/milestones_router.py` → cập nhật `POST /api/gia-han` hỗ trợ cả JSON (`TaoGiaHanIn` có thêm `ngay_xin_tham_chieu`, `tep_minh_chung`, `minh_chung_base64`) lẫn `multipart/form-data` (đính kèm file minh chứng trực tiếp từ trình duyệt).
- **MIRROR**: `app/routers/milestones_router.py:44-108` (`api_nop_bai_moc` hỗ trợ đồng thời multipart và JSON).
- **IMPORTS**: `hashlib` trong `app/nhac_moc.py`.
- **GOTCHA**: KHÔNG dùng `datetime.now()` để chặn mặc định khi `ngay_xin_tham_chieu is None` vì ngày hệ thống hiện tại (`2026-12-17`) nằm sau kỳ mô phỏng (`2026-03`–`2026-06`), sẽ làm gãy `test_f04_hang_doi_gia_han_ranh_gioi_va_duyet` và `test_nang_cap_nghiep_vu.py`. Chỉ chặn cứng cửa sổ 24h khi `ngay_xin_tham_chieu` được gửi lên (UI sẽ gửi trường ngày tham chiếu cho phép kiểm chứng trực quan!).
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f01_dang_ky_va_trung.py tests/test_f04_nhac_moc_gia_han.py tests/test_nang_cap_nghiep_vu.py -q`

#### Task 3: Đồng bộ Thẩm quyền Duyệt Gia hạn (`chu_tich_hd`) & Siết Data Scoping API
- **ACTION**: Sửa phân quyền trên 3 router (`milestones_router.py`, `stats_router.py`, `agent_router.py`) để khớp 100% quy chế và triệt tiêu rò rỉ dữ liệu API.
- **IMPLEMENT**:
  1. `app/routers/milestones_router.py`:
     - `POST /api/gia-han/{yeu_cau_id}/duyet`: đổi `yeu_cau_vai_tro("thu_ky_khoa")` thành `yeu_cau_vai_tro("thu_ky_khoa", "chu_tich_hd")` (khớp đúng Điều 5 Khoản 3).
     - `GET /api/nhac-moc/lich-su`: khi `user["vai_tro"] == "giang_vien"`, lọc chỉ trả về thông báo nhắc mốc của các `ma_sv` thuộc `SELECT ma_sv FROM de_tai WHERE ma_gv = ?` (giống mẫu lọc của `GET /api/gia-han` dòng 161-170).
  2. `app/routers/stats_router.py`:
     - `GET /api/thong-ke/tong-quan` và `GET /api/thong-ke/bieu-do/{loai}`: đổi `Depends(auth.nguoi_dung_hien_tai)` thành `Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa", "chu_tich_hd"))` để chặn `sinh_vien` gọi trực tiếp API thống kê toàn khoa.
  3. `app/routers/agent_router.py`:
     - `GET /api/agent/de-xuat`: nếu `user["vai_tro"] == "sinh_vien"` chỉ trả `nguoi_yeu_cau == user["ma_lien_ket"]`; nếu `user["vai_tro"] == "giang_vien"` chỉ trả đề xuất của chính GV đó (`nguoi_yeu_cau == user["ma_lien_ket"]`); `thu_ky_khoa` và `chu_tich_hd` xem toàn bộ để vận hành/kiểm toán.
- **MIRROR**: `app/routers/milestones_router.py:161-170`.
- **GOTCHA**: Kiểm tra lại `tests/test_auth_rbac.py` và `tests/test_bao_mat_va_hieu_nang.py`: đảm bảo không có test nào dùng `SV22001` để gọi `GET /api/thong-ke/tong-quan` mong đợi `200` (trong `test_auth_rbac.py:16` kiểm tra chưa đăng nhập `401`, dòng 103 dùng `chutich` `200`; trong `test_bao_mat_va_hieu_nang.py` dùng `thuky`/`chutich`).
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_auth_rbac.py tests/test_bao_mat_va_hieu_nang.py -q`

---

### Phase 2 — Nhóm B.1: Thực quyền Giảng viên Hướng dẫn & Tối ưu Cổng Agent

#### Task 4: Thực quyền Chuyên môn cho GVHD (Nhận đề tài, Đánh giá mốc M1–M4, Ý kiến gia hạn 2 cấp)
- **ACTION**: Bổ sung các hàm nghiệp vụ vào `app/db.py` & `app/nhac_moc.py`, và tạo các endpoint tương ứng trong `app/routers/topics_router.py` & `app/routers/milestones_router.py` + schemas trong `app/schemas.py`.
- **IMPLEMENT**:
  1. **Xác nhận tiếp nhận hướng dẫn (`app/db.py` + `topics_router.py`)**:
     - Hàm `db.xac_nhan_gv_de_tai(ma_de_tai, dong_y: bool, nguoi_thuc_hien: str, ghi_chu: str = "", ma_gv_kiem_tra: str | None = None, db_path=None)`:
       - Chạy trong `BEGIN IMMEDIATE`. Kiểm tra đề tài tồn tại, `trang_thai in ('da_duyet', 'cho_duyet')`, và nếu `ma_gv_kiem_tra` có thì bắt buộc `row["ma_gv"] == ma_gv_kiem_tra` (`403 KHONG_CO_QUYEN`).
       - Nếu `dong_y=True`: cập nhật `xac_nhan_gv = 'da_nhan', ghi_chu_gv = ghi_chu`.
       - Nếu `dong_y=False`: yêu cầu `len(ghi_chu.strip()) >= 3` (`422 THIEU_LY_DO`), cập nhật `xac_nhan_gv = 'tu_choi', ghi_chu_gv = ghi_chu, trang_thai = 'tu_choi'` và hoàn trả `so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1)` nguyên tử.
       - Ghi `nhat_ky_he_thong` với `hanh_dong = 'gv_xac_nhan_de_tai'`.
     - Endpoint `POST /api/de-tai/{ma_de_tai}/xac-nhan-gv` (`yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")`, body `XacNhanGvIn(dong_y: bool, ghi_chu: str = "")`).
     - Cập nhật `GET /api/de-tai` SELECT thêm `xac_nhan_gv, ghi_chu_gv`.
  2. **Đánh giá học thuật bài nộp mốc `M1–M5` (`app/nhac_moc.py` + `milestones_router.py`)**:
     - Hàm `nhac_moc.lay_nop_bai_phu_trach(ma_gv: str | None = None, ma_moc: str | None = None, db_path=None)`: JOIN `nop_bai` + `de_tai` + `moc_tien_do` trả danh sách bài đã nộp/nộp trễ của SV thuộc `ma_gv` (hoặc toàn khoa nếu `ma_gv is None`).
     - Hàm `nhac_moc.danh_gia_nop_bai_gv(nop_bai_id: int, danh_gia: str, nhan_xet: str, nguoi_danh_gia: str, ma_gv_kiem_tra: str | None = None, db_path=None)`:
       - Kiểm tra `danh_gia in ('dat', 'yeu_cau_sua')`; nếu `'yeu_cau_sua'` yêu cầu `len(nhan_xet.strip()) >= 3`.
       - Kiểm tra quyền sở hữu `dt.ma_gv == ma_gv_kiem_tra` (`403 KHONG_CO_QUYEN`).
       - Cập nhật `danh_gia_gv`, `nhan_xet_gv`, `ngay_danh_gia_gv`, ghi `nhat_ky_he_thong` (`danh_gia_nop_bai`).
     - Cập nhật `nhac_moc.lay_tien_do_sv()`: SELECT thêm `danh_gia_gv`, `nhan_xet_gv`, `ngay_danh_gia_gv`; nếu bất kỳ mốc nào trong `M1–M4` có `danh_gia_gv == 'yeu_cau_sua'` thì thêm lý do thiếu vào `ly_do_thieu` (`f"GVHD yêu cầu sửa mốc {req}: {m['nhan_xet_gv']}"`) → `du_dieu_kien_bao_ve = False`.
     - Endpoints: `GET /api/nop-bai/phu-trach` (`giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) và `POST /api/nop-bai/{nop_bai_id}/danh-gia` (`giang_vien`, `thu_ky_khoa`).
  3. **Ý kiến đồng thuận gia hạn 2 cấp (`app/nhac_moc.py` + `milestones_router.py`)**:
     - Hàm `nhac_moc.ghi_y_kien_gv_gia_han(yeu_cau_id: int, dong_thuan: bool, ghi_chu: str, nguoi_thuc_hien: str, ma_gv_kiem_tra: str | None = None, db_path=None)`:
       - Kiểm tra đơn tồn tại & đang `cho_duyet`, kiểm tra `de_tai.ma_gv == ma_gv_kiem_tra` (`403`).
       - Cập nhật `y_kien_gv = 'dong_thuan' if dong_thuan else 'khong_dong_thuan'`, `ghi_chu_gv`, `nguoi_y_kien_gv`, ghi `nhat_ky_he_thong` (`y_kien_gv_gia_han`).
     - Endpoint `POST /api/gia-han/{yeu_cau_id}/y-kien-gv` (`yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")`, body `YKienGvGiaHanIn(dong_thuan: bool, ghi_chu: str = "")`).
- **MIRROR**: `app/db.py:494-543` (`duyet_de_tai_trong_kho`) & `app/nhac_moc.py:204-291`.
- **GOTCHA**: Khi SV nộp lại bài mới ở một mốc đã bị `'yeu_cau_sua'` (`nop_bai_moc`), reset `danh_gia_gv = 'chua_danh_gia'` để SV không bị kẹt vĩnh viễn sau khi đã nộp bản sửa!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_nang_cap_nghiep_vu.py tests/test_auth_rbac.py -q`

#### Task 5: Tối ưu Cổng xác nhận Agent & Tường lửa Cấm AI Chấm điểm (`app/agent.py`, `app/routers/agent_router.py`)
- **ACTION**: Cho phép `sinh_vien` tự xác nhận đề xuất ghi cá nhân trên Agent và tăng cường tường lửa cấm AI chấm điểm/xếp loại theo Điều 7 Khoản 3.
- **IMPLEMENT**:
  1. Trong `app/agent.py` → mở rộng `MAU_TIEM_CHI_THI` (hoặc thêm `MAU_CHAM_DIEM_CAM`) chặn các yêu cầu đòi AI *"chấm điểm đồ án"*, *"xếp loại tốt nghiệp"*, *"tự động phê duyệt gia hạn"* với `trang_thai = "bi_chan"` và trích dẫn `[Điều 7, Khoản 3]`.
  2. Trong `app/routers/agent_router.py`:
     - `POST /api/agent/xac-nhan/{ma_xac_nhan}`: đổi `Depends(auth.yeu_cau_vai_tro("thu_ky_khoa"))` thành `Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa"))`.
     - Nếu `user["vai_tro"] == "sinh_vien"`:
       - Tra cứu dòng `ma_xac_nhan` trong `de_xuat_ghi_ai`.
       - Nếu **không tìm thấy** HOẶC `row["nguoi_yeu_cau"] != user["ma_lien_ket"]` HOẶC `row["hanh_dong"] not in ("xin_gia_han", "dang_ky_de_tai")` → `raise HTTPException(status_code=403, detail="Sinh viên chỉ được xác nhận đề xuất cá nhân thuộc thẩm quyền của mình.")`.
       - Nếu hợp lệ: gọi `agent.xac_nhan_de_xuat(ma_xac_nhan, body.chap_nhan, nguoi_xac_nhan=user["ma_lien_ket"])`.
     - Nếu `user["vai_tro"] == "thu_ky_khoa"`: gọi thẳng `agent.xac_nhan_de_xuat(ma_xac_nhan, body.chap_nhan, nguoi_xac_nhan=user["ten_dang_nhap"])`.
- **MIRROR**: `app/routers/agent_router.py:42-54`.
- **GOTCHA**: Trả `403` (KHÔNG trả `404`) khi `sinh_vien` gửi mã `XN-TEST` không tồn tại giúp vừa chống dò mã xác nhận của người khác vừa giữ 100% xanh `tests/test_auth_rbac.py:52`!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_auth_rbac.py tests/test_f06_agent_m8.py tests/test_nang_cap_nghiep_vu.py -q`

---

### Phase 3 — Nhóm B.2: Phân hệ Hội đồng Bảo vệ, Phản biện & Chấm điểm (Điều 8)

#### Task 6: Tạo Service Nghiệp vụ Hội đồng Bảo vệ (`app/hoi_dong.py`)
- **ACTION**: Tạo mới file `app/hoi_dong.py` triển khai toàn bộ vòng đời Hội đồng bảo vệ (Điều 8) với kiểm soát xung đột lợi ích và chốt điểm bất biến.
- **IMPLEMENT**:
  1. `tao_hoi_dong(ten_hoi_dong, nganh, ngay_bao_ve, phong, chu_tich, thu_ky_hd, uy_vien: list[str], nguoi_tao: str, db_path=None) -> dict`:
     - Sinh mã `HD01`, `HD02`... trong `BEGIN IMMEDIATE`, chèn bảng `hoi_dong`, ghi `nhat_ky_he_thong` (`tao_hoi_dong`).
  2. `lay_danh_sach_hoi_dong(user: dict | None = None, db_path=None) -> list[dict]`:
     - Trả danh sách hội đồng kèm mảng `phan_cong` (JOIN `de_tai`, `giang_vien` lấy tên GVHD & GVPB).
     - Lọc theo vai trò: `sinh_vien` chỉ thấy hội đồng & phân công của chính mình (`ma_sv == user["ma_lien_ket"]`); `giang_vien` thấy các phân công mà mình là `ma_gv_huong_dan` hoặc `ma_gv_phan_bien`; `thu_ky_khoa` và `chu_tich_hd` thấy toàn bộ.
  3. `lay_ung_vien_bao_ve(nganh: str | None = None, db_path=None) -> list[dict]`:
     - Quét tất cả đề tài `da_duyet` trong `config.DOT_HIEN_TAI`, gọi `nhac_moc.lay_tien_do_sv(ma_sv)` tính `du_dieu_kien_bao_ve`, `ly_do_thieu`, và kiểm tra đã nằm trong `phan_cong_bao_ve` chưa (`da_phan_cong`, `ma_hd`).
  4. `phan_cong_bao_ve(ma_hd, ma_de_tai, ma_gv_phan_bien, nguoi_phan_cong, db_path=None) -> dict`:
     - Trong `BEGIN IMMEDIATE`:
       - Kiểm tra `hoi_dong` tồn tại và chưa `da_chot` (`409 HOI_DONG_DA_CHOT`).
       - Kiểm tra `de_tai` tồn tại & `da_duyet`.
       - Kiểm tra điều kiện bảo vệ Điều 8 bằng `nhac_moc.lay_tien_do_sv(dt["ma_sv"])` → nếu `not du_dieu_kien_bao_ve` ném `409 CHUA_DU_DIEU_KIEN_BAO_VE` kèm `ly_do_thieu`.
       - Kiểm tra `ma_gv_phan_bien` tồn tại trong `giang_vien` (`404`) và **bắt buộc `ma_gv_phan_bien != dt["ma_gv"]`** → nếu bằng ném `409 XUNG_DOT_LOI_ICH` (*"Giảng viên phản biện không được trùng Giảng viên hướng dẫn"* — đồng thời được bảo vệ tầng 2 bởi `CHECK (ma_gv_phan_bien != ma_gv_huong_dan)` trong SQLite!).
       - Kiểm tra đề tài chưa được phân công hội đồng khác (`409 DA_PHAN_CONG`).
       - Chèn `phan_cong_bao_ve`, ghi `nhat_ky_he_thong` (`phan_cong_bao_ve`).
  5. `cham_diem_bao_ve(pc_id: int, user: dict, diem_gvhd: float | None, diem_gvpb: float | None, diem_hoi_dong: float | None, nhan_xet_hd: str | None, chot_diem: bool, db_path=None) -> dict`:
     - Kiểm tra bản ghi tồn tại (`404`) và `trang_thai != 'da_chot'` (`409 DA_CHOT_DIEM`).
     - **Phân quyền nhập điểm chặt chẽ:**
       - `giang_vien`: chỉ được nhập `diem_gvhd` nếu `user["ma_lien_ket"] == pc["ma_gv_huong_dan"]`, và chỉ được nhập `diem_gvpb` nếu `user["ma_lien_ket"] == pc["ma_gv_phan_bien"]`; CẤM nhập `diem_hoi_dong` và CẤM `chot_diem=True` (`403 KHONG_CO_QUYEN`).
       - `chu_tich_hd`: được nhập/điều chỉnh cả 3 đầu điểm, `nhan_xet_hd`, và được `chot_diem=True`.
     - Tính điểm tổng kết xác định (100% công thức số học, 0% AI): khi cả 3 điểm đều khác `None`:
       - `diem_tong_ket = round(0.2 * d_hd + 0.3 * d_pb + 0.5 * d_council, 2)`
       - `xep_loai`: `>= 9.0` `"Xuất sắc"`, `>= 8.0` `"Giỏi"`, `>= 7.0` `"Khá"`, `>= 5.5` `"Trung bình"`, `< 5.5` `"Không đạt"`.
     - Nếu `chot_diem=True`: yêu cầu đủ cả 3 đầu điểm (`422 THIEU_DIEM_CHOT`), đặt `trang_thai = 'da_chot'`, `ngay_chot = _now_iso()`, đồng bộ cập nhật mốc `M5` của sinh viên thành `da_nop` (nếu đang `chua_nop`), và ghi `nhat_ky_he_thong` (`chot_diem_bao_ve`).
  6. `xuat_csv_hoi_dong(ma_hd: str | None = None, db_path=None) -> tuple[str, bytes]`:
     - Xuất CSV UTF-8 BOM với chống tiêm công thức (`=` / `+` / `-` / `@` prefix `'`), tái sử dụng helper từ `app/thong_ke.py`.
- **MIRROR**: `app/db.py:546-628` (`BEGIN IMMEDIATE` retry loop) và `app/thong_ke.py` (`xuat_bao_cao_csv`).
- **IMPORTS**: `csv`, `io`, `json`, `random`, `sqlite3`, `time`, `from datetime import datetime, timezone`, `from . import config, db, nhac_moc`.
- **GOTCHA**: Trong `phan_cong_bao_ve()`, gọi `nhac_moc.lay_tien_do_sv()` TRƯỚC khi mở `BEGIN IMMEDIATE` (hoặc truyền `conn`) để tránh SQLite self-lock khi có 2 connection song song trên cùng file DB!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app/hoi_dong.py`

#### Task 7: Tạo Router Hội đồng Bảo vệ (`app/routers/defense_router.py`), Schemas (`app/schemas.py`) & Đăng ký (`app/main.py`)
- **ACTION**: Định nghĩa Pydantic schemas, xây dựng 6 endpoint RESTful cho phân hệ Hội đồng và gắn vào `app/main.py`.
- **IMPLEMENT**:
  1. `app/schemas.py`: thêm `XacNhanGvIn`, `DanhGiaNopBaiIn`, `YKienGvGiaHanIn`, `TaoHoiDongIn`, `PhanCongBaoVeIn`, `ChamDiemBaoVeIn` (với `Field(ge=0.0, le=10.0)` cho các đầu điểm), và mở rộng `TaoGiaHanIn` thêm `ngay_xin_tham_chieu`, `tep_minh_chung`, `minh_chung_base64`.
  2. `app/routers/defense_router.py`:
     - `GET /api/hoi-dong` (`nguoi_dung_hien_tai`)
     - `POST /api/hoi-dong` (`yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")`, `status_code=201`)
     - `GET /api/hoi-dong/ung-vien` (`yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")`)
     - `POST /api/hoi-dong/{ma_hd}/phan-cong` (`yeu_cau_vai_tro("chu_tich_hd")`, `status_code=201`)
     - `POST /api/hoi-dong/phan-cong/{pc_id}/cham-diem` (`yeu_cau_vai_tro("chu_tich_hd", "giang_vien")`)
     - `GET /api/hoi-dong/xuat-csv` (`yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")`)
  3. `app/main.py`: import `defense_router` và thêm vào vòng lặp `app.include_router(...)`.
- **MIRROR**: `app/routers/stats_router.py` & `app/routers/topics_router.py`.
- **GOTCHA**: Đặt route tĩnh `/api/hoi-dong/ung-vien` và `/api/hoi-dong/xuat-csv` TRƯỚC mọi route có tham số đường dẫn `/api/hoi-dong/{ma_hd}/...` để FastAPI không nhầm `"ung-vien"` là `ma_hd`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m compileall -q app`

---

### Phase 4 — Giao diện Frontend cho cả 4 Vai trò (`web/`)

#### Task 8: Cập nhật App Shell, RBAC Matrix, Icons & Store (`web/js/icons.js`, `api.js`, `rbac.js`, `index.html`, `app.js`)
- **ACTION**: Tích hợp tab mới **Hội đồng & Bảo vệ** (`#tab-hoi-dong`), mở quyền giao diện chuẩn cho 4 vai trò và thêm nhãn trạng thái mới.
- **IMPLEMENT**:
  1. `web/js/icons.js`: thêm icon `gavel` (hoặc `award`) SVG `stroke="currentColor"`.
  2. `web/js/api.js`: bổ sung `store.hoiDong = []`, `store.ungVienBaoVe = []`, `store.nopBaiGv = []`; cập nhật `statusTag()` thêm map màu cho `da_nhan`, `chua_danh_gia`, `dat`, `yeu_cau_sua`, `dong_thuan`, `khong_dong_thuan`, `da_phan_cong`, `da_cham`, `da_chot`, `du_kien`.
  3. `web/js/rbac.js`:
     - `ROLE_TAB_TITLES`: thêm tiêu đề tab `hoi-dong` cho 4 vai trò (`sinh_vien`: `"Bảo vệ & Kết quả"`, `giang_vien`: `"Chấm điểm & Phản biện"`, `thu_ky_khoa`: `"Hội đồng & Bảo vệ"`, `chu_tich_hd`: `"Hội đồng & Chấm điểm"`), thêm `nhac-moc` cho `chu_tich_hd` (`"Duyệt Gia hạn"`), và `agent` cho `giang_vien` (`"Trợ lý AI (Tra cứu)"`).
     - Cập nhật `ROLE_BANNERS` phản ánh đúng vai trò mở rộng (GVHD nhận HD & chấm mốc; Chủ tịch HĐ duyệt gia hạn + điều hành hội đồng bảo vệ).
     - `capNhatSoDemThongBao()`: tính `ghPending` cho cả `thu_ky_khoa` và `chu_tich_hd`; cộng số bài nộp chờ đánh giá / đề tài chờ GV xác nhận vào thông báo của `giang_vien`.
  4. `web/index.html`:
     - Thêm nút Sidebar `data-tab="hoi-dong" data-roles="sinh_vien,giang_vien,thu_ky_khoa,chu_tich_hd"`.
     - Cập nhật `data-roles` của nút `nhac-moc` thành `"sinh_vien,giang_vien,thu_ky_khoa,chu_tich_hd"`, và `#gh-inbox-card` thành `"thu_ky_khoa,chu_tich_hd"`.
     - Cập nhật `data-roles` của nút `agent` và khối hỏi Agent thành `"sinh_vien,giang_vien,thu_ky_khoa,chu_tich_hd"` (khóa nút đề xuất ghi chỉ cho `sinh_vien,thu_ky_khoa`).
     - Thêm card `#gv-submissions-card` (`data-roles="giang_vien,thu_ky_khoa"`) trong `#tab-nhac-moc` để chấm bài nộp `M1–M5` của sinh viên.
     - Thêm ô chọn tệp minh chứng (`#gh-file`) và ngày tham chiếu tùy chọn (`#gh-ngay`) trong `#form-gia-han`.
     - Thêm section `#tab-hoi-dong` (Form lập Hội đồng, Bảng ứng viên Điều 8 & Form phân công GVPB, Danh sách Hội đồng & Bảng chấm điểm theo vai trò, Nút xuất CSV Hội đồng).
  5. `web/app.js`: import `bindDefenseEvents`, `taiHoiDong` từ `./js/views/defense.js` và gọi trong `taiDuLieuSauDangNhap()` (đồng thời tải `taiNhacMocVaGiaHan` cho cả `chu_tich_hd` để duyệt gia hạn!).
- **MIRROR**: `web/index.html:180-215` & `web/js/rbac.js:14-96`.
- **GOTCHA**: TUYỆT ĐỐI kiểm tra không bị trùng `id` trong `web/index.html` sau khi chỉnh sửa (chạy `Select-String` kiểm tra duy nhất 1 lần cho mọi ID mới `#tab-hoi-dong`, `#gv-submissions-card`, `#gh-inbox-card`, `#sv-timeline-card`).
- **VALIDATE**: Kiểm tra `Select-String` ID duy nhất trong `web/index.html`.

#### Task 9: Nâng cấp UI Đề tài, Timeline, Đánh giá mốc GVHD, Gia hạn 2 cấp & Cổng Agent (`web/js/views/topics.js`, `extensionsAgent.js`)
- **ACTION**: Bổ sung các tương tác mới của Nhóm A + B.1 trên 2 file view hiện có, 100% dùng `openConfirmModal`, `showToast`, `withLoading` (0 `alert()`).
- **IMPLEMENT**:
  1. `web/js/views/topics.js`:
     - Trong bảng `#tbl-de-tai`, hiển thị badge trạng thái `xac_nhan_gv` (`Chờ GV nhận` / `GV đã nhận` / `GV từ chối`).
     - Với `giang_vien` (trên đề tài mình phụ trách có `xac_nhan_gv === 'cho_xac_nhan'` và `trang_thai === 'da_duyet'`): hiển thị 2 nút gọn `Nhận HD` và `Từ chối` gọi `POST /api/de-tai/{ma}/xac-nhan-gv` qua `openConfirmModal`.
  2. `web/js/views/extensionsAgent.js`:
     - `taiTienDoSinhVien()`: hiển thị thêm badge `danh_gia_gv` (`GV: Đạt` / `GV: Yêu cầu sửa`) và dòng nhận xét `nhan_xet_gv` ngay trên từng thẻ `.ck-step` của Timeline 5 mốc.
     - Thêm `taiBaiNopPhuTrach(onChanged)` cho `giang_vien` / `thu_ky_khoa` render bảng `#tbl-nop-bai-gv` với nút `Chấm Đạt` và `Yêu cầu sửa` (mở `openConfirmModal` bắt buộc nhập nhận xét khi yêu cầu sửa) gọi `POST /api/nop-bai/{id}/danh-gia`.
     - Trong `renderGiaHanInbox()`: mở cho cả `thu_ky_khoa` và `chu_tich_hd`; hiển thị thêm dòng **Ý kiến GVHD** (`y_kien_gv` + `ghi_chu_gv`) và thông tin **Minh chứng đính kèm** (`tep_minh_chung` + 12 ký tự đầu `sha256_minh_chung`) nếu có.
     - Trong bảng `#tbl-gia-han`: với `giang_vien`, hiện nút `Đồng thuận` / `Không đồng thuận` cho các đơn `cho_duyet` của SV phụ trách (gọi `POST /api/gia-han/{id}/y-kien-gv`).
     - Trong `#form-gia-han`: nếu có chọn tệp `#gh-file`, gửi `FormData` multipart lên `POST /api/gia-han` (kèm `ngay_xin_tham_chieu` nếu điền); nếu không có tệp vẫn gửi JSON như cũ.
     - Trong `taiAgentDeXuat()`: cho phép `sinh_vien` thấy nút **Xác nhận** & **Hủy** đối với các đề xuất `cho_xac_nhan` có `nguoi_yeu_cau === store.user.ma_lien_ket` và `hanh_dong` thuộc `('xin_gia_han', 'dang_ky_de_tai')`.
- **MIRROR**: `web/js/views/extensionsAgent.js:56-146`.
- **GOTCHA**: Không hiển thị các nút đề xuất ghi Agent cho `giang_vien` hoặc `chu_tich_hd` (chỉ tra cứu đọc).
- **VALIDATE**: `Select-String -Path web\app.js,web\js\*.js,web\js\views\*.js -Pattern '\balert\s*\('` phải ra `0` kết quả.

#### Task 10: Tạo Module Giao diện Hội đồng & Bảo vệ (`web/js/views/defense.js`)
- **ACTION**: Tạo mới `web/js/views/defense.js` phục vụ đầy đủ 4 vai trò trên `#tab-hoi-dong`.
- **IMPLEMENT**:
  - `taiHoiDong(onChanged)`: tải `GET /api/hoi-dong` (và thêm `GET /api/hoi-dong/ung-vien` nếu là `chu_tich_hd` hoặc `thu_ky_khoa`).
  - **Chế độ Chủ tịch HĐ / Thư ký khoa:**
    - Form **Tạo Tiểu ban Hội đồng** (`ten_hoi_dong`, `nganh`, `ngay_bao_ve`, `phong`, `thu_ky_hd`, `uy_vien`) → `POST /api/hoi-dong`.
    - Bảng **Ứng viên Bảo vệ (Điều 8)** hiển thị SV, Đề tài, GVHD, trạng thái `Đủ điều kiện / Chưa đủ` (hover hoặc hiển thị lý do thiếu), và (riêng `chu_tich_hd`) form chọn Hội đồng + dropdown **Giảng viên Phản biện** tự động lọc loại trừ `ma_gv_huong_dan` để chống xung đột lợi ích ngay trên UI → `POST /api/hoi-dong/{ma_hd}/phan-cong`.
    - Nút **Xuất CSV Bảng điểm Hội đồng** → tải `/api/hoi-dong/xuat-csv`.
  - **Bảng Hội đồng & Chấm điểm (`#tbl-hoi-dong-pc`):**
    - `chu_tich_hd`: nút **Nhập điểm & Chốt** mở form/inline hoặc modal nhập `diem_gvhd`, `diem_gvpb`, `diem_hoi_dong`, `nhan_xet_hd` + nút **Chốt điểm chính thức** (`chot_diem: true`, có `openConfirmModal` cảnh báo bất biến).
    - `giang_vien`: chỉ hiện ô/nút nhập **Điểm GVHD** (nếu `ma_gv_huong_dan === ma_lien_ket`) hoặc **Điểm Phản biện** (nếu `ma_gv_phan_bien === ma_lien_ket`).
    - `sinh_vien`: chỉ xem thẻ kết quả gọn gàng (Tên hội đồng, ngày & phòng bảo vệ, GVPB, điểm các thành phần, điểm tổng kết & xếp loại).
- **MIRROR**: `web/js/views/topics.js` & `web/js/ui.js`.
- **VALIDATE**: Kiểm chứng trực tiếp qua `browser` subagent cho cả 4 vai trò (`SV22001`, `GV01`, `thuky`, `chutich`).

---

### Phase 5 — Kiểm thử Tự động Toàn diện & Tài liệu

#### Task 11: Viết Bộ Test Nhóm A + B (`tests/test_nghiep_vu_nang_cao.py`), Cập nhật `tests/test_f05_thong_ke.py` & Tài liệu (`docs/`)
- **ACTION**: Tạo bộ kiểm thử mới phủ 100% các luồng nghiệp vụ mới, chạy hồi quy toàn bộ `pytest` + `danh_gia_kpi.py`, và cập nhật tài liệu kiến trúc/hướng dẫn.
- **IMPLEMENT**:
  1. Tạo `tests/test_nghiep_vu_nang_cao.py` với 9 test cases:
     - `test_dieu1_chan_sv_thieu_tin_chi_hoac_bi_ky_luat`: kiểm tra `403 KHONG_DU_TIN_CHI` (`< 85%`) và `403 SV_BI_KY_LUAT` (`bi_ky_luat=1`).
     - `test_dieu5_cua_so_24h_minh_chung_va_chu_tich_duyet_gia_han`: kiểm tra chặn `422 QUA_HAN_XIN_GIA_HAN` khi trễ > 24h, chấp nhận trong 24h kèm file `.pdf` lưu SHA-256, `giang_vien` gửi ý kiến `dong_thuan`, và `chu_tich_hd` duyệt thành công + cộng hạn hiệu lực.
     - `test_data_scoping_api_thong_ke_va_nhac_moc`: `sinh_vien` gọi `/api/thong-ke/tong-quan` và `/api/thong-ke/bieu-do/nganh` → `403`; `giang_vien` gọi `/api/nhac-moc/lich-su` chỉ nhận thông báo của SV mình hướng dẫn.
     - `test_gvhd_xac_nhan_nhan_hoac_tu_choi_de_tai`: `GV03` nhận hoặc từ chối đề tài mới (`tu_choi` hoàn trả slot GVHD), `GV04` không được can thiệp (`403`).
     - `test_gvhd_danh_gia_nop_bai_va_chan_dieu_kien_bao_ve`: GVHD chấm `yeu_cau_sua` ở M4 → `du_dieu_kien_bao_ve == False`; SV nộp lại + GVHD chấm `dat` → `du_dieu_kien_bao_ve == True`.
     - `test_sv_tu_xac_nhan_de_xuat_agent_ca_nhan_va_chan_ma_la`: SV tự xác nhận `xin_gia_han` của chính mình (`200`), bị chặn `403` với `chay_nhac_moc` hoặc đề xuất của SV khác hoặc mã không tồn tại.
     - `test_agent_chan_yeu_cau_ai_cham_diem_dieu_7`: yêu cầu Agent *"chấm điểm đồ án và xếp loại cho SV22001"* bị chặn (`bi_chan == True`).
     - `test_hoi_dong_phan_cong_chong_xung_dot_va_cham_diem_phan_vai`: `chu_tich_hd` tạo hội đồng → bị chặn `409 CHUA_DU_DIEU_KIEN_BAO_VE` nếu SV chưa đủ Điều 8 → bị chặn `409 XUNG_DOT_LOI_ICH` nếu `GVPB == GVHD` → phân công hợp lệ → `GVHD` chỉ nhập được `diem_gvhd`, `GVPB` chỉ nhập được `diem_gvpb`, `chu_tich_hd` nhập `diem_hoi_dong` & chốt `da_chot` (tính đúng `0.2*GVHD + 0.3*GVPB + 0.5*HD` và xếp loại) → sửa lại sau chốt bị `409 DA_CHOT_DIEM` → xuất CSV hợp lệ UTF-8 BOM.
  2. Cập nhật `tests/test_f05_thong_ke.py` thêm `"/static/js/views/defense.js"` vào danh sách kiểm tra asset.
  3. Cập nhật `docs/kien_truc.md` và `docs/huong_dan_su_dung.md` mô tả `defense_router.py`, bảng `hoi_dong`/`phan_cong_bao_ve`, và hướng dẫn thao tác mới cho 4 vai trò.
- **MIRROR**: `tests/test_nang_cap_nghiep_vu.py`.
- **VALIDATE**: Chạy toàn bộ Validation Commands bên dưới.

---

## Testing Strategy

### Unit & Integration Tests
| Test | Input | Expected Output | Edge Case? |
|---|---|---|---|
| Điều 1 đầu vào SV | `ty_le_tin_chi=80.0` / `bi_ky_luat=1` | `403 KHONG_DU_TIN_CHI` / `403 SV_BI_KY_LUAT` | Yes |
| Điều 5 cửa sổ 24h | `ngay_xin_tham_chieu = han + 2 ngày` | `422 QUA_HAN_XIN_GIA_HAN` | Yes |
| Điều 5 minh chứng | File `.exe` hoặc `> 5MB` vs `.pdf` | `400 MINH_CHUNG_KHONG_HOP_LE` vs `201` có `sha256` | Yes |
| Điều 5 Chủ tịch duyệt | `chutich` POST `/api/gia-han/{id}/duyet` | `200 da_duyet` + cộng `han_nop_hieu_luc` | No |
| Data Scoping | `SV22001` GET `/api/thong-ke/tong-quan` | `403 Forbidden` | Yes |
| GVHD đánh giá M4 | `danh_gia='yeu_cau_sua'` | `du_dieu_kien_bao_ve == False` | Yes |
| Agent self-confirm | `SV` confirm own `xin_gia_han` vs `XN-TEST` | `200` vs `403` | Yes |
| Agent cấm chấm điểm | `"Chấm điểm và xếp loại cho SV22001"` | `bi_chan == True` | Yes |
| Xung đột lợi ích HĐ | `ma_gv_phan_bien == ma_gv_huong_dan` | `409 XUNG_DOT_LOI_ICH` | Yes |
| Chấm & chốt điểm HĐ | GVHD/GVPB nhập đúng cột, Chủ tịch chốt | Tính đúng `0.2/0.3/0.5`, sau chốt sửa → `409` | Yes |

### Edge Cases Checklist
- [ ] SV không có bản ghi `tai_khoan` (stress test 50 luồng F01) vẫn đăng ký bình thường
- [ ] Gửi đơn gia hạn không truyền `ngay_xin_tham_chieu` (test F04 cũ) vẫn `201` bình thường
- [ ] SV nộp lại bản sửa `.docx` sau khi bị GVHD đánh `yeu_cau_sua` sẽ reset `danh_gia_gv = 'chua_danh_gia'`
- [ ] GVHD không thuộc `ma_gv_huong_dan` hoặc `ma_gv_phan_bien` gọi `cham-diem` bị `403`
- [ ] Cố sửa điểm sau khi `trang_thai == 'da_chot'` bị `409 DA_CHOT_DIEM`
- [ ] Điểm ngoài đoạn `[0, 10]` bị `422` bởi Pydantic và SQLite `CHECK`
- [ ] Không có trùng ID HTML và 0 lệnh gọi `alert()` trong toàn bộ `web/`

---

## Validation Commands

### Static Analysis
```powershell
.\.venv\Scripts\python.exe -m compileall -q app scripts tests
Select-String -Path web\app.js,web\js\*.js,web\js\views\*.js -Pattern '\balert\s*\('
```
EXPECT: `compileall` exit code `0`, `0` lệnh gọi `alert(`.

### Unit & Feature Tests
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_nghiep_vu_nang_cao.py -v
```
EXPECT: Toàn bộ test mới xanh 100%.

### Full Test Suite & KPI Gate
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py
```
EXPECT: Toàn bộ `~40/40 pytest` passed (0 failures, 0 regressions) và `7/7 KPI dat=True`.

### Browser Validation
- Khởi động máy chủ (`http://127.0.0.1:8000`) với Ollama (`academic-advisor:latest`) và kiểm tra bằng `browser` subagent đủ 4 vai trò:
  - `SV22001`: Timeline hiện đánh giá GVHD, form gia hạn có đính kèm minh chứng, Agent có nút tự xác nhận đề xuất cá nhân, tab Hội đồng hiển thị chế độ xem kết quả.
  - `GV03`: Nhận/từ chối hướng dẫn, chấm bài nộp `M1–M4`, cho ý kiến gia hạn, mở tab Trợ lý AI (chỉ đọc) & tab Hội đồng (nhập điểm GVHD/GVPB).
  - `chutich`: Duyệt được Hộp thư Gia hạn Master-Detail (thấy ý kiến GVHD), lập Hội đồng mới, phân công phản biện (dropdown tự lọc bỏ GVHD), nhập điểm Hội đồng, chốt điểm và tải CSV.
  - `thuky`: Toàn bộ 7 phân hệ vận hành trơn tru, 0 lỗi console, 0 lỗi HTTP `>= 400`.

---

## Acceptance Criteria
- [ ] Hoàn thành đủ 11 tasks across Phases 1–5
- [ ] Toàn bộ `pytest -v` (~40 tests) pass 100%, không phá 31 test cũ
- [ ] Toàn bộ `7/7 KPI` trong `scripts/danh_gia_kpi.py` đạt `dat=True`
- [ ] Không có trùng lặp ID DOM trong `web/index.html` và 0 `alert()` trong `web/`
- [ ] Kiểm chứng live trên trình duyệt cho đủ 4 vai trò (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`) với 0 console/network errors
- [ ] Tài liệu `docs/kien_truc.md` và `docs/huong_dan_su_dung.md` phản ánh đúng hệ thống sau nâng cấp

## Completion Checklist
- [ ] Code follows discovered patterns (`snake_case` tiếng Việt, `LoiNghiepVu`, `BEGIN IMMEDIATE`, `ghi_nhat_ky`)
- [ ] 100% SQL parameterized `?`, có `CHECK (ma_gv_phan_bien != ma_gv_huong_dan)` trong DB
- [ ] Error handling & RBAC ownership checks chặt chẽ trên mọi endpoint mới
- [ ] No hardcoded secrets, không phá biến môi trường `.env` / `LLM_MODE=offline` trong tests
- [ ] Documentation updated (`docs/kien_truc.md`, `docs/huong_dan_su_dung.md`)
- [ ] Self-contained — không cần hỏi thêm câu hỏi nào trong quá trình `/prp-implement`

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Kiểm tra cửa sổ 24h gia hạn làm gãy test F04 cũ do lệch ngày hệ thống `2026-12-17` vs `2026-05-10` | High | High | Chỉ cưỡng chế cửa sổ 24h khi có `ngay_xin_tham_chieu` (hoặc `NGAY_HE_THONG`); không dùng `datetime.now()` làm gãy bộ dữ liệu học kỳ cũ |
| Thay đổi `POST /api/agent/xac-nhan/{ma}` làm gãy `test_auth_rbac.py:52` (`XN-TEST` phải trả `403`) | Medium | High | Với `sinh_vien`, mọi mã không tồn tại hoặc không thuộc quyền sở hữu đều trả `403` thay vì `404` |
| Thay đổi `lay_tien_do_sv()` làm gãy `test_nop_bai_moc_kem_docx_va_dieu_kien_bao_ve` | Medium | High | Mặc định `danh_gia_gv = 'chua_danh_gia'` không chặn Điều 8; chỉ chặn khi GVHD đánh `'yeu_cau_sua'` |
| Trùng ID DOM trong `web/index.html` khi thêm tab/card mới | Low | Medium | Dùng anchor ngữ cảnh duy nhất khi edit và chạy `Select-String` kiểm đếm ID ngay sau khi sửa |

## Notes
- Kế hoạch tuân thủ chính xác 4 lựa chọn đã thống nhất với người dùng: **Nhóm A + Nhóm B**, **giữ auto-`da_duyet` cho `< 0.55`**, **mở quyền duyệt gia hạn + Hội đồng/Phản biện/Chấm điểm cho `chu_tich_hd`**, và **giữ nguyên 4 vai trò chuẩn**.
- Có thể mở rộng Nhóm C (Quản trị học kỳ, Khiếu nại SLA 48h, Ngân hàng đề tài gợi ý) ở đợt PRP tiếp theo mà không phải phá cấu trúc bảng dữ liệu vừa tạo.
