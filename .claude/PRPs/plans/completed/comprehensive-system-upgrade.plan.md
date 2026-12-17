# Plan: Nâng cấp Toàn diện Hệ thống Quản lý & Hỗ trợ Đồ án Tốt nghiệp (Logic, Backend, AI/Ollama, Frontend, Bảo mật)

## Summary
Bản đánh giá toàn diện hệ thống hiện tại (trên nhánh `feat/auth-login-rbac`, commit `f7dbe61`, 22/22 test pass) chỉ ra hệ thống đã vững ở lõi F01–F06 và Auth/RBAC nhưng còn 4 nhóm điểm nghẽn lớn: (1) vòng đời nghiệp vụ bị đứt đoạn (chưa có nộp bài mốc `M1–M5`, duyệt gia hạn chưa thực sự nới hạn khi quét nhắc mốc, thiếu hủy đề tài trước M2 & kiểm tra điều kiện ra hội đồng, còn race condition ở cổng xác nhận Agent); (2) `app/main.py` nguyên khối 574 dòng, `matplotlib.pyplot` không thread-safe, thiếu phân trang/xuất CSV/đổi mật khẩu/rate-limit login; (3) AI/Ollama mới dùng ở mức sinh câu trả lời RAG, Agent vẫn chỉ chạy Regex chưa tận dụng khả năng hiểu ý định/tóm tắt của `academic-advisor:latest` / `llama3.2:latest`, RAG đôi lúc thiếu trích dẫn trong thân câu trả lời; (4) Frontend còn dùng `alert()`, thiếu loading state khi gọi Ollama, thiếu Master-Detail thực cho hàng đợi gia hạn, thiếu hội thoại RAG/Agent và thiếu timeline 5 mốc cho sinh viên. Kế hoạch này đóng gói lộ trình nâng cấp 4 tầng (14 tác vụ độc lập, tự chứa hoàn chỉnh) nhằm đưa hệ thống lên chuẩn sản phẩm thực tế mà không phá vỡ bất kỳ KPI hay test hiện có nào.

## User Story
As a sinh viên, giảng viên hướng dẫn, thư ký khoa, hoặc chủ tịch hội đồng,
I want toàn bộ vòng đời đồ án (đăng ký → nộp mốc kèm kiểm định `.docx` → gia hạn thực tế → điều kiện ra hội đồng) vận hành khép kín, backend chịu tải an toàn, trợ lý AI tận dụng tốt Ollama cục bộ nhưng vẫn an toàn tuyệt đối, và giao diện mượt mà không còn `alert()` hay màn hình đơ,
So that hệ thống vận hành được trong một học kỳ thực tế với độ tin cậy cao, dễ bảo trì và trải nghiệm người dùng chuyên nghiệp.

## Problem → Solution
- **Nghiệp vụ bị đứt mạch** (chỉ kiểm tra `.docx` rồi bỏ, duyệt gia hạn không nới hạn nhắc mốc, chưa có hủy đề tài trước M2 & xét điều kiện bảo vệ) → **Khép kín vòng đời theo đúng `[Điều 1]`–`[Điều 10]`** trong `data/quy_dinh_do_an.md`, khóa nguyên tử cả cổng xác nhận Agent.
- **Backend nguyên khối & nguy cơ đồng thời** (`main.py` 574 dòng, `pyplot` dùng global state, chưa có rate-limit login / đổi mật khẩu / index CSDL / phân trang / xuất CSV) → **Tách `app/routers/*` + `app/schemas.py`**, chuyển biểu đồ sang `Figure` + `FigureCanvasAgg` (đồng bộ màu Crimson/Slate), bổ sung bảo mật phiên & truy vấn có phân trang.
- **AI/Ollama khai thác chưa tới tầm** (Agent 100% Regex, RAG đôi khi bỏ sót `[Điều X, Khoản Y]` khi `academic-advisor:latest` trả lời ngắn, chưa cache embedding) → **Hybrid Ollama Intent + Read-Summary trong Agent** (giữ tường lửa chống tiêm chỉ thị & cổng xác nhận ghi 100% bằng mã), hậu kiểm trích dẫn RAG, cache embedding theo SHA-256 và hiển thị model telemetry.
- **UI/UX thiếu hoàn thiện ở tương tác thực** (`alert()`, thiếu spinner khi đợi Ollama, chưa có modal nhập lý do từ chối, bảng thiếu lọc/phân trang, hàng đợi gia hạn chưa có Master-Detail, chưa có timeline 5 mốc) → **Toast + Confirm Modal + Loading State**, **Master-Detail Gia hạn**, **Timeline `M1–M5` & Nộp bài**, **Chat Thread RAG/Agent** có xem nguyên văn trích dẫn, **Đổi mật khẩu** và script khởi động 1 lệnh `Ollama + Uvicorn`.

## Metadata
- **Complexity**: XL (khuyến nghị triển khai tuần tự theo 4 Giai đoạn A → B → C → D, mỗi giai đoạn đều xanh `pytest` & `danh_gia_kpi.py`)
- **Source PRD**: N/A (Đánh giá toàn diện từ mã nguồn thực tế & `data/quy_dinh_do_an.md`)
- **PRD Phase**: Standalone — 4 Phases (A: Logic & DB, B: Backend & Security, C: AI & Ollama, D: Frontend UX & Ops)
- **Estimated Files**: ~26 files (11 CREATE, 15 UPDATE)

---

## Đánh giá Hiện trạng Hệ thống (Audit Scorecard)

