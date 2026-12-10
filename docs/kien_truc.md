# Kiến trúc hệ thống — CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp

## 1. Sơ đồ thành phần
```mermaid
flowchart LR
  ND([Sinh viên / GVHD / Thư ký khoa / Chủ tịch HĐ]) --> UI[Giao diện Web]
  UI -- "HTTP/JSON + X-Ma-SV / X-Admin-Key" --> API[FastAPI app/main.py]
  API --> F1[F1: Đăng ký nguyên tử & Trùng ngữ nghĩa]
  API --> F2[F2: Kiểm tra định dạng .docx]
  API --> F3[F3: RAG Quy chế đồ án]
  API --> F4[F4: Nhắc mốc Idempotent & Gia hạn]
  API --> F5[F5: Hồ sơ dữ liệu & Thống kê]
  API --> M8[M8: Agent + Cổng xác nhận]
  API --> EXT[Mở rộng: Gợi ý GVHD & Biên bản NĐ30]
  F1 & F4 & F5 & M8 --> DB[(SQLite WAL: PK / UNIQUE / CHECK)]
  F1 & F3 & M8 -. "LLM_MODE=auto|ollama|offline" .-> OL[Ollama cục bộ: qwen2.5:3b + bge-m3]
```

## 2. Luồng chính (Sequence Diagram)
```mermaid
sequenceDiagram
  actor SV as Sinh viên
  participant API as FastAPI (app/main.py)
  participant TL as app/trung_lap.py
  participant DK as app/dang_ky.py
  participant DB as SQLite (WAL)

  SV->>API: POST /api/de-tai/dang-ky (Header X-Ma-SV)
  API->>DK: dang_ky(db, ma_sv, ma_gv, ten, tom_tat, tu_khoa)
  DK->>TL: kiem_tra_trung(ten, tom_tat, tu_khoa)
  TL-->>DK: danh sách top-k tương đồng + muc_do (an_toan/canh_bao/chan)
  alt Trùng vượt ngưỡng chặn
    DK-->>API: 409 DE_TAI_TRUNG
  else Hợp lệ
    DK->>DB: INSERT INTO de_tai ... SELECT ... WHERE (đếm GV < han_muc)
    alt rowcount == 0 hoặc IntegrityError
      DK-->>API: 409 QUA_HAN_MUC / DA_DANG_KY
    else Thành công
      DK->>DB: INSERT INTO nhat_ky_quyet_dinh (...)
      DK-->>API: 201 Created
    end
  end
```

## 3. Danh mục API
| Phương thức | Đường dẫn | Quyền | Chức năng | Mã trả về |
|---|---|---|---|---|
| GET | `/api/suc-khoe` | Công khai | Trạng thái máy chủ và chế độ LLM (`ollama`/`offline`) | `200` |
| GET | `/api/giang-vien` | Công khai | Danh sách 25 GVHD, chuyên môn, hạn mức và số slot còn lại | `200` |
| GET | `/api/de-tai` | Công khai | Danh sách đề tài đã đăng ký | `200` |
| POST | `/api/de-tai/kiem-tra-trung` | SV | Kiểm tra độ tương đồng ngữ nghĩa với kho đề tài (chỉ cảnh báo, không kết luận đạo văn) | `200`, `401`, `422` |
| POST | `/api/de-tai/dang-ky` | SV | Đăng ký đề tài nguyên tử theo hạn mức GVHD | `201`, `401`, `403`, `404`, `409`, `422` |
| DELETE | `/api/de-tai/{ma_dt}` | SV | Hủy đề tài của chính mình đang ở trạng thái hoạt động | `200`, `401`, `403`, `404` |
| POST | `/api/bao-cao/kiem-tra` | SV | Kiểm tra định dạng `.docx` (lề, phông, mục, trích dẫn) — không sửa thay tệp | `200`, `401`, `422` |
| POST | `/api/quy-dinh/hoi` | SV | Hỏi đáp RAG quy chế đồ án có trích dẫn `[Điều n]` | `200`, `401`, `422` |
| POST | `/api/tu-dong/nhac-moc` | Quản trị | Chạy nhắc mốc idempotent theo ngày kiểm tra | `200`, `403` |
| POST | `/api/gia-han` | SV | Gửi yêu cầu xin gia hạn mốc nộp vào hàng đợi duyệt | `201`, `401`, `404`, `422` |
| GET | `/api/gia-han` | Quản trị | Xem hàng đợi yêu cầu gia hạn | `200`, `403` |
| POST | `/api/gia-han/{id}/duyet` | Quản trị | Thư ký khoa duyệt hoặc từ chối đơn gia hạn (có nhật ký) | `200`, `403`, `404`, `409`, `422` |
| GET | `/api/thong-ke/ho-so` | Quản trị | Kết quả 4 phép kiểm hồ sơ dữ liệu (`trung`, `khong_chuan`, `trong`, `nguoi_la`) | `200`, `403` |
| GET | `/api/thong-ke/chi-so` | Quản trị | Các chỉ số tiến độ theo hợp đồng chỉ số | `200`, `403` |
| GET | `/api/thong-ke/tien-do` | Quản trị | Thống kê tiến độ theo GVHD và theo ngành | `200`, `403` |
| GET | `/api/thong-ke/bieu-do` | Quản trị | Xuất biểu đồ PNG trung thực (`trục từ 0`, `n`, định nghĩa) | `200`, `403` |
| POST | `/api/agent/tro-chuyen` | SV | Agent M8 hỗ trợ đồ án (đọc tự do, ghi tạo `hanh_dong_cho`) | `200`, `401`, `422` |
| POST | `/api/agent/xac-nhan` | SV | Cổng xác nhận thao tác ghi của Agent | `200`, `401`, `404`, `409` |
| POST | `/api/mo-rong/goi-y-gvhd` | SV | Gợi ý Top-3 GVHD theo lĩnh vực có giải thích | `200`, `401`, `422` |
| POST | `/api/mo-rong/bien-ban` | Quản trị | Xuất biên bản hội đồng `.docx` theo thể thức NĐ 30/2020/NĐ-CP | `200`, `403`, `422` |

