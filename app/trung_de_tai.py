"""F01 — Phát hiện đề tài trùng lặp ngữ nghĩa (chạy song song chế độ offline và Ollama).

Lưu ý nghiệp vụ (NF01):
- Chỉ trả về điểm tương đồng và danh sách đề tài gần nhất để giảng viên/Thư ký khoa xem xét.
- Tuyệt đối KHÔNG kết luận đạo văn.
"""
import math
import re
import unicodedata
from collections import Counter

import numpy as np

from . import config, llm

DUNG_TU_VIET = {
    "xây", "dựng", "phát", "triển", "ứng", "dụng", "nghiên", "cứu", "thiết", "kế",
    "hệ", "thống", "phần", "mềm", "công", "cụ", "nền", "tảng", "bộ", "máy", "giải", "pháp",
    "dựa", "trên", "bằng", "sử", "cho", "của", "và", "với", "tại", "trong", "qua", "theo",
    "nhằm", "giúp", "tự", "động", "hóa", "kết", "hợp", "áp", "triển", "khai", "một", "các",
    "những", "này", "đó", "từ", "tới", "đến", "về", "là", "có", "được", "thực", "hiện",
    "mô", "hình", "thuật", "toán", "kỹ", "thuật", "phương", "pháp", "trực", "tuyến",
    "cổng", "vào", "phù", "hợp", "thông", "qua", "tổng", "hợp", "chương", "trình",
    "cơ", "sở", "dữ", "liệu", "người", "dùng", "khách", "hàng", "bài", "toán",
}

