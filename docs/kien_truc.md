# Kiến trúc hệ thống

## 1. Sơ đồ thành phần
```mermaid
flowchart LR
  ND([Sinh viên / GVHD / Thư ký khoa / Chủ tịch HĐ]) --> UI[Giao diện web 6 phân hệ · web/]
  UI -- HTTP/JSON + Binary --> API[FastAPI · app/main.py]
  API --> F01[app/trung_de_tai.py · F01]
  API --> F02[app/kiem_tra_docx.py · F02]
  API --> F03[app/rag.py · F03]
  API --> F04[app/nhac_moc.py · F04]
  API --> F05[app/thong_ke.py · F05]
  API --> F06[app/agent.py · F06 M8]
  F01 & F04 & F05 & F06 --> DB[(SQLite WAL + CHECK + Trigger · app/db.py)]
  F01 & F03 -. khi LLM_MODE!=offline .-> OL[Ollama cục bộ · app/llm.py]
  F02 -. chỉ đọc BytesIO .-> DOCX[Tệp báo cáo .docx]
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
| `GET` | `/api/suc-khoe` | Kiểm tra máy chủ sống & chế độ `ollama`/`offline` | `200` |
| `GET` | `/api/giang-vien`, `/api/de-tai` | Tra cứu danh sách GVHD (kèm hạn mức) và kho đề tài | `200` |
| `POST` | `/api/de-tai/kiem-tra-trung` | Tính điểm tương đồng ngữ nghĩa với kho đề tài | `200`, `422` |
| `POST` | `/api/de-tai/dang-ky` | Đăng ký đề tài chống trùng & giữ chỗ GVHD nguyên tử | `201`, `403`, `404`, `409`, `422` |
| `GET` | `/api/bao-cao/mau` | Liệt kê 10 tệp báo cáo mẫu và nhãn lỗi | `200` |
| `POST` | `/api/bao-cao/kiem-tra` | Kiểm tra `.docx` (multipart, raw binary, JSON base64) | `200`, `400` |
| `POST` | `/api/bao-cao/kiem-tra-mau/{ten_tep}` | Kiểm tra nhanh từng tệp mẫu `BC01.docx`–`BC10.docx` | `200`, `400`, `404` |
| `POST` | `/api/rag/hoi` | Hỏi đáp quy định có trích dẫn `[Điều X, Khoản Y]` | `200`, `422` |
| `GET` | `/api/moc-tien-do`, `/api/nhac-moc/lich-su` | Xem danh mục mốc `M1`–`M5` và lịch sử nhắc mốc | `200` |
| `POST` | `/api/nhac-moc/chay` | Chạy quét nhắc mốc idempotent (yêu cầu `X-Admin-Key` nếu đặt) | `200`, `403`, `422` |
| `POST`/`GET` | `/api/gia-han` | Sinh viên gửi đơn gia hạn (1–7 ngày) / xem hàng đợi | `201`, `200`, `404`, `422` |
| `POST` | `/api/gia-han/{id}/duyet` | Thư ký khoa duyệt/từ chối đơn gia hạn | `200`, `403`, `404`, `409` |
| `GET` | `/api/thong-ke/tong-quan` | Thống kê KPI theo GVHD, ngành, mốc | `200` |
| `GET` | `/api/thong-ke/bieu-do/{loai}` | Xuất biểu đồ PNG (`giang_vien`, `nganh`, `moc`) | `200`, `404` |
| `POST`/`GET` | `/api/agent/nhiem-vu`, `/api/agent/de-xuat` | Gửi nhiệm vụ Agent M8 / xem hàng đợi xác nhận | `200`, `422` |
| `POST` | `/api/agent/xac-nhan/{ma_xac_nhan}` | Con người xác nhận hoặc hủy thao tác ghi AI đề xuất | `200`, `403`, `404`, `409` |
| `GET` | `/api/nhat-ky` | Tra cứu nhật ký kiểm toán các quyết định | `200` |

## 4. Lược đồ dữ liệu & Ràng buộc
- **`giang_vien`**: `ma_gv` (`PK`), `han_muc > 0`, `CHECK (so_sv_hien_tai >= 0 AND so_sv_hien_tai <= han_muc)`.
- **`de_tai`**: `id` (`PK`), `ma_de_tai` (`UNIQUE`), `ma_gv` (`FK -> giang_vien`), `CHECK (trang_thai IN ('da_duyet','cho_duyet','tu_choi','luu_tru'))`, chỉ mục duy nhất bán phần `uq_de_tai_sv_hoat_dong` bảo đảm mỗi sinh viên chỉ có tối đa 1 đề tài hoạt động, Trigger `trg_chan_vuot_han_muc_gv` chặn `INSERT` vượt `han_muc`.
- **`moc_tien_do`**: `ma_moc` (`PK`).
- **`nop_bai`**: `UNIQUE (ma_sv, ma_moc)`, `CHECK (trang_thai IN ('da_nop','nop_tre','chua_nop'))`.
- **`nhac_moc_log`**: `khoa_chong_trung` (`UNIQUE`) bảo đảm nhắc mốc idempotent (`INSERT OR IGNORE`).
- **`hang_doi_gia_han`**: `CHECK (so_ngay_xin BETWEEN 1 AND 7)`, `CHECK (trang_thai IN ('cho_duyet','da_duyet','tu_choi'))`.
- **`de_xuat_ghi_ai`**: `ma_xac_nhan` (`PK`), `CHECK (trang_thai IN ('cho_xac_nhan','da_thuc_thi','da_huy'))`.
- **`nhat_ky_he_thong`**: Lưu vết mọi hành động quản trị, xác nhận AI và ca bị chặn.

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
