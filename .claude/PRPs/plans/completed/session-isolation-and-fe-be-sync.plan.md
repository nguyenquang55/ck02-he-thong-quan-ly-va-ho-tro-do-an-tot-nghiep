# Plan: Cô lập Phiên (Session/RAG) & Đồng bộ Toàn diện FE ↔ BE

## Summary
Khắc phục triệt để lỗi **chồng chéo phiên (Session) và lịch sử RAG/AI giữa các tài khoản** (cả khi đổi tài khoản trên cùng 1 tab lẫn khi mở nhiều tab song song trên cùng trình duyệt), đồng thời vá toàn bộ **5 lỗi lệch hợp đồng FE ↔ BE**, bổ sung **lịch sử RAG tách biệt theo từng tài khoản trong SQLite**, và kết nối đầy đủ các bộ lọc/tính năng Backend đã sẵn sàng lên giao diện Frontend.

## User Story
Là người dùng thuộc 4 vai trò (Sinh viên, Giảng viên hướng dẫn, Thư ký khoa, Chủ tịch Hội đồng),
tôi muốn phiên đăng nhập, lịch sử hỏi đáp RAG/AI và trạng thái giao diện của từng tài khoản được cô lập tuyệt đối trên từng tab lẫn khi chuyển tài khoản, đồng thời mọi thao tác FE ↔ BE đều khớp dữ liệu 100%,
để không bao giờ xảy ra lộ/trộn dữ liệu giữa các tài khoản hoặc lỗi 422/lệch số liệu khi vận hành.

## Problem → Solution
- **Hiện tại:**
  1. Đổi tài khoản trên cùng 1 tab không xóa `#rag-thread`, `#ag-thread`, kết quả `.docx`, bảng quản trị và `store.*` → dữ liệu tài khoản cũ chồng đè lên tài khoản mới.
  2. Nhiều tab trên cùng trình duyệt dùng chung 1 cookie `ck02_session` → Tab 2 đăng nhập làm ghi đè danh tính Tab 1 âm thầm.
  3. Thư ký bấm nộp `.docx` bị lỗi `422 Thiếu mã sinh viên`; lọc đợt ở Bảng điều khiển không ăn vào Biểu đồ/CSV; `store.deTai` bị cắt theo phân trang 20 dòng làm mất đề tài chờ duyệt ở Chuông & Hộp thư; sinh viên có thể gõ mã SV khác trong văn bản tự do gửi Agent; nút Xuất CSV Hội đồng dùng `window.open` không kèm Bearer; thiếu lọc vai trò cho 277 tài khoản & lọc từ khóa/trạng thái Ngân hàng đề tài; còn mã thừa `#sv-timeline`/`#acc-modal-close`.
- **Giải pháp:**
  1. **Cô lập phiên theo từng Tab (`sessionStorage` + `Authorization: Bearer`)** + hàm `resetClientSessionState()` dọn sạch 100% DOM, bộ nhớ `store`, bộ lọc và phân trang khi đăng xuất/đổi tài khoản.
  2. **Lưu lịch sử RAG riêng theo từng tài khoản (`lich_su_rag` trong SQLite)** kèm `GET /api/rag/lich-su` và `DELETE /api/rag/lich-su` (nút "Xóa hội thoại").
  3. **Vá đồng bộ 5 lỗi FE ↔ BE + nối đủ 4 bộ lọc/tính năng BE + xóa mã thừa**, kèm bộ kiểm thử tự động `pytest` mới xác minh cô lập phiên, RAG per-user, IDOR Agent và đồng bộ lọc `dot`.

## Metadata
- **Complexity**: Large
- **Source PRD**: `fe_be_session_audit_report.md` (Báo cáo kiểm toán FE ↔ BE & Session)
- **PRD Phase**: Standalone — Post-audit Hardening & Parity
- **Estimated Files**: 17 files (7 Backend + 9 Frontend + 1 Test file mới)

---

## UX Design

### Before
```
[Tab 1: SV22001] ── hỏi RAG ──► #rag-thread có chat của SV22001
      │
      ├── Đăng xuất ──► Đăng nhập thuky (cùng Tab 1)
      │     └─► #rag-thread, #ag-thread, .docx vẫn giữ nguyên dữ liệu SV22001!
      │
      └── Mở Tab 2 đăng nhập thuky (cùng trình duyệt)
            └─► Cookie ck02_session bị ghi đè thành thuky!
                Tab 1 vẫn hiện tên SV22001 nhưng API chạy bằng quyền thuky!
```

### After
```
[Tab 1: SV22001] ── sessionStorage("ck_tab_token") = token_SV22001 ──► Bearer Header
      │             └─► GET /api/rag/lich-su ──► Chỉ tải lịch sử RAG của SV22001
      │
      ├── Đăng xuất ──► resetClientSessionState() xóa sạch DOM/store/filter/RAG/Agent/.docx
      │     └─► Đăng nhập thuky ──► Chỉ tải dữ liệu & lịch sử RAG riêng của thuky (0% lẫn!)
      │
      └── Mở Tab 2 ──► sessionStorage trống ──► Hiện màn đăng nhập sạch
            └─► Đăng nhập thuky ──► sessionStorage("ck_tab_token") = token_thuky
                Tab 1 (SV22001) và Tab 2 (thuky) chạy song song 100% độc lập!
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Mở Tab mới khi Tab 1 đang đăng nhập | Tự dùng chung cookie Tab 1; đăng nhập ở Tab 2 làm ghi đè Tab 1 | Tab mới hiện màn đăng nhập sạch; mỗi Tab giữ token riêng trong `sessionStorage`, chạy song song nhiều vai trò không đè nhau | `F5` trên cùng Tab vẫn giữ nguyên phiên nhờ `sessionStorage` |
| Hỏi đáp Quy chế (RAG) | Chat dính vĩnh viễn trong DOM, lẫn giữa các tài khoản | Lưu riêng theo `ten_dang_nhap` trong SQLite, tự nạp lại khi `F5`, sạch hoàn toàn khi đổi tài khoản, có nút **Xóa hội thoại** | 100% tách biệt theo từng tài khoản |
| Thư ký nộp bài `.docx` hộ SV | Bấm "Nộp bài lên mốc" luôn báo lỗi `422 Thiếu mã sinh viên` | Hiện thêm ô `Mã sinh viên (nộp hộ)` cho riêng `thu_ky_khoa` | SV không thấy ô này (luôn nộp cho chính mình) |
| Bảng điều khiển — Lọc theo Đợt | Chỉ lọc KPI + 2 bảng; Biểu đồ & CSV vẫn hiện toàn bộ các đợt | Lọc đồng nhất KPI + 2 bảng + Biểu đồ PNG + Xuất CSV theo `?dot=` | Biểu đồ tải qua `fetch + Blob` kèm Bearer |
| Hộp thư Duyệt / Chuông / `Ctrl+K` | Bị mất đề tài chờ duyệt khi lọc bảng Kho đề tài | Đọc từ nguồn độc lập `store.deTaiAll` (không bị ảnh hưởng bởi phân trang/bộ lọc bảng) | Số đếm luôn chính xác 100% |
| Ngân hàng đề tài & Quản trị tài khoản | Thiếu ô tìm kiếm/trạng thái (Ngân hàng) & lọc vai trò (277 tài khoản chỉ hiện 60) | Có đủ ô tìm + lọc trạng thái (Ngân hàng), lọc vai trò + hiện đủ tới 300 tài khoản | Khai thác 100% năng lực BE |

---

## Mandatory Reading

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 | `app/auth.py` | 129-222 | Xác nhận cơ chế ưu tiên `Authorization: Bearer` trước `ck02_session` và thu hồi phiên theo token |
| P0 | `app/db.py` | 120-210 | Quy ước tạo bảng trong `LUOC_DO_SQL` và helper `ket_noi()` / `ghi_nhat_ky()` |
| P0 | `app/routers/rag_router.py` | 1-20 | Endpoint RAG hiện tại cần bổ sung lưu & đọc/xóa lịch sử theo `user["ten_dang_nhap"]` |
| P0 | `web/js/api.js` | 1-35, 305-333 | `store`, `apiFetch()` cần bổ sung `sessionStorage` Bearer token và `apiFetchBlob()` |
| P0 | `web/app.js` | 39-188 | Luồng đăng nhập, đăng xuất, khởi động và `taiDuLieuSauDangNhap()` |
| P1 | `app/routers/agent_router.py` & `app/agent.py` | 1-50, 100-260 | Chốt chặn IDOR khi sinh viên gõ mã SV khác trong văn bản tự do |
| P1 | `app/thong_ke.py` & `app/routers/stats_router.py` | 197-321, 1-42 | Thêm tham số `dot` cho `ve_bieu_do()` và `xuat_bao_cao_csv()` |
| P1 | `web/js/views/docxRag.js` | 140-291 | Tải/xóa lịch sử RAG, reset `.docx` workspace, gửi `ma_sv` khi Thư ký nộp hộ |
| P1 | `web/js/views/topics.js` & `web/js/views/home.js` & `web/js/views/overlays.js` | all | Tách `store.deTaiPending` / `store.deTaiCatalog` khỏi bảng phân trang `store.deTai` |
| P2 | `web/js/views/defense.js`, `operations.js`, `dashboard.js`, `extensionsAgent.js` | all | Xuất CSV bằng `apiFetchBlob()`, lọc bổ sung, xóa mã thừa |

## External Documentation
No external research needed — feature uses established internal patterns (FastAPI + SQLite WAL + Vanilla ES6 + `sessionStorage` Bearer auth).

---

## Patterns to Mirror

### NAMING_CONVENTION
```python
# SOURCE: app/routers/rag_router.py:10-15
@router.post("/api/rag/hoi")
def api_rag_hoi(
    body: HoiRagIn,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
```
```js
// SOURCE: web/js/views/docxRag.js:141-145
export async function taiBaoCaoMau() {
  const data = await apiFetch("/api/bao-cao/mau");
```

### ERROR_HANDLING
```python
# SOURCE: app/routers/agent_router.py:16-24
if user["vai_tro"] == "sinh_vien" and body.tham_so_goi_y:
    ma_ts = body.tham_so_goi_y.get("ma_sv")
    if ma_ts and ma_ts != user["ma_lien_ket"]:
        raise HTTPException(status_code=403, detail="Sinh viên không được đề xuất thao tác cho người khác.")
```

### REPOSITORY_PATTERN
```python
# SOURCE: app/db.py (contextmanager ket_noi + parameterized ?)
with db.ket_noi(db_path) as conn:
    rows = conn.execute(
        "SELECT ... FROM lich_su_rag WHERE ten_dang_nhap = ? ORDER BY id ASC LIMIT ?",
        (ten_dang_nhap, limit),
    ).fetchall()
```

### DOWNLOAD_BLOB_PATTERN
```js
// SOURCE: web/js/views/dashboard.js:132-146
const blob = await apiFetchBlob(`/api/thong-ke/xuat-csv?${params.toString()}`);
const url = URL.createObjectURL(blob);
const a = document.createElement("a");
a.href = url;
a.download = filename;
document.body.appendChild(a);
a.click();
a.remove();
URL.revokeObjectURL(url);
```

### TEST_STRUCTURE
```python
# SOURCE: tests/test_auth_rbac.py:9-41
def test_auth_login_logout_va_thu_hoi_phien():
    db.nap_du_lieu_mau_neu_trong()
    client = TestClient(app)
    r_ok = client.post("/api/auth/login", json={"ten_dang_nhap": "SV22001", "mat_khau": "ck02@2026"})
    assert r_ok.status_code == 200
```

---

## Files to Change

| File | Action | Justification |
|---|---|---|
| `app/db.py` | UPDATE | Thêm bảng `lich_su_rag` (+ index theo `ten_dang_nhap`) trong `LUOC_DO_SQL` |
| `app/rag.py` | UPDATE | Thêm 3 hàm `luu_lich_su_rag()`, `lay_lich_su_rag()`, `xoa_lich_su_rag()` gắn chặt `ten_dang_nhap` |
| `app/routers/rag_router.py` | UPDATE | Lưu câu hỏi/trả lời vào `lich_su_rag` theo `user["ten_dang_nhap"]`; thêm `GET /api/rag/lich-su` và `DELETE /api/rag/lich-su` |
| `app/thong_ke.py` | UPDATE | Thêm tham số `dot: str | None = None` cho `ve_bieu_do()` và `xuat_bao_cao_csv()` |
| `app/routers/stats_router.py` | UPDATE | Nhận query param `dot: str | None = None` tại `/api/thong-ke/bieu-do/{loai}` và `/api/thong-ke/xuat-csv` |
| `app/agent.py` | UPDATE | Hỗ trợ `ep_ma_sv: str | None = None` trong `chay_nhiem_vu()` để khóa cứng `ma_sv` cho vai trò `sinh_vien` (chống sửa mã SV qua văn bản tự do) |
| `app/routers/agent_router.py` | UPDATE | Truyền `ep_ma_sv=user["ma_lien_ket"]` khi `user["vai_tro"] == "sinh_vien"` và chặn 403 nếu văn bản cố ghi/đọc nhạy cảm của SV khác |
| `web/js/api.js` | UPDATE | Thêm `getSessionToken()`, `setSessionToken()`, `clearSessionToken()` (`sessionStorage`), gắn header `Authorization: Bearer` vào `apiFetch()` & thêm `apiFetchBlob()`, thêm `store.deTaiAll`, `resetStore()` |
| `web/app.js` | UPDATE | Lưu token vào `sessionStorage` khi login, xóa khi logout; khởi động chỉ auto-login khi tab có `sessionStorage` token (không mượn cookie từ tab khác); gọi `resetClientSessionState()` khi đăng xuất/đổi phiên; nạp `taiLichSuRag()` |
| `web/index.html` | UPDATE | Thêm nút **Xóa hội thoại** ở RAG, ô `Mã sinh viên (nộp hộ)` cho `thu_ky_khoa` ở khung `.docx`, checkbox `Duyệt ngoại lệ trùng` cho `thu_ky_khoa` ở `#form-dang-ky`, bộ lọc `q` + `trang_thai` ở Ngân hàng đề tài, bộ lọc `vai_tro` ở Quản trị tài khoản; cập nhật cache-buster `?v=20261219` |
| `web/js/rbac.js` | UPDATE | Đọc `store.deTaiAll` cho bộ đếm chuông/sidebar; cập nhật nút mẫu Agent (`#btn-agent-sample-gh`) theo đúng `user.ma_lien_ket` của SV đang đăng nhập |
| `web/js/views/docxRag.js` | UPDATE | Thêm `taiLichSuRag()`, `resetDocxRagView()`, nút xóa lịch sử RAG, gửi `ma_sv` khi `thu_ky_khoa` nộp hộ |
| `web/js/views/dashboard.js` | UPDATE | Tải biểu đồ PNG bằng `apiFetchBlob()` (kèm `?dot=` & Bearer, tự `revokeObjectURL`), gửi `?dot=` khi xuất CSV |
| `web/js/views/topics.js` | UPDATE | Tải thêm `store.deTaiAll` (không phụ thuộc phân trang/bộ lọc bảng) để phục vụ Hộp thư duyệt, Chuông, `Ctrl+K` và GVHD Home; gửi `duyet_ngoai_le_trung`; thêm `resetTopicFilters()` |
| `web/js/views/home.js` | UPDATE | Đọc `store.deTaiAll` ở `renderAdvisorHome()` để không bị thiếu đề tài khi GVHD lọc bảng |
| `web/js/views/defense.js` | UPDATE | Đổi nút Xuất CSV Hội đồng sang `apiFetchBlob()` (kèm Bearer & hỗ trợ xuất riêng từng tiểu ban `?ma_hd=`) |
| `web/js/views/operations.js` | UPDATE | Nối bộ lọc `q` và `trang_thai` cho Ngân hàng đề tài (`GET /api/ngan-hang-de-tai`) |
| `web/js/views/overlays.js` | UPDATE | Đọc `store.deTaiAll` ở Chuông & `Ctrl+K`; thêm bộ lọc `vai_tro` và `limit=300` cho Quản trị tài khoản; xóa dòng mồ côi `#acc-modal-close` |
| `web/js/views/extensionsAgent.js` | UPDATE | Xóa hàm thừa `taiTienDoSinhVien()` (`#sv-timeline`); thêm `resetExtensionAgentView()` (reset `#ag-thread`, `#nm-result`, `#log-*`, `logPage = 1`) |
| `tests/test_session_isolation_and_parity.py` | CREATE | Bộ kiểm thử tự động xác minh: (1) 2 phiên đồng thời không đè nhau khi 1 phiên đăng xuất; (2) lịch sử RAG tách biệt 100% giữa `SV22001` và `thuky` + xóa lịch sử không ảnh hưởng tài khoản khác; (3) Biểu đồ & CSV hỗ trợ `?dot=`; (4) Chặn SV tạo đề xuất Agent cho SV khác qua văn bản tự do; (5) Thư ký nộp bài hộ kèm `ma_sv` thành công |

## NOT Building
- Không thay đổi cơ chế `ck02_session` Cookie trên Backend (vẫn giữ nguyên để tương thích 100% bộ `41` test cũ và các client dùng Cookie).
- Không chuyển sang Framework (React/Vue) hay thêm công cụ build Node/Vite.
- Không thay đổi giao diện bố cục cố định chiều cao (`Zero Layout Shift`) và bộ ánh xạ 100% tiếng Việt có dấu đã đạt chuẩn.

---

## Step-by-Step Tasks

### Task 1: Bảng `lich_su_rag` & API lịch sử RAG cô lập theo từng tài khoản (Backend)
- **ACTION**: Cập nhật `app/db.py`, `app/rag.py`, `app/routers/rag_router.py`.
- **IMPLEMENT**:
  - Thêm bảng `lich_su_rag` và index `idx_lich_su_rag_user(ten_dang_nhap, id)` vào `LUOC_DO_SQL` trong `app/db.py`.
  - Trong `app/rag.py`, viết 3 hàm dùng `db.ket_noi(db_path)`:
    - `luu_lich_su_rag(ten_dang_nhap, ket_qua, db_path=None)`
    - `lay_lich_su_rag(ten_dang_nhap, limit=30, db_path=None)` (trả mảng theo thứ tự thời gian tăng dần, tự parse `nguon_json` thành `nguon_tham_chieu`)
    - `xoa_lich_su_rag(ten_dang_nhap, db_path=None)`
  - Trong `app/routers/rag_router.py`:
    - `POST /api/rag/hoi`: gọi `rag.luu_lich_su_rag(user["ten_dang_nhap"], kq)` sau khi có `kq` (giữ nguyên cấu trúc JSON trả về!).
    - `GET /api/rag/lich-su`: trả `{"danh_sach": rag.lay_lich_su_rag(user["ten_dang_nhap"], limit=limit)}`.
    - `DELETE /api/rag/lich-su`: gọi `rag.xoa_lich_su_rag(user["ten_dang_nhap"])` và trả `{"ok": True, "da_xoa": n}`.
- **MIRROR**: `app/db.py` (`ket_noi`, `LUOC_DO_SQL`) & `app/routers/rag_router.py`.
- **GOTCHA**: Gọi `db.nap_du_lieu_mau_neu_trong()` hoặc `db.khoi_tao_csdl()` trước khi truy vấn `lich_su_rag` để DB cũ tự tạo bảng mới ngay lần đầu không lỗi `no such table`.
- **VALIDATE**: `pytest tests/test_f03_rag.py` pass 100%.

### Task 2: Đồng bộ tham số `dot` cho Biểu đồ/CSV & Siết chặn IDOR Agent (Backend)
- **ACTION**: Cập nhật `app/thong_ke.py`, `app/routers/stats_router.py`, `app/agent.py`, `app/routers/agent_router.py`.
- **IMPLEMENT**:
  - `app/thong_ke.py`:
    - `ve_bieu_do(loai: str, db_path: str | None = None, dot: str | None = None) -> bytes`: truyền `dot` vào `thong_ke_tong_quan(db_path, dot=dot)` và ghi thêm `· Đợt {dot}` vào tiêu đề/chú thích biểu đồ nếu có `dot`.
    - `xuat_bao_cao_csv(loai: str, db_path: str | None = None, dot: str | None = None)`: truyền `dot` vào `thong_ke_tong_quan(db_path, dot=dot)` và thêm điều kiện `WHERE dot = ?` khi `loai == "de_tai"` và có `dot`.
  - `app/routers/stats_router.py`: thêm query param `dot: str | None = None` cho `api_bieu_do` và `api_xuat_csv`.
  - `app/agent.py` & `app/routers/agent_router.py`:
    - Thêm `vai_tro: str = ""` và `ma_sv_bat_buoc: str | None = None` vào `chay_nhiem_vu()`.
    - Khi `ma_sv_bat_buoc` được truyền (vai trò `sinh_vien`): nếu công cụ là `xin_gia_han`, `dang_ky_de_tai`, `xem_tien_do_sv`, `kiem_tra_dieu_kien_bao_ve` mà `tham_so.get("ma_sv")` khác `ma_sv_bat_buoc`, ném `db.LoiNghiepVu(403, "KHONG_CO_QUYEN_SV_KHAC", "Sinh viên chỉ được thao tác hoặc tra cứu tiến độ của chính mình.")`; nếu thiếu `ma_sv` thì tự gán `tham_so["ma_sv"] = ma_sv_bat_buoc`.
    - Khi `vai_tro == "sinh_vien"` và `cong_cu == "chay_nhac_moc"`, ném `403`.
- **GOTCHA**: Không làm hỏng bất kỳ test nào trong `tests/test_f05_thong_ke.py` và `tests/test_f06_agent.py` (tất cả tham số mới đều có giá trị mặc định `None` / `""`).
- **VALIDATE**: `pytest tests/test_f05_thong_ke.py tests/test_f06_agent.py` pass 100%.

### Task 3: Cô lập Phiên theo từng Tab (`sessionStorage` + Bearer) & Dọn sạch Trạng thái Client (Frontend Core)
- **ACTION**: Cập nhật `web/js/api.js`, `web/app.js`, `web/js/rbac.js`.
- **IMPLEMENT**:
  - `web/js/api.js`:
    - Quản lý `const TAB_TOKEN_KEY = "ck_tab_session_token"`: `getSessionToken()`, `setSessionToken(t)`, `clearSessionToken()`.
    - Trong `apiFetch(url, options)`: nếu có `getSessionToken()`, tự thêm `Authorization: Bearer ${token}` vào `headers`.
    - Thêm `apiFetchBlob(url, options)`: gửi kèm `Authorization: Bearer` + `credentials: "same-origin"`, kiểm tra `!res.ok` (xử lý `401` tương tự `apiFetch`), trả về `res.blob()`.
    - Thêm `store.deTaiAll = []` và `resetStore()` đặt toàn bộ mảng `store.*` về `[]`, `selected* = null`, `dotHienTai = ""`.
  - `web/app.js`:
    - Khi login thành công: `setSessionToken(data.access_token)`.
    - Khi logout: gửi `POST /api/auth/logout` (kèm Bearer token của riêng tab này, nên CHỈ thu hồi phiên tab này!), sau đó gọi `clearSessionToken()` và `resetClientSessionState()`.
    - Tạo hàm `resetClientSessionState()`: gọi `resetStore()`, `resetDocxRagView()`, `resetExtensionAgentView()`, `resetTopicFilters()`, xóa trắng DOM các bảng (`#tbl-nhat-ky`, `#tbl-accounts`, `#tbl-nop-bai-gv`, `#tbl-sv-nop-bai`, `#tbl-gv-home-dt`, `#tbl-de-tai`, `#tbl-gia-han`, `#tbl-khieu-nai`, `#hd-list-container`, `#sv-home-hero`, `#sv-home-timeline`), thu hồi ObjectURL biểu đồ cũ.
    - Khởi động trang (`IIFE` cuối `app.js`): chỉ gọi `GET /api/auth/me` khi `getSessionToken()` tồn tại trên tab hiện tại! Nếu mở tab mới (`sessionStorage` rỗng) → hiển thị ngay màn đăng nhập sạch, tuyệt đối không ăn ké cookie của tab khác.
    - Trong `taiDuLieuSauDangNhap()`: thêm `taiLichSuRag()` cho tất cả 4 vai trò.
  - `web/js/rbac.js`:
    - Đổi `capNhatSoDemThongBao()` đọc `store.deTaiAll` thay vì `store.deTai`.
    - Cập nhật nút mẫu Agent `#btn-agent-sample-gh`: nếu `user.vai_tro === "sinh_vien"`, đổi `data-q` và nhãn nút thành mã SV thực `user.ma_lien_ket` (thay vì cứng `SV22001`).
- **GOTCHA**: Khi gọi `POST /api/auth/login`, nếu tab trước đó đã đăng nhập tài khoản khác, luôn gọi `resetClientSessionState()` TRƯỚC `apDungPhanQuyen(data.nguoi_dung)` để đảm bảo 0% tàn dư DOM.
- **VALIDATE**: Mở 2 tab song song (Tab 1 `SV22001`, Tab 2 `thuky`), kiểm tra cả 2 tab gọi API độc lập và đăng xuất Tab 2 không làm mất phiên Tab 1.

### Task 4: Lịch sử RAG theo tài khoản + Vá 5 lỗi FE ↔ BE + Dọn mã thừa (Frontend Views & HTML)
- **ACTION**: Cập nhật `web/index.html`, `web/js/views/docxRag.js`, `web/js/views/dashboard.js`, `web/js/views/topics.js`, `web/js/views/home.js`, `web/js/views/defense.js`, `web/js/views/operations.js`, `web/js/views/overlays.js`, `web/js/views/extensionsAgent.js`, `web/styles.css`.
- **IMPLEMENT**:
  - **`docxRag.js` & `index.html`**:
    - Thêm `taiLichSuRag()`: gọi `GET /api/rag/lich-su`, xóa trắng `#rag-thread`, nếu có dữ liệu thì render từng cặp câu hỏi/trả lời kèm nút trích dẫn `[Điều/Khoản]` mở `openCitationModal()`; nếu trống thì hiện `#rag-empty-placeholder`.
    - Thêm nút **Xóa hội thoại** (`#btn-clear-rag`) trong sub-tab Hỏi đáp Quy chế gọi `DELETE /api/rag/lich-su`.
    - Thêm `resetDocxRagView()`: reset `#rag-thread`, `#docx-file`, `#docx-file-chip`, `#docx-summary`, `#docx-errors-wrap`, `#tbl-docx-errors tbody`, `#docx-empty-hint`, `#docx-status-pill`, `#docx-spec-grid`, `.sample-docx-btn.is-selected`, `#nop-sv-input`.
    - Thêm ô `<label data-roles="thu_ky_khoa">Mã sinh viên (Thư ký nộp hộ) <input id="nop-sv-input" ... /></label>` trong `#tab-tien-do` và gửi `fd.append("ma_sv", maSv)` khi `store.user?.vai_tro === "thu_ky_khoa"` (báo Toast nếu Thư ký chưa nhập `ma_sv`).
  - **`dashboard.js`**:
    - Tải biểu đồ qua `apiFetchBlob(`/api/thong-ke/bieu-do/${currentChart}${dot ? `?dot=${encodeURIComponent(dot)}` : ""}`)` và gán vào `#chart-img` qua `URL.createObjectURL` (tự giải phóng URL cũ).
    - Truyền `?dot=` vào `/api/thong-ke/xuat-csv` và dùng `apiFetchBlob()`.
  - **`topics.js`, `home.js`, `overlays.js`, `index.html`**:
    - `taiDeTai()` tải đồng thời trang hiện tại (`store.deTai`) và danh mục không lọc (`GET /api/de-tai?limit=500` → `store.deTaiAll`) hoặc giữ `store.deTaiAll` được nạp sạch mỗi chu kỳ thay đổi; `renderTopicInbox()`, `renderAdvisorHome()`, `renderNotifDrawer()`, `renderQuickSearchResults()` đều dùng `store.deTaiAll`.
    - Thêm checkbox `#dk-ngoai-le` (`data-roles="thu_ky_khoa"`) gửi `duyet_ngoai_le_trung` trong `POST /api/de-tai/dang-ky`.
    - Thêm `resetTopicFilters()` đặt lại `dtPage = 1` và các ô `#filter-*`, `#dk-result`.
  - **`defense.js`**:
    - Đổi `#btn-export-hd-csv` sang dùng `apiFetchBlob("/api/hoi-dong/xuat-csv")` tải tệp Blob sạch (kèm nút **Xuất CSV** riêng trên từng thẻ tiểu ban hội đồng gọi `?ma_hd=...`).
  - **`operations.js` & `index.html`**:
    - Thêm ô tìm kiếm `#filter-tb-q` và dropdown `#filter-tb-tt` (`Mọi trạng thái`, `Đang mở`, `Đã đủ suất`, `Đã đóng`) cho Ngân hàng Đề tài gợi ý (`GET /api/ngan-hang-de-tai?nganh=...&trang_thai=...&q=...`).
  - **`overlays.js` & `index.html`**:
    - Thêm dropdown lọc vai trò `#acc-role` (`Tất cả vai trò`, `Sinh viên`, `Giảng viên`, `Thư ký khoa`, `Chủ tịch HĐ`) và tăng `limit=300` trong `GET /api/admin/tai-khoan`.
    - Xóa dòng mồ côi `$("#acc-modal-close")`.
  - **`extensionsAgent.js`**:
    - Xóa hàm thừa `taiTienDoSinhVien()`.
    - Thêm `resetExtensionAgentView()` xóa `#ag-thread` (khôi phục placeholder), ẩn `#nm-result`, đặt `logPage = 1` và xóa giá trị `#log-q`, `#log-action`, `#filter-moc-gv`.
  - Cập nhật cache-buster `?v=20261219` ở `web/index.html` và `web/styles.css`.
- **GOTCHA**: Giữ nguyên 100% tiếng Việt có dấu (không để lọt bất kỳ mã `snake_case` hay từ tiếng Anh nào vào nhãn mới!) và giữ nguyên cấu trúc chiều cao cố định `.ck-table-scroll` / `.ck-card--locked`.
- **VALIDATE**: Kiểm tra tĩnh 0 duplicate IDs, 0 `alert()`, 0 missing DOM IDs, 0 unused exports.

### Task 5: Viết kiểm thử tự động & Xác minh đa tài khoản trên trình duyệt
- **ACTION**: Tạo `tests/test_session_isolation_and_parity.py`, chạy toàn bộ `pytest`, khởi động lại Uvicorn và kiểm thử thực tế trên trình duyệt.
- **IMPLEMENT**:
  - Viết 5 test case cốt lõi:
    1. `test_hai_phien_doc_lap_dang_xuat_khong_anh_huong_nhau`: `SV22001` và `thuky` cùng đăng nhập lấy 2 Bearer token riêng; `thuky` đăng xuất bằng Bearer token của mình → token của `SV22001` vẫn `200 OK` trên `/api/auth/me` trong khi token của `thuky` bị `401`.
    2. `test_lich_su_rag_tach_biet_theo_tai_khoan_va_xoa_doc_lap`: `SV22001` hỏi RAG câu A, `thuky` hỏi RAG câu B → `GET /api/rag/lich-su` của mỗi người chỉ thấy đúng câu của mình; `SV22001` gọi `DELETE /api/rag/lich-su` → lịch sử của `SV22001` rỗng nhưng lịch sử của `thuky` vẫn còn nguyên.
    3. `test_agent_chan_sv_tao_de_xuat_cho_sv_khac_qua_van_ban`: `SV22999` gửi văn bản `"Đề xuất xin gia hạn mốc M3 thêm 3 ngày cho SV22001 vì bận"` → bị chặn `403` (không tạo được đề xuất cho `SV22001`).
    4. `test_thong_ke_bieu_do_va_csv_ho_tro_loc_dot`: `GET /api/thong-ke/bieu-do/nganh?dot=2026-HK2` trả PNG hợp lệ (`200`), `GET /api/thong-ke/xuat-csv?loai=de_tai&dot=2026-HK2` chỉ chứa đề tài thuộc đợt `2026-HK2`.
    5. `test_thu_ky_nop_bai_ho_sinh_vien_kem_ma_sv`: `thuky` gọi `POST /api/nop-bai` kèm `ma_sv` + `ma_moc` + file `.docx` trả `200`, thiếu `ma_sv` trả `422`.
  - Xác minh trên trình duyệt thực tế (`http://127.0.0.1:8000/`):
    - Kiểm tra đổi tài khoản `SV22001` (hỏi RAG + bấm `BC07` + hỏi Agent) → Đăng xuất → Đăng nhập `thuky` → Xác nhận **0% tin nhắn RAG/Agent/.docx của `SV22001` bị lẫn**, lịch sử RAG riêng của `thuky` hoạt động độc lập, nút **Xóa hội thoại** hoạt động, lọc đợt đồng bộ Biểu đồ PNG, lọc `vai_tro` tài khoản & Ngân hàng đề tài hoạt động, `0` lỗi Console và `0` lỗi HTTP.
- **VALIDATE**: Toàn bộ `pytest` pass (`46+ passed`), xác minh trực quan trên trình duyệt 0 lỗi.

---

## Testing Strategy

### Unit & Integration Tests
| Test | Input | Expected Output | Edge Case? |
|---|---|---|---|
| Hai phiên đồng thời | Token SV + Token Thư ký; Thư ký logout | SV vẫn 200 `/api/auth/me`, Thư ký bị 401 | Có (cô lập phiên) |
| Lịch sử RAG riêng theo user | SV hỏi câu A, Thư ký hỏi câu B; SV xóa lịch sử | Mỗi người chỉ thấy câu của mình; xóa không ảnh hưởng người kia | Có (bảo mật dữ liệu) |
| Chặn SV mạo danh trong Agent text | SV22999 gửi prompt chứa `"SV22001"` | HTTP 403 `KHONG_CO_QUYEN_SV_KHAC` | Có (IDOR) |
| Lọc `dot` cho Biểu đồ & CSV | `?dot=2026-HK2` trên `/bieu-do/nganh` và `/xuat-csv?loai=de_tai` | PNG hợp lệ; CSV chỉ có dòng `2026-HK2` | Có |
| Thư ký nộp `.docx` hộ | `FormData(ma_sv, ma_moc, file)` bởi `thuky` | 200 OK và lưu kết quả kiểm định cho đúng SV | Có |

### Edge Cases Checklist
- [ ] DB cũ chưa có bảng `lich_su_rag` → tự khởi tạo mượt khi gọi API
- [ ] Mở tab mới trong khi tab cũ đang đăng nhập → tab mới hiện màn đăng nhập sạch, không mượn phiên
- [ ] `F5` trên cùng 1 tab → giữ nguyên phiên & tải lại đúng lịch sử RAG của tài khoản đó
- [ ] Lọc `Kho đề tài` sang trạng thái `Lưu trữ` → Hộp thư duyệt & số đếm Chuông thông báo vẫn giữ nguyên đề tài `Chờ duyệt`
- [ ] Chuỗi JSON / lỗi tiếng Việt 100% có dấu, 0 lỗi Console

---

## Validation Commands

### Static Analysis
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
@'
import re, pathlib
html = pathlib.Path("web/index.html").read_text(encoding="utf-8")
ids = re.findall(r'id="([^"]+)"', html)
dups = sorted({i for i in ids if ids.count(i) > 1})
print("DUPLICATE_IDS:", dups or "NONE")
html_ids = set(ids)
js_ids = set()
for p in pathlib.Path("web").rglob("*.js"):
    js_ids.update(re.findall(r'id="([^"$]+)"', p.read_text(encoding="utf-8")))
missing = []
for p in pathlib.Path("web").rglob("*.js"):
    for m in re.finditer(r'\$\(\s*["\']#([a-zA-Z0-9_-]+)["\']\s*\)', p.read_text(encoding="utf-8")):
        if m.group(1) not in html_ids and m.group(1) not in js_ids:
            missing.append((p.name, m.group(1)))
print("MISSING_DOM_IDS:", missing or "NONE")
'@ | .\.venv\Scripts\python.exe -
```
EXPECT: `DUPLICATE_IDS: NONE` và `MISSING_DOM_IDS: NONE`

### Full Test Suite
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
.\.venv\Scripts\python.exe -m pytest -q
```
EXPECT: `46 passed` (0 failures)

### Browser Validation
- Kiểm tra trên `http://127.0.0.1:8000/` ở `1920x1080`:
  1. `SV22001` hỏi RAG + kiểm định `BC07` + hỏi Agent → Đăng xuất → `thuky` đăng nhập → kiểm tra `#rag-thread`, `#ag-thread`, `.docx` hoàn toàn sạch dữ liệu `SV22001`.
  2. `thuky` hỏi RAG riêng → tải lại trang (`F5`) → vẫn giữ phiên `thuky` và hiện đúng lịch sử RAG của `thuky`; bấm **Xóa hội thoại** → xóa sạch.
  3. Kiểm tra mở trang ở tab/context mới hoặc xóa `sessionStorage` → không dính cookie phiên cũ.
  4. Kiểm tra lọc đợt đồng bộ Biểu đồ PNG, lọc vai trò Tài khoản, lọc Ngân hàng đề tài, và `0` lỗi Console/HTTP.

---

## Acceptance Criteria
- [ ] Tất cả 5 Task hoàn thành đầy đủ
- [ ] 0 chồng chéo lịch sử RAG, Agent, `.docx`, `store` khi đổi tài khoản trên cùng 1 tab
- [ ] Cô lập phiên độc lập theo từng Tab (`sessionStorage` + Bearer)
- [ ] Toàn bộ 5 lỗi lệch FE ↔ BE được vá và kiểm chứng
- [ ] Toàn bộ `pytest` pass (`46+ passed`), `0` lỗi Console/HTTP trên trình duyệt
- [ ] Giữ nguyên 100% tiếng Việt có dấu và bố cục cố định (`Zero Layout Shift`)

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Người dùng đang quen mở tab thứ 2 tự đăng nhập sẵn bằng cookie | Thấp | Thấp | Chủ động tách phiên theo tab bằng `sessionStorage` để giải quyết triệt để lỗi đè tài khoản; `F5` cùng tab vẫn giữ phiên mượt mà |
| Ảnh biểu đồ tải bằng `Blob` gây rò bộ nhớ URL | Thấp | Thấp | Lưu `lastChartObjectUrl` và gọi `URL.revokeObjectURL()` trước mỗi lần gán ảnh mới và khi đăng xuất |
| Test cũ `test_f03_rag.py` / `test_auth_rbac.py` bị ảnh hưởng bởi schema mới | Thấp | Trung bình | Giữ nguyên định dạng response của `/api/rag/hoi` và vẫn set cookie `ck02_session` song song với `access_token` |
