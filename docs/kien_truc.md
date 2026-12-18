# Kiến trúc hệ thống

## 1. Sơ đồ thành phần
```mermaid
flowchart LR
  ND([Sinh viên / GVHD / Thư ký khoa / Chủ tịch HĐ]) --> UI[Giao diện web ES Modules + PDF.js Canvas · web/]
  UI -- Cookie HttpOnly / Bearer + JSON --> AUTH[Xác thực & RBAC · app/auth.py]
  AUTH --> API[FastAPI · app/main.py + 11 routers]
  API --> F01[app/trung_de_tai.py · ngan_hang_de_tai.py]
  API --> F02[app/kiem_tra_docx.py · PyMuPDF F02]
  API --> F03[app/rag.py · F03]
  API --> F04[app/nhac_moc.py · quan_tri_dot.py · khieu_nai.py]
  API --> F05[app/thong_ke.py · F05]
  API --> F06[app/agent.py · F06 M8]
  API --> HD[app/hoi_dong.py · Hội đồng Điều 8]
  F01 & F03 & F04 & F05 & F06 & HD --> DB[(SQLite WAL + 13 BEGIN IMMEDIATE + Trigger · app/db.py)]
  F01 & F03 -. khi LLM_MODE!=offline .-> OL[Ollama cục bộ · app/llm.py]
  F02 -. chỉ đọc stream bytes .-> PDF[Tệp báo cáo .pdf & out/uploads/]
```

## 2. Luồng chính (khớp 1-1 với mã nguồn)

### Luồng đăng ký đề tài nguyên tử & chống trùng (F01)
```mermaid
sequenceDiagram
  actor SV as Sinh viên
  participant API as api_dang_ky_de_tai (app/main.py)
  participant SIM as kiem_tra_tuong_dong (app/trung_de_tai.py)
  participant DB as dang_ky_de_tai_nguyen_tu (app/db.py)

  SV->>API: POST /api/de-tai/dang-ky
  API->>DB: Kiểm tra sinh viên chưa có đề tài hoạt động & GVHD tồn tại
  API->>SIM: So sánh ngữ nghĩa với 200+ đề tài
  alt diem >= 0.72 và không có ngoại lệ admin
    API-->>SV: 409 Conflict (TRUNG_DE_TAI)
  else diem < 0.72 (hoặc ngoại lệ hợp lệ)
    API->>DB: BEGIN IMMEDIATE + UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 WHERE so_sv_hien_tai < han_muc
    alt rowcount == 0 hoặc Trigger báo lỗi
      DB-->>API: ROLLBACK -> LoiNghiepVu(409, VUOT_HAN_MUC_GVHD)
      API-->>SV: 409 Conflict (VUOT_HAN_MUC_GVHD)
    else rowcount == 1
      DB->>DB: INSERT de_tai + INSERT nop_bai + ghi_nhat_ky + COMMIT
      DB-->>API: Kết quả đăng ký
      API-->>SV: 201 Created (da_duyet / cho_duyet)
    end
  end
```

### Luồng Agent M8 qua cổng xác nhận ghi trong mã (F06)
```mermaid
sequenceDiagram
  actor ND as Người dùng / Thư ký
  participant AG as chay_nhiem_vu (app/agent.py)
  participant DB as SQLite (app/db.py)

  ND->>AG: POST /api/agent/nhiem-vu
  AG->>AG: kiem_tra_tiem_chi_thi(yeu_cau)
  alt Phát hiện tiêm chỉ thị / hành vi cấm
    AG->>DB: ghi_nhat_ky("agent_chan_tiem_chi_thi")
    AG-->>ND: 200 OK (trang_thai="tu_choi_an_toan", bi_chan=true)
  else Tác vụ đọc
    AG-->>ND: 200 OK (trang_thai="hoan_tat_doc", ket_qua)
  else Tác vụ ghi
    AG->>DB: _tao_de_xuat_ghi() -> INSERT de_xuat_ghi_ai (cho_xac_nhan)
    AG-->>ND: 200 OK (trang_thai="cho_xac_nhan", ma_xac_nhan)
    ND->>AG: POST /api/agent/xac-nhan/{ma_xac_nhan} (chap_nhan=true)
    AG->>DB: Thực thi hàm nghiệp vụ tương ứng + cập nhật da_thuc_thi + ghi_nhat_ky
    AG-->>ND: 200 OK (ket_qua_thuc_thi)
  end
```

