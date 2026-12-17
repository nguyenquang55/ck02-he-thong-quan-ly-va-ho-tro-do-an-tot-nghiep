"""F02 — Kiểm tra định dạng báo cáo đồ án tốt nghiệp (.pdf) theo [Điều 6].

Nguyên tắc:
- Chỉ đọc dữ liệu trong bộ nhớ (`stream=raw_bytes`), tuyệt đối không sửa đổi tệp gốc.
- Báo cáo đầy đủ mã SHA-256 của dữ liệu đã kiểm tra, danh sách lỗi kèm vị trí cụ thể và điều khoản quy định.
"""
import hashlib
import re
import unicodedata

import pymupdf

PT_TO_CM = 2.54 / 72.0

MUC_BAT_BUOC = [
    ("Lời cam đoan", ["lời cam đoan", "cam đoan"]),
    ("Tóm tắt", ["tóm tắt", "tom tat"]),
    ("Mục lục", ["mục lục", "muc luc"]),
    ("Mở đầu", ["mở đầu", "chương 1", "dat van de", "đặt vấn đề"]),
    ("Kết luận", ["kết luận", "kết luận và kiến nghị"]),
    ("Tài liệu tham khảo", ["tài liệu tham khảo", "tai lieu tham khao"]),
]


def _chuan_hoa(vb: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", vb).strip().lower())


def _la_tieu_de_dong(spans: list[dict], text: str) -> bool:
    if not spans:
        return False
    max_size = max(float(s.get("size", 0.0)) for s in spans)
    if max_size >= 14.5:
        return True
    ch = _chuan_hoa(text)
    if any(ch == kw or ch.startswith(f"{kw}:") for _, kws in MUC_BAT_BUOC for kw in kws):
        return True
    return bool(re.match(r"^(chương\s+\d+|lời cam đoan|tóm tắt|mục lục|mở đầu|kết luận|tài liệu tham khảo)\b", ch))


def _ten_phong_hien_thi(font_name: str) -> str:
    raw = (font_name or "").strip()
    if "+" in raw and len(raw.split("+", 1)[0]) == 6:
        raw = raw.split("+", 1)[1]
    return raw or "Không xác định"


def _la_times_new_roman(font_name: str) -> bool:
    fn = _ten_phong_hien_thi(font_name).lower()
    return "times" in fn


def kiem_tra_bao_cao_bytes(raw_bytes: bytes, ten_tep: str = "bao_cao.pdf") -> dict:
    """Kiểm tra tệp .pdf từ bytes trong bộ nhớ, trả về danh sách lỗi và vị trí."""
    if not raw_bytes:
        raise ValueError("Tệp báo cáo rỗng.")

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    try:
        doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Không thể đọc tệp .pdf hợp lệ: {exc}") from exc

    try:
        if doc.page_count == 0:
            raise ValueError("Tệp PDF không chứa trang nào.")

        loi_list: list[dict] = []
        cac_dong_van_ban: list[str] = []

        loi_phong_da_ghi: set[tuple[int, str]] = set()
        loi_co_da_ghi: set[tuple[int, float]] = set()
        loi_gian_dong_count = 0
        idx_doan_toan_bai = 0

        for idx_trang, page in enumerate(doc, start=1):
            rong = round(page.rect.width * PT_TO_CM, 2)
            cao = round(page.rect.height * PT_TO_CM, 2)
            if not (20.7 <= rong <= 21.3 and 29.4 <= cao <= 30.0) and len(loi_list) < 20:
                loi_list.append({
                    "loai_loi": "kho_giay",
                    "vi_tri": f"Trang {idx_trang}",
                    "hien_tai": f"{rong} x {cao} cm",
                    "yeu_cau": "A4 (21.0 x 29.7 cm)",
                    "dieu_khoan": "Điều 6, Khoản 1",
                    "mo_ta": f"Khổ giấy tại trang {idx_trang} là {rong}x{cao} cm, không đúng chuẩn A4.",
                })

            page_dict = page.get_text("dict")
            blocks = page_dict.get("blocks", [])

            min_x0 = None
            max_x1 = None
            min_y0 = None
            max_y1 = None
            dong_trang: list[tuple[float, float, float, float, float, str, bool]] = []

            for blk in blocks:
                if blk.get("type", 0) != 0:
                    continue
                for ln in blk.get("lines", []):
                    spans = [s for s in ln.get("spans", []) if s.get("text", "").strip()]
                    if not spans:
                        continue
                    text = " ".join(s.get("text", "").strip() for s in spans).strip()
                    if not text:
                        continue
                    cac_dong_van_ban.append(text)
                    idx_doan_toan_bai += 1

                    x0, y0, x1, y1 = ln["bbox"]
                    min_x0 = x0 if min_x0 is None else min(min_x0, x0)
                    max_x1 = x1 if max_x1 is None else max(max_x1, x1)
                    min_y0 = y0 if min_y0 is None else min(min_y0, y0)
                    max_y1 = y1 if max_y1 is None else max(max_y1, y1)

                    la_heading = _la_tieu_de_dong(spans, text)
                    main_span = max(spans, key=lambda s: len(s.get("text", "")))
                    main_size = round(float(main_span.get("size", 13.0)), 1)
                    dong_trang.append((x0, y0, x1, y1, main_size, text, la_heading))

                    for sp in spans:
                        ten_phong = _ten_phong_hien_thi(sp.get("font", ""))
                        if not _la_times_new_roman(ten_phong):
                            khoa = (idx_doan_toan_bai, ten_phong)
                            if khoa not in loi_phong_da_ghi and len(loi_phong_da_ghi) < 10:
                                loi_phong_da_ghi.add(khoa)
                                loi_list.append({
                                    "loai_loi": "phong_chu",
                                    "vi_tri": f"Trang {idx_trang} · Dòng {idx_doan_toan_bai}: '{text[:40]}...'",
                                    "hien_tai": ten_phong,
                                    "yeu_cau": "Times New Roman",
                                    "dieu_khoan": "Điều 6, Khoản 2",
                                    "mo_ta": f"Dòng {idx_doan_toan_bai} (Trang {idx_trang}) dùng phông '{ten_phong}' thay vì 'Times New Roman'.",
                                })

                        if not la_heading:
                            co_chu = round(float(sp.get("size", 0.0)), 1)
                            if co_chu > 0 and not (12.4 <= co_chu <= 13.6):
                                khoa_co = (idx_doan_toan_bai, co_chu)
                                if khoa_co not in loi_co_da_ghi and len(loi_co_da_ghi) < 10:
                                    loi_co_da_ghi.add(khoa_co)
                                    loi_list.append({
                                        "loai_loi": "co_chu",
                                        "vi_tri": f"Trang {idx_trang} · Dòng {idx_doan_toan_bai}: '{text[:40]}...'",
                                        "hien_tai": f"{co_chu:.1f} pt",
                                        "yeu_cau": "13 pt",
                                        "dieu_khoan": "Điều 6, Khoản 2",
                                        "mo_ta": f"Cỡ chữ nội dung tại trang {idx_trang}, dòng {idx_doan_toan_bai} là {co_chu:.1f} pt (quy định 13 pt).",
                                    })

            # Kiểm tra 4 lề trang trên trang có nội dung [Điều 6, Khoản 1]
            if min_x0 is not None and min_y0 is not None and max_x1 is not None and max_y1 is not None:
                le_trai = round(min_x0 * PT_TO_CM, 2)
                le_phai = round((page.rect.width - max_x1) * PT_TO_CM, 2)
                le_tren = round(min_y0 * PT_TO_CM, 2)
                le_duoi = round((page.rect.height - max_y1) * PT_TO_CM, 2)

                if abs(le_trai - 3.5) > 0.30:
                    loi_list.append({
                        "loai_loi": "le_trang",
                        "vi_tri": f"Trang {idx_trang} · Lề trái",
                        "hien_tai": f"{le_trai:.2f} cm",
                        "yeu_cau": "3.5 cm (±0.30 cm)",
                        "dieu_khoan": "Điều 6, Khoản 1",
                        "mo_ta": f"Lề trái trang {idx_trang} đang đặt {le_trai:.2f} cm, quy định yêu cầu 3.5 cm.",
                    })
                # Chỉ đánh giá lề phải khi có dòng văn bản dài trải qua vùng nội dung (>10 cm)
                co_dong_dai = any((d[2] - d[0]) * PT_TO_CM >= 10.0 for d in dong_trang)
                if co_dong_dai and (le_phai < 1.65 or le_phai > 2.60):
                    loi_list.append({
                        "loai_loi": "le_trang",
                        "vi_tri": f"Trang {idx_trang} · Lề phải",
                        "hien_tai": f"{le_phai:.2f} cm",
                        "yeu_cau": "2.0 cm (±0.35 cm)",
                        "dieu_khoan": "Điều 6, Khoản 1",
                        "mo_ta": f"Lề phải trang {idx_trang} đang đặt {le_phai:.2f} cm, quy định yêu cầu 2.0 cm.",
                    })
                if abs(le_tren - 2.5) > 0.35:
                    loi_list.append({
                        "loai_loi": "le_trang",
                        "vi_tri": f"Trang {idx_trang} · Lề trên",
                        "hien_tai": f"{le_tren:.2f} cm",
                        "yeu_cau": "2.5 cm (±0.35 cm)",
                        "dieu_khoan": "Điều 6, Khoản 1",
                        "mo_ta": f"Lề trên trang {idx_trang} đang đặt {le_tren:.2f} cm, quy định yêu cầu 2.5 cm.",
                    })
                if le_duoi < 2.15:
                    loi_list.append({
                        "loai_loi": "le_trang",
                        "vi_tri": f"Trang {idx_trang} · Lề dưới",
                        "hien_tai": f"{le_duoi:.2f} cm",
                        "yeu_cau": "≥ 2.5 cm",
                        "dieu_khoan": "Điều 6, Khoản 1",
                        "mo_ta": f"Nội dung trang {idx_trang} tràn xuống vùng lề dưới ({le_duoi:.2f} cm < 2.5 cm).",
                    })

            # Kiểm tra giãn dòng giữa các dòng nội dung liền kề cùng cỡ chữ [Điều 6, Khoản 2]
            for i in range(1, len(dong_trang)):
                p_x0, p_y0, _, _, p_size, p_txt, p_head = dong_trang[i - 1]
                c_x0, c_y0, _, _, c_size, c_txt, c_head = dong_trang[i]
                if p_head or c_head or abs(p_size - c_size) > 0.5 or abs(c_x0 - p_x0) > 25.0:
                    continue
                dy = c_y0 - p_y0
                if dy <= 0 or c_size <= 0:
                    continue
                ratio = round(dy / c_size, 2)
                # Chỉ đo giữa 2 dòng cùng đoạn (dòng trước chưa kết thúc câu bằng dấu . : ? !) để tránh nhầm khoảng cách giữa các đoạn
                la_cung_doan = not p_txt.rstrip().endswith((".", ":", "?", "!"))
                if la_cung_doan and not (1.30 <= ratio <= 1.72) and loi_gian_dong_count < 10:
                    loi_gian_dong_count += 1
                    loi_list.append({
                        "loai_loi": "gian_dong",
                        "vi_tri": f"Trang {idx_trang}: '{c_txt[:40]}...'",
                        "hien_tai": f"{ratio:.2f}",
                        "yeu_cau": "1.5",
                        "dieu_khoan": "Điều 6, Khoản 2",
                        "mo_ta": f"Giãn dòng tại trang {idx_trang} là {ratio:.2f}, quy định yêu cầu 1.5.",
                    })

        # 3. Kiểm tra các mục bắt buộc [Điều 6, Khoản 3]
        doan_chuan = [_chuan_hoa(d) for d in cac_dong_van_ban if d.strip()]
        chi_so_tltk = None
        for idx_d, d in enumerate(cac_dong_van_ban):
            txt = _chuan_hoa(d)
            if txt.startswith("tài liệu tham khảo") or txt.startswith("tai lieu tham khao"):
                chi_so_tltk = idx_d
                break

        for ten_muc, tu_khoa_muc in MUC_BAT_BUOC:
            tim_thay = any(any(tk in d for tk in tu_khoa_muc) for d in doan_chuan)
            if not tim_thay:
                loi_list.append({
                    "loai_loi": "thieu_muc",
                    "vi_tri": "Cấu trúc toàn tài liệu",
                    "hien_tai": f"Thiếu mục '{ten_muc}'",
                    "yeu_cau": f"Có đầy đủ mục '{ten_muc}'",
                    "dieu_khoan": "Điều 6, Khoản 3",
                    "mo_ta": f"Không tìm thấy mục bắt buộc '{ten_muc}' trong báo cáo.",
                })

        # 4. Kiểm tra tính khớp trích dẫn [1], [2]... [Điều 6, Khoản 4]
        than_bai_lines = cac_dong_van_ban[:chi_so_tltk] if chi_so_tltk is not None else cac_dong_van_ban
        tltk_lines = cac_dong_van_ban[chi_so_tltk + 1 :] if chi_so_tltk is not None else []

        trich_dan_than: list[tuple[int, str]] = []
        for idx_d, d in enumerate(than_bai_lines, start=1):
            for m in re.findall(r"\[(\d+)\]", d):
                trich_dan_than.append((idx_d, m))

        nguon_tltk: set[str] = set()
        for d in tltk_lines:
            for m in re.findall(r"^\s*\[(\d+)\]", d):
                nguon_tltk.add(m)

        if chi_so_tltk is not None and not trich_dan_than:
            loi_list.append({
                "loai_loi": "khong_co_trich_dan",
                "vi_tri": "Phần nội dung chính (trước Tài liệu tham khảo)",
                "hien_tai": "0 trích dẫn [k]",
                "yeu_cau": "Có trích dẫn dạng [1], [2]... khớp với Tài liệu tham khảo",
                "dieu_khoan": "Điều 6, Khoản 4",
                "mo_ta": "Báo cáo có mục Tài liệu tham khảo nhưng thân bài không có trích dẫn nào dạng [k].",
            })

        if chi_so_tltk is not None and trich_dan_than:
            da_bao_thieu = set()
            for idx_d, ma in trich_dan_than:
                if ma not in nguon_tltk and ma not in da_bao_thieu:
                    da_bao_thieu.add(ma)
                    loi_list.append({
                        "loai_loi": "trich_dan_thieu_nguon",
                        "vi_tri": f"Dòng {idx_d} (trích dẫn [{ma}])",
                        "hien_tai": f"[{ma}] chưa có trong Tài liệu tham khảo",
                        "yeu_cau": f"Bổ sung mục [{ma}] vào phần Tài liệu tham khảo",
                        "dieu_khoan": "Điều 6, Khoản 4",
                        "mo_ta": f"Trích dẫn [{ma}] tại dòng {idx_d} không tìm thấy nguồn tương ứng trong Tài liệu tham khảo.",
                    })

        loai_duy_nhat = sorted({l["loai_loi"] for l in loi_list})
        return {
            "ten_tep": ten_tep,
            "sha256": sha256,
            "khong_sua_tep": True,
            "dat_chuan": len(loi_list) == 0,
            "tong_loi": len(loi_list),
            "loai_loi_phat_hien": loai_duy_nhat,
            "chi_tiet_loi": loi_list,
        }
    finally:
        doc.close()


def trich_xuat_xem_truoc_pdf(
    raw_bytes: bytes,
    ten_tep: str = "bao_cao.pdf",
) -> dict:
    """Trích xuất thông tin tóm tắt PDF (số trang, số từ, mục lục, kiểm định Điều 6) kèm kiểm định chỉ đọc."""
    kiem_dinh = kiem_tra_bao_cao_bytes(raw_bytes, ten_tep=ten_tep)
    doc = pymupdf.open(stream=raw_bytes, filetype="pdf")
    try:
        muc_luc: list[str] = []
        tong_doan = 0
        tong_tu = 0
        for page in doc:
            txt = page.get_text("text") or ""
            for line in txt.splitlines():
                s = line.strip()
                if not s:
                    continue
                tong_doan += 1
                tong_tu += len(s.split())
                ch = _chuan_hoa(s)
                if (
                    len(muc_luc) < 40
                    and len(s) <= 140
                    and re.match(r"^(chương\s+\d+|lời cam đoan|tóm tắt|mục lục|mở đầu|kết luận|tài liệu tham khảo)\b", ch)
                ):
                    muc_luc.append(s)
        return {
            "ten_tep": ten_tep,
            "loai_tep": "pdf",
            "sha256": kiem_dinh["sha256"],
            "tong_trang": doc.page_count,
            "tong_doan": tong_doan,
            "tong_tu": tong_tu,
            "muc_luc": muc_luc,
            "kiem_dinh_docx": kiem_dinh,
        }
    finally:
        doc.close()


# Giữ alias tương thích tên hàm cũ
trich_xuat_xem_truoc_docx = trich_xuat_xem_truoc_pdf