# Ánh xạ cụm thuật ngữ đồng nghĩa Việt - Anh chuyên ngành CNTT
CUM_DONG_NGHIA = [
    ("mạng nơ ron tích chập", "k_cnn"),
    ("mạng nơ-ron tích chập", "k_cnn"),
    ("mạng tích chập sâu", "k_cnn"),
    ("mạng tích chập", "k_cnn"),
    ("convolutional neural network", "k_cnn"),
    ("cnn", "k_cnn"),
    ("yolo", "k_yolo"),
    ("học sâu", "k_hoc_sau"),
    ("deep learning", "k_hoc_sau"),
    ("nhận dạng ký tự quang học", "k_ocr"),
    ("ký tự quang học", "k_ocr"),
    ("đọc ký tự", "k_ocr"),
    ("ocr", "k_ocr"),
    ("biển kiểm soát", "k_bien_so"),
    ("biển số xe", "k_bien_so"),
    ("biển số", "k_bien_so"),
    ("xe gắn máy", "k_xe_may"),
    ("xe hai bánh", "k_xe_may"),
    ("xe máy", "k_xe_may"),
    ("bãi giữ xe", "k_bai_xe"),
    ("nhà xe", "k_bai_xe"),
    ("bãi xe", "k_bai_xe"),
    ("thời gian thực", "k_realtime"),
    ("nhận diện", "k_nhan_dien"),
    ("nhận dạng", "k_nhan_dien"),
    ("phát hiện", "k_nhan_dien"),
    ("nhận biết", "k_nhan_dien"),
    ("trích xuất", "k_doc_ky_tu"),
    ("đọc tự động", "k_doc_ky_tu"),
    ("gợi ý", "k_goi_y"),
    ("đề xuất", "k_goi_y"),
    ("khuyến nghị", "k_goi_y"),
    ("lọc cộng tác", "k_loc_cong_tac"),
    ("collaborative filtering", "k_loc_cong_tac"),
    ("thương mại điện tử", "k_tmdt"),
    ("bán hàng trực tuyến", "k_tmdt"),
    ("mua sắm trực tuyến", "k_tmdt"),
    ("mua sắm online", "k_tmdt"),
    ("mua sắm", "k_tmdt"),
    ("người mua", "k_nguoi_mua"),
    ("hành vi", "k_hanh_vi"),
    ("lịch sử đơn hàng", "k_don_hang"),
    ("lịch sử mua", "k_don_hang"),
    ("sản phẩm", "k_san_pham"),
    ("mặt hàng", "k_san_pham"),
    ("trợ lý ảo", "k_chatbot"),
    ("chatbot", "k_chatbot"),
    ("hỏi đáp", "k_hoi_dap"),
    ("giải đáp", "k_hoi_dap"),
    ("quy chế đào tạo", "k_quy_dinh_hv"),
    ("quy định học vụ", "k_quy_dinh_hv"),
    ("sổ tay sinh viên", "k_quy_dinh_hv"),
    ("thủ tục đào tạo", "k_quy_dinh_hv"),
    ("trích dẫn nguồn", "k_trich_dan"),
    ("dẫn chứng điều khoản", "k_trich_dan"),
    ("mô hình ngôn ngữ lớn", "k_llm"),
    ("llm", "k_llm"),
    ("truy hồi tăng cường", "k_rag"),
    ("tìm kiếm ngữ nghĩa", "k_rag"),
    ("truy hồi văn bản", "k_rag"),
    ("rag", "k_rag"),
    ("xâm nhập mạng", "k_xam_nhap"),
    ("tấn công mạng", "k_xam_nhap"),
    ("xâm nhập trái phép", "k_xam_nhap"),
    ("mạng nội bộ", "k_mang_lan"),
    ("mạng lan", "k_mang_lan"),
    ("gói tin", "k_goi_tin"),
    ("lưu lượng", "k_luu_luong"),
    ("bất thường", "k_bat_thuong"),
    ("từ chối dịch vụ", "k_ddos"),
    ("ddos", "k_ddos"),
    ("rừng ngẫu nhiên", "k_random_forest"),
    ("random forest", "k_random_forest"),
    ("học máy", "k_hoc_may"),
    ("chuỗi khối", "k_blockchain"),
    ("blockchain", "k_blockchain"),
    ("sổ cái phân tán", "k_so_cai"),
    ("hợp đồng thông minh", "k_smart_contract"),
    ("truy xuất nguồn gốc", "k_truy_xuat"),
    ("theo dõi nguồn gốc", "k_truy_xuat"),
    ("lưu vết", "k_truy_xuat"),
    ("nông sản", "k_nong_san"),
    ("thực phẩm nông nghiệp", "k_nong_san"),
    ("rau củ quả", "k_nong_san"),
    ("mã qr", "k_qr"),
    ("qr", "k_qr"),
    ("bệnh án điện tử", "k_benh_an"),
    ("hồ sơ y tế điện tử", "k_benh_an"),
    ("sổ khám bệnh số hóa", "k_benh_an"),
    ("hồ sơ bệnh án", "k_benh_an"),
    ("đơn thuốc", "k_don_thuoc"),
    ("đặt lịch khám", "k_dat_kham"),
    ("hẹn lịch bác sĩ", "k_dat_kham"),
    ("đăng ký lịch khám", "k_dat_kham"),
    ("phòng khám", "k_co_so_yte"),
    ("cơ sở y tế", "k_co_so_yte"),
    ("bệnh nhân", "k_benh_nhan"),
    ("người bệnh", "k_benh_nhan"),
    ("quản trị", "k_quan_ly"),
    ("quản lý", "k_quan_ly"),
    ("cảm xúc", "k_cam_xuc"),
    ("sắc thái", "k_cam_xuc"),
    ("bình luận", "k_binh_luan"),
    ("phản hồi", "k_binh_luan"),
    ("ý kiến", "k_binh_luan"),
    ("đánh giá", "k_binh_luan"),
    ("khen chê", "k_cam_xuc"),
    ("tích cực", "k_cam_xuc"),
    ("mạng xã hội", "k_mxh"),
    ("diễn đàn xã hội", "k_mxh"),
    ("tiếng việt", "k_tieng_viet"),
    ("phobert", "k_phobert"),
    ("transformer", "k_transformer"),
    ("nhà kính", "k_nha_kinh"),
    ("nhà màng", "k_nha_kinh"),
    ("vi khí hậu", "k_moi_truong"),
    ("môi trường", "k_moi_truong"),
    ("mạng cảm biến vạn vật", "k_iot"),
    ("cảm biến", "k_cam_bien"),
    ("thiết bị nhúng", "k_cam_bien"),
    ("iot", "k_iot"),
    ("mqtt", "k_mqtt"),
    ("nhiệt độ", "k_nhiet_do"),
    ("độ ẩm", "k_do_am"),
    ("tưới tiêu", "k_tuoi"),
    ("tưới thông minh", "k_tuoi"),
    ("phun sương", "k_tuoi"),
    ("thư điện tử", "k_email"),
    ("email", "k_email"),
    ("lừa đảo", "k_phishing"),
    ("giả mạo", "k_phishing"),
    ("phishing", "k_phishing"),
    ("đường dẫn độc hại", "k_url_doc"),
    ("liên kết url", "k_url_doc"),
    ("xử lý ngôn ngữ tự nhiên", "k_nlp"),
    ("phân tích văn bản", "k_nlp"),
    ("nlp", "k_nlp"),
    ("điểm danh", "k_diem_danh"),
    ("chuyên cần", "k_diem_danh"),
    ("khuôn mặt", "k_khuon_mat"),
    ("gương mặt", "k_khuon_mat"),
    ("di động", "k_di_dong"),
    ("smartphone", "k_di_dong"),
    ("flutter", "k_di_dong"),
    ("chống giả mạo", "k_chong_gia"),
    ("chống gian lận", "k_chong_gia"),
    ("sinh viên", "k_sinh_vien"),
    ("người học", "k_sinh_vien"),
    ("giám sát", "k_giam_sat"),
    ("theo dõi", "k_giam_sat"),
    ("cảnh báo", "k_canh_bao"),
    ("phân loại", "k_phan_loai"),
]