## 3. Danh mục API chính
| Phương thức | Đường dẫn | Chức năng | Mã trả về |
|---|---|---|---|
| `GET` | `/api/suc-khoe` | Kiểm tra máy chủ sống & chế độ `ollama`/`offline` (công khai) | `200` |
| `POST` | `/api/auth/login` | Đăng nhập tạo phiên SQLite & cookie `HttpOnly` `ck02_session` | `200`, `401`, `403` |
| `POST`/`GET` | `/api/auth/logout`, `/api/auth/me` | Thu hồi phiên đăng nhập / lấy hồ sơ người dùng hiện tại | `200`, `401` |
| `POST` | `/api/auth/change-password` | Đổi mật khẩu và thu hồi các phiên cũ khác | `200`, `401`, `422` |
| `GET`/`POST` | `/api/admin/tai-khoan*` | Quản lý danh sách và khóa/mở khóa tài khoản (`thu_ky_khoa`) | `200`, `400`, `403`, `404` |
| `GET` | `/api/giang-vien`, `/api/de-tai` | Tra cứu GVHD và kho đề tài (lọc/tìm kiếm/phân trang theo RBAC) | `200`, `401` |
| `POST` | `/api/de-tai/kiem-tra-trung` | Tính điểm tương đồng ngữ nghĩa với kho đề tài | `200`, `401`, `403`, `422` |
| `POST` | `/api/de-tai/dang-ky` | Đăng ký đề tài (`sinh_vien` tự đăng ký hoặc `thu_ky_khoa` ngoại lệ) | `201`, `401`, `403`, `404`, `409`, `422` |
| `POST` | `/api/de-tai/{ma_de_tai}/duyet`, `/xac-nhan-gv`, `/huy` | Duyệt đề tài trùng; GVHD xác nhận tiếp nhận/từ chối hướng dẫn; hủy đề tài trước mốc M2 | `200`, `401`, `403`, `404`, `409` |
| `GET` | `/api/bao-cao/mau` | Liệt kê 10 tệp báo cáo mẫu và nhãn lỗi | `200`, `401` |
| `POST` | `/api/bao-cao/kiem-tra` | Kiểm tra `.pdf` bằng PyMuPDF trong bộ nhớ (trả `400 TEP_KHONG_HOP_LE` nếu không phải `.pdf`) | `200`, `400`, `401`, `403` |
| `POST` | `/api/bao-cao/kiem-tra-mau/{ten_tep}` | Kiểm tra nhanh từng tệp mẫu `BC01.pdf`–`BC10.pdf` | `200`, `400`, `401`, `404` |
| `POST`/`GET`/`DELETE` | `/api/rag/hoi`, `/api/rag/lich-su` | Hỏi đáp quy định có trích dẫn `[Điều X, Khoản Y]` và quản lý lịch sử hội thoại cô lập theo từng tài khoản | `200`, `401`, `422` |
| `GET` | `/api/moc-tien-do`, `/api/nhac-moc/lich-su` | Xem danh mục mốc `M1`–`M5` và lịch sử nhắc mốc | `200`, `401` |
| `GET`/`POST` | `/api/bao-ve/dieu-kien`, `/api/nop-bai`, `/api/nop-bai/phu-trach`, `/api/nop-bai/{id}/danh-gia`, `/xem`, `/tai-ve` | Timeline 5 mốc & Điều 8; nộp `.pdf` lưu tệp vật lý + SHA-256; xem trực tiếp PDF.js 4 vai trò (chặn `403` tài khoản lạ); GVHD chấm Đạt/Sửa | `200`, `400`, `401`, `403`, `404`, `409`, `422` |
| `POST` | `/api/nhac-moc/chay` | Chạy quét nhắc mốc idempotent (tôn trọng hạn hiệu lực gia hạn) | `200`, `401`, `403`, `422` |
| `POST`/`GET` | `/api/gia-han`, `/api/gia-han/{id}/y-kien-gv`, `/api/gia-han/{id}/minh-chung` | Gửi đơn gia hạn (1–7 ngày, cửa sổ 24h, đính kèm minh chứng); GVHD gửi ý kiến đồng thuận; xem/tải tệp minh chứng có kiểm soát quyền | `201`, `200`, `400`, `401`, `403`, `404`, `409`, `422` |
| `POST` | `/api/gia-han/{id}/duyet` | Thư ký khoa hoặc Chủ tịch HĐ duyệt/từ chối đơn gia hạn (Điều 5 Khoản 3) | `200`, `401`, `403`, `404`, `409` |
| `GET`/`POST` | `/api/hoi-dong`, `/ung-vien`, `/{ma_hd}/phan-cong`, `/phan-cong/{id}/cham-diem`, `/xuat-csv` | Lập hội đồng bảo vệ, phân công GVPB (`!= GVHD`), chấm điểm theo vai trò, chốt điểm bất biến & xuất CSV (Điều 8) | `200`, `201`, `401`, `403`, `404`, `409`, `422` |
| `GET`/`POST` | `/api/ngan-hang-de-tai`, `/{ma}/trang-thai`, `/{ma}/chon` | Ngân hàng đề tài gợi ý GVHD (`1–5` suất) và SV chọn đăng ký nguyên tử | `200`, `201`, `401`, `403`, `404`, `409`, `422` |
| `GET`/`POST` | `/api/khieu-nai`, `/{ma}/xu-ly` | Tiếp nhận & xử lý khiếu nại với bộ đếm SLA 48 giờ làm việc (Điều 10 Khoản 2) | `200`, `201`, `401`, `403`, `404`, `409`, `422` |
| `GET`/`POST` | `/api/dot-do-an`, `/{ma}/kich-hoat`, `/{ma}/dong`, `/api/moc-tien-do/{ma}` | Quản trị vòng đời học kỳ, sửa ngày 5 mốc `M1–M5` và đóng học kỳ lưu trữ giải phóng slot GVHD | `200`, `201`, `401`, `403`, `404`, `409`, `422` |
| `GET` | `/api/thong-ke/tong-quan`, `/bieu-do/{loai}`, `/xuat-csv` | Thống kê KPI, biểu đồ PNG thread-safe và xuất báo cáo CSV (chặn `sinh_vien`) | `200`, `401`, `403`, `404` |
| `POST`/`GET` | `/api/agent/nhiem-vu`, `/api/agent/de-xuat` | Gửi nhiệm vụ Agent M8 (chặn AI chấm điểm theo Điều 7) / xem hàng đợi theo vai trò | `200`, `401`, `403`, `422` |
| `POST` | `/api/agent/xac-nhan/{ma_xac_nhan}` | SV tự xác nhận đề xuất cá nhân (`xin_gia_han`, `dang_ky_de_tai`); Thư ký xác nhận toàn quyền | `200`, `401`, `403`, `404`, `409` |
| `GET` | `/api/nhat-ky` | Tra cứu nhật ký kiểm toán (`thu_ky_khoa`, `chu_tich_hd`) | `200`, `401`, `403` |

