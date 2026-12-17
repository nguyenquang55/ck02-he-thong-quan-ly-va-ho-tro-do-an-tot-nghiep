"""Router F04: Mốc tiến độ, Nộp bài .pdf theo mốc, Xem/Tải PDF, Điều kiện bảo vệ, Nhắc mốc & Gia hạn."""
import base64
import binascii
import json
import mimetypes
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .. import auth, db, kiem_tra_docx, nhac_moc
from ..schemas import ChayNhacMocIn, DanhGiaNopBaiIn, DuyetGiaHanIn, YKienGvGiaHanIn

router = APIRouter()


def _content_disposition(ten_tep: str, inline: bool = False) -> str:
    ten_sach = Path(ten_tep or "tai_lieu.pdf").name
    ascii_name = ten_sach.encode("ascii", "ignore").decode("ascii") or "tai_lieu.pdf"
    kieu = "inline" if inline else "attachment"
    return f"{kieu}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(ten_sach)}"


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
                    ten_tep = part.get_filename() or "bao_cao.pdf"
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


@router.get("/api/nop-bai/phu-trach")
def api_nop_bai_phu_trach(
    ma_moc: str | None = None,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return {"danh_sach": nhac_moc.lay_nop_bai_phu_trach(ma_gv=ma_gv, ma_moc=ma_moc)}


@router.post("/api/nop-bai/{nop_bai_id}/danh-gia")
def api_danh_gia_nop_bai(
    nop_bai_id: int,
    body: DanhGiaNopBaiIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return nhac_moc.danh_gia_nop_bai_gv(
        nop_bai_id=nop_bai_id,
        danh_gia=body.danh_gia,
        nhan_xet=body.nhan_xet,
        nguoi_danh_gia=user["ten_dang_nhap"],
        ma_gv_kiem_tra=ma_gv_kiem_tra,
    )


@router.get("/api/nop-bai/{nop_bai_id}/xem")
def api_xem_tai_lieu_nop_bai(
    nop_bai_id: int,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    info, raw = nhac_moc.lay_tai_lieu_nop_bai(nop_bai_id=nop_bai_id, user=user)
    try:
        xem_truoc = kiem_tra_docx.trich_xuat_xem_truoc_pdf(raw, ten_tep=info.get("ten_tep") or "bao_cao.pdf")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Không thể đọc nội dung tệp .pdf: {exc}") from exc
    return {
        "nop_bai_id": info["id"],
        "ma_sv": info["ma_sv"],
        "ho_ten_sv": info["ho_ten_sv"],
        "ma_de_tai": info["ma_de_tai"],
        "ten_de_tai": info["ten_de_tai"],
        "ma_gv": info["ma_gv"],
        "nganh": info["nganh"],
        "ma_moc": info["ma_moc"],
        "ten_moc": info["ten_moc"],
        "ngay_nop": info["ngay_nop"],
        "trang_thai": info["trang_thai"],
        "danh_gia_gv": info["danh_gia_gv"],
        "nhan_xet_gv": info["nhan_xet_gv"],
        **xem_truoc,
    }


@router.get("/api/nop-bai/{nop_bai_id}/tai-ve")
def api_tai_ve_tai_lieu_nop_bai(
    nop_bai_id: int,
    inline: bool = False,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    info, raw = nhac_moc.lay_tai_lieu_nop_bai(nop_bai_id=nop_bai_id, user=user)
    ten = info.get("ten_tep") or f"{info['ma_sv']}_{info['ma_moc']}.pdf"
    return Response(
        content=raw,
        media_type="application/pdf",
        headers={"Content-Disposition": _content_disposition(ten, inline=inline)},
    )


@router.get("/api/gia-han/{yeu_cau_id}/minh-chung")
def api_xem_hoac_tai_minh_chung(
    yeu_cau_id: int,
    download: bool = False,
    preview: bool = False,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    info, raw = nhac_moc.lay_minh_chung_gia_han(yeu_cau_id=yeu_cau_id, user=user)
    ten = info.get("tep_minh_chung") or f"minh_chung_{yeu_cau_id}"
    if preview and ten.lower().endswith(".pdf"):
        try:
            xem = kiem_tra_docx.trich_xuat_xem_truoc_pdf(raw, ten_tep=ten)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Không thể đọc tệp minh chứng .pdf: {exc}") from exc
        return {
            "yeu_cau_id": info["id"],
            "ma_sv": info["ma_sv"],
            "ho_ten_sv": info["ho_ten_sv"],
            "ma_de_tai": info["ma_de_tai"],
            "ten_de_tai": info["ten_de_tai"],
            "ma_moc": info["ma_moc"],
            **xem,
        }
    mime, _ = mimetypes.guess_type(ten)
    media_type = mime or "application/octet-stream"
    return Response(
        content=raw,
        media_type=media_type,
        headers={"Content-Disposition": _content_disposition(ten, inline=not download)},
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


@router.post("/api/gia-han", status_code=201)
async def api_tao_gia_han(
    request: Request,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    content_type = request.headers.get("content-type", "")
    raw_body = await request.body()

    ma_sv = user["ma_lien_ket"] if user["vai_tro"] == "sinh_vien" else ""
    ma_moc = ""
    so_ngay_xin = 0
    ly_do = ""
    ngay_xin_tham_chieu = None
    tep_minh_chung = ""
    raw_minh_chung = None

    try:
        if "multipart/form-data" in content_type.lower():
            from email.parser import BytesParser
            from email.policy import default as email_default_policy
            raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin1") + raw_body
            msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
            for part in msg.iter_parts():
                name = part.get_param("name", header="content-disposition")
                if name == "file" or part.get_filename():
                    tep_minh_chung = part.get_filename() or ""
                    raw_minh_chung = part.get_payload(decode=True)
                elif name == "ma_sv":
                    val = part.get_content().strip()
                    if user["vai_tro"] == "sinh_vien" and val and val != user["ma_lien_ket"]:
                        raise HTTPException(status_code=403, detail="Sinh viên chỉ được xin gia hạn cho chính mình.")
                    if user["vai_tro"] == "thu_ky_khoa":
                        ma_sv = val
                elif name == "ma_moc":
                    ma_moc = part.get_content().strip()
                elif name == "so_ngay_xin":
                    so_ngay_xin = int(part.get_content().strip() or "0")
                elif name == "ly_do":
                    ly_do = part.get_content().strip()
                elif name == "ngay_xin_tham_chieu":
                    v = part.get_content().strip()
                    ngay_xin_tham_chieu = v or None
        else:
            data = json.loads(raw_body.decode("utf-8"))
            req_sv = str(data.get("ma_sv", "")).strip()
            if user["vai_tro"] == "sinh_vien":
                if req_sv and req_sv != user["ma_lien_ket"]:
                    raise HTTPException(status_code=403, detail="Sinh viên chỉ được xin gia hạn cho chính mình.")
                ma_sv = user["ma_lien_ket"]
            else:
                ma_sv = req_sv
            ma_moc = str(data.get("ma_moc", "")).strip()
            so_ngay_xin = int(data.get("so_ngay_xin", 0))
            ly_do = str(data.get("ly_do", "")).strip()
            ngay_xin_tham_chieu = data.get("ngay_xin_tham_chieu") or None
            tep_minh_chung = str(data.get("tep_minh_chung", "")).strip()
            if data.get("minh_chung_base64"):
                raw_minh_chung = base64.b64decode(data["minh_chung_base64"], validate=True)
    except HTTPException:
        raise
    except (ValueError, KeyError, TypeError, binascii.Error) as exc:
        raise HTTPException(status_code=422, detail=f"Dữ liệu xin gia hạn không hợp lệ: {exc}") from exc

    if not ma_sv:
        raise HTTPException(status_code=422, detail="Thiếu mã sinh viên.")
    if len(ly_do) < 5:
        raise HTTPException(status_code=422, detail="Lý do xin gia hạn phải dài tối thiểu 5 ký tự.")

    return nhac_moc.tao_yeu_cau_gia_han(
        ma_sv=ma_sv,
        ma_moc=ma_moc,
        so_ngay_xin=so_ngay_xin,
        ly_do=ly_do,
        ngay_xin_tham_chieu=ngay_xin_tham_chieu,
        tep_minh_chung=tep_minh_chung,
        raw_minh_chung=raw_minh_chung,
        bo_qua_cua_so=(user["vai_tro"] == "thu_ky_khoa"),
    )


@router.post("/api/gia-han/{yeu_cau_id}/y-kien-gv")
def api_y_kien_gv_gia_han(
    yeu_cau_id: int,
    body: YKienGvGiaHanIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("giang_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv_kiem_tra = user["ma_lien_ket"] if user["vai_tro"] == "giang_vien" else None
    return nhac_moc.ghi_y_kien_gv_gia_han(
        yeu_cau_id=yeu_cau_id,
        dong_thuan=body.dong_thuan,
        ghi_chu=body.ghi_chu,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        ma_gv_kiem_tra=ma_gv_kiem_tra,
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
    user: dict = Depends(auth.yeu_cau_vai_tro("thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    return nhac_moc.duyet_yeu_cau_gia_han(
        yeu_cau_id=yeu_cau_id,
        chap_nhan=body.chap_nhan,
        nguoi_duyet=user["ten_dang_nhap"],
        ghi_chu=body.ghi_chu,
    )
