"""F02 — Kiểm tra định dạng báo cáo đồ án tốt nghiệp (.docx) theo [Điều 6].

Nguyên tắc:
- Chỉ đọc dữ liệu trong bộ nhớ (`io.BytesIO`), tuyệt đối không sửa đổi tệp gốc.
- Báo cáo đầy đủ mã SHA-256 của dữ liệu đã kiểm tra, danh sách lỗi kèm vị trí cụ thể và điều khoản quy định.
"""
import hashlib
import io
import re
import unicodedata
from zipfile import BadZipFile

from docx import Document
from docx.oxml.ns import qn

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


def _lay_ten_phong_run(run, para, normal_style) -> str | None:
    if run.font.name:
        return run.font.name
    rPr = run._r.find(qn("w:rPr"))
    if rPr is not None:
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is not None:
            for attr in ("w:ascii", "w:hAnsi", "w:cs"):
                val = rFonts.get(qn(attr))
                if val:
                    return val
    if para.style and para.style.font and para.style.font.name:
        return para.style.font.name
    if normal_style and normal_style.font and normal_style.font.name:
        return normal_style.font.name
    return None


def _lay_co_chu_run(run, para, normal_style) -> float | None:
    if run.font.size is not None:
        return float(run.font.size.pt)
    if para.style and para.style.font and para.style.font.size is not None:
        return float(para.style.font.size.pt)
    if normal_style and normal_style.font and normal_style.font.size is not None:
        return float(normal_style.font.size.pt)
    return None


def _lay_gian_dong(para, normal_style) -> float | None:
    ls = para.paragraph_format.line_spacing
    if ls is not None:
        try:
            return float(ls)
        except (TypeError, ValueError):
            pass
    if para.style and para.style.paragraph_format and para.style.paragraph_format.line_spacing is not None:
        try:
            return float(para.style.paragraph_format.line_spacing)
        except (TypeError, ValueError):
            pass
    if normal_style and normal_style.paragraph_format and normal_style.paragraph_format.line_spacing is not None:
        try:
            return float(normal_style.paragraph_format.line_spacing)
        except (TypeError, ValueError):
            pass
    return None


def _la_tieu_de_muc(para) -> bool:
    ten_style = (para.style.name or "").lower() if para.style else ""
    return "heading" in ten_style or "title" in ten_style or "toc" in ten_style


