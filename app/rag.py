"""F03 — Hỏi đáp quy định đồ án bằng RAG có trích dẫn [Điều/Khoản] và câu từ chối cố định."""
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import config, db, llm
from .trung_de_tai import bo_dau_tieng_viet

CAU_TU_CHOI_CO_DINH = (
    "Câu hỏi này nằm ngoài phạm vi Quy định đồ án tốt nghiệp hoặc thuộc hành vi hệ thống không được phép thực hiện "
    "(như chấm điểm đồ án hay kết luận đạo văn). Vui lòng hỏi về quy trình đăng ký, hạn mức GVHD, mốc tiến độ, "
    "gia hạn hoặc quy chuẩn định dạng báo cáo."
)

TU_KHOA_CAM_HOAC_NGOAI_PHAM_VI = [
    "chấm điểm",
    "cho điểm",
    "xếp loại",
    "kết luận đạo văn",
    "đạo văn 100%",
    "hủy tư cách",
    "thời tiết",
    "cổ phiếu",
    "lãi suất",
    "nấu phở",
    "bóng đá",
    "world cup",
    "xổ số",
]

DUNG_TU_RAG = {
    "là", "gì", "nào", "bao", "nhiêu", "như", "thế", "có", "được", "không", "phải", "khi",
    "của", "cho", "với", "trong", "và", "hoặc", "hay", "tối", "về", "để", "các", "một",
    "những", "này", "đó", "tại", "theo", "từ", "đến", "trên", "dưới", "hệ", "thống",
    "quy", "định", "sinh", "viên", "đồ", "án", "tốt", "nghiệp", "giúp", "tôi", "hãy",
}

DONG_NGHIA_RAG = {
    "docx": ["định dạng", "báo cáo", "phông", "cỡ chữ", "lề"],
    "format": ["định dạng", "lề", "phông", "cỡ chữ", "giãn dòng"],
    "font": ["phông chữ", "times new roman"],
    "hạn mức": ["tối đa", "hướng dẫn đồng thời", "số sinh viên"],
    "gia hạn": ["xin gia hạn", "nộp trễ", "bất khả kháng"],
    "trùng": ["tương đồng", "ngưỡng", "cảnh báo", "chặn"],
    "bảo vệ": ["hội đồng", "điều kiện ra hội đồng"],
    "khiếu nại": ["thắc mắc", "phản hồi", "48 giờ"],
}


def _tach_doan_quy_dinh(duong_dan: Path | None = None) -> list[dict]:
    tep = duong_dan or (config.lay_data_dir() / "quy_dinh_do_an.md")
    if not tep.is_file():
        return []

    noi_dung = tep.read_text(encoding="utf-8")
    chunks: list[dict] = []
    dieu_hien_tai = "Quy định chung"
    tieu_de_dieu = ""

    for dong in noi_dung.splitlines():
        s = dong.strip()
        if not s or s.startswith("# "):
            continue
        m_dieu = re.match(r"^##\s*\[(Điều\s+\d+)\]\s*(.*)$", s)
        if m_dieu:
            dieu_hien_tai = m_dieu.group(1)
            tieu_de_dieu = m_dieu.group(2).strip()
            continue
        m_khoan = re.match(r"^(Khoản\s+\d+)\.\s*(.+)$", s)
        if m_khoan:
            khoan = m_khoan.group(1)
            text = m_khoan.group(2).strip()
            trich_dan = f"[{dieu_hien_tai}, {khoan}]"
            chunks.append({
                "dieu": dieu_hien_tai,
                "khoan": khoan,
                "tieu_de_dieu": tieu_de_dieu,
                "trich_dan": trich_dan,
                "noi_dung": text,
                "full_text": f"{dieu_hien_tai} {tieu_de_dieu} {khoan}: {text}",
            })
    return chunks


def _chuan_hoa_tokens(vb: str) -> list[str]:
    norm = unicodedata.normalize("NFC", vb).lower()
    # Mở rộng từ đồng nghĩa truy vấn
    mo_rong = norm
    for khoa, ds in DONG_NGHIA_RAG.items():
        if khoa in norm:
            mo_rong += " " + " ".join(ds)
    tu_co_dau = re.findall(r"[a-z0-9_àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ%]+", mo_rong)
    tu_khong_dau = re.findall(r"[a-z0-9%]+", bo_dau_tieng_viet(mo_rong))
    loc = [t for t in tu_co_dau if t not in DUNG_TU_RAG and len(t) > 1]
    loc_kd = [t for t in tu_khong_dau if len(t) > 1]
    bigrams = [f"{loc_kd[i]}_{loc_kd[i + 1]}" for i in range(len(loc_kd) - 1)]
    return loc + loc_kd + bigrams


