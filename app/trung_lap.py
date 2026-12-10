"""Phát hiện trùng đề tài theo độ tương đồng ngữ nghĩa (F1, Buổi 6).

Nguyên tắc M6: Kết quả chỉ mang tính cảnh báo/hỗ trợ kiểm tra trùng lặp, KHÔNG kết luận đạo văn.
Hai chế độ:
  - ollama  : dùng bge-m3 nhúng vector ngữ nghĩa.
  - offline : TF-IDF trên từ, cụm 2 từ, cụm 3 ký tự kết hợp chuẩn hóa thuật ngữ đồng nghĩa Việt–Anh.
"""
import math
import re
import sqlite3
import unicodedata
from collections import Counter

from . import config, llm

HU_TU = set("""
xây dựng hệ thống phát triển ứng dụng nghiên cứu thiết kế giải pháp hỗ trợ quản lý
bằng sử dụng dựa trên theo cho của và các những một trong tại với từ đến về
nhằm giúp tự động thông minh mô hình dữ liệu bài toán thực hiện áp dụng cơ chế vận hành mã
""".split())

# Bảng quy chuẩn thuật ngữ đồng nghĩa kỹ thuật (Việt – Anh / viết tắt phổ biến)
DONG_NGHIA_KY_THUAT = {
    "deep learning": "hoc_sau mang_no_ron",
    "học sâu": "hoc_sau mang_no_ron",
    "mạng nơ ron sâu": "hoc_sau mang_no_ron",
    "mạng nơ-ron sâu": "hoc_sau mang_no_ron",
    "mạng nơ-ron tích chập": "hoc_sau mang_no_ron",
    "vạn vật kết nối": "iot thiet_bi_iot",
    "iot": "iot thiet_bi_iot",
    "xâm nhập": "xam_nhap tan_cong_mang",
    "tấn công mạng": "xam_nhap tan_cong_mang",
    "truy xuất tăng cường": "rag truy_xuat",
    "rag": "rag truy_xuat",
    "quy chế": "quy_dinh quy_che",
    "quy định": "quy_dinh quy_che",
    "dẫn nguồn": "trich_dan nguon",
    "trích dẫn": "trich_dan nguon",
    "giả danh": "gia_mao lua_dao",
    "giả mạo": "gia_mao lua_dao",
    "lừa đảo": "gia_mao lua_dao",
    "đồng thời": "dong_thoi cung_luc",
    "cùng lúc": "dong_thoi cung_luc",
    "cùng thời điểm": "dong_thoi cung_luc",
    "sức chứa": "chi_tieu si_so",
    "sĩ số": "chi_tieu si_so",
    "nghị định 30": "nd30 the_thuc_van_ban",
    "nđ 30": "nd30 the_thuc_van_ban",
    "nđ 30/2020/nđ-cp": "nd30 the_thuc_van_ban",
    "word": "tep_docx word",
    "docx": "tep_docx word",
    "thể thức": "the_thuc_van_ban trinh_bay",
    "gợi ý": "goi_y de_xuat",
    "đề xuất": "goi_y de_xuat",
    "phòng lab": "phong_thi_nghiem",
    "phòng thí nghiệm": "phong_thi_nghiem",
    "điện năng": "tieu_thu_dien dien",
    "công suất điện": "tieu_thu_dien dien",
    "một cửa": "mot_cua helpdesk",
    "helpdesk": "mot_cua helpdesk",
    "sla": "sla thoi_han_xu_ly",
    "thời hạn xử lý": "sla thoi_han_xu_ly",
    "nhật ký": "nhat_ky log",
    "log": "nhat_ky log",
    "tài khoản wi-fi": "wifi xac_thuc",
    "wi-fi": "wifi xac_thuc",
}


def _chuan(s: str) -> str:
    return unicodedata.normalize("NFC", s.lower())


def _mo_rong_van_ban(s: str) -> str:
    s_chuan = _chuan(s)
    them = [v for k, v in DONG_NGHIA_KY_THUAT.items() if k in s_chuan]
    return s_chuan + (" " + " ".join(them) if them else "")


def _dac_trung(s: str) -> Counter:
    s_mo = _mo_rong_van_ban(s)
    tu = [w for w in re.findall(r"[a-z0-9_àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]+", s_mo) if w not in HU_TU and len(w) > 1]
    c = Counter({w: 1.0 for w in tu})
    for a, b in zip(tu, tu[1:]):
        c[f"{a}_{b}"] += 1.0
    for w in set(tu):
        if "_" not in w and len(w) >= 4:
            w2 = f"#{w}#"
            for i in range(len(w2) - 2):
                c[w2[i:i + 3]] += 0.25
    return c


