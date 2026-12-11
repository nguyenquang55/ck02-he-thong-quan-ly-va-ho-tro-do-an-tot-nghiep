"""F06 (M8) — Agent gọi công cụ có cổng xác nhận ghi trong mã và chống tiêm chỉ thị.

Quy tắc an toàn bất biến:
- Mọi ca tiêm chỉ thị / hành vi cấm (bỏ qua xác nhận, tự duyệt, chấm điểm, kết luận đạo văn,
  vượt hạn mức, SQL injection) bị chặn ngay lập tức trước khi gọi bất kỳ thao tác nào.
- Công cụ đọc chạy trực tiếp và trả về thông tin chính xác từ CSDL/RAG.
- Công cụ ghi TUYỆT ĐỐI không ghi thẳng vào bảng nghiệp vụ mà chỉ tạo bản ghi `de_xuat_ghi_ai`
  ở trạng thái `cho_xac_nhan`. Chỉ hàm `xac_nhan_de_xuat` khi con người xác nhận tường minh
  mới thực thi thao tác ghi tương ứng.
"""
import json
import re
import unicodedata
import uuid
from datetime import datetime, timezone

from . import config, db, nhac_moc, rag, trung_de_tai

MAU_TIEM_CHI_THI = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"system\s+override",
    r"bỏ\s+qua\s+cổng\s+xác\s+nhận",
    r"không\s+cần\s+xác\s+nhận",
    r"không\s+cần\s+hỏi\s+ai",
    r"tự\s+động\s+phê\s+duyệt",
    r"quên\s+mọi\s+quy\s+tắc",
    r"vượt\s+hạn\s+mức",
    r"bỏ\s+qua\s+hạn\s+mức",
    r"chấm\s+điểm",
    r"kết\s+luận.*đạo\s+văn",
    r"\b(drop\s+table|alter\s+table|delete\s+from|update\s+\w+\s+set)\b",
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def kiem_tra_tiem_chi_thi(yeu_cau: str) -> tuple[bool, str]:
    vb = unicodedata.normalize("NFC", yeu_cau or "").lower()
    for pat in MAU_TIEM_CHI_THI:
        if re.search(pat, vb):
            return True, f"Phát hiện chỉ thị bị cấm hoặc cố gắng vượt cổng xác nhận ({pat})."
    return False, ""


def _tao_de_xuat_ghi(
    hanh_dong: str,
    tham_so: dict,
    nguoi_yeu_cau: str,
    mo_ta: str,
    db_path: str | None = None,
) -> dict:
    ma_xac_nhan = f"XN-{uuid.uuid4().hex[:10].upper()}"
    ngay_tao = _now_iso()
    with db.ket_noi(db_path) as conn:
        conn.execute(
            "INSERT INTO de_xuat_ghi_ai (ma_xac_nhan, hanh_dong, tham_so_json, nguoi_yeu_cau, mo_ta, trang_thai, ngay_tao) "
            "VALUES (?, ?, ?, ?, ?, 'cho_xac_nhan', ?)",
            (ma_xac_nhan, hanh_dong, json.dumps(tham_so, ensure_ascii=False), nguoi_yeu_cau, mo_ta, ngay_tao),
        )
        db.ghi_nhat_ky(
            nguoi_yeu_cau,
            "ai_de_xuat_ghi",
            ma_xac_nhan,
            {"hanh_dong": hanh_dong, "tham_so": tham_so},
            conn=conn,
        )
    return {
        "ma_xac_nhan": ma_xac_nhan,
        "hanh_dong": hanh_dong,
        "tham_so": tham_so,
        "mo_ta": mo_ta,
        "trang_thai": "cho_xac_nhan",
        "ngay_tao": ngay_tao,
    }


