"""Mở rộng sáng tạo 1: Gợi ý giảng viên hướng dẫn theo lĩnh vực có giải thích (CK02)."""
import re
import sqlite3
import unicodedata

from . import dang_ky


def _chuan(s: str) -> str:
    return unicodedata.normalize("NFC", s.lower())


def goi_y(db: sqlite3.Connection, mo_ta: str, nganh: str | None = None, top_n: int = 3) -> list[dict]:
    """Xếp hạng GVHD còn chỗ theo độ khớp từ khóa lĩnh vực và ngành học, kèm lý do giải thích."""
    ds_gv = [g for g in dang_ky.danh_sach_giang_vien(db) if g["con_cho"] > 0]
    tu_mo_ta = set(re.findall(r"\w+", _chuan(mo_ta)))

    ket_qua = []
    for gv in ds_gv:
        tu_gv = set(re.findall(r"\w+", _chuan(gv["linh_vuc"])))
        tu_khop = sorted((tu_mo_ta & tu_gv) - {"hệ", "thống", "dữ", "liệu", "bằng", "cho", "và", "mô", "hình"})
        cung_nganh = bool(nganh and _chuan(nganh) == _chuan(gv["nganh"]))
        diem = len(tu_khop) * 2.0 + (1.5 if cung_nganh else 0.0) + min(gv["con_cho"], 5) * 0.1

        ly_do_parts = []
        if cung_nganh:
            ly_do_parts.append(f"Cùng chuyên ngành {gv['nganh']}")
        if tu_khop:
            ly_do_parts.append(f"Khớp từ khóa chuyên môn: {', '.join(tu_khop[:5])}")
        else:
            ly_do_parts.append(f"Lĩnh vực chính: {gv['linh_vuc']}")
        ly_do_parts.append(f"Còn {gv['con_cho']}/{gv['han_muc']} chỗ hướng dẫn")

        ket_qua.append({
            "ma_gv": gv["ma_gv"],
            "ho_ten": f"{gv['hoc_vi']} {gv['ho_ten']}",
            "nganh": gv["nganh"],
            "linh_vuc": gv["linh_vuc"],
            "con_cho": gv["con_cho"],
            "han_muc": gv["han_muc"],
            "diem_phu_hop": round(diem, 2),
            "ly_do": "; ".join(ly_do_parts),
        })

    ket_qua.sort(key=lambda x: (-x["diem_phu_hop"], -x["con_cho"], x["ma_gv"]))
    return ket_qua[:top_n]
