"""Xuất toàn bộ hồ sơ quản lý nhóm & tài liệu kỹ thuật sang định dạng Word (.docx) chuẩn A4.

Chạy:
    python scripts/xuat_tai_lieu_docx.py
Đầu ra:
    docs/docx/*.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT_DIR = DOCS / "docx"

ACCENT_HEX = "82141A"
ACCENT_RGB = RGBColor(0x82, 0x14, 0x1A)
INK_900 = RGBColor(0x0F, 0x17, 0x2A)
INK_700 = RGBColor(0x33, 0x41, 0x55)
INK_500 = RGBColor(0x64, 0x74, 0x8B)
ROW_ALT_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _init_doc(doc_title: str, subtitle: str = "") -> Document:
    doc = Document()
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = INK_900
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(4)

    p_kicker = doc.add_paragraph()
    p_kicker.paragraph_format.space_after = Pt(2)
    r_k = p_kicker.add_run("CSE3051 · DỰ ÁN CUỐI KỲ CK02 · HỆ THỐNG QUẢN LÝ & HỖ TRỢ ĐỒ ÁN TỐT NGHIỆP")
    r_k.font.name = "Times New Roman"
    r_k.font.size = Pt(9.5)
    r_k.font.bold = True
    r_k.font.color.rgb = ACCENT_RGB

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(4)
    r_t = p_title.add_run(doc_title)
    r_t.font.name = "Times New Roman"
    r_t.font.size = Pt(18)
    r_t.font.bold = True
    r_t.font.color.rgb = INK_900

    if subtitle:
        p_sub = doc.add_paragraph()
        p_sub.paragraph_format.space_after = Pt(10)
        r_s = p_sub.add_run(subtitle)
        r_s.font.name = "Times New Roman"
        r_s.font.size = Pt(10.5)
        r_s.font.italic = True
        r_s.font.color.rgb = INK_500

    return doc


def _add_inline_runs(paragraph, text: str, font_size: float = 12, color: RGBColor = INK_900, default_bold: bool = False) -> None:
    clean = text.replace("<br>", "\n").replace("<br/>", "\n")
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    tokens = re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", clean)
    for tok in tokens:
        if not tok:
            continue
        bold = default_bold
        italic = False
        font_name = "Times New Roman"
        val = tok
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            bold = True
            val = tok[2:-2]
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            font_name = "Consolas"
            val = tok[1:-1]
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            italic = True
            val = tok[1:-1]
        run = paragraph.add_run(val)
        run.font.name = font_name
        run.font.size = Pt(font_size - 1 if font_name == "Consolas" else font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    cols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(table)

    hdr_cells = table.rows[0].cells
    for c_idx, h_text in enumerate(headers):
        cell = hdr_cells[c_idx]
        _set_cell_shading(cell, ACCENT_HEX)
        _set_cell_margins(cell, top=90, bottom=90, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        _add_inline_runs(p, h_text.strip(), font_size=10.5, color=RGBColor(0xFF, 0xFF, 0xFF), default_bold=True)

    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        for c_idx in range(cols):
            val = row[c_idx].strip() if c_idx < len(row) else ""
            cell = cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_shading(cell, ROW_ALT_HEX)
            _set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            _add_inline_runs(p, val, font_size=10.5, color=INK_900)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def _append_markdown(doc: Document, md_text: str, skip_first_h1: bool = False) -> None:
    lines = md_text.splitlines()
    i = 0
    in_code = False
    code_buf: list[str] = []
    skipped_h1 = False

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                p_code = doc.add_paragraph()
                p_code.paragraph_format.left_indent = Cm(0.5)
                p_code.paragraph_format.space_after = Pt(6)
                p_code.paragraph_format.line_spacing = 1.1
                r = p_code.add_run("\n".join(code_buf))
                r.font.name = "Consolas"
                r.font.size = Pt(9.5)
                r.font.color.rgb = INK_700
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

        if not stripped or stripped == "---":
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            _add_table(doc, headers, rows)
            continue

        if stripped.startswith("# "):
            if skip_first_h1 and not skipped_h1:
                skipped_h1 = True
                i += 1
                continue
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(stripped[2:].strip())
            r.font.name = "Times New Roman"
            r.font.size = Pt(15)
            r.font.bold = True
            r.font.color.rgb = ACCENT_RGB
            i += 1
            continue

        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(stripped[3:].strip())
            r.font.name = "Times New Roman"
            r.font.size = Pt(13.5)
            r.font.bold = True
            r.font.color.rgb = ACCENT_RGB
            i += 1
            continue

        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(stripped[4:].strip())
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
            r.font.bold = True
            r.font.color.rgb = INK_900
            i += 1
            continue

        if stripped.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_after = Pt(5)
            _add_inline_runs(p, stripped[2:].strip(), font_size=11, color=INK_700)
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            indent = 0.6 if raw.startswith("  ") else 0.0
            p = doc.add_paragraph(style="List Bullet")
            if indent:
                p.paragraph_format.left_indent = Cm(1.2)
            p.paragraph_format.space_after = Pt(3)
            _add_inline_runs(p, re.sub(r"^[-*]\s+", "", stripped), font_size=11.5)
            i += 1
            continue

        m_num = re.match(r"^(\d+\.)\s+(.*)$", stripped)
        if m_num:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_after = Pt(3)
            _add_inline_runs(p, f"**{m_num.group(1)}** {m_num.group(2)}", font_size=11.5)
            i += 1
            continue

        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        _add_inline_runs(p, stripped, font_size=11.5)
        i += 1


def _build_single_md(out_name: str, title: str, subtitle: str, md_path: Path) -> Path:
    doc = _init_doc(title, subtitle)
    _append_markdown(doc, md_path.read_text(encoding="utf-8"), skip_first_h1=True)
    target = OUT_DIR / out_name
    doc.save(str(target))
    return target


def _build_combined_md(out_name: str, title: str, subtitle: str, sections: list[tuple[str, Path]]) -> Path:
    doc = _init_doc(title, subtitle)
    for idx, (sec_title, md_path) in enumerate(sections):
        if idx > 0:
            doc.add_page_break()
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(sec_title)
        r.font.name = "Times New Roman"
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = ACCENT_RGB
        _append_markdown(doc, md_path.read_text(encoding="utf-8"), skip_first_h1=True)
    target = OUT_DIR / out_name
    doc.save(str(target))
    return target


def _build_peer_review_docx(out_name: str, reviewer_name: str, reviewer_role: str, rows: list[list[str]]) -> Path:
    doc = _init_doc(
        f"PHIẾU ĐÁNH GIÁ CHÉO THÀNH VIÊN NHÓM (NỘP RIÊNG)",
        f"Người đánh giá: {reviewer_name} ({reviewer_role}) · Ngày lập: 18/12/2026 · Bảo mật gửi trực tiếp Giảng viên",
    )
    p_note = doc.add_paragraph()
    _add_inline_runs(
        p_note,
        "Thang điểm đánh giá: **1–5** cho mỗi tiêu chí (*Chất lượng, Đúng hạn, Hợp tác, Chủ động*). "
        "Trường hợp thành viên không liên lạc được và không tham gia thực hiện bất kỳ hạng mục nào của dự án được chấm **0 điểm** kèm dẫn chứng khách quan.",
        font_size=11.5,
        color=INK_700,
    )
    _add_table(
        doc,
        ["Thành viên được đánh giá", "Chất lượng", "Đúng hạn", "Hợp tác", "Chủ động", "Tổng điểm", "Nhận xét có dẫn chứng"],
        rows,
    )
    p_sign = doc.add_paragraph()
    p_sign.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sign.paragraph_format.space_before = Pt(16)
    _add_inline_runs(
        p_sign,
        f"Hà Nội, ngày 18 tháng 12 năm 2026\n**Người lập phiếu (ký và ghi rõ họ tên)**\n\n\n**{reviewer_name}**",
        font_size=11.5,
    )
    target = OUT_DIR / out_name
    doc.save(str(target))
    return target


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        _build_single_md(
            "01_Cam_Ket_Nhom.docx",
            "CAM KẾT NHÓM DỰ ÁN CK02",
            "Quy tắc làm việc, kênh liên lạc, cơ chế xử lý vi phạm và xác nhận thành viên",
            DOCS / "quan_ly_nhom" / "cam_ket_nhom.md",
        ),
        _build_single_md(
            "02_Bien_Ban_Hop_Nhom_4_Buoi.docx",
            "TỔNG HỢP BIÊN BẢN HỌP NHÓM (04 BUỔI)",
            "Ghi nhận tiến độ, phân công lại và tình trạng thành viên từ 10/12/2026 đến 18/12/2026",
            DOCS / "quan_ly_nhom" / "bien_ban_hop.md",
        ),
        _build_single_md(
            "03_Nhat_Ky_Dong_Gop_3_Tuan.docx",
            "NHẬT KÝ ĐÓNG GÓP HÀNG TUẦN (03 TUẦN)",
            "Đối chiếu thực tế theo lịch sử commit GitHub & sản phẩm bàn giao",
            DOCS / "quan_ly_nhom" / "nhat_ky_dong_gop.md",
        ),
        _build_peer_review_docx(
            "04a_Phieu_Danh_Gia_Cheo_NguyenTheQuang.docx",
            "Nguyễn Thế Quang",
            "Trưởng nhóm (Lead · Back-end)",
            [
                [
                    "**Bùi Quang Vinh**",
                    "5 / 5",
                    "5 / 5",
                    "5 / 5",
                    "5 / 5",
                    "**20 / 20**",
                    "Hoàn thành xuất sắc toàn bộ 11 routers mở rộng, kiểm định .pdf PyMuPDF Điều 6, Hội đồng bảo vệ Điều 8, Khiếu nại SLA 48h, Quản trị học kỳ và chủ động gánh toàn bộ phần Front-end (PDF.js 4 vai trò, phân trang 15 bảng, badge sub-tab, tiếng Việt 100%) thay cho thành viên vắng mặt. Kiểm thử đạt 48/48 xanh, KPI 7/7 đạt ngưỡng.",
                ],
                [
                    "**Phạm Văn Quang**",
                    "**0**",
                    "**0**",
                    "**0**",
                    "**0**",
                    "**0 / 20**",
                    "**Không liên lạc được trong suốt quá trình làm dự án** (10/12/2026 – 18/12/2026). Vắng mặt 4/4 buổi họp nhóm, không ký cam kết nhóm, không phản hồi tin nhắn nhắc nhở, 0 commit/PR, 0 giờ đóng góp mã nguồn và 0 tài liệu bàn giao. Toàn bộ phần việc phân công ban đầu phải chuyển sang Nguyễn Thế Quang và Bùi Quang Vinh gánh vác. **Đề nghị đánh giá 0 điểm.**",
                ],
            ],
        ),
        _build_peer_review_docx(
            "04b_Phieu_Danh_Gia_Cheo_BuiQuangVinh.docx",
            "Bùi Quang Vinh",
            "Back-end · Front-end",
            [
                [
                    "**Nguyễn Thế Quang**",
                    "5 / 5",
                    "5 / 5",
                    "5 / 5",
                    "5 / 5",
                    "**20 / 20**",
                    "Điều phối tiến độ chặt chẽ, xây dựng lõi SQLite WAL (13 giao dịch BEGIN IMMEDIATE + Trigger), Auth/RBAC 4 vai trò, chống trùng F01, RAG cô lập phiên F03, Agent cổng xác nhận F06 và kết nối Ollama cục bộ; trực tiếp gánh phần hoàn thiện bộ tài liệu bàn giao, 10 slide bảo vệ, video demo 3:02 có phụ đề và đóng gói release v1.0.",
                ],
                [
                    "**Phạm Văn Quang**",
                    "**0**",
                    "**0**",
                    "**0**",
                    "**0**",
                    "**0 / 20**",
                    "**Không liên lạc được để làm dự án.** Không tham gia bất kỳ buổi họp nào (0/4 buổi), không phản hồi kênh liên lạc nhóm, không đóng góp mã nguồn hay tài liệu (0 giờ, 0 commit). **Đề nghị đánh giá 0 điểm.**",
                ],
            ],
        ),
        _build_single_md(
            "05_Khai_Bao_Su_Dung_AI.docx",
            "KHAI BÁO SỬ DỤNG CÔNG CỤ AI TRONG DỰ ÁN",
            "Minh bạch mục đích sử dụng, phần kết quả giữ lại và phương pháp kiểm chứng",
            DOCS / "khai_bao_ai.md",
        ),
        _build_combined_md(
            "06_Tai_Lieu_Ky_Thuat_Tong_Hop.docx",
            "HỒ SƠ TÀI LIỆU KỸ THUẬT TỔNG HỢP",
            "Gồm: SRS rút gọn · Kiến trúc hệ thống · Thẻ dữ liệu (Data Card) · Hợp đồng chỉ số · Báo cáo đánh giá KPI",
            [
                ("PHẦN 1. ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS RÚT GỌN)", DOCS / "SRS.md"),
                ("PHẦN 2. KIẾN TRÚC HỆ THỐNG, API & LƯỢC ĐỒ DỮ LIỆU", DOCS / "kien_truc.md"),
                ("PHẦN 3. THẺ DỮ LIỆU MÔ PHỎNG (DATA CARD)", DOCS / "data_card.md"),
                ("PHẦN 4. HỢP ĐỒNG CHỈ SỐ (METRIC CONTRACT)", DOCS / "chi_so.md"),
                ("PHẦN 5. ĐÁNH GIÁ CHẤT LƯỢNG & THÍ NGHIỆM KPI", DOCS / "danh_gia.md"),
            ],
        ),
        _build_combined_md(
            "07_Huong_Dan_Trien_Khai_Va_Su_Dung.docx",
            "HƯỚNG DẪN TRIỂN KHAI & HƯỚNG DẪN SỬ DỤNG",
            "Dành cho Quản trị hệ thống và 4 vai trò người dùng cuối (SV, GVHD, Thư ký khoa, Chủ tịch HĐ)",
            [
                ("PHẦN 1. HƯỚNG DẪN TRIỂN KHAI HỆ THỐNG", DOCS / "huong_dan_trien_khai.md"),
                ("PHẦN 2. HƯỚNG DẪN SỬ DỤNG THEO 4 VAI TRÒ", DOCS / "huong_dan_su_dung.md"),
            ],
        ),
        _build_single_md(
            "08_Bo_10_Cau_Hoi_Bao_Ve_Va_Bang_Chung.docx",
            "KỊCH BẢN THUYẾT TRÌNH 10 PHÚT & BỘ 10 CÂU HỎI BẢO VỆ",
            "Đối chiếu 1–1 với 10 trang chiếu slide_bao_ve_ck02.pptx và tệp bằng chứng mở trong < 10 giây",
            DOCS / "bo_cau_hoi_bao_ve.md",
        ),
    ]
    for p in outputs:
        print(f"Generated: {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