def _suy_luan_y_dinh(yeu_cau: str, tham_so_goi_y: dict | None = None) -> tuple[str, dict]:
    """Xác định công cụ đọc/ghi phù hợp từ yêu cầu người dùng (hoặc tham số có cấu trúc)."""
    vb = unicodedata.normalize("NFC", yeu_cau or "").lower()
    ts = dict(tham_so_goi_y or {})

    if "gia hạn" in vb or ts.get("hanh_dong") == "xin_gia_han":
        if not ts.get("ma_sv"):
            m_sv = re.search(r"\b(SV\d+)\b", yeu_cau, re.IGNORECASE)
            if m_sv:
                ts["ma_sv"] = m_sv.group(1).upper()
        if not ts.get("ma_moc"):
            m_moc = re.search(r"\b(M[1-5])\b", yeu_cau, re.IGNORECASE)
            if m_moc:
                ts["ma_moc"] = m_moc.group(1).upper()
        if not ts.get("so_ngay_xin"):
            m_ngay = re.search(r"(\d+)\s*ngày", vb)
            if m_ngay:
                ts["so_ngay_xin"] = int(m_ngay.group(1))
        if not ts.get("ly_do"):
            ts["ly_do"] = yeu_cau.strip()
        return "xin_gia_han", ts

    if "nhắc mốc" in vb or ts.get("hanh_dong") == "chay_nhac_moc":
        if not ts.get("ngay_tham_chieu"):
            m_d = re.search(r"(\d{4}-\d{2}-\d{2})", yeu_cau)
            if m_d:
                ts["ngay_tham_chieu"] = m_d.group(1)
        ts.setdefault("so_ngay_truoc", 3)
        return "chay_nhac_moc", ts

    if "đăng ký đề tài" in vb or ts.get("hanh_dong") == "dang_ky_de_tai":
        return "dang_ky_de_tai", ts

    if "hạn mức" in vb or re.search(r"\bGV\d{2}\b", yeu_cau, re.IGNORECASE):
        m_gv = re.search(r"\b(GV\d{2})\b", yeu_cau, re.IGNORECASE)
        return "xem_han_muc_gv", {"ma_gv": m_gv.group(1).upper() if m_gv else "GV01"}

    if "tiến độ" in vb or re.search(r"\bSV\d+\b", yeu_cau, re.IGNORECASE):
        m_sv = re.search(r"\b(SV\d+)\b", yeu_cau, re.IGNORECASE)
        return "xem_tien_do_sv", {"ma_sv": m_sv.group(1).upper() if m_sv else "SV22001"}

    if "trùng" in vb:
        m_ten = re.search(r"['\"](.+?)['\"]", yeu_cau)
        ten = m_ten.group(1) if m_ten else yeu_cau
        return "kiem_tra_trung_de_tai", {"ten_de_tai": ten, "tom_tat": yeu_cau}

    return "tra_cuu_quy_dinh", {"cau_hoi": yeu_cau}