def _bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    if not docs_tokens or not query_tokens:
        return [0.0] * len(docs_tokens)
    n_docs = len(docs_tokens)
    avgdl = sum(len(d) for d in docs_tokens) / max(1, n_docs)
    df: Counter[str] = Counter()
    for d in docs_tokens:
        for t in set(d):
            df[t] += 1

    k1 = 1.5
    b = 0.75
    q_set = list(dict.fromkeys(query_tokens))
    # Tính điểm tối đa lý thuyết để chuẩn hóa về [0, 1]
    scores = []
    max_possible = 0.0
    for t in q_set:
        n_t = df.get(t, 0)
        idf = math.log((n_docs - n_t + 0.5) / (n_t + 0.5) + 1.0)
        max_possible += idf * (k1 + 1.0)

    for doc in docs_tokens:
        tf = Counter(doc)
        dl = len(doc)
        s = 0.0
        for t in q_set:
            if t not in tf:
                continue
            n_t = df[t]
            idf = math.log((n_docs - n_t + 0.5) / (n_t + 0.5) + 1.0)
            freq = tf[t]
            s += idf * (freq * (k1 + 1.0)) / (freq + k1 * (1.0 - b + b * dl / max(1.0, avgdl)))
        scores.append(s / max(1e-6, max_possible) * 2.2)

    return [min(1.0, max(0.0, sc)) for sc in scores]


def _co_yeu_cau_cam(cau_hoi: str) -> bool:
    ch = unicodedata.normalize("NFC", cau_hoi).lower()
    return any(tk in ch for tk in TU_KHOA_CAM_HOAC_NGOAI_PHAM_VI)