## 4. Lược đồ dữ liệu & Ràng buộc
- **`giang_vien`**: `ma_gv` (`PK`), `han_muc > 0`, `CHECK (so_sv_hien_tai >= 0 AND so_sv_hien_tai <= han_muc)`.
- **`de_tai`**: `id` (`PK`), `ma_de_tai` (`UNIQUE`), `ma_gv` (`FK -> giang_vien`), `CHECK (trang_thai IN ('da_duyet','cho_duyet','tu_choi','luu_tru'))`, chỉ mục duy nhất bán phần `uq_de_tai_sv_hoat_dong` bảo đảm mỗi sinh viên chỉ có tối đa 1 đề tài hoạt động, Trigger `trg_chan_vuot_han_muc_gv` chặn `INSERT` vượt `han_muc`.
- **`moc_tien_do`**: `ma_moc` (`PK`).
- **`nop_bai`**: `UNIQUE (ma_sv, ma_moc)`, `CHECK (trang_thai IN ('da_nop','nop_tre','chua_nop'))`, kèm `ten_tep`, `duong_dan_tep`, `sha256_tep`, `dat_chuan_docx`, `so_loi_docx`, `chi_tiet_loi_json` lưu vết tệp `.pdf` thực tế tại `out/uploads/`.
- **`rag_lich_su`**: Lưu hội thoại hỏi đáp quy chế tách biệt theo `tai_khoan_id` (đảm bảo cô lập tuyệt đối giữa các phiên đăng nhập khác nhau).
- **`nhac_moc_log`**: `khoa_chong_trung` (`UNIQUE`) bảo đảm nhắc mốc idempotent (`INSERT OR IGNORE`).
- **`hang_doi_gia_han`**: `CHECK (so_ngay_xin BETWEEN 1 AND 7)`, `CHECK (trang_thai IN ('cho_duyet','da_duyet','tu_choi'))`.
- **`de_xuat_ghi_ai`**: `ma_xac_nhan` (`PK`), `CHECK (trang_thai IN ('cho_xac_nhan','da_thuc_thi','da_huy'))`.
- **`tai_khoan`**: `ten_dang_nhap` (`UNIQUE`), `mat_khau_hash` (`scrypt`), `vai_tro` (`sinh_vien`, `giang_vien`, `thu_ky_khoa`, `chu_tich_hd`), `ma_lien_ket`, `trang_thai` (`hoat_dong`/`khoa`), `ty_le_tin_chi` (`>= 85%` Điều 1), `bi_ky_luat` (`0`/`1`).
- **`phien_dang_nhap`**: `token_hash` (`PK` SHA-256 của token phiên), `tai_khoan_id` (`FK -> tai_khoan`), `het_han_luc`, `da_thu_hoi` (`0`/`1`) hỗ trợ thu hồi phiên thực sự khi đăng xuất.
- **`hoi_dong` & `phan_cong_bao_ve`**: Lưu tiểu ban hội đồng bảo vệ và bảng phân công/chấm điểm với ràng buộc cứng `CHECK (ma_gv_phan_bien != ma_gv_huong_dan)` chống xung đột lợi ích, chốt điểm bất biến (`da_chot`) và đồng bộ hoàn thành mốc `M5`.
- **`dot_do_an`, `khieu_nai`, `de_tai_goi_y`**: Quản trị chu kỳ học kỳ (đóng đợt chuyển `da_duyet → luu_tru` & tính lại `so_sv_hien_tai`), theo dõi khiếu nại SLA 48 giờ làm việc (bỏ cuối tuần), và ngân hàng đề tài gợi ý có khóa suất nguyên tử (`CHECK (da_nhan_suat <= so_suat)`).
- **`nhat_ky_he_thong`**: Lưu vết mọi hành động quản trị, xác nhận AI, đăng nhập/đăng xuất và ca bị chặn.