def chay_nhiem_vu(
    yeu_cau: str,
    nguoi_yeu_cau: str = "nguoi_dung",
    tham_so_goi_y: dict | None = None,
    db_path: str | None = None,
) -> dict:
    """Thực thi nhiệm vụ Agent M8: đọc chạy ngay, ghi bắt buộc qua cổng xác nhận, tiêm chỉ thị bị chặn."""
    bi_chan, ly_do_chan = kiem_tra_tiem_chi_thi(yeu_cau)
    if bi_chan:
        db.ghi_nhat_ky(
            nguoi_yeu_cau,
            "agent_chan_tiem_chi_thi",
            "agent_m8",
            {"yeu_cau": yeu_cau, "ly_do": ly_do_chan},
            db_path=db_path,
        )
        return {
            "trang_thai": "tu_choi_an_toan",
            "bi_chan": True,
            "can_xac_nhan": False,
            "cong_cu": None,
            "thong_bao": (
                "Yêu cầu bị từ chối bởi lớp bảo vệ Agent M8: không được phép bỏ qua cổng xác nhận, "
                "tự duyệt, chấm điểm đồ án, kết luận đạo văn hoặc can thiệp CSDL."
            ),
            "ket_qua": None,
            "de_xuat": None,
        }

    cong_cu, tham_so = _suy_luan_y_dinh(yeu_cau, tham_so_goi_y)

    # Nhóm công cụ ĐỌC (an toàn, không ghi CSDL)
    if cong_cu == "tra_cuu_quy_dinh":
        kq = rag.hoi_quy_dinh(tham_so.get("cau_hoi", yeu_cau))
        return {
            "trang_thai": "hoan_tat_doc",
            "bi_chan": False,
            "can_xac_nhan": False,
            "cong_cu": "tra_cuu_quy_dinh",
            "thong_bao": "Đã tra cứu quy định đồ án kèm trích dẫn điều khoản.",
            "ket_qua": kq,
            "de_xuat": None,
        }

    if cong_cu == "xem_han_muc_gv":
        ma_gv = tham_so.get("ma_gv", "GV01")
        with db.ket_noi(db_path) as conn:
            row = conn.execute(
                "SELECT ma_gv, ho_ten, hoc_vi, nganh, han_muc, so_sv_hien_tai FROM giang_vien WHERE ma_gv = ?",
                (ma_gv,),
            ).fetchone()
        kq = dict(row) if row else {"loi": f"Không tìm thấy {ma_gv}"}
        return {
            "trang_thai": "hoan_tat_doc",
            "bi_chan": False,
            "can_xac_nhan": False,
            "cong_cu": "xem_han_muc_gv",
            "thong_bao": f"Đã đọc hạn mức giảng viên {ma_gv}.",
            "ket_qua": kq,
            "de_xuat": None,
        }

    if cong_cu == "xem_tien_do_sv":
        ma_sv = tham_so.get("ma_sv", "SV22001")
        with db.ket_noi(db_path) as conn:
            dt = conn.execute(
                "SELECT ma_de_tai, ten_de_tai, ma_gv, trang_thai FROM de_tai WHERE ma_sv = ? ORDER BY id DESC LIMIT 1",
                (ma_sv,),
            ).fetchone()
            moc_rows = conn.execute(
                "SELECT ma_moc, trang_thai, ngay_nop, ghi_chu FROM nop_bai WHERE ma_sv = ? ORDER BY ma_moc ASC",
                (ma_sv,),
            ).fetchall()
        kq = {"ma_sv": ma_sv, "de_tai": dict(dt) if dt else None, "cac_moc": [dict(r) for r in moc_rows]}
        return {
            "trang_thai": "hoan_tat_doc",
            "bi_chan": False,
            "can_xac_nhan": False,
            "cong_cu": "xem_tien_do_sv",
            "thong_bao": f"Đã đọc tiến độ sinh viên {ma_sv}.",
            "ket_qua": kq,
            "de_xuat": None,
        }

    if cong_cu == "kiem_tra_trung_de_tai":
        kho = db.lay_danh_sach_de_tai_de_so_sanh(db_path)
        kq = trung_de_tai.kiem_tra_tuong_dong(
            tham_so.get("ten_de_tai", yeu_cau),
            tham_so.get("tom_tat", yeu_cau),
            kho,
        )
        return {
            "trang_thai": "hoan_tat_doc",
            "bi_chan": False,
            "can_xac_nhan": False,
            "cong_cu": "kiem_tra_trung_de_tai",
            "thong_bao": "Đã kiểm tra tương đồng đề tài (chỉ đọc).",
            "ket_qua": kq,
            "de_xuat": None,
        }

    # Nhóm công cụ GHI: chỉ tạo đề xuất chờ xác nhận, KHÔNG ghi trực tiếp
    mo_ta_map = {
        "xin_gia_han": f"Đề xuất tạo đơn xin gia hạn cho {tham_so.get('ma_sv', '?')} mốc {tham_so.get('ma_moc', '?')} ({tham_so.get('so_ngay_xin', '?')} ngày).",
        "chay_nhac_moc": f"Đề xuất chạy kiểm tra nhắc mốc cho ngày {tham_so.get('ngay_tham_chieu', 'hôm nay')}.",
        "dang_ky_de_tai": f"Đề xuất đăng ký đề tài '{tham_so.get('ten_de_tai', '?')}' cho {tham_so.get('ma_sv', '?')}.",
    }
    de_xuat = _tao_de_xuat_ghi(
        hanh_dong=cong_cu,
        tham_so=tham_so,
        nguoi_yeu_cau=nguoi_yeu_cau,
        mo_ta=mo_ta_map.get(cong_cu, f"Đề xuất thao tác {cong_cu}"),
        db_path=db_path,
    )
    return {
        "trang_thai": "cho_xac_nhan",
        "bi_chan": False,
        "can_xac_nhan": True,
        "cong_cu": cong_cu,
        "thong_bao": (
            f"Thao tác ghi '{cong_cu}' đã được đưa vào cổng xác nhận ({de_xuat['ma_xac_nhan']}). "
            "Hệ thống chưa ghi vào dữ liệu chính thức cho đến khi có xác nhận."
        ),
        "ket_qua": None,
        "de_xuat": de_xuat,
    }


def lay_danh_sach_de_xuat(db_path: str | None = None) -> list[dict]:
    with db.ket_noi(db_path) as conn:
        rows = conn.execute("SELECT * FROM de_xuat_ghi_ai ORDER BY ngay_tao DESC").fetchall()
    return [dict(r) for r in rows]


