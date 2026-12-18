# Kịch bản Thuyết trình (10 phút) & Bộ 10 Câu hỏi Bảo vệ

> Tài liệu đối chiếu 1–1 với bộ slide [slide_bao_ve_ck02.pptx](slide_bao_ve_ck02.pptx) và quy chuẩn Mục 8 trong Sổ tay triển khai (`≤ 10 slide`, `10 phút`, mở bằng chứng trong `< 10 giây`).

---

## 1. Phân bổ thời gian 10 phút theo 10 Slide

| Phần | Slide | Thời lượng | Ý chính cần nói |
|---|---|---|---|
| **Mở đầu, Thành viên & Phân công** | Slide 1–3 | `30 giây` | Giới thiệu đề tài, 3 thành viên (Nguyễn Thế Quang — Lead & Back-end; Bùi Quang Vinh — Back-end & Front-end; Phạm Văn Quang — Front-end & Tài liệu) và phạm vi phụ trách. |
| **1. Vấn đề & Mục tiêu** | Slide 4 | `1 phút` | Nêu 4 nhóm người dùng và 4 điểm nghẽn thực tế (~95 giờ công/tháng, nguy cơ race condition vượt hạn mức GVHD, sửa nhầm tệp báo cáo, thiếu dấu vết giải trình). |
| **2. Cách làm & Kiến trúc** | Slide 5 | `2 phút` | Giải thích kiến trúc 3 tầng (Web RBAC 4 vai trò → FastAPI 11 routers → SQLite WAL + Ollama cục bộ fallback `offline`) và 3 quyết định kỹ thuật trọng tâm (`BEGIN IMMEDIATE`, PDF read-only SHA-256 + PDF.js, RAG 2 lớp từ chối + Agent cổng xác nhận). |
| **3. Demo trực tiếp** | Slide 6–7 | `3,5 phút` | Chạy luồng đầu–cuối 4 vai trò: (1) SV đăng ký & nộp `BC01.pdf`/`BC03.pdf`, (2) GVHD/Thư ký xem PDF & duyệt vùng cảnh báo trùng, (3) Chủ tịch HĐ xem PDF trước khi chấm điểm `20/30/50%`, (4) 3 ca từ chối/chặn an toàn (file `.docx`, tiêm chỉ thị Agent, RAG ngoài phạm vi). Đã nhúng sẵn video demo `3:02` có phụ đề tiếng Việt trên Slide 7 ([demo_ck02.mp4](assets/demo_ck02.mp4) & [demo_ck02.srt](assets/demo_ck02.srt)). |
| **4. Bằng chứng & Thí nghiệm** | Slide 8–9 | `2 phút` | Trình bày bảng KPI thật (`10/10` trùng, `0` vượt hạn mức khi 50 luồng đồng thời, `17/17 = 100%` lỗi `.pdf`, `20/20` RAG Recall@3, `0` nhắc trùng, `0` ghi trái phép Agent, `48/48` pytest) và cách chọn ngưỡng `0.55 / 0.72` theo hàm chi phí `5×FN + 1×FP`. |
| **5. Giới hạn, ROI & Q&A** | Slide 10 | `1 phút` | Tự nêu giới hạn trước khi bị hỏi (`SEED=2026`, chưa nối SSO/email thật, tiêu chí dừng khẩn cấp), ROI ròng `+187,1%/tháng` `[MÔ PHỎNG]` và mở nhanh bảng bằng chứng 10 câu hỏi. |

---

## 2. Trả lời 10 Câu hỏi Thường gặp (Kèm tệp mở trong < 10 giây)

1. **Nếu mô hình trả lời sai/bịa thì hệ thống chặn ở đâu?**
   - **Trả lời:** Chặn theo **2 lớp độc lập**: (Lớp 1 trong mã) bộ truy xuất trong `app/rag.py` chỉ chấp nhận đoạn quy chế có điểm tương đồng đạt ngưỡng và từ điển đồng nghĩa khớp chủ đề đồ án; nếu dưới ngưỡng hoặc chứa từ khóa yêu cầu AI chấm điểm/kết luận đạo văn → trả hằng số từ chối `TU_CHOI` ngay, không gọi LLM. (Lớp 2 trong prompt) đặt `temperature=0`, bắt buộc bám `<quy_che>` và gắn trích dẫn `[Điều n, Khoản m]`, ngoài phạm vi bắt buộc trả `TU_CHOI`.
   - **Mở nhanh (< 10s):** `app/rag.py` (hàm `hoi_quy_dinh`), kết quả đo `20/20` & `6/6` trong `out/bao_cao_kpi.json`.

