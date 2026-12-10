"""Mở rộng sáng tạo 2: Xuất biên bản hội đồng bảo vệ .docx theo thể thức Nghị định 30/2020/NĐ-CP."""
import io
import sqlite3
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from . import db as csdl
from .dang_ky import LoiNghiepVu


def tao_bien_ban_docx(
    db: sqlite3.Connection,
    ma_dt: str,
    chu_tich: str,
    thu_ky: str,
    uy_vien: str,
    nhan_xet: str,
    ket_luan: str,
    nguoi_xuat: str = "thu_ky_khoa",
) -> bytes:
    ma_dt = ma_dt.strip().upper()
    row = db.execute(
        """SELECT d.ma_dt, d.ten_de_tai, d.nganh, s.ma_sv, s.ho_ten AS ten_sv,
                  g.hoc_vi || ' ' || g.ho_ten AS ten_gv
             FROM de_tai d
             JOIN sinh_vien s ON s.ma_sv = d.ma_sv
             JOIN giang_vien g ON g.ma_gv = d.ma_gv
            WHERE d.ma_dt = ? AND d.trang_thai != 'da_huy'""",
        (ma_dt,),
    ).fetchone()
    if row is None:
        raise LoiNghiepVu(404, "KHONG_CO_DE_TAI")

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(13)

    # Quốc hiệu & Tiêu ngữ (NĐ 30/2020/NĐ-CP) đặt trực tiếp trong paragraphs để cả bản in và trình đọc đều truy cập được
    p_qh = doc.add_paragraph()
    p_qh.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_qh = p_qh.add_run(
        "TRƯỜNG ĐẠI HỌC MÔ PHỎNG · KHOA CÔNG NGHỆ THÔNG TIN\n"
        "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n"
        "Độc lập - Tự do - Hạnh phúc\n"
        "—————\n"
        "Số: …/BB-HĐĐA · Hà Nội, ngày … tháng … năm 2026"
    )
    r_qh.bold = True
    r_qh.font.name = "Times New Roman"
    r_qh.font.size = Pt(12)

    tieu_de = doc.add_paragraph()
    tieu_de.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = tieu_de.add_run("\nBIÊN BẢN BẢO VỆ ĐỒ ÁN TỐT NGHIỆP")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(14)

    cac_dong = [
        f"1. Thông tin đề tài ({row['ma_dt']}): {row['ten_de_tai']}",
        f"2. Sinh viên thực hiện: {row['ten_sv']} (Mã SV: {row['ma_sv']}) — Ngành: {row['nganh']}",
        f"3. Giảng viên hướng dẫn: {row['ten_gv']}",
        f"4. Thành phần Hội đồng: Chủ tịch {chu_tich}; Thư ký {thu_ky}; Ủy viên {uy_vien}.",
        f"5. Nhận xét chuyên môn của Hội đồng: {nhan_xet}",
        f"6. Kết luận của Hội đồng: {ket_luan}",
        f"Lưu ý quản trị (Điều 11): Biên bản được Hội đồng thông qua và ký xác nhận; AI không chấm điểm và không kết luận đạo văn. Thời điểm xuất: {datetime.now():%Y-%m-%d %H:%M}.",
    ]
    for dong in cac_dong:
        p = doc.add_paragraph()
        run = p.add_run(dong)
        run.font.name = "Times New Roman"
        run.font.size = Pt(13)

    ky = doc.add_table(rows=1, cols=2)
    for cell, text in [(ky.rows[0].cells[0], "THƯ KÝ HỘI ĐỒNG\n(Ký, ghi rõ họ tên)"),
                       (ky.rows[0].cells[1], "CHỦ TỊCH HỘI ĐỒNG\n(Ký, ghi rõ họ tên)")]:
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("\n" + text)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)

    buf = io.BytesIO()
    doc.save(buf)
    csdl.ghi_nhat_ky(db, nguoi_xuat, "thu_ky_khoa", "xuat_bien_ban_nd30", ma_dt, f"Chủ tịch: {chu_tich}")
    return buf.getvalue()
