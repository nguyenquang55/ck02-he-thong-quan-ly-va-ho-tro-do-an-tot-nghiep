"""Máy chủ FastAPI cho hệ thống CK02 · Quản lý và hỗ trợ đồ án tốt nghiệp.

Chạy: uvicorn app.main:app --reload    → http://localhost:8000/ (giao diện) · /docs (OpenAPI)
"""
import base64
import binascii
import hmac
from contextlib import asynccontextmanager
from email.parser import BytesParser
from email.policy import default as email_default_policy
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import agent, config, db, kiem_tra_docx, llm, nhac_moc, rag, thong_ke, trung_de_tai


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.nap_du_lieu_mau_neu_trong()
    yield


app = FastAPI(
    title="CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Admin-Key", "X-Nguoi-Thuc-Hien"],
)


@app.exception_handler(db.LoiNghiepVu)
def _xu_ly_loi_nghiep_vu(_request: Request, exc: db.LoiNghiepVu):
    return JSONResponse(
        status_code=exc.status_code,
        content={"ma_loi": exc.ma_loi, "thong_bao": exc.thong_bao, "chi_tiet": exc.chi_tiet},
    )


def _dam_bao_csdl():
    db.nap_du_lieu_mau_neu_trong()


def _kiem_tra_admin(x_admin_key: str | None = Header(default=None)) -> str:
    """Kiểm tra khóa quản trị nếu ADMIN_KEY được cấu hình; so sánh hằng thời gian."""
    khoa_chuan = config.lay_admin_key()
    if khoa_chuan:
        if not x_admin_key or not hmac.compare_digest(x_admin_key, khoa_chuan):
            raise HTTPException(status_code=403, detail="Thiếu hoặc sai X-Admin-Key cho thao tác quản trị.")
    return "thu_ky_khoa"


# --- Schemas Pydantic ---