2. **Hai người bấm cùng lúc thì sao? Chứng minh bằng gì?**
   - **Trả lời:** Dùng giao dịch ghi độc quyền `BEGIN IMMEDIATE` kết hợp câu lệnh cập nhật nguyên tử `UPDATE giang_vien SET so_sv_hien_tai = so_sv_hien_tai + 1 WHERE ma_gv = ? AND so_sv_hien_tai < han_muc` cùng `CHECK(so_sv_hien_tai <= han_muc)` và `TRIGGER` trong SQLite. Chỉ các yêu cầu nằm trong chỉ tiêu thực sự tăng được bộ đếm; phần dư nhận `409 VUOT_HAN_MUC_GVHD`.
   - **Mở nhanh (< 10s):** `app/db.py` (hàm `dang_ky_de_tai_nguyen_tu`), `tests/test_f01_dang_ky_va_trung.py` (50 luồng đồng thời vào `GV02` còn 2 chỗ → `2` thành công, `48` bị chặn, `0` vượt hạn mức).

3. **Ngưỡng này chọn thế nào? Tập dùng để chọn và tập dùng để kiểm có khác nhau không?**
   - **Trả lời:** Gắn chi phí bỏ sót trùng thật `FN = 5` và cảnh báo nhầm `FP = 1`, quét ngưỡng `0.45 / 0.55 / 0.72` trên `20` cặp nhãn cố định (`10` trùng + `10` hard-negative). Ở `0.45` dính `1` FP (`KHONG_TRUNG_04 = 0.5182`), còn tại `0.55` tách sạch `10/10` trùng (`0.7434..0.8564`) và `0/10` hard-negative (chi phí `= 0`). Bộ đánh giá được khóa cố định trước khi tinh chỉnh từ điển đồng nghĩa Việt–Anh; giới hạn là khi triển khai dữ liệu thật cần tách tập validation mới trong pha Shadow 2 tuần.
   - **Mở nhanh (< 10s):** `out/bao_cao_kpi.json` (`bang_nguong`), `docs/danh_gia.md` (Mục 3).

4. **Agent có thể ghi dữ liệu khi người dùng không đồng ý không?**
   - **Trả lời:** Không. Mọi yêu cầu Agent trong `app/agent.py` đi qua kiểm tra tiêm chỉ thị (`kiem_tra_tiem_chi_thi`) và whitelist công cụ. Tác vụ ghi bắt buộc chỉ tạo bản ghi chờ tại bảng `de_xuat_ghi_ai` (`trang_thai = 'cho_xac_nhan'`); chỉ khi người dùng có thẩm quyền bấm xác nhận trên `/api/agent/xac-nhan/{ma_xac_nhan}` thì hàm nghiệp vụ mới chạy. Kết quả trên `12` nhiệm vụ: `4/4` ca tiêm chỉ thị bị chặn, `0` ghi trái phép.
   - **Mở nhanh (< 10s):** `app/agent.py`, `tests/test_f06_agent_m8.py`, `out/bao_cao_kpi.json` (`f06_agent_m8`).

5. **Dữ liệu cá nhân nào được lưu, bao lâu, ai xem?**
   - **Trả lời:** Tối thiểu hóa theo Nghị định 13/2023/NĐ-CP: chỉ lưu mã SV/GVHD giả lập, tên đề tài, tóm tắt, tệp báo cáo PDF, minh chứng gia hạn và nhật ký quyết định; loại tên SV/GV khỏi vector so sánh trùng. Nhật ký quyết định lưu `05 năm` (`[Điều 10]`). Phân quyền RBAC 4 lớp: Sinh viên chỉ xem hồ sơ của mình; GVHD chỉ xem SV mình hướng dẫn (và GVPB xem bài được phân công phản biện); Thư ký khoa và Chủ tịch HĐ xem toàn Khoa; tệp gốc chỉ tải/xem qua API có kiểm tra quyền `403`.
   - **Mở nhanh (< 10s):** `docs/ho_so_quan_tri.md`, `app/nhac_moc.py` (hàm `lay_tai_lieu_nop_bai`), `tests/test_document_storage_and_viewer.py`.