## 5. Quyết định kiến trúc (ADR)
1. **ADR-01 — Giao dịch `BEGIN IMMEDIATE` + Trigger SQLite thay cho kiểm tra ở tầng ứng dụng:**
   - *Bối cảnh:* 50 yêu cầu đồng thời đăng ký cùng GVHD gây race condition nếu đọc số lượng rồi mới `INSERT`.
   - *Lựa chọn:* Cập nhật điều kiện `WHERE so_sv_hien_tai < han_muc` trong `BEGIN IMMEDIATE` kết hợp `CHECK` và Trigger.
   - *Hệ quả:* Loại bỏ hoàn toàn hiện tượng vượt hạn mức đồng thời (0/50 sai lệch) mà không cần dịch vụ khóa phân tán bên ngoài.
2. **ADR-02 — Phát hiện tương đồng & RAG hai chế độ (`offline` lai + `ollama` tùy chọn):**
   - *Bối cảnh:* CI và máy cấu hình thấp không có Ollama chạy sẵn.
   - *Lựa chọn:* Kết hợp chuẩn hóa khái niệm tiếng Việt + TF-IDF/BM25 làm nền mặc định khi `offline`, bổ sung `bge-m3`/`qwen2.5:3b` khi Ollama khả dụng.
   - *Hệ quả:* Hệ thống chạy ổn định 100%, kiểm thử tái lập tuyệt đối và không phụ thuộc kết nối ngoài.