def kiem_tra_bao_cao_bytes(raw_bytes: bytes, ten_tep: str = "bao_cao.docx") -> dict:
    """Kiểm tra tệp .docx từ bytes trong bộ nhớ, trả về danh sách lỗi và vị trí."""
    if not raw_bytes:
        raise ValueError("Tệp báo cáo rỗng.")

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    try:
        doc = Document(io.BytesIO(raw_bytes))
    except (BadZipFile, Exception) as exc:
        raise ValueError(f"Không thể đọc tệp .docx hợp lệ: {exc}") from exc

    loi_list: list[dict] = []

    # 1. Kiểm tra khổ giấy A4 và 4 lề trang [Điều 6, Khoản 1]
    for idx_sec, sec in enumerate(doc.sections, start=1):
        rong = round(sec.page_width.cm, 2) if sec.page_width else 0.0
        cao = round(sec.page_height.cm, 2) if sec.page_height else 0.0
        if not (20.7 <= rong <= 21.3 and 29.4 <= cao <= 30.0):
            loi_list.append({
                "loai_loi": "kho_giay",
                "vi_tri": f"Phần {idx_sec}",
                "hien_tai": f"{rong} x {cao} cm",
                "yeu_cau": "A4 (21.0 x 29.7 cm)",
                "dieu_khoan": "Điều 6, Khoản 1",
                "mo_ta": f"Khổ giấy tại phần {idx_sec} là {rong}x{cao} cm, không đúng chuẩn A4.",
            })

        le_checks = [
            ("Lề trái", sec.left_margin.cm if sec.left_margin else 0.0, 3.5),
            ("Lề phải", sec.right_margin.cm if sec.right_margin else 0.0, 2.0),
            ("Lề trên", sec.top_margin.cm if sec.top_margin else 0.0, 2.5),
            ("Lề dưới", sec.bottom_margin.cm if sec.bottom_margin else 0.0, 2.5),
        ]
        for ten_le, gia_tri, chuan in le_checks:
            gt = round(gia_tri, 2)
            if abs(gt - chuan) > 0.15:
                loi_list.append({
                    "loai_loi": "le_trang",
                    "vi_tri": f"Phần {idx_sec} · {ten_le}",
                    "hien_tai": f"{gt:.2f} cm",
                    "yeu_cau": f"{chuan:.1f} cm (±0.15 cm)",
                    "dieu_khoan": "Điều 6, Khoản 1",
                    "mo_ta": f"{ten_le} đang đặt {gt:.2f} cm, quy định yêu cầu {chuan:.1f} cm.",
                })

    # 2. Kiểm tra phông chữ, cỡ chữ, giãn dòng trên các đoạn nội dung [Điều 6, Khoản 2]
    normal_style = doc.styles["Normal"] if "Normal" in doc.styles else None
    loi_phong_da_ghi: set[tuple[int, str]] = set()
    loi_co_da_ghi: set[tuple[int, float]] = set()
    loi_gian_dong_count = 0

    for idx_p, para in enumerate(doc.paragraphs, start=1):
        vb = para.text.strip()
        if not vb:
            continue
        la_heading = _la_tieu_de_muc(para)

        for run in para.runs:
            if not run.text.strip():
                continue
            ten_phong = _lay_ten_phong_run(run, para, normal_style)
            if ten_phong and ten_phong.strip().lower() != "times new roman":
                khoa = (idx_p, ten_phong.strip())
                if khoa not in loi_phong_da_ghi and len(loi_phong_da_ghi) < 10:
                    loi_phong_da_ghi.add(khoa)
                    loi_list.append({
                        "loai_loi": "phong_chu",
                        "vi_tri": f"Đoạn {idx_p}: '{vb[:45]}...'",
                        "hien_tai": ten_phong.strip(),
                        "yeu_cau": "Times New Roman",
                        "dieu_khoan": "Điều 6, Khoản 2",
                        "mo_ta": f"Đoạn {idx_p} dùng phông '{ten_phong.strip()}' thay vì 'Times New Roman'.",
                    })

            if not la_heading:
                co_chu = _lay_co_chu_run(run, para, normal_style)
                if co_chu is not None and not (12.5 <= co_chu <= 13.5):
                    khoa_co = (idx_p, round(co_chu, 1))
                    if khoa_co not in loi_co_da_ghi and len(loi_co_da_ghi) < 10:
                        loi_co_da_ghi.add(khoa_co)
                        loi_list.append({
                            "loai_loi": "co_chu",
                            "vi_tri": f"Đoạn {idx_p}: '{vb[:45]}...'",
                            "hien_tai": f"{co_chu:.1f} pt",
                            "yeu_cau": "13 pt",
                            "dieu_khoan": "Điều 6, Khoản 2",
                            "mo_ta": f"Cỡ chữ nội dung tại đoạn {idx_p} là {co_chu:.1f} pt (quy định 13 pt).",
                        })

        if not la_heading:
            gd = _lay_gian_dong(para, normal_style)
            if gd is not None and not (1.35 <= gd <= 1.65) and loi_gian_dong_count < 10:
                loi_gian_dong_count += 1
                loi_list.append({
                    "loai_loi": "gian_dong",
                    "vi_tri": f"Đoạn {idx_p}: '{vb[:45]}...'",
                    "hien_tai": f"{gd:.2f}",
                    "yeu_cau": "1.5",
                    "dieu_khoan": "Điều 6, Khoản 2",
                    "mo_ta": f"Giãn dòng đoạn {idx_p} là {gd:.2f}, quy định yêu cầu 1.5.",
                })

    # 3. Kiểm tra các mục bắt buộc [Điều 6, Khoản 3]
    doan_chuan = [_chuan_hoa(p.text) for p in doc.paragraphs if p.text.strip()]
    chi_so_tltk = None
    for idx_p, p in enumerate(doc.paragraphs):
        txt = _chuan_hoa(p.text)
        if txt.startswith("tài liệu tham khảo") or txt.startswith("tai lieu tham khao"):
            chi_so_tltk = idx_p
            break

    for ten_muc, tu_khoa_muc in MUC_BAT_BUOC:
        tim_thay = any(
            any(tk in d for tk in tu_khoa_muc)
            for d in doan_chuan
        )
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
    than_bai_paras = doc.paragraphs[:chi_so_tltk] if chi_so_tltk is not None else doc.paragraphs
    tltk_paras = doc.paragraphs[chi_so_tltk + 1 :] if chi_so_tltk is not None else []

    trich_dan_than: list[tuple[int, str]] = []
    for idx_p, p in enumerate(than_bai_paras, start=1):
        for m in re.findall(r"\[(\d+)\]", p.text):
            trich_dan_than.append((idx_p, m))

    nguon_tltk: set[str] = set()
    for p in tltk_paras:
        for m in re.findall(r"^\s*\[(\d+)\]", p.text):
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
        for idx_p, ma in trich_dan_than:
            if ma not in nguon_tltk and ma not in da_bao_thieu:
                da_bao_thieu.add(ma)
                loi_list.append({
                    "loai_loi": "trich_dan_thieu_nguon",
                    "vi_tri": f"Đoạn {idx_p} (trích dẫn [{ma}])",
                    "hien_tai": f"[{ma}] chưa có trong Tài liệu tham khảo",
                    "yeu_cau": f"Bổ sung mục [{ma}] vào phần Tài liệu tham khảo",
                    "dieu_khoan": "Điều 6, Khoản 4",
                    "mo_ta": f"Trích dẫn [{ma}] tại đoạn {idx_p} không tìm thấy nguồn tương ứng trong Tài liệu tham khảo.",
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


def trich_xuat_xem_truoc_docx(
    raw_bytes: bytes,
    ten_tep: str = "bao_cao.docx",
    max_doan: int = 120,
) -> dict:
    """Đọc chỉ đọc nội dung văn bản, mục lục, bảng biểu và kết quả kiểm định Điều 6 để hiển thị trực tiếp."""
    kiem_dinh = kiem_tra_bao_cao_bytes(raw_bytes, ten_tep=ten_tep)
    doc = Document(io.BytesIO(raw_bytes))

    muc_luc: list[str] = []
    doan_van: list[dict] = []
    tong_doan = 0
    tong_tu = 0

    for idx_p, para in enumerate(doc.paragraphs, start=1):
        vb = para.text.strip()
        if not vb:
            continue
        tong_doan += 1
        tong_tu += len(vb.split())
        la_tieu_de = _la_tieu_de_muc(para) or bool(
            re.match(r"^(chương\s+\d+|lời cam đoan|tóm tắt|mục lục|mở đầu|kết luận|tài liệu tham khảo|\d+\.\d*\s+[A-ZÀ-Ỹ])", vb, re.IGNORECASE)
        )
        if la_tieu_de and len(muc_luc) < 40 and len(vb) <= 140:
            muc_luc.append(vb)
        if len(doan_van) < max_doan:
            doan_van.append({
                "thu_tu": idx_p,
                "la_tieu_de": la_tieu_de,
                "noi_dung": vb,
            })

    bang_tom_tat: list[list[list[str]]] = []
    for tbl in doc.tables[:5]:
        hang_list: list[list[str]] = []
        for row in tbl.rows[:10]:
            hang_list.append([" ".join(cell.text.split())[:120] for cell in row.cells[:8]])
        if hang_list:
            bang_tom_tat.append(hang_list)

    return {
        "ten_tep": ten_tep,
        "sha256": kiem_dinh["sha256"],
        "tong_doan": tong_doan,
        "tong_bang": len(doc.tables),
        "tong_tu": tong_tu,
        "bi_cat_bot": tong_doan > max_doan,
        "muc_luc": muc_luc,
        "doan_van": doan_van,
        "bang_tom_tat": bang_tom_tat,
        "kiem_dinh_docx": kiem_dinh,
    }