def _vector_tfidf(tai_lieu: list[str]) -> list[dict[str, float]]:
    df = Counter()
    ds_dac_trung = [_dac_trung(t) for t in tai_lieu]
    for c in ds_dac_trung:
        df.update(c.keys())
    n = max(len(tai_lieu), 1)
    idf = {k: math.log((1 + n) / (1 + v)) + 1 for k, v in df.items()}
    kq = []
    for c in ds_dac_trung:
        v = {k: f * idf[k] for k, f in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        kq.append({k: x / norm for k, x in v.items()})
    return kq


def _cosine_dense(a: list[float], b: list[float]) -> float:
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb or 1.0)


def _cosine_sparse(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(val * b.get(k, 0.0) for k, val in a.items())


def ghep_noi_dung(ten_de_tai: str, tom_tat: str = "", tu_khoa: str = "") -> str:
    return f"{ten_de_tai}. {tom_tat}. {tu_khoa}".strip()


def nguong_hien_tai() -> tuple[float, float, str]:
    if llm.co_ollama():
        return config.NGUONG_CANH_BAO_OLLAMA, config.NGUONG_CHAN_OLLAMA, "ollama"
    return config.NGUONG_CANH_BAO_OFFLINE, config.NGUONG_CHAN_OFFLINE, "offline"


def kiem_tra_trung(
    db: sqlite3.Connection,
    ten_de_tai: str,
    tom_tat: str = "",
    tu_khoa: str = "",
    top_k: int = 5,
    loai_tru_ma_dt: set[str] | None = None,
) -> dict:
    """So khớp đề tài đầu vào với toàn bộ đề tài đang hoạt động trong CSDL."""
    loai_tru = loai_tru_ma_dt or set()
    rows = db.execute(
        "SELECT ma_dt, ma_sv, ma_gv, ten_de_tai, tom_tat, tu_khoa, nganh FROM de_tai WHERE trang_thai != 'da_huy'"
    ).fetchall()
    ung_vien = [dict(r) for r in rows if r["ma_dt"] not in loai_tru]
    ng_canh_bao, ng_chan, che_do = nguong_hien_tai()

    if not ung_vien:
        return {"che_do": che_do, "nguong_canh_bao": ng_canh_bao, "nguong_chan": ng_chan,
                "diem_cao_nhat": 0.0, "muc_do": "an_toan", "ket_qua": []}

    van_ban_moi = ghep_noi_dung(ten_de_tai, tom_tat, tu_khoa)
    van_ban_kho = [ghep_noi_dung(u["ten_de_tai"], u["tom_tat"], u["tu_khoa"]) for u in ung_vien]

    if che_do == "ollama":
        try:
            vecs = llm.embed([van_ban_moi] + van_ban_kho)
            v_moi, v_kho = vecs[0], vecs[1:]
            diem = [_cosine_dense(v_moi, vk) for vk in v_kho]
        except Exception:
            che_do = "offline"
            ng_canh_bao, ng_chan = config.NGUONG_CANH_BAO_OFFLINE, config.NGUONG_CHAN_OFFLINE
            vecs = _vector_tfidf([van_ban_moi] + van_ban_kho)
            v_moi, v_kho = vecs[0], vecs[1:]
            diem = [_cosine_sparse(v_moi, vk) for vk in v_kho]
    else:
        vecs = _vector_tfidf([van_ban_moi] + van_ban_kho)
        v_moi, v_kho = vecs[0], vecs[1:]
        diem = [_cosine_sparse(v_moi, vk) for vk in v_kho]

    xep = sorted(zip(diem, ung_vien), key=lambda x: -x[0])[:top_k]
    ket_qua = [
        {
            "ma_dt": u["ma_dt"],
            "ten_de_tai": u["ten_de_tai"],
            "nganh": u["nganh"],
            "ma_gv": u["ma_gv"],
            "do_tuong_dong": round(float(s), 4),
        }
        for s, u in xep
    ]
    max_score = ket_qua[0]["do_tuong_dong"] if ket_qua else 0.0
    if max_score >= ng_chan:
        muc_do = "chan"
    elif max_score >= ng_canh_bao:
        muc_do = "canh_bao"
    else:
        muc_do = "an_toan"

    return {
        "che_do": che_do,
        "nguong_canh_bao": ng_canh_bao,
        "nguong_chan": ng_chan,
        "diem_cao_nhat": max_score,
        "muc_do": muc_do,
        "ghi_chu": "Chỉ số tương đồng chỉ dùng cảnh báo trùng lặp, không kết luận đạo văn.",
        "ket_qua": ket_qua,
    }