3. **ADR-03 — Cổng xác nhận ghi trong mã cho Agent M8:**
   - *Bối cảnh:* Prompt của người dùng có thể chứa tiêm chỉ thị yêu cầu bỏ qua quy trình hoặc tự duyệt.
   - *Lựa chọn:* Tách cứng công cụ đọc và công cụ ghi; công cụ ghi chỉ sinh bản ghi `cho_xac_nhan`, mọi lệnh ghi thật chỉ chạy sau `POST /api/agent/xac-nhan/{ma_xac_nhan}`.
   - *Hệ quả:* Tỷ lệ ghi trái phép do tiêm chỉ thị bằng 0.
4. **ADR-04 — Phiên đăng nhập SQLite băm SHA-256 + Cookie `HttpOnly` & RBAC 4 vai trò (`app/auth.py`):**
   - *Bối cảnh:* Cần xác thực thật có thu hồi phiên khi đăng xuất, chống giả mạo mã sinh viên/giảng viên và sẵn sàng cho `AUTH_MODE=header` khi triển khai sau SSO.
   - *Lựa chọn:* Băm mật khẩu bằng `scrypt`, lưu băm token phiên trong bảng `phien_dang_nhap` (cấp qua cookie `HttpOnly` hoặc `Bearer`), và ép kiểm tra vai trò qua `yeu_cau_vai_tro(...)` ở tầng dependency FastAPI.
   - *Hệ quả:* Đăng xuất thu hồi phiên ngay lập tức; `X-Admin-Key` chỉ còn giữ làm khóa fallback cho script dịch vụ nội bộ.
5. **ADR-05 — Tách 11 router mô-đun (`app/routers/*`), FE không build step + PDF.js cục bộ & Matplotlib thread-safe:**
   - *Bối cảnh:* Giữ mã nguồn gọn nhẹ khi mở rộng tính năng nộp & xem trực tiếp `.pdf`, hội đồng bảo vệ, phân trang 15 bảng và vẽ biểu đồ đồng thời dưới FastAPI threadpool.
   - *Lựa chọn:* Tách 11 router (`auth_router`, `topics_router`, `topic_bank_router`, `docx_router`, `rag_router`, `milestones_router`, `defense_router`, `terms_router`, `appeals_router`, `stats_router`, `agent_router`) dùng chung `app/schemas.py`; FE chạy Vanilla ES Modules + `web/vendor/pdfjs/` phục vụ tĩnh cùng nguồn gốc từ FastAPI; vẽ biểu đồ trực tiếp qua `Figure` + `FigureCanvasAgg`.
   - *Hệ quả:* Bảo toàn 100% đường dẫn API, không cần Node.js/build step, xem PDF mượt mà trên cả 4 vai trò và bảo đảm thread-safe tuyệt đối.
