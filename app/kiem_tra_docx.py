"""Kiểm tra định dạng báo cáo .docx theo Quy chế (F2 — Điều 5, 6, 7).

Nguyên tắc bắt buộc:
  - Chỉ đọc tệp từ bộ nhớ (BytesIO), tuyệt đối không chỉnh sửa thay tệp gốc của sinh viên.
  - Mọi lỗi đều trả kèm vị trí cụ thể và điều khoản viện dẫn.
"""
import hashlib
import io
import re
import unicodedata

from docx import Document

from .dang_ky import LoiNghiepVu

MUC_BAT_BUOC = [
    ("Lời cam đoan", ("lời cam đoan",)),
    ("Mục lục", ("mục lục",)),
    ("Mở đầu / Chương 1", ("mở đầu", "chương 1")),
    ("Kết luận", ("kết luận",)),
    ("Tài liệu tham khảo", ("tài liệu tham khảo",)),
]


def _chuan(s: str) -> str:
    return unicodedata.normalize("NFC", s.strip().lower())


def _lay_ten_phong(run, para, normal_style) -> str | None:
    if run.font and run.font.name:
        return run.font.name
    if para.style and para.style.font and para.style.font.name:
        return para.style.font.name
    if normal_style and normal_style.font and normal_style.font.name:
        return normal_style.font.name
    return None


def _lay_co_chu_pt(run, para, normal_style) -> float | None:
    for obj in (run.font, para.style.font if para.style else None, normal_style.font if normal_style else None):
        if obj and obj.size is not None:
            return round(obj.size.pt, 1)
    return None


def _kiem_tra_le(doc: Document) -> list[dict]:
    loi = []
    for idx, sec in enumerate(doc.sections, start=1):
        vi_tri = f"Section {idx}"
        trai = round(sec.left_margin.cm, 2) if sec.left_margin else 0.0
        phai = round(sec.right_margin.cm, 2) if sec.right_margin else 0.0
        tren = round(sec.top_margin.cm, 2) if sec.top_margin else 0.0
        duoi = round(sec.bottom_margin.cm, 2) if sec.bottom_margin else 0.0

        if not (3.0 <= trai <= 3.5):
            loi.append({
                "loai_loi": "le_trang",
                "vi_tri": vi_tri,
                "mo_ta": f"Lề trái hiện tại {trai} cm (quy định 3,0–3,5 cm).",
                "quy_dinh": "Điều 5",
            })
        for ten, gia_tri in [("Lề phải", phai), ("Lề trên", tren), ("Lề dưới", duoi)]:
            if not (2.0 <= gia_tri <= 2.5):
                loi.append({
                    "loai_loi": "le_trang",
                    "vi_tri": vi_tri,
                    "mo_ta": f"{ten} hiện tại {gia_tri} cm (quy định 2,0–2,5 cm).",
                    "quy_dinh": "Điều 5",
                })
    return loi


def _kiem_tra_phong_va_co_chu(doc: Document) -> list[dict]:
    loi = []
    normal_style = doc.styles["Normal"] if "Normal" in doc.styles else None
    da_bao_phong = False
    da_bao_co = False

    for idx, para in enumerate(doc.paragraphs, start=1):
        noi_dung = para.text.strip()
        if not noi_dung:
            continue
        ten_style = (para.style.name or "").lower() if para.style else ""
        la_tieu_de = ten_style.startswith("heading")

        runs = para.runs if para.runs else [type("_R", (), {"font": None, "text": noi_dung})()]
        for run in runs:
            if not getattr(run, "text", "").strip():
                continue
            phong = _lay_ten_phong(run, para, normal_style)
            if phong and phong.lower() != "times new roman" and not da_bao_phong:
                loi.append({
                    "loai_loi": "phong_chu",
                    "vi_tri": f"Đoạn {idx} ('{noi_dung[:40]}')",
                    "mo_ta": f"Phông chữ '{phong}' không đúng chuẩn Times New Roman.",
                    "quy_dinh": "Điều 6",
                })
                da_bao_phong = True

            if not la_tieu_de:
                co = _lay_co_chu_pt(run, para, normal_style)
                if co is not None and not (12.5 <= co <= 13.5) and not da_bao_co:
                    loi.append({
                        "loai_loi": "co_chu",
                        "vi_tri": f"Đoạn {idx} ('{noi_dung[:40]}')",
                        "mo_ta": f"Cỡ chữ thân bài {co} pt (quy định 13 pt).",
                        "quy_dinh": "Điều 6",
                    })
                    da_bao_co = True
    return loi


def _kiem_tra_muc_va_trich_dan(doc: Document) -> list[dict]:
    loi = []
    van_ban_muc = [_chuan(p.text) for p in doc.paragraphs if p.text.strip() and "..." not in p.text and "…" not in p.text]

    for ten_muc, tu_khoa_muc in MUC_BAT_BUOC:
        if not any(any(line.startswith(tk) or tk in line for tk in tu_khoa_muc) for line in van_ban_muc):
            loi.append({
                "loai_loi": "thieu_muc",
                "vi_tri": "Cấu trúc toàn tài liệu",
                "mo_ta": f"Thiếu mục bắt buộc '{ten_muc}'.",
                "quy_dinh": "Điều 7",
            })

    # Tách phần thân bài và phần Tài liệu tham khảo để đối chiếu trích dẫn [n]
    vi_tri_tltk = None
    for idx, p in enumerate(doc.paragraphs):
        if _chuan(p.text).startswith("tài liệu tham khảo"):
            vi_tri_tltk = idx
            break

    if vi_tri_tltk is not None:
        than_bai = doc.paragraphs[:vi_tri_tltk]
        phan_tltk = "\n".join(p.text for p in doc.paragraphs[vi_tri_tltk + 1:])
        ma_tltk = set(re.findall(r"\[(\d+)\]", phan_tltk))
        for idx, p in enumerate(than_bai, start=1):
            for so in re.findall(r"\[(\d+)\]", p.text):
                if so not in ma_tltk:
                    loi.append({
                        "loai_loi": "trich_dan",
                        "vi_tri": f"Đoạn {idx} ('{p.text.strip()[:40]}')",
                        "mo_ta": f"Trích dẫn [{so}] trong nội dung chưa có nguồn tương ứng ở Tài liệu tham khảo.",
                        "quy_dinh": "Điều 7",
                    })
    return loi


def kiem_tra_docx(noi_dung_bytes: bytes, ten_tep: str = "bao_cao.docx") -> dict:
    """Phân tích tệp .docx trên bộ nhớ, trả về danh sách lỗi kèm vị trí (không sửa tệp gốc)."""
    if not ten_tep.lower().endswith(".docx") or not noi_dung_bytes.startswith(b"PK"):
        raise LoiNghiepVu(422, "TEP_KHONG_HOP_LE")
    try:
        doc = Document(io.BytesIO(noi_dung_bytes))
    except Exception:
        raise LoiNghiepVu(422, "TEP_KHONG_HOP_LE")

    loi_phat_hien = (
        _kiem_tra_le(doc)
        + _kiem_tra_phong_va_co_chu(doc)
        + _kiem_tra_muc_va_trich_dan(doc)
    )
    return {
        "ten_tep": ten_tep,
        "sha256": hashlib.sha256(noi_dung_bytes).hexdigest(),
        "hop_le": len(loi_phat_hien) == 0,
        "so_loi": len(loi_phat_hien),
        "ghi_chu": "Chỉ kiểm tra và báo lỗi kèm vị trí, không sửa thay tệp gốc.",
        "loi_phat_hien": loi_phat_hien,
    }
