"""Router Khiếu nại & Bộ đếm SLA 48 giờ làm việc [Điều 10, Khoản 2]."""
from fastapi import APIRouter, Depends

from .. import auth, db, khieu_nai
from ..schemas import TaoKhieuNaiIn, XuLyKhieuNaiIn

router = APIRouter()


@router.get("/api/khieu-nai")
def api_danh_sach_khieu_nai(
    trang_thai: str | None = None,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": khieu_nai.lay_danh_sach_khieu_nai(user=user, trang_thai=trang_thai)}


@router.post("/api/khieu-nai", status_code=201)
def api_tao_khieu_nai(
    body: TaoKhieuNaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "giang_vien")),
):
    db.nap_du_lieu_mau_neu_trong()
    return khieu_nai.tao_khieu_nai(
        nguoi_gui=user["ma_lien_ket"] or user["ten_dang_nhap"],
        vai_tro_gui=user["vai_tro"],
        loai_khieu_nai=body.loai_khieu_nai,
        doi_tuong=body.doi_tuong,
        tieu_de=body.tieu_de,
        noi_dung=body.noi_dung,
    )


@router.post("/api/khieu-nai/{ma_khieu_nai}/xu-ly")
def api_xu_ly_khieu_nai(
    ma_khieu_nai: str,
    body: XuLyKhieuNaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    return khieu_nai.xu_ly_khieu_nai(
        ma_khieu_nai=ma_khieu_nai,
        trang_thai_moi=body.trang_thai,
        phan_hoi=body.phan_hoi,
        nguoi_xu_ly=user["ten_dang_nhap"],
    )