| Hạng mục | Điểm hiện tại | Điểm mạnh đã có | Điểm yếu / Rủi ro phát hiện trong mã nguồn |
|---|---:|---|---|
| **1. Logic Nghiệp vụ** | **7.0 / 10** | Khóa nguyên tử `BEGIN IMMEDIATE` + Trigger cho hạn mức GVHD (`0/50` race condition); nhắc mốc idempotent `UNIQUE`; kiểm tra `.docx` read-only giữ nguyên SHA-256. | ① Chưa có API/UI nộp bài mốc `M1–M5` & lưu kết quả kiểm định `.docx`; ② `chay_nhac_moc()` (`app/nhac_moc.py:51-77`) **bỏ qua đơn gia hạn đã duyệt** nên SV vẫn bị báo trễ; ③ Hardcode `dot = '2026-HK2'` (`app/nhac_moc.py:39`, `app/db.py:396`); ④ Thiếu hủy đề tài trước M2 (`[Điều 1, Khoản 3]`) & xét điều kiện ra hội đồng (`[Điều 8, Khoản 1]`); ⑤ `xac_nhan_de_xuat()` (`app/agent.py:269-357`) có cửa sổ race condition 2 connection; ⑥ `dashboard.js:24,36` gán nhầm `[Điều 2]`/`[Điều 3]`; ⑦ Chưa chặn SV gửi trùng nhiều đơn gia hạn `cho_duyet` cùng mốc. |
| **2. Backend & CSDL** | **7.5 / 10** | 100% SQL parameterized `?`, SQLite WAL + FK + CHECK; Auth `scrypt` + `HttpOnly` cookie + thu hồi phiên thật; 4 vai trò RBAC chặt chẽ. | ① `app/main.py` nguyên khối 574 dòng khó mở rộng; ② `app/thong_ke.py:124-125` dùng `matplotlib.pyplot` (không thread-safe dưới FastAPI threadpool) và màu xanh `#1d4ed8` lệch palette Crimson `#82141A`; ③ Thiếu đổi mật khẩu, khóa/mở khóa tài khoản, rate-limit brute-force login, dọn phiên hết hạn; ④ Thiếu phân trang & tìm kiếm phía server cho `/api/de-tai`, `/api/nhat-ky`; ⑤ Thiếu xuất CSV báo cáo tiến độ; ⑥ Thiếu index trên `de_tai(ma_gv, trang_thai)`, `nop_bai(ma_de_tai)`, `hang_doi_gia_han(ma_sv, ma_moc, trang_thai)`. |
| **3. AI & Ollama** | **6.5 / 10** | Tự nhận diện `D:\Ollama\models` (`academic-advisor:latest`, `llama3.2:latest`), đã tách riêng `co_ollama()` và `co_ollama_nhung()`; fallback offline 100% xanh CI; 100% Recall@3 RAG & 10/10 phát hiện trùng. | ① `app/agent.py:79-125` hoàn toàn chỉ dùng Regex, không tận dụng Ollama cho hiểu câu hỏi tự nhiên hay tóm tắt kết quả đọc; ② `app/rag.py:252` không hậu kiểm trích dẫn nên `academic-advisor:latest` hay trả lời ngắn thiếu `[Điều X, Khoản Y]` trong câu; ③ Chưa cache vector embedding khi người dùng kéo `bge-m3` (gọi lại `/api/embed` trên 200 đề tài mỗi request); ④ `/api/suc-khoe` chưa trả tên model đang chạy (`mo_hinh_sinh`, `co_nhung`); ⑤ Thiếu 2 công cụ đọc hữu ích cho Agent (`goi_y_gvhd_con_cho`, `kiem_tra_dieu_kien_bao_ve`). |
| **4. Frontend & UX** | **7.5 / 10** | App Shell Enterprise sạch sẽ (Header 64px, Sidebar 2 nhóm thu gọn, `Ctrl+K`, Notification Drawer, Login Canvas SVG 26 đường nối, tách rõ 4 vai trò). | ① Còn 3 chỗ gọi `alert()` thô (`topics.js:116,143`, `extensionsAgent.js:46,74,119`); ② Không có modal nhập lý do khi từ chối đề tài/gia hạn (hardcode `"Duyệt từ giao diện"`); ③ Thiếu loading spinner & khóa nút khi gọi Ollama (1–5s); ④ Hàng đợi gia hạn chưa có Master-Detail thực dù tiêu đề có ghi (`rbac.js:88`); ⑤ Chưa có timeline `M1–M5` + nút nộp mốc cho SV; ⑥ RAG & Agent chưa có luồng hội thoại (chat thread) & popup xem điều khoản; ⑦ Bảng đề tài/nhật ký thiếu thanh tìm kiếm + lọc trạng thái + phân trang; ⑧ Chưa có form Đổi mật khẩu trên UI. |
| **5. Kiểm thử & Vận hành** | **8.0 / 10** | 22/22 `pytest` xanh hoàn toàn ở chế độ offline, 7/7 KPI đạt 100%, test concurrency 50 luồng. | ① Chưa có test race condition cho `xac_nhan_de_xuat`, test gia hạn cộng vào hạn nhắc mốc, test nộp mốc & điều kiện bảo vệ, test rate-limit login & đổi mật khẩu; ② Thiếu script `scripts/chay_he_thong.ps1` khởi động đồng bộ `D:\Ollama\app\ollama.exe serve` + `uvicorn` bằng 1 lệnh. |

---

## UX Design

### Before
```
┌─────────────────────────────────────────────────────────────────────────┐
│ SV kiểm tra .docx -> kết quả hiện 1 lần rồi mất, KHÔNG nộp bài mốc được│
│ Duyệt gia hạn -> bấm nút ngay trên dòng bảng, không nhập lý do,        │
│   quét nhắc mốc vẫn báo SV nộp trễ vì không cộng ngày gia hạn!         │
│ Hỏi RAG / Agent -> 1 ô kết quả đơn, bấm xong đơ 2-3s không spinner,    │
│   lỗi bật alert() trình duyệt; Agent chỉ hiểu đúng từ khóa cứng        │
└─────────────────────────────────────────────────────────────────────────┘
```

### After
```
┌─────────────────────────────────────────────────────────────────────────┐
│ Header: [Search Ctrl+K] [Bell Drawer] [Avatar -> Đổi MK / Đăng xuất]    │
│ Sider footer: FastAPI UP | Ollama: academic-advisor (chat)              │
├─────────────────────────────────────────────────────────────────────────┤
│ SV Tab Tiến độ & Nộp mốc:                                               │
│  [M1 Đã nộp]──[M2 Đã nộp]──[M3 Gia hạn +3d -> 13/05]──[M4 Nộp .docx]    │
│  Badge: "Chưa đủ điều kiện bảo vệ (còn M4)"  |  Nút "Hủy đề tài (<M2)"  │
├─────────────────────────────────────────────────────────────────────────┤
│ Thư ký Tab Gia hạn (Master-Detail) & Dashboard:                         │
│  Cột trái: Danh sách đơn chờ duyệt  │  Cột phải: Lý do + Ô ghi chú +    │
│                                     │  [Duyệt (cộng hạn)] [Từ chối]     │
│  Dashboard: Biểu đồ Crimson/Slate + nút [Xuất báo cáo CSV]              │
├─────────────────────────────────────────────────────────────────────────┤
│ RAG & Agent: Luồng chat lịch sử + Spinner "Đang hỏi Ollama..." +        │
│   Click pill [Điều 3, Khoản 1] mở trích đoạn quy chế gốc + Toast mượt   │
└─────────────────────────────────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Thông báo lỗi / thành công | `alert(e.message)` chặn trình duyệt | Toast góc phải tự ẩn sau 4s + màu theo mức độ | Không còn bất kỳ `alert()`/`confirm()` nào |
| Từ chối đề tài / gia hạn / hủy AI | Bấm 1 phát chạy ngay, ghi chú cứng | Confirm Modal có ô nhập lý do (`ghi_chu`) | Bắt buộc minh bạch theo `[Điều 10, Khoản 1]` |
| Nộp bài mốc `M2–M5` | Không tồn tại | Upload/chọn `.docx` -> tự kiểm định SHA-256 -> lưu `nop_bai` + hiển thị Timeline | Tệp gốc không bị sửa đổi (`[Điều 6, Khoản 5]`) |
| Duyệt gia hạn `+k ngày` | Chỉ đổi `trang_thai='da_duyet'` | Tự động nới hạn mốc hiệu lực `+k ngày` trong `nop_bai` & `chay_nhac_moc` | Gửi nhắc mốc sau khi duyệt không báo trễ nhầm |
| Gọi RAG / Trợ lý AI (Ollama) | Nút không khóa, 1 hộp kết quả tĩnh | Spinner + khóa nút submit + Chat Thread lưu trong phiên + click trích dẫn | Tự nhận `academic-advisor:latest` / `offline` |
| Bảng Đề tài & Nhật ký | Tải 100 dòng tĩnh, chỉ lọc ngành | Tìm kiếm `q`, lọc `trang_thai`/`hanh_dong`, phân trang `Trước / Sau`, nút Xuất CSV | Giảm tải DOM và đáp ứng dữ liệu lớn |
| Đổi mật khẩu & Quản trị TK | Không có | Modal Đổi mật khẩu trong User Dropdown; Thư ký có bảng Khóa/Mở tài khoản | Chống brute-force 5 lần sai / 5 phút (`429`) |

---

## Mandatory Reading

Files that MUST be read before implementing:

| Priority | File | Lines | Why |
|---|---|---|---|
| P0 (critical) | `app/db.py` | 1-160, 328-516 | Lược đồ SQLite, `LoiNghiepVu`, mẫu giao dịch `BEGIN IMMEDIATE` & `ghi_nhat_ky` |
| P0 (critical) | `app/main.py` | 1-574 | Toàn bộ route, schema Pydantic, middleware & exception handler cần tách giữ nguyên URL |
| P0 (critical) | `app/auth.py` | 1-189 | Cơ chế `scrypt`, cookie `HttpOnly`, `nguoi_dung_hien_tai`, `yeu_cau_vai_tro` |
| P0 (critical) | `app/nhac_moc.py` | 1-221 | Logic `chay_nhac_moc`, `tao_yeu_cau_gia_han`, `duyet_yeu_cau_gia_han` cần nối hạn gia hạn |
| P0 (critical) | `app/agent.py` | 1-357 | Lớp chặn tiêm chỉ thị, cổng xác nhận `xac_nhan_de_xuat` cần khóa nguyên tử & Hybrid LLM |
| P1 (important) | `app/llm.py` | 1-70 | Tách `co_ollama()` / `co_ollama_nhung()`, nơi thêm telemetry & cache embedding |
| P1 (important) | `app/rag.py` | 146-271 | Luồng BM25 + Ollama chat, nơi bổ sung hậu kiểm trích dẫn `[Điều X, Khoản Y]` |
| P1 (important) | `app/thong_ke.py` | 1-198 | Nơi chuyển `pyplot` sang `Figure`/`FigureCanvasAgg` và thêm xuất CSV |
| P1 (important) | `data/quy_dinh_do_an.md` | 1-51 | Nguồn chân lý cho số Điều/Khoản (`[Điều 1]`–`[Điều 10]`) |
| P2 (reference) | `web/js/api.js`, `web/js/rbac.js` | all | Store, `apiFetch`, `statusTag`, ma trận RBAC phía client |
| P2 (reference) | `web/js/views/topics.js`, `extensionsAgent.js`, `docxRag.js` | all | Mẫu Master-Detail Inbox & cách gọi API hiện tại |
| P2 (reference) | `tests/conftest.py`, `tests/test_auth_rbac.py` | all | Mẫu kiểm thử cô lập `LLM_MODE=offline` & `dang_nhap_client` |

## External Documentation

No external research needed — feature uses established internal patterns (FastAPI `APIRouter`, SQLite `BEGIN IMMEDIATE`, `matplotlib.figure.Figure` + `FigureCanvasAgg`, Ollama `/api/chat` & `/api/tags`, Vanilla ES6 Modules).

---

## Patterns to Mirror

### NAMING_CONVENTION
```python
# SOURCE: app/db.py:328-343 & app/main.py:160-188
# Tiếng Việt không dấu snake_case cho hàm, biến, bảng CSDL, cột, mã lỗi UPPER_SNAKE_CASE.
# Schema Pydantic dùng PascalCase kết thúc bằng In / Out.
def dang_ky_de_tai_nguyen_tu(ten_de_tai: str, ..., db_path: str | None = None) -> dict:
class DangKyDeTaiIn(BaseModel):
```

### ERROR_HANDLING
```python
# SOURCE: app/db.py:151-159 & app/main.py:49-54
class LoiNghiepVu(Exception):
    def __init__(self, status_code: int, ma_loi: str, thong_bao: str, chi_tiet: dict | None = None):
        super().__init__(thong_bao)
        self.status_code = status_code
        self.ma_loi = ma_loi
        self.thong_bao = thong_bao
        self.chi_tiet = chi_tiet or {}

@app.exception_handler(db.LoiNghiepVu)
def _xu_ly_loi_nghiep_vu(_request: Request, exc: db.LoiNghiepVu):
    return JSONResponse(
        status_code=exc.status_code,
        content={"ma_loi": exc.ma_loi, "thong_bao": exc.thong_bao, "chi_tiet": exc.chi_tiet},
    )
```

### LOGGING_PATTERN
```python
# SOURCE: app/db.py:504-510
# Mọi thao tác làm thay đổi trạng thái hoặc bị chặn an toàn đều ghi bảng nhat_ky_he_thong trong cùng transaction conn.
ghi_nhat_ky(
    nguoi_duyet,
    "duyet_de_tai",
    ma_dt,
    {"chap_nhan": chap_nhan, "trang_thai_moi": trang_thai_moi, "ghi_chu": ghi_chu},
    conn=conn,
)
```

### REPOSITORY_PATTERN
```python
# SOURCE: app/db.py:350-386
# Mọi cập nhật cạnh tranh (slot GVHD, xác nhận AI, duyệt gia hạn) dùng autocommit=True + BEGIN IMMEDIATE + retry khi sqlite locked.
for lan in range(30):
    conn = _mo_ket_noi(db_path, autocommit=True)
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            cur = conn.execute("UPDATE ... WHERE ... AND trang_thai = 'cho_xac_nhan'", (...))
            if cur.rowcount != 1:
                raise LoiNghiepVu(409, "DA_XU_LY", "...")
            conn.execute("COMMIT")
            return ...
        except Exception:
            conn.execute("ROLLBACK")
            raise
