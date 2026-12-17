"""Router Ngân hàng Đề tài gợi ý của Giảng viên (Topic Bank)."""
from fastapi import APIRouter, Depends, HTTPException

from .. import auth, db, ngan_hang_de_tai
from ..schemas import CapNhatTrangThaiGoiYIn, TaoDeTaiGoiYIn

router = APIRouter()


@router.get("/api/ngan-hang-de-tai")
def api_danh_sach_goi_y(
    nganh: str | None = None,
    trang_thai: str | None = None,
    q: str | None = None,
    _user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": ngan_hang_de_tai.lay_danh_sach_goi_y(nganh=nganh, trang_thai=trang_thai, q=q)}


@router.post("/api/ngan-hang-de-tai", status_code=201)
def api_tao_de_tai_goi_y(
    body: TaoDeTaiGoiYIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    if user["vai_tro"] == "giang_vien":
        ma_gv = user["ma_lien_ket"]
    else:
        ma_gv = (body.ma_gv or "").strip().upper()
        if not ma_gv:
            raise HTTPException(status_code=422, detail="Thư ký khoa cần chọn mã giảng viên phụ trách đề tài gợi ý.")
    return ngan_hang_de_tai.tao_de_tai_goi_y(
        ten_de_tai=body.ten_de_tai,
        tom_tat=body.tom_tat,
        tu_khoa=body.tu_khoa,
        nganh=body.nganh,
        yeu_cau_ky_nang=body.yeu_cau_ky_nang,
        ma_gv=ma_gv,
        so_suat=body.so_suat,
        nguoi_tao=user["ten_dang_nhap"],
    )


@router.post("/api/ngan-hang-de-tai/{ma_goi_y}/trang-thai")
def api_cap_nhat_trang_thai_goi_y(
    ma_goi_y: str,
    body: CapNhatTrangThaiGoiYIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return ngan_hang_de_tai.cap_nhat_trang_thai_goi_y(
        ma_goi_y=ma_goi_y,
        trang_thai=body.trang_thai,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        ma_gv_kiem_tra=ma_gv_kiem_tra,
    )


@router.post("/api/ngan-hang-de-tai/{ma_goi_y}/chon", status_code=201)
def api_chon_de_tai_goi_y(
    ma_goi_y: str,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien")),
):
    db.nap_du_lieu_mau_neu_trong()
    return ngan_hang_de_tai.chon_dang_ky_goi_y(
        ma_goi_y=ma_goi_y,
        ma_sv=user["ma_lien_ket"],
        ho_ten_sv=user["ho_ten"],
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )
