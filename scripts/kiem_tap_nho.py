"""Kiểm chứng câu SQL chỉ số trên tập nhỏ có đáp án tính tay trước khi chạy dữ liệu thật (M5, Buổi 8)."""
import os
import tempfile

import _goc  # noqa: F401
from app import db, phan_tich

if __name__ == "__main__":
    tep = os.path.join(tempfile.mkdtemp(), "tap_nho.db")
    k = db.ket_noi(tep)
    k.executemany(
        "INSERT INTO giang_vien VALUES (?, ?, 'TS.', ?, 'AI', ?)",
        [("GV1", "GV Một", "Khoa học máy tính", 2), ("GV2", "GV Hai", "Kỹ thuật phần mềm", 3)],
    )
    k.executemany(
        "INSERT INTO sinh_vien VALUES (?, ?, 'K22', 'Khoa học máy tính')",
        [("S1", "SV1"), ("S2", "SV2"), ("S3", "SV3"), ("S4", "SV4")],
    )
    k.executemany(
        "INSERT INTO de_tai(ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh, trang_thai) VALUES (?,?,?,?,?,?,?, 'da_dang_ky')",
        [
            ("D1", "S1", "GV1", "T1", "TT1", "K1", "Khoa học máy tính"),
            ("D2", "S2", "GV1", "T2", "TT2", "K2", "Khoa học máy tính"),
            ("D3", "S3", "GV2", "T3", "TT3", "K3", "Kỹ thuật phần mềm"),
        ],
    )
    k.execute("INSERT INTO moc_nop VALUES ('M2_TIEN_DO_GIUA_KY', 'Giữa kỳ', '2026-11-20', 1)")
    k.executemany(
        "INSERT INTO nop_bai(ma_sv, ma_moc, ngay_nop, tep_bao_cao) VALUES (?,?,?,?)",
        [
            ("S1", "M2_TIEN_DO_GIUA_KY", "2026-11-19", "s1.docx"),
            ("S1", "m2_tien_do_giua_ky", "2026-11-19", "s1_dup.docx"),
            ("S2", "M2_TIEN_DO_GIUA_KY", "2026-11-25", "s2.docx"),
            ("S3", "M2_TIEN_DO_GIUA_KY", "", "s3.docx"),
            ("S_LA", "M2_TIEN_DO_GIUA_KY", "2026-11-18", "la.docx"),
        ],
    )
    hs = phan_tich.ho_so(k)
    cs = phan_tich.chi_so(k)
    ky_vong = {"TL_SV_CO_DE_TAI": 75.0, "TL_LAP_DAY_HAN_MUC": 60.0, "TL_NOP_DUNG_HAN_M2": 33.3}
    print("Hồ sơ tập nhỏ:", {m: len(v) for m, v in hs.items()})
    for ten, kv in ky_vong.items():
        tt = cs[ten]["gia_tri"]
        print(f"{'✓' if tt == kv else '✕'} {ten}: tính tay={kv}% · SQL={tt}%")
    k.close()