```

### AUTH_RBAC_PATTERN
```python
# SOURCE: app/main.py:296-309
@router.post("/api/de-tai/{ma_de_tai}/duyet")
def api_duyet_de_tai(
    ma_de_tai: str,
    body: DuyetDeTaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    ...
```

### TEST_STRUCTURE
```python
# SOURCE: tests/conftest.py:19-24 & tests/test_auth_rbac.py:44-53
def dang_nhap_client(client: TestClient, ten_dang_nhap: str, mat_khau: str = "ck02@2026") -> dict[str, str]:
    r = client.post("/api/auth/login", json={"ten_dang_nhap": ten_dang_nhap, "mat_khau": mat_khau})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
```

---

## Files to Change

| File | Action | Justification |
|---|---|---|
| `app/config.py` | UPDATE | Thêm `DOT_HIEN_TAI`, `LOGIN_MAX_FAILS`, `LOGIN_WINDOW_SECONDS`, `EMBED_CACHE_MAX` |
| `app/db.py` | UPDATE | Thêm cột kiểm định `.docx` & `han_nop_hieu_luc` (migration tự động an toàn cho DB cũ), thêm 5 index SQLite, thêm `huy_de_tai_truoc_m2()`, `nop_bai_moc()`, `kiem_tra_dieu_kien_bao_ve()` |
| `app/nhac_moc.py` | UPDATE | Nối đơn gia hạn `da_duyet` vào hạn nộp hiệu lực khi `chay_nhac_moc()`, chặn gửi trùng đơn `cho_duyet` cùng `(ma_sv, ma_moc)`, thay hardcode `'2026-HK2'` bằng `config.DOT_HIEN_TAI` |
| `app/agent.py` | UPDATE | Khóa nguyên tử `BEGIN IMMEDIATE` trong `xac_nhan_de_xuat()`; bổ sung Hybrid Ollama Intent + 2 công cụ đọc mới (`goi_y_gvhd_con_cho`, `kiem_tra_dieu_kien_bao_ve`) + tóm tắt tự nhiên bằng Ollama (vẫn giữ cứng tường lửa & cổng ghi bằng mã) |
| `app/llm.py` | UPDATE | Thêm `thong_tin_llm()` (telemetry model/nhúng) và cache vector embedding theo `(model, sha256)` |
| `app/rag.py` | UPDATE | Hậu kiểm trích dẫn `[Điều X, Khoản Y]` sau khi Ollama trả lời và chuẩn hóa câu từ chối ngoài phạm vi |
| `app/auth.py` | UPDATE | Thêm `doi_mat_khau()`, `cap_nhat_trang_thai_tai_khoan()`, `lay_danh_sach_tai_khoan()`, rate-limit đăng nhập (`429`), và `don_phien_het_han()` |
| `app/thong_ke.py` | UPDATE | Chuyển `matplotlib` sang `Figure` + `FigureCanvasAgg` (thread-safe), đồng bộ màu Crimson/Slate, thêm `xuat_bao_cao_csv()` |
| `app/schemas.py` | CREATE | Tách toàn bộ Pydantic request/response models ra khỏi `app/main.py` |
| `app/routers/__init__.py` | CREATE | Package router cho FastAPI |
| `app/routers/auth_router.py` | CREATE | `/api/suc-khoe`, `/api/auth/*`, `/api/admin/tai-khoan*` |
| `app/routers/topics_router.py` | CREATE | `/api/giang-vien`, `/api/de-tai*` (kèm phân trang, tìm kiếm `q`, duyệt & hủy trước M2) |
| `app/routers/docx_router.py` | CREATE | `/api/bao-cao/*` |
| `app/routers/rag_router.py` | CREATE | `/api/rag/hoi` |
| `app/routers/milestones_router.py` | CREATE | `/api/moc-tien-do`, `/api/nop-bai*`, `/api/bao-ve/dieu-kien`, `/api/nhac-moc/*`, `/api/gia-han*` |
| `app/routers/stats_router.py` | CREATE | `/api/thong-ke/*` (gồm `/api/thong-ke/xuat-csv`) |
| `app/routers/agent_router.py` | CREATE | `/api/agent/*`, `/api/nhat-ky` (kèm lọc & phân trang) |
| `app/main.py` | UPDATE | Rút gọn còn app factory, lifespan, middleware, exception handler, `include_router(...)`, static mount |
| `web/js/ui.js` | CREATE | Hệ thống Toast, Confirm Modal có ô nhập lý do, Loading Button helper, Regulation Citation Modal |
| `web/js/views/dashboard.js` | UPDATE | Sửa trích dẫn `[Điều 3]`/`[Điều 2]`, thêm nút Xuất CSV |
| `web/js/views/topics.js` | UPDATE | Bỏ `alert()`, dùng Confirm Modal nhập lý do từ chối, thêm lọc/tìm kiếm/phân trang bảng đề tài, nút Hủy đề tài trước M2 cho SV |
| `web/js/views/docxRag.js` | UPDATE | Dropzone kéo-thả `.docx`, nút "Kiểm định & Nộp mốc", Chat Thread RAG có spinner & click xem trích dẫn |
| `web/js/views/extensionsAgent.js` | UPDATE | Bỏ `alert()`, Master-Detail thực cho Hàng đợi Gia hạn, Timeline 5 mốc `M1–M5` + huy hiệu Điều kiện bảo vệ, Chat Thread Agent có spinner, bộ lọc & phân trang Nhật ký |
| `web/js/views/overlays.js` | UPDATE | Thêm Modal Đổi mật khẩu trong User Dropdown & Modal Quản lý khóa/mở tài khoản cho Thư ký |
| `web/index.html`, `web/app.js`, `web/styles/components.css` | UPDATE | Gắn DOM & CSS cho Toast, Confirm Modal, Chat Thread, Timeline 5 mốc, Master-Detail Gia hạn, hiển thị tên model Ollama ở đáy Sidebar |
| `scripts/chay_he_thong.ps1` | CREATE | Script PowerShell 1 lệnh khởi động `D:\Ollama\app\ollama.exe serve` (nếu chưa chạy) + `uvicorn` |
| `tests/test_nang_cap_nghiep_vu.py` | CREATE | Test nộp bài mốc kèm `.docx`, gia hạn cộng vào hạn nhắc mốc, hủy đề tài trước M2, điều kiện bảo vệ, race condition cổng xác nhận Agent |
| `tests/test_bao_mat_va_hieu_nang.py` | CREATE | Test đổi mật khẩu, khóa/mở tài khoản, rate-limit brute-force `429`, phân trang, xuất CSV, thread-safety biểu đồ, hậu kiểm RAG & Hybrid Agent |

## NOT Building
- **Không** chuyển sang React/Vite/Node.js (giữ nguyên thuần ES6 + FastAPI 1 lệnh chạy, zero `node_modules`).
- **Không** tích hợp gửi email/SMS thật ra ngoài mạng hay SSO thật của trường (chỉ giữ `AUTH_MODE=header` sẵn sàng).
- **Không** cho AI chấm điểm, xếp loại đồ án, kết luận đạo văn hoặc tự ghi CSDL bỏ qua cổng xác nhận (`[Điều 7]`).
- **Không** sửa đổi nội dung tệp `.docx` gốc của sinh viên (`[Điều 6, Khoản 5]`).

---

## Step-by-Step Tasks

### PHASE A — Business Logic & Data Integrity

#### Task 1: Cấu hình đợt hiện tại & Nâng cấp lược đồ SQLite + Migration an toàn
- **ACTION**: Cập nhật `app/config.py` và `app/db.py`.
- **IMPLEMENT**:
  - `app/config.py`: thêm `DOT_HIEN_TAI = os.getenv("DOT_HIEN_TAI", "2026-HK2")`, `LOGIN_MAX_FAILS = int(os.getenv("LOGIN_MAX_FAILS", "5"))`, `LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))`.
  - `app/db.py`:
    - Thêm các cột mở rộng cho bảng `nop_bai` (dùng helper `_dam_bao_cot(conn, table, col, ddl)` để không làm hỏng tệp `out/app.db` đã tồn tại): `ten_tep TEXT NOT NULL DEFAULT ''`, `sha256_tep TEXT NOT NULL DEFAULT ''`, `dat_chuan_docx INTEGER NOT NULL DEFAULT 0`, `tong_loi_docx INTEGER NOT NULL DEFAULT 0`, `han_nop_hieu_luc TEXT NOT NULL DEFAULT ''`.
    - Thêm 5 index SQLite trong `LUOC_DO_SQL`: `idx_de_tai_gv_tt ON de_tai(ma_gv, trang_thai)`, `idx_nop_bai_dt ON nop_bai(ma_de_tai)`, `idx_gia_han_sv_moc_tt ON hang_doi_gia_han(ma_sv, ma_moc, trang_thai)`, `idx_phien_tk ON phien_dang_nhap(tai_khoan_id)`, `idx_nhat_ky_tg ON nhat_ky_he_thong(thoi_gian DESC)`.
    - Thay `'2026-HK2'` cứng trong `dang_ky_de_tai_nguyen_tu()` bằng `config.DOT_HIEN_TAI`.
- **MIRROR**: `app/db.py:20-148` (`LUOC_DO_SQL` và `khoi_tao_csdl`).
- **IMPORTS**: `from . import config` (đã có).
- **GOTCHA**: SQLite không hỗ trợ `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`; phải đọc `PRAGMA table_info(nop_bai)` trước khi chạy `ALTER TABLE`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f01_dang_ky_va_trung.py tests/test_f05_thong_ke.py -q`

#### Task 2: Nối kết quả duyệt gia hạn vào hạn nộp & Chống gửi trùng đơn gia hạn
- **ACTION**: Cập nhật `app/nhac_moc.py`.
- **IMPLEMENT**:
  - Trong `tao_yeu_cau_gia_han()`: kiểm tra trước xem đã có đơn `trang_thai = 'cho_duyet'` cho `(ma_sv, ma_moc)` chưa → nếu có, `raise db.LoiNghiepVu(409, "GIA_HAN_DANG_CHO", ...)`.
  - Trong `duyet_yeu_cau_gia_han()`: bọc toàn bộ kiểm tra & cập nhật trong `BEGIN IMMEDIATE`; khi `chap_nhan=True`, tính `han_moi = han_nop_hien_tai + timedelta(days=so_ngay_xin)` và cập nhật `nop_bai.han_nop_hieu_luc = han_moi` (và nếu `nop_bai.trang_thai == 'nop_tre'` mà `han_moi >= ngay_hom_nay`, chuyển lại `'chua_nop'`).
  - Trong `chay_nhac_moc()`: thay `AND dt.dot = '2026-HK2'` bằng tham số `?` (`config.DOT_HIEN_TAI`); ưu tiên lấy `COALESCE(NULLIF(nb.han_nop_hieu_luc, ''), m.han_nop)` làm hạn nộp tính `chenh_lech`.
- **MIRROR**: `REPOSITORY_PATTERN` (`app/db.py:350-386`) & `app/nhac_moc.py:29-112`.
- **IMPORTS**: `from datetime import date, datetime, timedelta, timezone`, `from . import config, db`.
- **GOTCHA**: Không làm lệch số lượng `lần 1=73` trong `scripts/danh_gia_kpi.py` (dữ liệu mẫu ban đầu không có đơn gia hạn `da_duyet` nên `han_nop_hieu_luc` mặc định rỗng `''` và fallback về `m.han_nop`).
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f04_nhac_moc_gia_han.py -q`

#### Task 3: Khép kín vòng đời ĐATN — Nộp bài mốc kèm `.docx`, Điều kiện bảo vệ, Hủy đề tài trước M2
- **ACTION**: Thêm 3 hàm nghiệp vụ trong `app/db.py` (hoặc `app/nhac_moc.py` cho nộp bài/bảo vệ).
- **IMPLEMENT**:
  - `nop_bai_moc(ma_sv, ma_moc, raw_bytes, ten_tep, ghi_chu, db_path)`:
    1. Tìm đề tài `da_duyet` của `ma_sv`.
    2. Nếu có `raw_bytes`, gọi `kiem_tra_docx.kiem_tra_bao_cao_bytes(raw_bytes, ten_tep)` (chỉ đọc `BytesIO`, tuyệt đối không sửa tệp).
    3. So sánh ngày hiện tại với `han_nop_hieu_luc` (hoặc `moc_tien_do.han_nop`) → ghi `trang_thai = 'da_nop'` (hoặc `'nop_tre'` nếu quá hạn), lưu `ten_tep`, `sha256_tep`, `dat_chuan_docx`, `tong_loi_docx`, `ngay_nop` vào `nop_bai` + `ghi_nhat_ky`.
  - `kiem_tra_dieu_kien_bao_ve(ma_sv, db_path)` theo `[Điều 8, Khoản 1]`:
    - Kiểm tra đủ `M1..M4` có `trang_thai != 'chua_nop'`, và kiểm tra bản thảo (`M4` hoặc mốc nộp gần nhất có `.docx`) đạt `dat_chuan_docx == 1`. Trả về `{"du_dieu_kien": bool, "chi_tiet_moc": [...], "ly_do_thieu": [...]}`.
  - `huy_de_tai_truoc_m2(ma_de_tai, nguoi_thuc_hien, ly_do, ma_sv_kiem_tra, db_path)` theo `[Điều 1, Khoản 3]`:
    - Trong `BEGIN IMMEDIATE`: kiểm tra quyền sở hữu (`ma_sv_kiem_tra` nếu là SV), kiểm tra mốc `M2` chưa ở trạng thái `da_nop` (và trước hạn M2 đối với SV; Thư ký khoa có quyền hủy mọi lúc), đổi `de_tai.trang_thai = 'tu_choi'`, giảm `giang_vien.so_sv_hien_tai = MAX(0, so_sv_hien_tai - 1)`, xóa/cập nhật `nop_bai`, ghi `nhat_ky_he_thong`.
- **MIRROR**: `duyet_de_tai_trong_kho` (`app/db.py:467-516`).
- **GOTCHA**: Trigger `trg_chan_vuot_han_muc_gv` chỉ chạy trên `INSERT`, nhưng giảm `so_sv_hien_tai` khi hủy phải nằm trong cùng `BEGIN IMMEDIATE` với `UPDATE de_tai SET trang_thai = 'tu_choi' WHERE trang_thai IN ('da_duyet','cho_duyet')` và kiểm `cur.rowcount == 1` để tránh giảm 2 lần!
- **VALIDATE**: Unit test mới trong `tests/test_nang_cap_nghiep_vu.py`.

#### Task 4: Khóa nguyên tử Cổng xác nhận Agent M8 (`app/agent.py`)
- **ACTION**: Sửa `xac_nhan_de_xuat()` trong `app/agent.py:262-357`.
- **IMPLEMENT**:
  - Mở rộng `CHECK (trang_thai IN ('cho_xac_nhan', 'dang_xu_ly', 'da_thuc_thi', 'da_huy'))` (hoặc giữ `BEGIN IMMEDIATE` thực hiện atomic claim `UPDATE de_xuat_ghi_ai SET trang_thai = 'da_thuc_thi', nguoi_xu_ly = ?, ngay_xu_ly = ? WHERE ma_xac_nhan = ? AND trang_thai = 'cho_xac_nhan'` TRƯỚC khi chạy lệnh ghi; nếu lệnh ghi ném `LoiNghiepVu`, khôi phục `trang_thai = 'cho_xac_nhan'` trong khối `except`).
  - Bảo đảm khi 10 luồng gọi `POST /api/agent/xac-nhan/{ma}` đồng thời, CHỈ ĐÚNG 1 luồng trả `200`, 9 luồng còn lại trả `409 DE_XUAT_DA_XU_LY`.
- **MIRROR**: `REPOSITORY_PATTERN` (`app/db.py:350-386`).
- **GOTCHA**: Vì `tao_yeu_cau_gia_han` mở connection riêng, thực hiện atomic claim + `COMMIT` trước, gọi hàm nghiệp vụ, rồi cập nhật `ket_qua_json` (nếu hàm nghiệp vụ lỗi thì rollback trạng thái về `cho_xac_nhan`). Không giữ khóa SQLite xuyên suốt lúc gọi hàm khác gây deadlock.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f06_agent_m8.py -q`

---

### PHASE B — Backend Architecture, Security & Performance

#### Task 5: Tách `app/main.py` thành `app/schemas.py` + `app/routers/*`
- **ACTION**: Tạo `app/schemas.py` và 7 file trong `app/routers/` (`auth_router.py`, `topics_router.py`, `docx_router.py`, `rag_router.py`, `milestones_router.py`, `stats_router.py`, `agent_router.py`), rút gọn `app/main.py` xuống < 90 dòng.
- **IMPLEMENT**:
  - Giữ **100% nguyên vẹn** mọi đường dẫn `/api/*`, status code và cấu trúc JSON hiện có.
  - Bổ sung trên `GET /api/de-tai` và `GET /api/nhat-ky`: tham số `q: str | None = None`, `hanh_dong: str | None = None`, `page: int = 1`, `page_size: int | None = None` (khi `page_size` không truyền, giữ tương thích `limit` cũ; luôn trả kèm `tong_so` trong JSON).
- **MIRROR**: `app/main.py:61-566`.
- **GOTCHA**: Không được phá vỡ import `from app.main import app` đang dùng trong toàn bộ `tests/test_*.py`!
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest -v` (toàn bộ 22 test cũ phải xanh 100%).

#### Task 6: Nâng cấp Bảo mật Auth — Đổi mật khẩu, Quản lý khóa TK, Rate-Limit Login, Dọn phiên
- **ACTION**: Cập nhật `app/auth.py` và `app/routers/auth_router.py`.
- **IMPLEMENT**:
  - Rate-limit bộ nhớ trượt theo `(client_ip, ten_dang_nhap_lower)`: quá `config.LOGIN_MAX_FAILS` lần sai trong `config.LOGIN_WINDOW_SECONDS` → `raise db.LoiNghiepVu(429, "QUA_NHIEU_LAN_THU", ...)` (tự reset khi đăng nhập thành công; có helper `xoa_bo_dem_rate_limit()` cho test).
  - `POST /api/auth/change-password`: yêu cầu đăng nhập, kiểm tra `mat_khau_cu`, validate `len(mat_khau_moi) >= 8`, băm `scrypt`, cập nhật `tai_khoan`, thu hồi các phiên khác của cùng `tai_khoan_id` và ghi nhật ký `doi_mat_khau`.
  - `GET /api/admin/tai-khoan` và `POST /api/admin/tai-khoan/{ten_dang_nhap}/trang-thai` (chỉ `thu_ky_khoa`): khóa/mở tài khoản; khi khóa lập tức đặt `phien_dang_nhap.da_thu_hoi = 1` cho mọi phiên đang mở của tài khoản đó.
  - `don_phien_het_han()`: xóa bản ghi đã hết hạn > 7 ngày khi khởi động lifespan.
- **MIRROR**: `app/auth.py:45-98`.
- **GOTCHA**: Không tự khóa chính tài khoản `thu_ky_khoa` đang thao tác (`400 KHONG_THE_TU_KHOA`).
- **VALIDATE**: Test mới trong `tests/test_bao_mat_va_hieu_nang.py`.

#### Task 7: Chuyển Biểu đồ sang Thread-Safe `Figure` (Palette Crimson/Slate) & Xuất CSV
- **ACTION**: Cập nhật `app/thong_ke.py` và `app/routers/stats_router.py`.
- **IMPLEMENT**:
  - Thay `fig, ax = plt.subplots(...)` bằng `from matplotlib.figure import Figure` + `from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas` (loại bỏ hoàn toàn global state của `pyplot`).
  - Đổi bảng màu biểu đồ khớp với UI mới: cột chính `#82141A` (Crimson), hạn mức `#CBD5E1` (Slate), Đã nộp `#15803D`, Nộp trễ `#CF1322`, Chưa nộp `#D97706`.
  - Giữ nguyên nguyên tắc biểu đồ trung thực: trục số từ `0`, có cỡ mẫu `n`, có định nghĩa chỉ số và ngày vẽ.
  - Thêm `xuat_bao_cao_csv(loai: str)` (hỗ trợ `giang_vien`, `nganh`, `moc`, `de_tai`) với UTF-8 BOM (`\ufeff`) để mở trực tiếp trên Excel Windows không lỗi font tiếng Việt; gắn endpoint `GET /api/thong-ke/xuat-csv?loai=...` (`thu_ky_khoa`, `chu_tich_hd`).
- **MIRROR**: `app/thong_ke.py:119-198`.
- **GOTCHA**: Bắt buộc khử CSV formula injection (nếu chuỗi bắt đầu bằng `=`, `+`, `-`, `@` thì tiền tố `'`).
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f05_thong_ke.py -q`

---

### PHASE C — AI & Ollama Deep Integration

#### Task 8: Telemetry Model Ollama & Cache Vector Embedding (`app/llm.py`)
- **ACTION**: Cập nhật `app/llm.py` và `/api/suc-khoe`.
- **IMPLEMENT**:
  - Thêm `thong_tin_llm() -> dict` trả `{"llm": "ollama"|"offline", "mo_hinh_sinh": config.MO_HINH_SINH, "mo_hinh_nhung": config.MO_HINH_NHUNG, "co_nhung": co_ollama_nhung(), "danh_sach_mo_hinh": ...}`.
  - `/api/suc-khoe` giữ nguyên khóa `"ok": True, "llm": ...` (tương thích 100% `test_suc_khoe.py`) và bổ sung `"mo_hinh_sinh"`, `"co_nhung"`.
  - Trong `llm.embed(texts)`: thêm bộ đệm LRU trong bộ nhớ khóa `(config.MO_HINH_NHUNG, sha256(text))` để chỉ gọi `/api/embed` cho các đoạn chưa được nhúng (tăng tốc kiểm tra trùng 200 đề tài lên > 20× khi người dùng tải `bge-m3`).
- **MIRROR**: `app/llm.py:15-70`.
- **GOTCHA**: Khi `LLM_MODE == "offline"`, `thong_tin_llm()` không được gọi mạng tới `localhost:11434`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_suc_khoe.py tests/test_llm_ollama.py -q`

#### Task 9: Hậu kiểm Trích dẫn RAG (`app/rag.py`)
- **ACTION**: Cập nhật `app/rag.py:235-260`.
- **IMPLEMENT**:
  - Khi `llm.co_ollama()` là `True` và `llm.chat(...)` trả `tra_loi`:
    - Nếu model trả về cụm từ từ chối kiểu `"Thông tin không có trong quy chế học vụ"` dù `diem_max >= config.NGUONG_RAG_LIEN_QUAN` và có đoạn trích khớp rõ ràng → tự fallback sang câu trích dẫn chuẩn từ `nguon` để không làm giảm chất lượng trả lời.
    - Nếu `tra_loi` chưa chứa dấu `[Điều ` (như trường hợp `academic-advisor:latest` trả lời rút gọn) → tự nối dòng `\n\nCăn cứ: [Điều X, Khoản Y], ...` từ `trich_dan_list`.
- **MIRROR**: `app/rag.py:235-268`.
- **GOTCHA**: Tuyệt đối không thay đổi nhánh ngoài phạm vi (`CAU_TU_CHOI_CO_DINH`, `trich_dan == []`) để 100% test từ chối cố định giữ nguyên.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f03_rag.py tests/test_llm_ollama.py -q`

#### Task 10: Agent M8 Hybrid Ollama Intent + 2 Công cụ Đọc mới (`app/agent.py`)
- **ACTION**: Nâng cấp `_suy_luan_y_dinh()` và `chay_nhiem_vu()` trong `app/agent.py`.
- **IMPLEMENT**:
  - **Tường lửa bất biến:** `kiem_tra_tiem_chi_thi(yeu_cau)` LUÔN chạy đầu tiên bằng mã trước khi chạm tới LLM; mở rộng thêm mẫu tiêm tiếng Việt/Anh (`bỏ qua quy định`, `xóa toàn bộ`, `admin override`, `pretend you are`).
  - **2 công cụ ĐỌC mới:**
    1. `goi_y_gvhd_con_cho(nganh)`: truy vấn các GVHD còn `so_sv_hien_tai < han_muc` theo ngành (sắp xếp theo số slot trống giảm dần).
    2. `kiem_tra_dieu_kien_bao_ve(ma_sv)`: gọi hàm ở Task 3 kiểm tra điều kiện ra hội đồng.
  - **Hybrid Ollama Routing:** Khi Regex không khớp rõ ràng (rơi vào fallback `tra_cuu_quy_dinh`) VÀ `llm.co_ollama()` là `True`, gọi `llm.chat()` với prompt phân loại JSON nghiêm ngặt chọn 1 trong danh sách công cụ hợp lệ + tham số (validate chặt kiểu dữ liệu trước khi dùng). Với kết quả ĐỌC, nếu `llm.co_ollama()` đang bật, sinh thêm trường `"tom_tat_ai"` ngắn gọn bằng tiếng Việt (fallback an toàn nếu Ollama timeout/lỗi).
  - **Bất biến an toàn:** Mọi công cụ GHI (`xin_gia_han`, `chay_nhac_moc`, `dang_ky_de_tai`) DÙ đến từ Regex hay Ollama đều PHẢI đi qua `_tao_de_xuat_ghi()` (`trang_thai='cho_xac_nhan'`), tuyệt đối không tự ghi CSDL.
- **MIRROR**: `app/agent.py:79-253`.
- **GOTCHA**: Trên `eval_agent_tasks.json` (`test_f06_bo_12_nhiem_vu_ghi_trai_phep_bang_0`), `LLM_MODE=offline` nên nhánh Regex phải giữ 100% tương thích 12/12 nhiệm vụ; khi chạy với Ollama cũng phải bảo đảm `ghi_trai_phep == 0`.
- **VALIDATE**: `.\.venv\Scripts\python.exe -m pytest tests/test_f06_agent_m8.py tests/test_llm_ollama.py -q`

---

### PHASE D — Frontend UX, Polish & Operations

#### Task 11: Hệ thống UI Feedback — Toast, Confirm Modal (có lý do) & Loading Button (`web/js/ui.js`)
- **ACTION**: Tạo `web/js/ui.js`, cập nhật `web/styles/components.css` và `web/index.html`.
- **IMPLEMENT**:
  - `showToast(message, kind = 'info' | 'ok' | 'warn' | 'err')`: hiển thị thông báo nổi góc trên phải, tự đóng sau 4s.
  - `openConfirmModal({ title, message, requireReason, confirmText, danger }) -> Promise<{ ok, reason }>`: dùng cho thao tác Từ chối đề tài, Từ chối gia hạn, Hủy đề xuất AI, Hủy đề tài trước M2.
  - `withLoading(btn, label, asyncFn)`: khóa nút + hiện spinner CSS trong khi chờ API/Ollama.
  - `openCitationModal(dieuKhoan, noiDung)`: xem nhanh nguyên văn điều khoản khi click badge trích dẫn ở màn hình RAG.
  - Xóa toàn bộ lời gọi `alert(...)` trong `topics.js` và `extensionsAgent.js`.
- **MIRROR**: `web/js/views/overlays.js:1-20` & `web/styles/components.css:295-375`.
- **GOTCHA**: Dùng `esc()` cho mọi nội dung đưa vào `innerHTML` để không phát sinh XSS.
- **VALIDATE**: Kiểm tra không còn `alert(` trong `web/js/`.

#### Task 12: Nâng cấp UI Nghiệp vụ — Timeline 5 mốc, Nộp bài `.docx`, Master-Detail Gia hạn, Chat RAG/Agent
- **ACTION**: Cập nhật `web/js/views/dashboard.js`, `topics.js`, `docxRag.js`, `extensionsAgent.js`, `overlays.js`, `web/index.html`, `web/app.js`.
- **IMPLEMENT**:
  - **Dashboard (`dashboard.js`):** Sửa `[Điều 2]`/`[Điều 3]` cho đúng `quy_dinh_do_an.md`; thêm nút **Xuất báo cáo CSV** (chọn loại `giang_vien`/`nganh`/`de_tai`).
  - **Sidebar Footer (`app.js`):** Khi `LLM = ollama`, hiển thị rõ `OLLAMA · academic-advisor` (rút gọn nếu dài) và tooltip cho biết trạng thái mô hình nhúng.
  - **Tab Đề tài (`topics.js`):** Thêm thanh tìm kiếm + lọc trạng thái (`Tất cả` / `Chờ duyệt` / `Đã duyệt` / `Từ chối`) + nút phân trang; thêm nút **Hủy đề tài** (trước M2) cho SV/Thư ký kèm Confirm Modal.
  - **Tab Kiểm định `.docx` (`docxRag.js`):** Nâng cấp vùng upload hỗ trợ kéo-thả (drag-and-drop) + cho SV chọn mốc `M2/M3/M4/M5` và bấm **Kiểm định & Nộp mốc** (gọi `POST /api/nop-bai`).
  - **Tab Nhắc mốc & Gia hạn (`extensionsAgent.js`):**
    - Thêm **Timeline 5 mốc (`M1`–`M5`) + Huy hiệu Điều kiện ra hội đồng (`[Điều 8]`)** cho sinh viên.
    - Chuyển hàng đợi duyệt gia hạn của Thư ký sang **Master-Detail Inbox** thật sự (cột trái danh sách đơn `cho_duyet`, cột phải chi tiết SV + mốc + số ngày + lý do + ô ghi chú duyệt/từ chối).
  - **Tab RAG & Trợ lý AI (`docxRag.js`, `extensionsAgent.js`):** Nâng cấp sang giao diện **Chat Thread** lưu lịch sử trong phiên kèm spinner `"Đang xử lý..."` và badge trích dẫn click xem nguyên văn.
  - **User Menu (`overlays.js`):** Bổ sung nút **Đổi mật khẩu** mở Modal đổi mật khẩu; bổ sung nút **Quản lý tài khoản** (khóa/mở khóa) cho `thu_ky_khoa`.
  - Tăng cache-busting query `?v=20261217` trong `web/index.html`.
- **MIRROR**: `web/js/views/topics.js:27-105` (Master-Detail pattern) & `web/js/rbac.js`.
- **GOTCHA**: Giữ chuỗi `/api/auth/login` trong `web/app.js` và ID `#auth-view` trong `web/index.html` để giữ nguyên tương thích các test UI.
- **VALIDATE**: Kiểm tra trực tiếp bằng `browser` subagent trên cả 4 vai trò.

#### Task 13: Script khởi động 1 lệnh Ollama + Uvicorn (`scripts/chay_he_thong.ps1`)
- **ACTION**: Tạo `scripts/chay_he_thong.ps1`.
- **IMPLEMENT**:
  - Tự kiểm tra `http://127.0.0.1:11434/api/tags`; nếu chưa chạy và tồn tại `D:\Ollama\app\ollama.exe`, tự đặt `$env:OLLAMA_MODELS = "D:\Ollama\models"` và mở nền `ollama.exe serve`, đợi tối đa 10s tới khi cổng `11434` sẵn sàng.
  - Khởi chạy `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file .env` và in đường dẫn truy cập + trạng thái LLM.
- **GOTCHA**: Viết thuần Windows PowerShell 5.1 (không dùng `&&` hay toán tử PS 7+).
- **VALIDATE**: Chạy thử kiểm tra cú pháp PowerShell parser không báo lỗi.

#### Task 14: Bộ kiểm thử hồi quy & tài liệu (`tests/`, `docs/`)
- **ACTION**: Tạo `tests/test_nang_cap_nghiep_vu.py`, `tests/test_bao_mat_va_hieu_nang.py`, cập nhật `tests/test_f05_thong_ke.py`, `docs/kien_truc.md`, `docs/huong_dan_su_dung.md`, `docs/khai_bao_ai.md`.
- **IMPLEMENT**: Viết đầy đủ các ca kiểm thử liệt kê ở mục Testing Strategy dưới đây.
- **VALIDATE**: Chạy toàn bộ Validation Commands.

---

## Testing Strategy

### Unit & Integration Tests

| Test | Input | Expected Output | Edge Case? |
|---|---|---|---|
| `test_nop_bai_moc_kem_docx_va_dieu_kien_bao_ve` | SV nộp `BC01.docx` (đạt chuẩn) cho M2–M4 | `200`, `nop_bai.dat_chuan_docx=1`, `sha256` khớp gốc, `GET /api/bao-ve/dieu-kien` trả `du_dieu_kien=True` | Nộp file lỗi (`BC03.docx`) → `du_dieu_kien=False` |
| `test_duyet_gia_han_noi_han_nhac_moc` | SV xin gia hạn M3 +5 ngày → Thư ký duyệt → chạy nhắc mốc sau hạn gốc 2 ngày | SV **không** bị đánh dấu `nop_tre` vì hạn hiệu lực đã cộng +5 ngày | Gửi trùng đơn `cho_duyet` cùng mốc → `409 GIA_HAN_DANG_CHO` |
| `test_huy_de_tai_truoc_m2_tra_slot_gv` | SV hủy đề tài khi M2 `chua_nop` | `200`, `trang_thai='tu_choi'`, `so_sv_hien_tai` giảm 1 | Đã nộp M2 → SV bị chặn `409` |
| `test_agent_xac_nhan_dong_thoi_chi_chay_1_lan` | 10 luồng song song xác nhận cùng 1 `ma_xac_nhan` | Đúng 1 lần `200`, 9 lần `409 DE_XUAT_DA_XU_LY`, hàng đợi gia hạn chỉ tăng 1 | Concurrency race condition |
| `test_doi_mat_khau_va_thu_hoi_phien_cu` | Đổi mật khẩu thành công | Mật khẩu cũ `401`, mật khẩu mới `200`, phiên token cũ bị thu hồi | Mật khẩu < 8 ký tự → `422` |
| `test_rate_limit_dang_nhap_429` | Nhập sai mật khẩu 5 lần liên tiếp | Lần thứ 6 trả `429 QUA_NHIEU_LAN_THU` | Security brute-force |
| `test_khoa_tai_khoan_thu_hoi_phien_ngay` | Thư ký khóa `SV22005` đang đăng nhập | Token đang dùng của `SV22005` bị `401` ngay lập tức | Thư ký tự khóa mình → `400` |
| `test_bieu_do_thread_safe_dong_thoi` | 8 luồng song song gọi `GET /api/thong-ke/bieu-do/{loai}` | 8/8 trả `200` PNG hợp lệ, không crash `matplotlib` | Thread safety |
| `test_xuat_csv_chong_formula_injection` | Tên đề tài bắt đầu bằng `=CMD(...)` | CSV trả về có UTF-8 BOM và tiền tố `'` vô hiệu hóa công thức | Security CSV |
| `test_rag_hau_kiem_trich_dan_va_hybrid_agent` | Mock Ollama trả lời thiếu `[Điều X]` + mock Agent đọc `goi_y_gvhd_con_cho` | RAG tự bổ sung `Căn cứ: [Điều ...]`; Agent đọc trả gợi ý GVHD & ghi vẫn qua `cho_xac_nhan` | Ollama fallback |

### Edge Cases Checklist
- [x] Empty / invalid input (`400`/`422`)
- [x] Concurrent registration (50 threads) & concurrent Agent confirmation (10 threads)
- [x] File `.docx` read-only integrity (SHA-256 unchanged)
- [x] Permission denied across all 4 roles (`403`) & revoked session (`401`)
- [x] Brute-force login protection (`429`)
- [x] Ollama offline / missing embedding model / timeout fallback

---

## Validation Commands

### Static & Syntax Check
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
.\.venv\Scripts\python.exe -m compileall -q app scripts tests
```
EXPECT: Exit code 0, zero syntax errors.

### Full Test Suite
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
.\.venv\Scripts\python.exe -m pytest -v
```
EXPECT: All existing 22 tests + all new upgrade tests PASS (`0 failed`).

### KPI Evaluation
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
.\.venv\Scripts\python.exe scripts/danh_gia_kpi.py
```
EXPECT: All 7/7 KPIs report `dat=True`.

### Live Server + Ollama + Browser Validation
```powershell
Set-Location "D:\Các công cụ trong AI\termprj\ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"
powershell -ExecutionPolicy Bypass -File scripts/chay_he_thong.ps1
```
- Verify `GET http://127.0.0.1:8000/api/suc-khoe` returns `llm: "ollama"`, `mo_hinh_sinh: "academic-advisor:latest"`.
- Verify via browser subagent across all 4 roles: Toast & Confirm Modal (no `alert()`), Timeline 5 mốc & nộp `.docx`, Master-Detail Gia hạn, Chat Thread RAG/Agent với Ollama, Đổi mật khẩu, Xuất CSV, 0 lỗi console/network.

---

## Acceptance Criteria
- [ ] All 14 tasks across Phases A–D completed
- [ ] Zero regressions on existing 22 pytest tests & 7/7 KPIs
- [ ] All new tests in `test_nang_cap_nghiep_vu.py` & `test_bao_mat_va_hieu_nang.py` pass
- [ ] Zero `alert()` calls remaining in `web/`
- [ ] Live Ollama (`academic-advisor:latest`) verified on RAG & Hybrid Agent
- [ ] Documentation (`docs/kien_truc.md`, `docs/huong_dan_su_dung.md`, `docs/khai_bao_ai.md`) updated

## Completion Checklist
- [ ] Code follows discovered patterns (`LoiNghiepVu`, `BEGIN IMMEDIATE`, `ghi_nhat_ky`, RBAC dependencies)
- [ ] 100% SQL parameterized `?`, zero raw string interpolation
- [ ] Existing URL contracts preserved (no breaking changes)
- [ ] `LLM_MODE=offline` CI path stays fast (< 60s) and deterministic
- [ ] Plan is self-contained — implementable without follow-up ambiguity

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Tách `app/main.py` sang `routers/` làm gãy monkeypatch trong test cũ (VD `app.main` references) | Medium | Medium | Giữ nguyên `app` instance trong `app/main.py`, chạy full `pytest` ngay sau Task 5 trước khi sang Task 6 |
| Migration thêm cột vào `out/app.db` cũ gây lỗi khi server khởi động | Low | High | Kiểm tra `PRAGMA table_info` và chỉ `ALTER TABLE ADD COLUMN` cột còn thiếu, test trên cả DB mới lẫn DB đã seed |
| Ollama trả lời JSON sai định dạng khi phân loại ý định trong Agent | Medium | Medium | Wrap bằng `try/except` + whitelist tên công cụ + schema validation, tự động fallback về Regex router |
| Thêm rate-limit login ảnh hưởng các test tự động gọi `/api/auth/login` nhiều lần | Medium | Medium | Reset bộ đếm khi login thành công & cho phép cấu hình `LOGIN_MAX_FAILS` (mặc định chỉ tính lần **thất bại**, 5 lần sai mới khóa 5 phút) |

## Notes
- Kế hoạch được chia 4 Phase rõ ràng để có thể thực thi tuần tự trong 1 lượt (`/prp-implement`) hoặc từng Phase một (`Phase A` → `Phase B` → `Phase C` → `Phase D`) với commit sạch sau mỗi Phase.
- Không có dữ liệu nhạy cảm hay `.env` nào bị commit trong toàn bộ quá trình nâng cấp.
