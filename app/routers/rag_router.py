"""Router F03: RAG hỏi đáp quy định đồ án có trích dẫn."""
from fastapi import APIRouter, Depends

from .. import auth, rag
from ..schemas import HoiRagIn

router = APIRouter()


@router.post("/api/rag/hoi")
def api_rag_hoi(
    body: HoiRagIn,
    _user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    return rag.hoi_quy_dinh(body.cau_hoi, top_k=body.top_k)