def bo_dau_tieng_viet(van_ban: str) -> str:
    vb = van_ban.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", vb)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def _tien_xu_ly_khai_niem(van_ban: str) -> str:
    vb = unicodedata.normalize("NFC", van_ban).lower()
    vb = re.sub(r"[-_/]", " ", vb)
    for cum, ma in sorted(CUM_DONG_NGHIA, key=lambda x: len(x[0]), reverse=True):
        vb = re.sub(rf"(?<!\w){re.escape(cum)}(?!\w)", f" {ma} ", vb)
    return vb


def _tach_token_khai_niem(van_ban: str) -> tuple[list[str], set[str]]:
    vb = _tien_xu_ly_khai_niem(van_ban)
    tu = re.findall(r"[a-z0-9_àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]+", vb)
    loc = [t for t in tu if t.startswith("k_") or (t not in DUNG_TU_VIET and len(t) > 1)]
    if not loc:
        loc = tu
    khai_niem_set = {t for t in loc if t.startswith("k_")}
    tokens = []
    for t in loc:
        tokens.append(t)
        if t.startswith("k_"):
            tokens.extend([t, t])  # nhấn mạnh token khái niệm chuẩn hóa trong TF-IDF
    return tokens, khai_niem_set


def _tach_token_khong_dau(van_ban: str) -> list[str]:
    vb = bo_dau_tieng_viet(van_ban.lower())
    tu = re.findall(r"[a-z0-9]+", vb)
    loc = [t for t in tu if len(t) > 1]
    bigrams = [f"{loc[i]}_{loc[i + 1]}" for i in range(len(loc) - 1)]
    return loc + bigrams


def _tinh_tfidf_cosine(truy_van_tokens: list[str], kho_tokens: list[list[str]]) -> list[float]:
    if not kho_tokens:
        return []
    tat_ca = [truy_van_tokens] + kho_tokens
    n_docs = len(tat_ca)
    df: Counter[str] = Counter()
    for doc in tat_ca:
        for tok in set(doc):
            df[tok] += 1

    idf = {tok: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0 for tok, freq in df.items()}

    def vec_norm(tokens: list[str]) -> tuple[dict[str, float], float]:
        tf = Counter(tokens)
        vec = {tok: (1.0 + math.log(cnt)) * idf[tok] for tok, cnt in tf.items() if tok in idf}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return vec, norm

    q_vec, q_norm = vec_norm(truy_van_tokens)
    if q_norm == 0.0:
        return [0.0] * len(kho_tokens)

    scores = []
    for doc in kho_tokens:
        d_vec, d_norm = vec_norm(doc)
        if d_norm == 0.0:
            scores.append(0.0)
            continue
        dot = sum(v * d_vec.get(k, 0.0) for k, v in q_vec.items())
        scores.append(dot / (q_norm * d_norm))
    return scores


