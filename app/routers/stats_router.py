"""Router F05: Thống kê tổng quan, biểu đồ PNG và xuất báo cáo CSV."""
from fastapi import APIRouter, Depends, Response

from .. import auth, db, thong_ke

router = APIRouter()


@router.get("/api/thong-ke/tong-quan")
def api_thong_ke_tong_quan(
    dot: str | None = None,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin", "giang_vien", "thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    return thong_ke.thong_ke_tong_quan(dot=dot)


@router.get("/api/thong-ke/bieu-do/{loai}")
def api_bieu_do(
    loai: str,
    dot: str | None = None,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin", "giang_vien", "thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    png_bytes = thong_ke.ve_bieu_do(loai, dot=dot)
    return Response(content=png_bytes, media_type="image/png")


@router.get("/api/thong-ke/xuat-csv")
def api_xuat_csv(
    loai: str = "giang_vien",
    dot: str | None = None,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    ten_tep, csv_bytes = thong_ke.xuat_bao_cao_csv(loai, dot=dot)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ten_tep}"'},
    )
