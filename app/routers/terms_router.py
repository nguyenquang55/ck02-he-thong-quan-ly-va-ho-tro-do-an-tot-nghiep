"""Router Quản trị Vòng đời Học kỳ (Term Lifecycle) và cấu hình ngày 5 mốc M1–M5."""
from fastapi import APIRouter, Depends

from .. import auth, db, quan_tri_dot
from ..schemas import CapNhatMocIn, DongHocKyIn, TaoDotMoiIn

router = APIRouter()


@router.get("/api/dot-do-an")
def api_danh_sach_dot(_user: dict = Depends(auth.nguoi_dung_hien_tai)):
    db.nap_du_lieu_mau_neu_trong()
    return {
        "dot_hien_tai": db.lay_dot_hien_tai(),
        "danh_sach": quan_tri_dot.lay_danh_sach_dot(),
    }


@router.post("/api/dot-do-an", status_code=201)
def api_tao_dot_moi(
    body: TaoDotMoiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return quan_tri_dot.tao_dot_moi(
        ma_dot=body.ma_dot,
        ten_dot=body.ten_dot,
        ngay_bat_dau=body.ngay_bat_dau,
        ngay_ket_thuc=body.ngay_ket_thuc,
        dat_lam_hien_tai=body.dat_lam_hien_tai,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )


@router.post("/api/dot-do-an/{ma_dot}/kich-hoat")
def api_kich_hoat_dot(
    ma_dot: str,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return quan_tri_dot.dat_dot_hien_tai(ma_dot=ma_dot, nguoi_thuc_hien=user["ten_dang_nhap"])


@router.post("/api/dot-do-an/{ma_dot}/dong")
def api_dong_hoc_ky(
    ma_dot: str,
    body: DongHocKyIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return quan_tri_dot.dong_hoc_ky_luu_tru(
        ma_dot=ma_dot,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        ghi_chu=body.ghi_chu,
    )


@router.post("/api/moc-tien-do/{ma_moc}")
def api_cap_nhat_moc(
    ma_moc: str,
    body: CapNhatMocIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return quan_tri_dot.cap_nhat_moc_tien_do(
        ma_moc=ma_moc,
        han_nop=body.han_nop,
        ten_moc=body.ten_moc,
        mo_ta=body.mo_ta,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )
