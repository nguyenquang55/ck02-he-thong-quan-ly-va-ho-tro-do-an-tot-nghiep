"""Router Hội đồng Bảo vệ, Phân công Phản biện (GVPB != GVHD) và Chấm điểm [Điều 8]."""
from fastapi import APIRouter, Depends, Response

from .. import auth, db, hoi_dong
from ..schemas import ChamDiemBaoVeIn, PhanCongBaoVeIn, TaoHoiDongIn

router = APIRouter()


@router.get("/api/hoi-dong")
def api_danh_sach_hoi_dong(user: dict = Depends(auth.nguoi_dung_hien_tai)):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": hoi_dong.lay_danh_sach_hoi_dong(user=user)}


@router.post("/api/hoi-dong", status_code=201)
def api_tao_hoi_dong(
    body: TaoHoiDongIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return hoi_dong.tao_hoi_dong(
        ten_hoi_dong=body.ten_hoi_dong,
        nganh=body.nganh,
        ngay_bao_ve=body.ngay_bao_ve,
        phong=body.phong,
        chu_tich=body.chu_tich or user["ho_ten"],
        thu_ky_hd=body.thu_ky_hd,
        uy_vien=body.uy_vien,
        nguoi_tao=user["ten_dang_nhap"],
    )


@router.get("/api/hoi-dong/ung-vien")
def api_ung_vien_bao_ve(
    nganh: str | None = None,
    _user: dict = Depends(auth.yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": hoi_dong.lay_ung_vien_bao_ve(nganh=nganh)}


@router.get("/api/hoi-dong/xuat-csv")
def api_xuat_csv_hoi_dong(
    ma_hd: str | None = None,
    _user: dict = Depends(auth.yeu_cau_vai_tro("chu_tich_hd", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ten_tep, csv_bytes = hoi_dong.xuat_csv_hoi_dong(ma_hd=ma_hd)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ten_tep}"'},
    )


@router.post("/api/hoi-dong/{ma_hd}/phan-cong", status_code=201)
def api_phan_cong_bao_ve(
    ma_hd: str,
    body: PhanCongBaoVeIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    return hoi_dong.phan_cong_bao_ve(
        ma_hd=ma_hd,
        ma_de_tai=body.ma_de_tai,
        ma_gv_phan_bien=body.ma_gv_phan_bien,
        nguoi_phan_cong=user["ten_dang_nhap"],
    )


@router.post("/api/hoi-dong/phan-cong/{pc_id}/cham-diem")
def api_cham_diem_bao_ve(
    pc_id: int,
    body: ChamDiemBaoVeIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("chu_tich_hd", "giang_vien")),
):
    db.nap_du_lieu_mau_neu_trong()
    return hoi_dong.cham_diem_bao_ve(
        pc_id=pc_id,
        user=user,
        diem_gvhd=body.diem_gvhd,
        diem_gvpb=body.diem_gvpb,
        diem_hoi_dong=body.diem_hoi_dong,
        nhan_xet_hd=body.nhan_xet_hd,
        chot_diem=body.chot_diem,
    )
