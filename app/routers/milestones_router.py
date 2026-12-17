"""Router F04: Mốc tiến độ, Nộp bài .docx theo mốc, Điều kiện bảo vệ, Nhắc mốc & Gia hạn."""
import base64
import binascii
import json

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import auth, db, nhac_moc
from ..schemas import ChayNhacMocIn, DuyetGiaHanIn, TaoGiaHanIn
from .docx_router import tach_tep_tu_multipart

router = APIRouter()


@router.get("/api/moc-tien-do")
def api_moc_tien_do(_user: dict = Depends(auth.nguoi_dung_hien_tai)):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": nhac_moc.lay_danh_sach_moc()}


@router.get("/api/bao-ve/dieu-kien")
def api_dieu_kien_bao_ve(
    ma_sv: str | None = None,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    if user["vai_tro"] == "sinh_vien":
        target = user["ma_lien_ket"]
    elif ma_sv:
        target = ma_sv.strip()
    else:
        return {"danh_sach": [], "ma_sv": ""}
    if user["vai_tro"] == "giang_vien" and target:
        with db.ket_noi() as conn:
            ok = conn.execute(
                "SELECT 1 FROM de_tai WHERE ma_sv = ? AND ma_gv = ?",
                (target, user["ma_lien_ket"]),
            ).fetchone()
            if not ok:
                raise HTTPException(status_code=403, detail="Giảng viên chỉ xem được tiến độ sinh viên phụ trách.")
    return nhac_moc.lay_tien_do_sv(target)


@router.post("/api/nop-bai")
async def api_nop_bai_moc(
    request: Request,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    content_type = request.headers.get("content-type", "")
    body = await request.body()

    ma_sv = user["ma_lien_ket"] if user["vai_tro"] == "sinh_vien" else ""
    ma_moc = ""
    ten_tep = ""
    raw_bytes = None
    ghi_chu = ""
    ngay_nop = None

    try:
        if "multipart/form-data" in content_type.lower():
            from email.parser import BytesParser
            from email.policy import default as email_default_policy
            raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin1") + body
            msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
            for part in msg.iter_parts():
                name = part.get_param("name", header="content-disposition")
                if name == "file" or part.get_filename():
                    ten_tep = part.get_filename() or "bao_cao.docx"
                    raw_bytes = part.get_payload(decode=True)
                elif name == "ma_moc":
                    ma_moc = part.get_content().strip()
                elif name == "ma_sv":
                    if user["vai_tro"] == "thu_ky_khoa":
                        ma_sv = part.get_content().strip()
                elif name == "ghi_chu":
                    ghi_chu = part.get_content().strip()
        else:
            data = json.loads(body.decode("utf-8"))
            ma_moc = str(data.get("ma_moc", "")).strip()
            ten_tep = str(data.get("ten_tep", "")).strip()
            ghi_chu = str(data.get("ghi_chu", "")).strip()
            ngay_nop = data.get("ngay_nop_tham_chieu")
            if user["vai_tro"] == "thu_ky_khoa" and data.get("ma_sv"):
                ma_sv = str(data["ma_sv"]).strip()
            elif user["vai_tro"] == "sinh_vien" and data.get("ma_sv") and data["ma_sv"] != user["ma_lien_ket"]:
                raise HTTPException(status_code=403, detail="Sinh viên chỉ được nộp bài cho chính mình.")
            if data.get("du_lieu_base64"):
                raw_bytes = base64.b64decode(data["du_lieu_base64"], validate=True)
    except HTTPException:
        raise
    except (ValueError, KeyError, binascii.Error) as exc:
        raise HTTPException(status_code=400, detail=f"Dữ liệu nộp bài không hợp lệ: {exc}") from exc

    if not ma_sv:
        raise HTTPException(status_code=422, detail="Thiếu mã sinh viên.")
    if ma_moc not in ("M1", "M2", "M3", "M4", "M5"):
        raise HTTPException(status_code=422, detail="Mã mốc phải thuộc M1–M5.")

    return nhac_moc.nop_bai_moc(
        ma_sv=ma_sv,
        ma_moc=ma_moc,
        raw_bytes=raw_bytes,
        ten_tep=ten_tep,
        ghi_chu=ghi_chu,
        ngay_nop_tham_chieu=ngay_nop,
    )


@router.post("/api/nhac-moc/chay")
def api_chay_nhac_moc(
    body: ChayNhacMocIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return nhac_moc.chay_nhac_moc(
        ngay_tham_chieu=body.ngay_tham_chieu,
        so_ngay_truoc=body.so_ngay_truoc,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )


@router.get("/api/nhac-moc/lich-su")
def api_lich_su_nhac_moc(
    limit: int = 100,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    ds = nhac_moc.lay_lich_su_nhac_moc(limit=max(1, min(limit, 500)))
    if user["vai_tro"] == "sinh_vien":
        ds = [x for x in ds if x["ma_sv"] == user["ma_lien_ket"]]
    return {"danh_sach": ds}


@router.post("/api/gia-han", status_code=201)
def api_tao_gia_han(
    body: TaoGiaHanIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    if user["vai_tro"] == "sinh_vien" and body.ma_sv != user["ma_lien_ket"]:
        raise HTTPException(status_code=403, detail="Sinh viên chỉ được xin gia hạn cho chính mình.")
    ma_sv_thuc = user["ma_lien_ket"] if user["vai_tro"] == "sinh_vien" else body.ma_sv
    return nhac_moc.tao_yeu_cau_gia_han(
        ma_sv=ma_sv_thuc,
        ma_moc=body.ma_moc,
        so_ngay_xin=body.so_ngay_xin,
        ly_do=body.ly_do,
    )


@router.get("/api/gia-han")
def api_danh_sach_gia_han(
    trang_thai: str | None = None,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    ds = nhac_moc.lay_hang_doi_gia_han(trang_thai=trang_thai)
    if user["vai_tro"] == "sinh_vien":
        ds = [x for x in ds if x["ma_sv"] == user["ma_lien_ket"]]
    elif user["vai_tro"] == "giang_vien":
        with db.ket_noi() as conn:
            sv_hd = {
                r[0]
                for r in conn.execute(
                    "SELECT ma_sv FROM de_tai WHERE ma_gv = ?",
                    (user["ma_lien_ket"],),
                ).fetchall()
            }
        ds = [x for x in ds if x["ma_sv"] in sv_hd]
    return {"danh_sach": ds}


@router.post("/api/gia-han/{yeu_cau_id}/duyet")
def api_duyet_gia_han(
    yeu_cau_id: int,
    body: DuyetGiaHanIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return nhac_moc.duyet_yeu_cau_gia_han(
        yeu_cau_id=yeu_cau_id,
        chap_nhan=body.chap_nhan,
        nguoi_duyet=user["ten_dang_nhap"],
        ghi_chu=body.ghi_chu,
    )
