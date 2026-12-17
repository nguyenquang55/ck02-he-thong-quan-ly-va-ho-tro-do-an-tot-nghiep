"""Router F01: Giảng viên, Đề tài, Kiểm tra trùng, Duyệt & Hủy trước M2."""
from fastapi import APIRouter, Depends, HTTPException

from .. import auth, db, trung_de_tai
from ..schemas import DangKyDeTaiIn, DuyetDeTaiIn, HuyDeTaiIn, KiemTraTrungIn, XacNhanGvIn

router = APIRouter()


@router.get("/api/giang-vien")
def danh_sach_giang_vien(
    nganh: str | None = None,
    _user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    with db.ket_noi() as conn:
        if nganh:
            rows = conn.execute(
                "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
                "FROM giang_vien WHERE nganh = ? ORDER BY ma_gv ASC",
                (nganh,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
                "FROM giang_vien ORDER BY ma_gv ASC"
            ).fetchall()
    return {"danh_sach": [dict(r) for r in rows]}


@router.get("/api/de-tai")
def danh_sach_de_tai(
    nganh: str | None = None,
    trang_thai: str | None = None,
    dot: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int | None = None,
    limit: int = 200,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    dieu_kien = []
    tham_so: list = []
    if nganh:
        dieu_kien.append("nganh = ?")
        tham_so.append(nganh)
    if trang_thai:
        dieu_kien.append("trang_thai = ?")
        tham_so.append(trang_thai)
    if dot:
        dieu_kien.append("dot = ?")
        tham_so.append(dot.strip().upper())
    if q and q.strip():
        like = f"%{q.strip()}%"
        dieu_kien.append("(ma_de_tai LIKE ? OR ten_de_tai LIKE ? OR ma_sv LIKE ? OR ma_gv LIKE ?)")
        tham_so.extend([like, like, like, like])
    if user["vai_tro"] == "giang_vien":
        dieu_kien.append("ma_gv = ?")
        tham_so.append(user["ma_lien_ket"])

    where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
    per_page = max(1, min(page_size if page_size is not None else limit, 500))
    cur_page = max(1, page)
    offset = (cur_page - 1) * per_page

    with db.ket_noi() as conn:
        tong_so = conn.execute(f"SELECT COUNT(*) FROM de_tai {where_sql}", tuple(tham_so)).fetchone()[0]
        rows = conn.execute(
            f"SELECT ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, ma_gv, "
            f"trang_thai, diem_trung_max, de_tai_trung_ma, ngay_dang_ky, dot, "
            f"COALESCE(xac_nhan_gv, 'da_nhan') AS xac_nhan_gv, COALESCE(ghi_chu_gv, '') AS ghi_chu_gv "
            f"FROM de_tai {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            (*tham_so, per_page, offset),
        ).fetchall()

    ket_qua = []
    for r in rows:
        item = dict(r)
        if user["vai_tro"] == "sinh_vien" and item["ma_sv"] != user["ma_lien_ket"]:
            item["ho_ten_sv"] = "Đã ẩn danh"
        ket_qua.append(item)
    return {"danh_sach": ket_qua, "tong_so": tong_so, "page": cur_page, "page_size": per_page}


@router.post("/api/de-tai/kiem-tra-trung")
def api_kiem_tra_trung(
    body: KiemTraTrungIn,
    _user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    kho = db.lay_danh_sach_de_tai_de_so_sanh()
    return trung_de_tai.kiem_tra_tuong_dong(
        body.ten_de_tai, body.tom_tat, kho, tu_khoa=body.tu_khoa, top_k=body.top_k
    )


@router.post("/api/de-tai/dang-ky", status_code=201)
def api_dang_ky_de_tai(
    body: DangKyDeTaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()

    if user["vai_tro"] == "sinh_vien":
        if body.ma_sv != user["ma_lien_ket"]:
            raise HTTPException(status_code=403, detail="Sinh viên chỉ được đăng ký đề tài cho chính mình.")
        if body.duyet_ngoai_le_trung:
            raise HTTPException(status_code=403, detail="Chỉ Thư ký khoa mới được duyệt ngoại lệ trùng đề tài.")
        ma_sv_thuc = user["ma_lien_ket"]
        ho_ten_thuc = body.ho_ten_sv.strip() or user["ho_ten"]
    else:
        ma_sv_thuc = body.ma_sv.strip()
        ho_ten_thuc = body.ho_ten_sv.strip()

    with db.ket_noi() as conn:
        db.kiem_tra_dieu_kien_sv(conn, ma_sv_thuc)
        sv_ton_tai = conn.execute(
            "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (ma_sv_thuc,),
        ).fetchone()
        if sv_ton_tai:
            raise db.LoiNghiepVu(
                409,
                "SV_DA_DANG_KY",
                f"Sinh viên {ma_sv_thuc} đã có đề tài đang hoạt động ({sv_ton_tai['ma_de_tai']}).",
                {"ma_de_tai_hien_tai": sv_ton_tai["ma_de_tai"]},
            )
        gv_ton_tai = conn.execute("SELECT ma_gv FROM giang_vien WHERE ma_gv = ?", (body.ma_gv,)).fetchone()
        if not gv_ton_tai:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên {body.ma_gv}.")

    kho = db.lay_danh_sach_de_tai_de_so_sanh()
    kq_trung = trung_de_tai.kiem_tra_tuong_dong(body.ten_de_tai, body.tom_tat, kho, tu_khoa=body.tu_khoa, top_k=5)

    if kq_trung["muc_do"] == "chan":
        duoc_ngoai_le = body.duyet_ngoai_le_trung and user["vai_tro"] == "thu_ky_khoa"
        if not duoc_ngoai_le:
            raise db.LoiNghiepVu(409, "TRUNG_DE_TAI", kq_trung["thong_bao"], kq_trung)

    trang_thai = "cho_duyet" if kq_trung["muc_do"] in ("canh_bao", "chan") else "da_duyet"
    ma_trung = kq_trung["ket_qua_gan_nhat"][0]["ma_de_tai"] if kq_trung["ket_qua_gan_nhat"] else ""
    ly_do = kq_trung["thong_bao"] if trang_thai == "cho_duyet" else ""

    ket_qua = db.dang_ky_de_tai_nguyen_tu(
        ten_de_tai=body.ten_de_tai,
        tom_tat=body.tom_tat,
        tu_khoa=body.tu_khoa,
        nganh=body.nganh,
        ma_sv=ma_sv_thuc,
        ho_ten_sv=ho_ten_thuc,
        ma_gv=body.ma_gv,
        trang_thai=trang_thai,
        diem_trung_max=kq_trung["diem_cao_nhat"],
        de_tai_trung_ma=ma_trung,
        ly_do_canh_bao=ly_do,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )
    ket_qua["kiem_tra_trung"] = kq_trung
    return ket_qua


@router.post("/api/de-tai/{ma_de_tai}/duyet")
def api_duyet_de_tai(
    ma_de_tai: str,
    body: DuyetDeTaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return db.duyet_de_tai_trong_kho(
        ma_de_tai=ma_de_tai,
        chap_nhan=body.chap_nhan,
        nguoi_duyet=user["ten_dang_nhap"],
        ghi_chu=body.ghi_chu,
        ma_gv_kiem_tra=ma_gv_kiem_tra,
    )


@router.post("/api/de-tai/{ma_de_tai}/xac-nhan-gv")
def api_xac_nhan_gv_de_tai(
    ma_de_tai: str,
    body: XacNhanGvIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return db.xac_nhan_gv_de_tai(
        ma_de_tai=ma_de_tai,
        dong_y=body.dong_y,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        ghi_chu=body.ghi_chu,
        ma_gv_kiem_tra=ma_gv_kiem_tra,
    )


@router.post("/api/de-tai/{ma_de_tai}/huy")
def api_huy_de_tai(
    ma_de_tai: str,
    body: HuyDeTaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_sv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "sinh_vien" else None
    return db.huy_de_tai_truoc_m2(
        ma_de_tai=ma_de_tai,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        ly_do=body.ly_do,
        ma_sv_kiem_tra=ma_sv_kiem_tra,
        la_thu_ky=(user["vai_tro"] == "thu_ky_khoa"),
    )
