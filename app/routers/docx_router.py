"""Router F02: Kiểm tra định dạng báo cáo .docx không sửa tệp gốc."""
import base64
import binascii
import json
from email.parser import BytesParser
from email.policy import default as email_default_policy

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import auth, config, kiem_tra_docx

router = APIRouter()


def tach_tep_tu_multipart(content_type: str, body: bytes) -> tuple[str, bytes]:
    raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin1") + body
    msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
    for part in msg.iter_parts():
        cd = part.get("Content-Disposition", "")
        if "form-data" in cd:
            ten = part.get_filename() or ""
            payload = part.get_payload(decode=True)
            if payload is not None and (ten or part.get_param("name", header="content-disposition") == "file"):
                return ten or "bao_cao.docx", payload
    raise ValueError("Không tìm thấy tệp .docx trong biểu mẫu tải lên.")


@router.get("/api/bao-cao/mau")
def api_danh_sach_bao_cao_mau(_user: dict = Depends(auth.nguoi_dung_hien_tai)):
    thu_muc = config.lay_data_dir() / "bao_cao_mau"
    nhan_tep = thu_muc / "nhan_loi.json"
    if nhan_tep.is_file():
        return json.loads(nhan_tep.read_text(encoding="utf-8"))
    if not thu_muc.is_dir():
        return {"danh_sach": []}
    return {"danh_sach": [{"ten_tep": p.name} for p in sorted(thu_muc.glob("*.docx"))]}


@router.post("/api/bao-cao/kiem-tra")
async def api_kiem_tra_bao_cao(
    request: Request,
    _user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "giang_vien", "thu_ky_khoa")),
):
    content_type = request.headers.get("content-type", "")
    body = await request.body()
    ten_tep = request.headers.get("x-file-name", "bao_cao.docx")

    try:
        if "multipart/form-data" in content_type.lower():
            ten_tep, raw_bytes = tach_tep_tu_multipart(content_type, body)
        elif "application/json" in content_type.lower():
            data = json.loads(body.decode("utf-8"))
            ten_tep = data.get("ten_tep", "bao_cao.docx")
            raw_bytes = base64.b64decode(data["du_lieu_base64"], validate=True)
        else:
            raw_bytes = body
    except (ValueError, KeyError, binascii.Error) as exc:
        raise HTTPException(status_code=400, detail=f"Dữ liệu tải lên không hợp lệ: {exc}") from exc

    if not ten_tep.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ kiểm tra tệp định dạng .docx.")

    try:
        return kiem_tra_docx.kiem_tra_bao_cao_bytes(raw_bytes, ten_tep=ten_tep)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/bao-cao/kiem-tra-mau/{ten_tep}")
def api_kiem_tra_bao_cao_mau(
    ten_tep: str,
    _user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    if "/" in ten_tep or "\\" in ten_tep or ".." in ten_tep or not ten_tep.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Tên tệp báo cáo mẫu không hợp lệ.")
    duong_dan = config.lay_data_dir() / "bao_cao_mau" / ten_tep
    if not duong_dan.is_file():
        raise HTTPException(status_code=404, detail=f"Không tìm thấy báo cáo mẫu '{ten_tep}'.")
    return kiem_tra_docx.kiem_tra_bao_cao_bytes(duong_dan.read_bytes(), ten_tep=ten_tep)
