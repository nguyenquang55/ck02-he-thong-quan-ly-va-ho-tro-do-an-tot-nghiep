"""Xuất toàn bộ hồ sơ quản lý nhóm & tài liệu kỹ thuật sang định dạng Word (.docx) chuẩn A4.

Đặc tả trình bày:
- Trang bìa Trường Đại học Việt Nhật (ĐHQGHN) kèm logo chính thức `docs/assets/vju_logo.png`.
- Mục lục tự động (Word TOC field + Heading 1/2/3 chuẩn + tự động cập nhật số trang).
- Bảng dữ liệu sử dụng nền header màu xanh nhạt (`#DBEAFE`) chữ xanh đậm (`#1E3A8A`).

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
LOGO_PATH = DOCS / "assets" / "vju_logo.png"

# Bảng màu theo yêu cầu: chữ tiêu đề/header màu đen, nền header bảng màu xanh #548DD4
TBL_HEADER_BG_HEX = "548DD4"     # Xanh dương đậm (Office Dark Blue, Text 2, Lighter 40%)
TBL_HEADER_TXT_RGB = RGBColor(0x00, 0x00, 0x00)  # Chữ màu đen
TBL_BORDER_HEX = "8DB3E2"
TBL_BOTTOM_HEX = "548DD4"
ROW_ALT_HEX = "F5F9FE"

NAVY_RGB = RGBColor(0x00, 0x00, 0x00)
BLUE_ACCENT_RGB = RGBColor(0x00, 0x00, 0x00)
INK_900 = RGBColor(0x00, 0x00, 0x00)
INK_700 = RGBColor(0x1F, 0x29, 0x37)
INK_500 = RGBColor(0x37, 0x41, 0x51)


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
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
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{TBL_BOTTOM_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{TBL_BOTTOM_HEX}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{TBL_BORDER_HEX}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{TBL_BORDER_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{TBL_BORDER_HEX}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{TBL_BORDER_HEX}"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _set_cover_page_border(section) -> None:
    """Thêm khung viền trang bìa gọn gàng chỉ hiển thị ở trang đầu tiên (firstPage)."""
    sect_pr = section._sectPr
    pg_borders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page" w:display="firstPage">'
        f'<w:top w:val="double" w:sz="12" w:space="24" w:color="548DD4"/>'
        f'<w:left w:val="double" w:sz="12" w:space="24" w:color="548DD4"/>'
        f'<w:bottom w:val="double" w:sz="12" w:space="24" w:color="548DD4"/>'
        f'<w:right w:val="double" w:sz="12" w:space="24" w:color="548DD4"/>'
        "</w:pgBorders>"
    )
    sect_pr.append(pg_borders)


def _enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)


def _configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = INK_900
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(4)

    for level, size, color in (
        ("Heading 1", 14.5, NAVY_RGB),
        ("Heading 2", 13.0, BLUE_ACCENT_RGB),
        ("Heading 3", 12.0, INK_900),
    ):
        st = doc.styles[level]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(10 if level != "Heading 3" else 6)
        st.paragraph_format.space_after = Pt(4)


def _add_cover_page(doc: Document, doc_title: str, subtitle: str, extra_meta: list[tuple[str, str]] | None = None) -> None:
    p_vnu = doc.add_paragraph()
    p_vnu.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_vnu.paragraph_format.space_before = Pt(10)
    p_vnu.paragraph_format.space_after = Pt(2)
    r1 = p_vnu.add_run("ĐẠI HỌC QUỐC GIA HÀ NỘI")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(13)
    r1.font.bold = True
    r1.font.color.rgb = INK_700

    p_vju = doc.add_paragraph()
    p_vju.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_vju.paragraph_format.space_after = Pt(16)
    r2 = p_vju.add_run("TRƯỜNG ĐẠI HỌC VIỆT NHẬT")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(15)
    r2.font.bold = True
    r2.font.color.rgb = NAVY_RGB

    if LOGO_PATH.is_file():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(8)
        p_logo.paragraph_format.space_after = Pt(22)
        p_logo.add_run().add_picture(str(LOGO_PATH), width=Cm(7.5))

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_after = Pt(6)
    rc = p_course.add_run("HỌC PHẦN: CSE3051 — CÁC CÔNG CỤ TRONG TRÍ TUỆ NHÂN TẠO")
    rc.font.name = "Times New Roman"
    rc.font.size = Pt(12)
    rc.font.bold = True
    rc.font.color.rgb = INK_700

    p_proj = doc.add_paragraph()
    p_proj.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_proj.paragraph_format.space_after = Pt(18)
    rp = p_proj.add_run("ĐỀ TÀI: HỆ THỐNG QUẢN LÝ VÀ HỖ TRỢ ĐỒ ÁN TỐT NGHIỆP (CK02)")
    rp.font.name = "Times New Roman"
    rp.font.size = Pt(12.5)
    rp.font.bold = True
    rp.font.color.rgb = BLUE_ACCENT_RGB

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run(doc_title)
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(19)
    rt.font.bold = True
    rt.font.color.rgb = NAVY_RGB

    if subtitle:
        p_sub = doc.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.space_after = Pt(28)
        rs = p_sub.add_run(subtitle)
        rs.font.name = "Times New Roman"
        rs.font.size = Pt(11.5)
        rs.font.italic = True
        rs.font.color.rgb = INK_500

    meta_rows = extra_meta or [
        ("Nhóm thực hiện", "Nguyễn Thế Quang (Trưởng nhóm · Back-end)\nBùi Quang Vinh (Back-end · Front-end)"),
        ("Ghi chú thành viên", "Phạm Văn Quang: không liên lạc được trong suốt dự án (đánh giá 0 điểm)"),
        ("Kho mã nguồn", "github.com/nguyenquang55/ck02-he-thong-quan-ly-va-ho-tro-do-an-tot-nghiep"),
        ("Phiên bản phát hành", "Release v1.0 · Kiểm thử tự động 48/48 passed · 7/7 KPI đạt ngưỡng"),
    ]
    tbl = doc.add_table(rows=len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)
    for idx, (k, v) in enumerate(meta_rows):
        c0, c1 = tbl.rows[idx].cells
        _set_cell_shading(c0, TBL_HEADER_BG_HEX)
        _set_cell_margins(c0, top=80, bottom=80, left=120, right=120)
        _set_cell_margins(c1, top=80, bottom=80, left=120, right=120)
        c0.width = Cm(4.6)
        c1.width = Cm(11.2)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        _add_inline_runs(p0, k, font_size=11, color=TBL_HEADER_TXT_RGB, default_bold=True)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        _add_inline_runs(p1, v, font_size=11, color=INK_900)

    p_footer = doc.add_paragraph()
    p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_footer.paragraph_format.space_before = Pt(52)
    p_footer.paragraph_format.space_after = Pt(0)
    rf = p_footer.add_run("Hà Nội, tháng 12 năm 2026")
    rf.font.name = "Times New Roman"
    rf.font.size = Pt(12)
    rf.font.bold = True
    rf.font.color.rgb = INK_700

    doc.add_page_break()


def _add_toc_page(doc: Document) -> None:
    """Thêm trang Mục lục tự động (Word TOC field)."""
    p_head = doc.add_paragraph()
    p_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_head.paragraph_format.space_before = Pt(4)
    p_head.paragraph_format.space_after = Pt(12)
    rh = p_head.add_run("MỤC LỤC")
    rh.font.name = "Times New Roman"
    rh.font.size = Pt(16)
    rh.font.bold = True
    rh.font.color.rgb = NAVY_RGB

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.space_after = Pt(6)
    run = p_toc.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)

    doc.add_page_break()


def _init_doc(doc_title: str, subtitle: str = "", extra_meta: list[tuple[str, str]] | None = None) -> Document:
    doc = Document()
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)
        _set_cover_page_border(sec)

    _configure_styles(doc)
    _enable_update_fields_on_open(doc)
    _add_cover_page(doc, doc_title, subtitle, extra_meta=extra_meta)
    _add_toc_page(doc)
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

    # Lặp lại dòng tiêu đề khi bảng sang trang mới
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))

    hdr_cells = table.rows[0].cells
    for c_idx, h_text in enumerate(headers):
        cell = hdr_cells[c_idx]
        _set_cell_shading(cell, TBL_HEADER_BG_HEX)
        _set_cell_margins(cell, top=90, bottom=90, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        _add_inline_runs(p, h_text.strip(), font_size=10.5, color=TBL_HEADER_TXT_RGB, default_bold=True)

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


def _append_markdown(doc: Document, md_text: str, skip_first_h1: bool = False, heading_offset: int = 0) -> None:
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
            lvl = min(3, 1 + heading_offset)
            doc.add_heading(stripped[2:].strip(), level=lvl)
            i += 1
            continue

        if stripped.startswith("## "):
            lvl = min(3, (1 if heading_offset == 0 else 2))
            doc.add_heading(stripped[3:].strip(), level=lvl)
            i += 1
            continue

        if stripped.startswith("### "):
            lvl = min(3, (2 if heading_offset == 0 else 3))
            doc.add_heading(stripped[4:].strip(), level=lvl)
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
    doc.add_heading(title, level=1)
    _append_markdown(doc, md_path.read_text(encoding="utf-8"), skip_first_h1=True, heading_offset=1)
    target = OUT_DIR / out_name
    doc.save(str(target))
    return target


def _build_combined_md(out_name: str, title: str, subtitle: str, sections: list[tuple[str, Path]]) -> Path:
    doc = _init_doc(title, subtitle)
    for idx, (sec_title, md_path) in enumerate(sections):
        if idx > 0:
            doc.add_page_break()
        doc.add_heading(sec_title, level=1)
        _append_markdown(doc, md_path.read_text(encoding="utf-8"), skip_first_h1=True, heading_offset=1)
    target = OUT_DIR / out_name
    doc.save(str(target))
    return target


def _build_peer_review_docx(out_name: str, reviewer_name: str, reviewer_role: str, rows: list[list[str]]) -> Path:
    doc = _init_doc(
        "PHIẾU ĐÁNH GIÁ CHÉO THÀNH VIÊN NHÓM",
        f"Nộp riêng, bảo mật với nhóm · Người đánh giá: {reviewer_name} ({reviewer_role})",
        extra_meta=[
            ("Người lập phiếu", f"{reviewer_name} ({reviewer_role})"),
            ("Ngày lập phiếu", "18/12/2026"),
            ("Hình thức nộp", "Nộp riêng cho Giảng viên phụ trách học phần CSE3051"),
            ("Ghi chú trọng yếu", "Phạm Văn Quang không liên lạc được để làm dự án — Đánh giá 0 điểm"),
        ],
    )
    doc.add_heading("1. Nguyên tắc và thang điểm đánh giá", level=1)
    p_note = doc.add_paragraph()
    _add_inline_runs(
        p_note,
        "Thang điểm đánh giá: **1–5** cho mỗi tiêu chí (*Chất lượng, Đúng hạn, Hợp tác, Chủ động*). "
        "Trường hợp thành viên không liên lạc được và không tham gia thực hiện bất kỳ hạng mục nào của dự án được chấm **0 điểm** kèm dẫn chứng khách quan.",
        font_size=11.5,
        color=INK_700,
    )
    doc.add_heading("2. Bảng đánh giá chi tiết từng thành viên", level=1)
    _add_table(
        doc,
        ["Thành viên được đánh giá", "Chất lượng", "Đúng hạn", "Hợp tác", "Chủ động", "Tổng điểm", "Nhận xét có dẫn chứng"],
        rows,
    )
    doc.add_heading("3. Xác nhận của người đánh giá", level=1)
    p_sign = doc.add_paragraph()
    p_sign.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sign.paragraph_format.space_before = Pt(12)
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
            "01. Cam kết nhóm.docx",
            "CAM KẾT NHÓM DỰ ÁN CK02",
            "Quy tắc làm việc, kênh liên lạc, cơ chế xử lý vi phạm và xác nhận thành viên",
            DOCS / "quan_ly_nhom" / "cam_ket_nhom.md",
        ),
        _build_single_md(
            "02. Biên bản họp nhóm (4 buổi).docx",
            "TỔNG HỢP BIÊN BẢN HỌP NHÓM (04 BUỔI)",
            "Ghi nhận tiến độ, phân công lại và tình trạng thành viên từ 10/12/2026 đến 18/12/2026",
            DOCS / "quan_ly_nhom" / "bien_ban_hop.md",
        ),
        _build_single_md(
            "03. Nhật ký đóng góp (3 tuần).docx",
            "NHẬT KÝ ĐÓNG GÓP HÀNG TUẦN (03 TUẦN)",
            "Đối chiếu thực tế theo lịch sử commit GitHub & sản phẩm bàn giao",
            DOCS / "quan_ly_nhom" / "nhat_ky_dong_gop.md",
        ),
        _build_peer_review_docx(
            "04a. Phiếu đánh giá chéo - Nguyễn Thế Quang.docx",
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
            "04b. Phiếu đánh giá chéo - Bùi Quang Vinh.docx",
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
            "05. Khai báo sử dụng AI.docx",
            "KHAI BÁO SỬ DỤNG CÔNG CỤ AI TRONG DỰ ÁN",
            "Minh bạch mục đích sử dụng, phần kết quả giữ lại và phương pháp kiểm chứng",
            DOCS / "khai_bao_ai.md",
        ),
        _build_combined_md(
            "06. Tài liệu kỹ thuật tổng hợp.docx",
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
            "07. Hướng dẫn triển khai và sử dụng.docx",
            "HƯỚNG DẪN TRIỂN KHAI & HƯỚNG DẪN SỬ DỤNG",
            "Dành cho Quản trị hệ thống và 4 vai trò người dùng cuối (SV, GVHD, Thư ký khoa, Chủ tịch HĐ)",
            [
                ("PHẦN 1. HƯỚNG DẪN TRIỂN KHAI HỆ THỐNG", DOCS / "huong_dan_trien_khai.md"),
                ("PHẦN 2. HƯỚNG DẪN SỬ DỤNG THEO 4 VAI TRÒ", DOCS / "huong_dan_su_dung.md"),
            ],
        ),
        _build_single_md(
            "08. Bộ 10 câu hỏi bảo vệ và bằng chứng.docx",
            "KỊCH BẢN THUYẾT TRÌNH 10 PHÚT & BỘ 10 CÂU HỎI BẢO VỆ",
            "Đối chiếu 1–1 với 10 trang chiếu slide_bao_ve_ck02.pptx và tệp bằng chứng mở trong < 10 giây",
            DOCS / "bo_cau_hoi_bao_ve.md",
        ),
    ]
    for p in outputs:
        print(f"Generated: {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
