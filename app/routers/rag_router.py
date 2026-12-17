"""Router F03: RAG hỏi đáp quy định đồ án có trích dẫn và lịch sử tách biệt theo tài khoản."""
from fastapi import APIRouter, Depends

from .. import auth, db, rag
from ..schemas import HoiRagIn

router = APIRouter()


@router.post("/api/rag/hoi")
def api_rag_hoi(
    body: HoiRagIn,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    kq = rag.hoi_quy_dinh(body.cau_hoi, top_k=body.top_k)
    rag.luu_lich_su_rag(user["ten_dang_nhap"], kq)
    return kq


@router.get("/api/rag/lich-su")
def api_rag_lich_su(
    limit: int = 30,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": rag.lay_lich_su_rag(user["ten_dang_nhap"], limit=limit)}


@router.delete("/api/rag/lich-su")
def api_rag_xoa_lich_su(user: dict = Depends(auth.nguoi_dung_hien_tai)):
    db.nap_du_lieu_mau_neu_trong()
    da_xoa = rag.xoa_lich_su_rag(user["ten_dang_nhap"])
    return {"ok": True, "da_xoa": da_xoa}