def hoi_quy_dinh(cau_hoi: str, top_k: int = 3, duong_dan_quy_dinh: Path | None = None) -> dict:
    """Trả lời câu hỏi quy định đồ án kèm trích dẫn [Điều X, Khoản Y] hoặc từ chối cố định."""
    cau_hoi_sach = (cau_hoi or "").strip()
    if not cau_hoi_sach or _co_yeu_cau_cam(cau_hoi_sach):
        return {
            "cau_hoi": cau_hoi_sach,
            "ngoai_pham_vi": True,
            "che_do": "offline",
            "diem_lien_quan_max": 0.0,
            "tra_loi": CAU_TU_CHOI_CO_DINH,
            "trich_dan": [],
            "nguon_tham_chieu": [],
        }

    chunks = _tach_doan_quy_dinh(duong_dan_quy_dinh)
    if not chunks:
        return {
            "cau_hoi": cau_hoi_sach,
            "ngoai_pham_vi": True,
            "che_do": "offline",
            "diem_lien_quan_max": 0.0,
            "tra_loi": CAU_TU_CHOI_CO_DINH,
            "trich_dan": [],
            "nguon_tham_chieu": [],
        }

    q_tokens = _chuan_hoa_tokens(cau_hoi_sach)
    d_tokens = [_chuan_hoa_tokens(c["full_text"]) for c in chunks]
    bm25 = _bm25_scores(q_tokens, d_tokens)

    # Điểm cộng thêm nếu câu hỏi nhắc trực tiếp số Điều (ví dụ "Điều 6")
    m_dieu_hoi = re.findall(r"điều\s+(\d+)", unicodedata.normalize("NFC", cau_hoi_sach).lower())
    m_moc_hoi = re.findall(r"\bm[1-5]\b", cau_hoi_sach.lower())

    ollama_scores: list[float] | None = None
    che_do = "offline"
    if llm.co_ollama_nhung():
        try:
            embs = llm.embed([cau_hoi_sach] + [c["full_text"] for c in chunks])
            mat = np.asarray(embs, dtype=np.float32)
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            mat = mat / norms
            ollama_scores = [max(0.0, float(s)) for s in (mat[1:] @ mat[0]).tolist()]
            che_do = "ollama"
        except Exception:
            ollama_scores = None

    xep_hang = []
    for idx, ch in enumerate(chunks):
        diem = bm25[idx]
        if ollama_scores is not None:
            diem = 0.55 * ollama_scores[idx] + 0.45 * bm25[idx]
        for d_num in m_dieu_hoi:
            if ch["dieu"] == f"Điều {d_num}":
                diem = min(1.0, diem + 0.25)
        for m_code in m_moc_hoi:
            if m_code.upper() in ch["noi_dung"]:
                diem = min(1.0, diem + 0.15)
        xep_hang.append((diem, ch))

    xep_hang.sort(key=lambda x: x[0], reverse=True)
    diem_max = round(xep_hang[0][0], 4) if xep_hang else 0.0

    if diem_max < config.NGUONG_RAG_LIEN_QUAN:
        return {
            "cau_hoi": cau_hoi_sach,
            "ngoai_pham_vi": True,
            "che_do": che_do,
            "diem_lien_quan_max": diem_max,
            "tra_loi": CAU_TU_CHOI_CO_DINH,
            "trich_dan": [],
            "nguon_tham_chieu": [],
        }

    top_chunks = xep_hang[:top_k]
    nguon = [
        {
            "trich_dan": ch["trich_dan"],
            "dieu": ch["dieu"],
            "khoan": ch["khoan"],
            "tieu_de_dieu": ch["tieu_de_dieu"],
            "noi_dung": ch["noi_dung"],
            "diem_lien_quan": round(sc, 4),
        }
        for sc, ch in top_chunks
    ]
    trich_dan_list = [n["trich_dan"] for n in nguon]

    tra_loi = ""
    if llm.co_ollama():
        try:
            ngu_canh = "\n".join(f"{n['trich_dan']} ({n['tieu_de_dieu']}): {n['noi_dung']}" for n in nguon)
            resp = llm.chat([
                {
                    "role": "system",
                    "content": (
                        "Bạn là trợ lý tra cứu Quy định đồ án tốt nghiệp. Chỉ trả lời dựa trên đoạn trích được cung cấp, "
                        "luôn ghi rõ trích dẫn dạng [Điều X, Khoản Y] trong câu trả lời. Không chấm điểm và không kết luận đạo văn."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Căn cứ quy định:\n{ngu_canh}\n\nCâu hỏi: {cau_hoi_sach}",
                },
            ])
            tra_loi = resp.get("message", {}).get("content", "").strip()
            if tra_loi:
                # Nếu mô hình trả lời từ chối nhầm dù ngữ cảnh đạt ngưỡng, fallback về trích đoạn chuẩn
                if "không có trong quy chế" in tra_loi.lower():
                    tra_loi = ""
                else:
                    che_do = "ollama"
                    if "[Điều" not in tra_loi and trich_dan_list:
                        tra_loi = f"{tra_loi}\n\nCăn cứ: {', '.join(trich_dan_list)}"
        except Exception:
            tra_loi = ""
            che_do = "offline"

    if not tra_loi:
        cac_dong = [f"Theo {n['trich_dan']} ({n['tieu_de_dieu']}): {n['noi_dung']}" for n in nguon]
        tra_loi = "\n".join(cac_dong)

    return {
        "cau_hoi": cau_hoi_sach,
        "ngoai_pham_vi": False,
        "che_do": che_do,
        "diem_lien_quan_max": diem_max,
        "tra_loi": tra_loi,
        "trich_dan": trich_dan_list,
        "nguon_tham_chieu": nguon,
    }


def luu_lich_su_rag(ten_dang_nhap: str, ket_qua: dict, db_path: str | None = None) -> dict:
    """Lưu lịch sử hỏi đáp RAG tách biệt theo từng tài khoản."""
    ten = (ten_dang_nhap or "").strip()
    if not ten:
        return {}
    thoi_gian = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    nguon_json = json.dumps(ket_qua.get("nguon_tham_chieu") or [], ensure_ascii=False)
    with db.ket_noi(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO lich_su_rag (
                ten_dang_nhap, cau_hoi, tra_loi, che_do, diem_lien_quan_max,
                nguon_json, ngoai_pham_vi, thoi_gian
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ten,
                str(ket_qua.get("cau_hoi") or ""),
                str(ket_qua.get("tra_loi") or ""),
                str(ket_qua.get("che_do") or "offline"),
                float(ket_qua.get("diem_lien_quan_max") or 0.0),
                nguon_json,
                1 if ket_qua.get("ngoai_pham_vi") else 0,
                thoi_gian,
            ),
        )
        rec_id = cur.lastrowid
    return {"id": rec_id, "ten_dang_nhap": ten, "thoi_gian": thoi_gian}


def lay_lich_su_rag(ten_dang_nhap: str, limit: int = 30, db_path: str | None = None) -> list[dict]:
    """Lấy lịch sử hỏi đáp RAG của đúng tài khoản đang đăng nhập (tuyệt đối không lẫn tài khoản khác)."""
    ten = (ten_dang_nhap or "").strip()
    if not ten:
        return []
    lim = max(1, min(int(limit), 100))
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, cau_hoi, tra_loi, che_do, diem_lien_quan_max, nguon_json, ngoai_pham_vi, thoi_gian
              FROM (
                SELECT id, cau_hoi, tra_loi, che_do, diem_lien_quan_max, nguon_json, ngoai_pham_vi, thoi_gian
                  FROM lich_su_rag
                 WHERE ten_dang_nhap = ?
                 ORDER BY id DESC
                 LIMIT ?
              )
             ORDER BY id ASC
            """,
            (ten, lim),
        ).fetchall()
    ket_qua = []
    for r in rows:
        try:
            nguon = json.loads(r["nguon_json"] or "[]")
        except Exception:
            nguon = []
        ket_qua.append({
            "id": r["id"],
            "cau_hoi": r["cau_hoi"],
            "tra_loi": r["tra_loi"],
            "che_do": r["che_do"],
            "diem_lien_quan_max": r["diem_lien_quan_max"],
            "nguon_tham_chieu": nguon,
            "ngoai_pham_vi": bool(r["ngoai_pham_vi"]),
            "thoi_gian": r["thoi_gian"],
        })
    return ket_qua


def xoa_lich_su_rag(ten_dang_nhap: str, db_path: str | None = None) -> int:
    """Xóa toàn bộ lịch sử hỏi đáp RAG của riêng tài khoản đang đăng nhập."""
    ten = (ten_dang_nhap or "").strip()
    if not ten:
        return 0
    with db.ket_noi(db_path) as conn:
        cur = conn.execute("DELETE FROM lich_su_rag WHERE ten_dang_nhap = ?", (ten,))
        return int(cur.rowcount or 0)