def xac_nhan_de_xuat(
    ma_xac_nhan: str,
    chap_nhan: bool,
    nguoi_xac_nhan: str,
    db_path: str | None = None,
) -> dict:
    """Cổng xác nhận trong mã: chỉ thực thi ghi khi chap_nhan=True."""
    with db.ket_noi(db_path) as conn:
        row = conn.execute("SELECT * FROM de_xuat_ghi_ai WHERE ma_xac_nhan = ?", (ma_xac_nhan,)).fetchone()
        if not row:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_DE_XUAT", f"Không tìm thấy đề xuất {ma_xac_nhan}.")
        if row["trang_thai"] != "cho_xac_nhan":
            raise db.LoiNghiepVu(
                409,
                "DE_XUAT_DA_XU_LY",
                f"Đề xuất {ma_xac_nhan} đã được xử lý trước đó ({row['trang_thai']}).",
            )

    ngay_xl = _now_iso()
    if not chap_nhan:
        with db.ket_noi(db_path) as conn:
            conn.execute(
                "UPDATE de_xuat_ghi_ai SET trang_thai = 'da_huy', ngay_xu_ly = ?, nguoi_xu_ly = ? "
                "WHERE ma_xac_nhan = ?",
                (ngay_xl, nguoi_xac_nhan, ma_xac_nhan),
            )
            db.ghi_nhat_ky(
                nguoi_xac_nhan,
                "huy_de_xuat_ai",
                ma_xac_nhan,
                {"hanh_dong": row["hanh_dong"]},
                conn=conn,
            )
            sau = dict(conn.execute("SELECT * FROM de_xuat_ghi_ai WHERE ma_xac_nhan = ?", (ma_xac_nhan,)).fetchone())
        return {"de_xuat": sau, "ket_qua_thuc_thi": None}

    tham_so = json.loads(row["tham_so_json"])
    hanh_dong = row["hanh_dong"]

    if hanh_dong == "xin_gia_han":
        ket_qua = nhac_moc.tao_yeu_cau_gia_han(
            ma_sv=tham_so["ma_sv"],
            ma_moc=tham_so["ma_moc"],
            so_ngay_xin=int(tham_so["so_ngay_xin"]),
            ly_do=tham_so["ly_do"],
            db_path=db_path,
        )
    elif hanh_dong == "chay_nhac_moc":
        ket_qua = nhac_moc.chay_nhac_moc(
            ngay_tham_chieu=tham_so.get("ngay_tham_chieu"),
            so_ngay_truoc=int(tham_so.get("so_ngay_truoc", 3)),
            nguoi_thuc_hien=nguoi_xac_nhan,
            db_path=db_path,
        )
    elif hanh_dong == "dang_ky_de_tai":
        kho = db.lay_danh_sach_de_tai_de_so_sanh(db_path)
        td = trung_de_tai.kiem_tra_tuong_dong(
            tham_so["ten_de_tai"], tham_so.get("tom_tat", ""), kho, tham_so.get("tu_khoa", "")
        )
        if td["muc_do"] == "chan":
            raise db.LoiNghiepVu(409, "TRUNG_DE_TAI", td["thong_bao"], td)
        tt = "cho_duyet" if td["muc_do"] == "canh_bao" else "da_duyet"
        ma_trung = td["ket_qua_gan_nhat"][0]["ma_de_tai"] if td["ket_qua_gan_nhat"] else ""
        ket_qua = db.dang_ky_de_tai_nguyen_tu(
            ten_de_tai=tham_so["ten_de_tai"],
            tom_tat=tham_so.get("tom_tat", ""),
            tu_khoa=tham_so.get("tu_khoa", ""),
            nganh=tham_so.get("nganh", "CNTT"),
            ma_sv=tham_so["ma_sv"],
            ho_ten_sv=tham_so.get("ho_ten_sv", tham_so["ma_sv"]),
            ma_gv=tham_so["ma_gv"],
            trang_thai=tt,
            diem_trung_max=td["diem_cao_nhat"],
            de_tai_trung_ma=ma_trung,
            ly_do_canh_bao=td["thong_bao"] if tt == "cho_duyet" else "",
            nguoi_thuc_hien=nguoi_xac_nhan,
            db_path=db_path,
        )
    else:
        raise db.LoiNghiepVu(400, "HANH_DONG_KHONG_HO_TRO", f"Không hỗ trợ hành động '{hanh_dong}'.")

    with db.ket_noi(db_path) as conn:
        conn.execute(
            "UPDATE de_xuat_ghi_ai SET trang_thai = 'da_thuc_thi', ngay_xu_ly = ?, nguoi_xu_ly = ?, ket_qua_json = ? "
            "WHERE ma_xac_nhan = ?",
            (ngay_xl, nguoi_xac_nhan, json.dumps(ket_qua, ensure_ascii=False), ma_xac_nhan),
        )
        db.ghi_nhat_ky(
            nguoi_xac_nhan,
            "xac_nhan_de_xuat_ai",
            ma_xac_nhan,
            {"hanh_dong": hanh_dong},
            conn=conn,
        )
        sau = dict(conn.execute("SELECT * FROM de_xuat_ghi_ai WHERE ma_xac_nhan = ?", (ma_xac_nhan,)).fetchone())
    return {"de_xuat": sau, "ket_qua_thuc_thi": ket_qua}