class KiemTraTrungIn(BaseModel):
    ten_de_tai: str = Field(..., min_length=5, max_length=300)
    tom_tat: str = Field(default="", max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    top_k: int = Field(default=5, ge=1, le=20)


class DangKyDeTaiIn(BaseModel):
    ten_de_tai: str = Field(..., min_length=5, max_length=300)
    tom_tat: str = Field(..., min_length=10, max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    nganh: str = Field(..., min_length=2, max_length=20)
    ma_sv: str = Field(..., min_length=3, max_length=30)
    ho_ten_sv: str = Field(..., min_length=2, max_length=120)
    ma_gv: str = Field(..., min_length=3, max_length=20)
    duyet_ngoai_le_trung: bool = False


class HoiRagIn(BaseModel):
    cau_hoi: str = Field(..., min_length=2, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


class ChayNhacMocIn(BaseModel):
    ngay_tham_chieu: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    so_ngay_truoc: int = Field(default=3, ge=0, le=30)


class TaoGiaHanIn(BaseModel):
    ma_sv: str = Field(..., min_length=3, max_length=30)
    ma_moc: str = Field(..., min_length=2, max_length=10)
    so_ngay_xin: int = Field(..., ge=1, le=7)
    ly_do: str = Field(..., min_length=5, max_length=500)


class DuyetGiaHanIn(BaseModel):
    chap_nhan: bool
    nguoi_duyet: str = Field(default="thu_ky_khoa", min_length=2, max_length=80)
    ghi_chu: str = Field(default="", max_length=500)


class NhiemVuAgentIn(BaseModel):
    yeu_cau: str = Field(..., min_length=2, max_length=1500)
    nguoi_yeu_cau: str = Field(default="nguoi_dung", min_length=2, max_length=80)
    tham_so_goi_y: dict | None = None


class XacNhanAgentIn(BaseModel):
    chap_nhan: bool
    nguoi_xac_nhan: str = Field(default="nguoi_dung", min_length=2, max_length=80)


# --- Endpoints ---

@app.get("/api/suc-khoe")
def suc_khoe():
    """Kiểm tra máy chủ sống và chế độ mô hình (ollama/offline)."""
    return {"ok": True, "llm": "ollama" if llm.co_ollama() else "offline"}


@app.get("/api/giang-vien")
def danh_sach_giang_vien(nganh: str | None = None):
    _dam_bao_csdl()
    with db.ket_noi() as conn:
        if nganh:
            rows = conn.execute(
                "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
                "FROM giang_vien WHERE nganh = ? ORDER BY ma_gv ASC",
                (nganh,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
                "FROM giang_vien ORDER BY ma_gv ASC"
            ).fetchall()
    return {"danh_sach": [dict(r) for r in rows]}


@app.get("/api/de-tai")
def danh_sach_de_tai(nganh: str | None = None, trang_thai: str | None = None, limit: int = 200):
    _dam_bao_csdl()
    dieu_kien = []
    tham_so: list = []
    if nganh:
        dieu_kien.append("nganh = ?")
        tham_so.append(nganh)
    if trang_thai:
        dieu_kien.append("trang_thai = ?")
        tham_so.append(trang_thai)

    where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
    tham_so.append(max(1, min(limit, 500)))
    with db.ket_noi() as conn:
        rows = conn.execute(
            f"SELECT ma_de_tai, ten_de_tai, tom_tat, tu_khoa, nganh, ma_sv, ho_ten_sv, ma_gv, "
            f"trang_thai, diem_trung_max, de_tai_trung_ma, ngay_dang_ky, dot "
            f"FROM de_tai {where_sql} ORDER BY id DESC LIMIT ?",
            tuple(tham_so),
        ).fetchall()
    return {"danh_sach": [dict(r) for r in rows]}


@app.post("/api/de-tai/kiem-tra-trung")
def api_kiem_tra_trung(body: KiemTraTrungIn):
    _dam_bao_csdl()
    kho = db.lay_danh_sach_de_tai_de_so_sanh()
    return trung_de_tai.kiem_tra_tuong_dong(
        body.ten_de_tai, body.tom_tat, kho, tu_khoa=body.tu_khoa, top_k=body.top_k
    )


@app.post("/api/de-tai/dang-ky", status_code=201)
def api_dang_ky_de_tai(body: DangKyDeTaiIn, x_admin_key: str | None = Header(default=None)):
    _dam_bao_csdl()

    # Thứ tự báo lỗi: (1) Pydantic 422 -> (2) SV đã có đề tài -> (3) GVHD không tồn tại -> (4) Trùng đề tài -> (5) Hạn mức GVHD nguyên tử
    with db.ket_noi() as conn:
        sv_ton_tai = conn.execute(
            "SELECT ma_de_tai FROM de_tai WHERE ma_sv = ? AND trang_thai IN ('da_duyet', 'cho_duyet')",
            (body.ma_sv,),
        ).fetchone()
        if sv_ton_tai:
            raise db.LoiNghiepVu(
                409,
                "SV_DA_DANG_KY",
                f"Sinh viên {body.ma_sv} đã có đề tài đang hoạt động ({sv_ton_tai['ma_de_tai']}).",
                {"ma_de_tai_hien_tai": sv_ton_tai["ma_de_tai"]},
            )
        gv_ton_tai = conn.execute("SELECT ma_gv FROM giang_vien WHERE ma_gv = ?", (body.ma_gv,)).fetchone()
        if not gv_ton_tai:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên {body.ma_gv}.")

    kho = db.lay_danh_sach_de_tai_de_so_sanh()
    kq_trung = trung_de_tai.kiem_tra_tuong_dong(body.ten_de_tai, body.tom_tat, kho, tu_khoa=body.tu_khoa, top_k=5)

    if kq_trung["muc_do"] == "chan":
        duoc_ngoai_le = False
        if body.duyet_ngoai_le_trung:
            _kiem_tra_admin(x_admin_key)
            duoc_ngoai_le = True
        if not duoc_ngoai_le:
            raise db.LoiNghiepVu(409, "TRUNG_DE_TAI", kq_trung["thong_bao"], kq_trung)

    trang_thai = "cho_duyet" if kq_trung["muc_do"] in ("canh_bao", "chan") else "da_duyet"
    ma_trung = kq_trung["ket_qua_gan_nhat"][0]["ma_de_tai"] if kq_trung["ket_qua_gan_nhat"] else ""
    ly_do = kq_trung["thong_bao"] if trang_thai == "cho_duyet" else ""

    ket_qua = db.dang_ky_de_tai_nguyen_tu(
        ten_de_tai=body.ten_de_tai,
        tom_tat=body.tom_tat,
        tu_khoa=body.tu_khoa,
        nganh=body.nganh,
        ma_sv=body.ma_sv,
        ho_ten_sv=body.ho_ten_sv,
        ma_gv=body.ma_gv,
        trang_thai=trang_thai,
        diem_trung_max=kq_trung["diem_cao_nhat"],
        de_tai_trung_ma=ma_trung,
        ly_do_canh_bao=ly_do,
        nguoi_thuc_hien=body.ma_sv,
    )
    ket_qua["kiem_tra_trung"] = kq_trung
    return ket_qua


# --- F02: Kiểm tra báo cáo .docx ---

@app.get("/api/bao-cao/mau")
def danh_sach_bao_cao_mau():
    thu_muc = config.lay_data_dir() / "bao_cao_mau"
    nhan_tep = thu_muc / "nhan_loi.json"
    if nhan_tep.is_file():
        import json
        return json.loads(nhan_tep.read_text(encoding="utf-8"))
    ds = sorted(p.name for p in thu_muc.glob("*.docx")) if thu_muc.is_dir() else []
    return {"tong_tep": len(ds), "danh_sach": [{"ten_tep": ten} for ten in ds]}


def _tach_tep_tu_multipart(content_type: str, body: bytes) -> tuple[str, bytes]:
    raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1") + body
    msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
    if not msg.is_multipart():
        raise ValueError("Nội dung multipart không hợp lệ.")
    for part in msg.iter_parts():
        ten = part.get_filename()
        if ten or part.get_content_disposition() == "form-data":
            payload = part.get_payload(decode=True)
            if payload is not None and (ten or part.get_param("name", header="content-disposition") == "file"):
                return ten or "bao_cao.docx", payload
    raise ValueError("Không tìm thấy tệp .docx trong biểu mẫu tải lên.")


@app.post("/api/bao-cao/kiem-tra")
async def api_kiem_tra_bao_cao(request: Request):
    content_type = request.headers.get("content-type", "")
    body = await request.body()
    ten_tep = request.headers.get("x-file-name", "bao_cao.docx")

    try:
        if "multipart/form-data" in content_type.lower():
            ten_tep, raw_bytes = _tach_tep_tu_multipart(content_type, body)
        elif "application/json" in content_type.lower():
            import json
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


@app.post("/api/bao-cao/kiem-tra-mau/{ten_tep}")
def api_kiem_tra_bao_cao_mau(ten_tep: str):
    if "/" in ten_tep or "\\" in ten_tep or ".." in ten_tep or not ten_tep.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Tên tệp báo cáo mẫu không hợp lệ.")
    duong_dan = config.lay_data_dir() / "bao_cao_mau" / ten_tep
    if not duong_dan.is_file():
        raise HTTPException(status_code=404, detail=f"Không tìm thấy báo cáo mẫu '{ten_tep}'.")
    return kiem_tra_docx.kiem_tra_bao_cao_bytes(duong_dan.read_bytes(), ten_tep=ten_tep)


# --- F03: RAG hỏi đáp quy định ---

@app.post("/api/rag/hoi")
def api_rag_hoi(body: HoiRagIn):
    return rag.hoi_quy_dinh(body.cau_hoi, top_k=body.top_k)


# --- F04: Nhắc mốc & Gia hạn ---

@app.get("/api/moc-tien-do")
def api_moc_tien_do():
    _dam_bao_csdl()
    return {"danh_sach": nhac_moc.lay_danh_sach_moc()}


@app.post("/api/nhac-moc/chay")
def api_chay_nhac_moc(body: ChayNhacMocIn, nguoi: str = Depends(_kiem_tra_admin)):
    _dam_bao_csdl()
    return nhac_moc.chay_nhac_moc(
        ngay_tham_chieu=body.ngay_tham_chieu,
        so_ngay_truoc=body.so_ngay_truoc,
        nguoi_thuc_hien=nguoi,
    )


@app.get("/api/nhac-moc/lich-su")
def api_lich_su_nhac_moc(limit: int = 100):
    _dam_bao_csdl()
    return {"danh_sach": nhac_moc.lay_lich_su_nhac_moc(limit=max(1, min(limit, 500)))}


@app.post("/api/gia-han", status_code=201)
def api_tao_gia_han(body: TaoGiaHanIn):
    _dam_bao_csdl()
    return nhac_moc.tao_yeu_cau_gia_han(
        ma_sv=body.ma_sv,
        ma_moc=body.ma_moc,
        so_ngay_xin=body.so_ngay_xin,
        ly_do=body.ly_do,
    )


@app.get("/api/gia-han")
def api_danh_sach_gia_han(trang_thai: str | None = None):
    _dam_bao_csdl()
    return {"danh_sach": nhac_moc.lay_hang_doi_gia_han(trang_thai=trang_thai)}


@app.post("/api/gia-han/{yeu_cau_id}/duyet")
def api_duyet_gia_han(yeu_cau_id: int, body: DuyetGiaHanIn, _admin: str = Depends(_kiem_tra_admin)):
    _dam_bao_csdl()
    return nhac_moc.duyet_yeu_cau_gia_han(
        yeu_cau_id=yeu_cau_id,
        chap_nhan=body.chap_nhan,
        nguoi_duyet=body.nguoi_duyet,
        ghi_chu=body.ghi_chu,
    )


# --- F05: Thống kê & Biểu đồ ---

@app.get("/api/thong-ke/tong-quan")
def api_thong_ke_tong_quan():
    _dam_bao_csdl()
    return thong_ke.thong_ke_tong_quan()


@app.get("/api/thong-ke/bieu-do/{loai}")
def api_bieu_do(loai: str):
    _dam_bao_csdl()
    png_bytes = thong_ke.ve_bieu_do(loai)
    return Response(content=png_bytes, media_type="image/png")


# --- F06 (M8): Agent có cổng xác nhận & Nhật ký ---

@app.post("/api/agent/nhiem-vu")
def api_agent_nhiem_vu(body: NhiemVuAgentIn):
    _dam_bao_csdl()
    return agent.chay_nhiem_vu(
        yeu_cau=body.yeu_cau,
        nguoi_yeu_cau=body.nguoi_yeu_cau,
        tham_so_goi_y=body.tham_so_goi_y,
    )


@app.get("/api/agent/de-xuat")
def api_agent_de_xuat():
    _dam_bao_csdl()
    return {"danh_sach": agent.lay_danh_sach_de_xuat()}


@app.post("/api/agent/xac-nhan/{ma_xac_nhan}")
def api_agent_xac_nhan(ma_xac_nhan: str, body: XacNhanAgentIn, _admin: str = Depends(_kiem_tra_admin)):
    _dam_bao_csdl()
    return agent.xac_nhan_de_xuat(
        ma_xac_nhan=ma_xac_nhan,
        chap_nhan=body.chap_nhan,
        nguoi_xac_nhan=body.nguoi_xac_nhan,
    )


@app.get("/api/nhat-ky")
def api_nhat_ky(limit: int = 50):
    _dam_bao_csdl()
    with db.ket_noi() as conn:
        rows = conn.execute(
            "SELECT id, thoi_gian, nguoi_thuc_hien, hanh_dong, doi_tuong, chi_tiet_json "
            "FROM nhat_ky_he_thong ORDER BY id DESC LIMIT ?",
            (max(1, min(limit, 300)),),
        ).fetchall()
    return {"danh_sach": [dict(r) for r in rows]}


# --- Phục vụ giao diện web tĩnh ---
WEB_DIR = Path(__file__).resolve().parent.parent / "web"
if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def trang_chu():
        return FileResponse(WEB_DIR / "index.html")