## 4. Lược đồ dữ liệu và ràng buộc (SQLite WAL)
- `giang_vien(ma_gv PK, ho_ten, hoc_vi, nganh, linh_vuc, han_muc CHECK(han_muc > 0))`
- `sinh_vien(ma_sv PK, ho_ten, lop, nganh)`
- `de_tai(ma_dt PK, ma_sv, ma_gv FK, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai CHECK(...), do_tuong_dong_max, tao_luc)` + Partial Unique Index `uq_de_tai_sv_active ON de_tai(ma_sv) WHERE trang_thai != 'da_huy'`
- `moc_nop(ma_moc PK, ten_moc, han_nop, bat_buoc CHECK(bat_buoc IN (0,1)))`
- `nop_bai(id PK, ma_sv, ma_moc, ngay_nop, tep_bao_cao, trang_thai)` *(bảng dữ liệu thô để kiểm 4 lỗi hồ sơ dữ liệu)*
- `nhac_moc_log(id PK, ma_sv, ma_moc, loai_nhac CHECK(...), ngay_chay, noi_dung, UNIQUE(ma_sv, ma_moc, loai_nhac))`
- `yeu_cau_gia_han(id PK, ma_sv FK, ma_moc FK, ly_do, han_de_xuat, trang_thai CHECK(...), nguoi_duyet, ghi_chu_duyet, tao_luc, xu_ly_luc)`
- `hanh_dong_cho(id PK, ma_sv, cong_cu, tham_so, cau_xac_nhan, tao_luc, trang_thai CHECK(...))`
- `nhat_ky_quyet_dinh(id PK, tac_nhan, vai_tro, hanh_dong, doi_tuong, chi_tiet, tao_luc)`

## 5. Quyết định kiến trúc (ADR)
1. **ADR-01 — Ghi đăng ký nguyên tử trong CSDL:** Dùng `INSERT ... SELECT ... WHERE` kiểm tra đồng thời điều kiện `COUNT(*) < han_muc` thay vì đếm trước bằng Python rồi mới `INSERT`, nhằm triệt tiêu race condition khi 50 yêu cầu đồng thời (M3).
2. **ADR-02 — Kiểm tra `.docx` chỉ đọc trên bộ nhớ:** Phân tích trực tiếp đối tượng `BytesIO` bằng `python-docx`, không ghi ra hay chỉnh sửa tệp của sinh viên (tuân thủ yêu cầu F2).
3. **ADR-03 — Hai chế độ nhúng & sinh (Ollama / Offline):** Tận dụng `bge-m3` + `qwen2.5:3b`/`llama3.2` qua Ollama cục bộ khi chạy thật, và tự động fallback sang TF-IDF (`word + bigram + char 3-gram`) + trích xuất quy tắc ở chế độ `offline` để CI GitHub luôn xanh không cần GPU.
4. **ADR-04 — Ranh giới trách nhiệm AI (M6):** Mọi điểm tương đồng đề tài chỉ phục vụ cảnh báo/tham khảo cho con người; AI không có quyền chấm điểm hay kết luận đạo văn; mọi quyết định duyệt gia hạn/hủy đề tài/ghi qua Agent đều lưu `nhat_ky_quyet_dinh`.