def _tinh_diem_ollama(van_ban_truy_van: str, van_ban_kho: list[str]) -> list[float] | None:
    if not llm.co_ollama_nhung():
        return None
    try:
        tat_ca = [van_ban_truy_van] + van_ban_kho
        embs = llm.embed(tat_ca)
        mat = np.asarray(embs, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        mat = mat / norms
        q = mat[0]
        sims = (mat[1:] @ q).tolist()
        return [max(0.0, min(1.0, float(s))) for s in sims]
    except Exception:
        return None


def kiem_tra_tuong_dong(
    ten_de_tai: str,
    tom_tat: str,
    danh_sach_de_tai: list[dict],
    tu_khoa: str = "",
    top_k: int = 5,
    nguong_canh_bao: float | None = None,
    nguong_chan: float | None = None,
) -> dict:
    """So sánh độ tương đồng ngữ nghĩa giữa đề tài mới và kho đề tài hiện có."""
    nguong_cb = config.NGUONG_CANH_BAO_TRUNG if nguong_canh_bao is None else nguong_canh_bao
    nguong_bl = config.NGUONG_CHAN_TRUNG if nguong_chan is None else nguong_chan

    if not danh_sach_de_tai:
        return {
            "diem_cao_nhat": 0.0,
            "muc_do": "an_toan",
            "che_do": "offline",
            "nguong_canh_bao": nguong_cb,
            "nguong_chan": nguong_bl,
            "thong_bao": "Kho đề tài chưa có dữ liệu đối chiếu; chưa phát hiện trùng lặp.",
            "ket_qua_gan_nhat": [],
        }

    vb_truy_van = f"{ten_de_tai}. {ten_de_tai}. {tom_tat}. {tu_khoa}".strip()
    vb_kho = [
        f"{d['ten_de_tai']}. {d['ten_de_tai']}. {d.get('tom_tat', '')}. {d.get('tu_khoa', '')}".strip()
        for d in danh_sach_de_tai
    ]

    q_kn_tok, q_kn_set = _tach_token_khai_niem(vb_truy_van)
    kho_kn_pairs = [_tach_token_khai_niem(x) for x in vb_kho]
    diem_kn = _tinh_tfidf_cosine(q_kn_tok, [p[0] for p in kho_kn_pairs])
    diem_kd = _tinh_tfidf_cosine(
        _tach_token_khong_dau(vb_truy_van),
        [_tach_token_khong_dau(x) for x in vb_kho],
    )

    diem_ollama = _tinh_diem_ollama(vb_truy_van, vb_kho)
    che_do = "ollama" if diem_ollama is not None else "offline"

    ket_qua = []
    for idx, dt in enumerate(danh_sach_de_tai):
        d_kn_set = kho_kn_pairs[idx][1]
        if q_kn_set and d_kn_set:
            dice_kn = (2.0 * len(q_kn_set & d_kn_set)) / (len(q_kn_set) + len(d_kn_set))
        else:
            dice_kn = 0.0
        diem_offline = 0.50 * diem_kn[idx] + 0.35 * dice_kn + 0.15 * diem_kd[idx]
        if diem_ollama is not None:
            diem_tong = 0.50 * diem_ollama[idx] + 0.50 * diem_offline
        else:
            diem_tong = diem_offline
        ket_qua.append({
            "ma_de_tai": dt["ma_de_tai"],
            "ten_de_tai": dt["ten_de_tai"],
            "nganh": dt.get("nganh", ""),
            "trang_thai": dt.get("trang_thai", ""),
            "dot": dt.get("dot", ""),
            "diem_tuong_dong": round(min(1.0, max(0.0, diem_tong)), 4),
        })

    ket_qua.sort(key=lambda x: x["diem_tuong_dong"], reverse=True)
    top = ket_qua[:top_k]
    diem_max = top[0]["diem_tuong_dong"] if top else 0.0

    if diem_max >= nguong_bl:
        muc_do = "chan"
        thong_bao = (
            f"Điểm tương đồng ngữ nghĩa đạt {diem_max:.2f} (vượt ngưỡng chặn {nguong_bl:.2f}) "
            f"so với đề tài {top[0]['ma_de_tai']}. Đây là chỉ số tương đồng hỗ trợ rà soát, không phải kết luận đạo văn."
        )
    elif diem_max >= nguong_cb:
        muc_do = "canh_bao"
        thong_bao = (
            f"Điểm tương đồng ngữ nghĩa đạt {diem_max:.2f} (vùng cảnh báo {nguong_cb:.2f}–{nguong_bl:.2f}) "
            f"so với đề tài {top[0]['ma_de_tai']}. Đề tài đưa vào trạng thái chờ duyệt để GVHD/Thư ký xem xét."
        )
    else:
        muc_do = "an_toan"
        thong_bao = f"Điểm tương đồng cao nhất đạt {diem_max:.2f} (dưới ngưỡng cảnh báo {nguong_cb:.2f})."

    return {
        "diem_cao_nhat": diem_max,
        "muc_do": muc_do,
        "che_do": che_do,
        "nguong_canh_bao": nguong_cb,
        "nguong_chan": nguong_bl,
        "thong_bao": thong_bao,
        "ket_qua_gan_nhat": top,
    }