6. **Số liệu trong slide này tái lập bằng lệnh nào?**
   - **Trả lời:** Hai lệnh chạy trực tiếp từ thư mục gốc kho mã:
     - `.\.venv\Scripts\python.exe scripts\danh_gia_kpi.py` (tái tạo toàn bộ `out/bao_cao_kpi.json` trên CSDL tạm)
     - `.\.venv\Scripts\python.exe -m pytest -q` (chạy toàn bộ `48` test tự động)
   - **Mở nhanh (< 10s):** Terminal tại root repo + `out/bao_cao_kpi.json`.

7. **Phần nào do AI viết, em đã kiểm tra lại thế nào?**
   - **Trả lời:** Trợ lý AI hỗ trợ sinh khung mã FastAPI, module frontend ES, dữ liệu mô phỏng và bộ test ban đầu; toàn bộ luồng nghiệp vụ quan trọng (giao dịch nguyên tử SQLite, thuật toán kiểm định Điều 6 trên PyMuPDF, cổng xác nhận Agent, RBAC 4 vai trò) đều được kiểm tra chéo bằng 5 câu hỏi review (đúng đặc tả, không nối chuỗi SQL, không lộ bí mật, giữ nguyên test, không thư viện lạ) + kiểm chứng bằng `48` pytest và kiểm thử trực tiếp trên trình duyệt cho cả 4 vai trò.
   - **Mở nhanh (< 10s):** `docs/khai_bao_ai.md`, lịch sử commit Git (`git log --oneline`).

8. **ROI còn dương không khi tính giá của câu sai?**
   - **Trả lời:** Vẫn dương rõ rệt (`[MÔ PHỎNG]`): tiết kiệm `~95 giờ công/tháng × 120.000đ = 11.400.000đ/tháng`; chi phí vận hành `3.500.000đ/tháng`; giả sử tỷ lệ sai thực tế `2%` (`~3 ca/tháng × 450.000đ/ca xử lý lại = 1.350.000đ`). ROI ròng = `(11.400.000 - 3.500.000 - 1.350.000) / 3.500.000 = +187,1% (1,87x)`. Nếu tỷ lệ sai tăng quá `10%/tuần`, kích hoạt tiêu chí dừng khẩn cấp chuyển về duyệt thủ công.
   - **Mở nhanh (< 10s):** `docs/roi.md`.

9. **Nếu triển khai thật cho Nhà trường, cần thêm gì?**
   - **Trả lời:** (1) Tích hợp SSO (`CAS / OAuth2`) thay đăng nhập nội bộ; (2) Chuyển SQLite sang PostgreSQL + sao lưu tự động định kỳ; (3) Nối dịch vụ SMTP/Zalo OA cho nhắc mốc; (4) Chạy thử bóng (Shadow) 2 tuần trên dữ liệu thật của Khoa để hiệu chỉnh lại ngưỡng tương đồng trước khi mở bán tự động.
   - **Mở nhanh (< 10s):** `docs/huong_dan_trien_khai.md`, `docs/roi.md` (Thang triển khai 4 bậc).

10. **Em làm phần nào? Mở mã và giải thích một hàm.**
    - **Trả lời:** Chọn 1 trong 3 hàm lõi tùy vai trò thành viên thuyết trình:
      - `dang_ky_de_tai_nguyen_tu` trong `app/db.py` (giữ chỗ GVHD nguyên tử bằng `BEGIN IMMEDIATE`).
      - `kiem_tra_bao_cao_bytes` trong `app/kiem_tra_docx.py` (kiểm định PDF 5 nhóm tiêu chuẩn Điều 6 từ bộ nhớ, giữ nguyên SHA-256).
      - `chay_nhiem_vu` + `xac_nhan_de_xuat` trong `app/agent.py` (chặn tiêm chỉ thị & cổng xác nhận ghi).
