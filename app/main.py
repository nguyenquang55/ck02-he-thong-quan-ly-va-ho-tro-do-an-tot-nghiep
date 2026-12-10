"""Máy chủ FastAPI cho dự án CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp.

Chạy: uvicorn app.main:app --reload    → http://localhost:8000/docs
"""
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import config, dang_ky, db as csdl, kiem_tra_docx, llm, rag, trung_lap

app = FastAPI(title="CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,  # không dùng "*"
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Ma-SV", "X-Admin-Key", "X-Remote-User", "X-Remote-Groups"],
)


@app.exception_handler(dang_ky.LoiNghiepVu)
def xu_ly_loi_nghiep_vu(_, exc: dang_ky.LoiNghiepVu):
    body = {"detail": exc.chi_tiet}
    if exc.du_lieu:
        body.update(exc.du_lieu)
    return JSONResponse(status_code=exc.ma, content=body)


def lay_db():
    conn = csdl.ket_noi()
    try:
        yield conn
    finally:
        conn.close()


def nguoi_dung(
    x_ma_sv: str | None = Header(None),
    x_remote_user: str | None = Header(None),
    db=Depends(lay_db),
) -> str:
    """Lấy danh tính sinh viên từ header đăng nhập, không lấy từ body."""
    ma = x_remote_user if config.AUTH_MODE == "header" else x_ma_sv
    if not ma:
        raise HTTPException(401, "CHUA_DANG_NHAP")
    ma = ma.strip()
    if not db.execute("SELECT 1 FROM sinh_vien WHERE ma_sv = ?", (ma,)).fetchone():
        raise HTTPException(403, "KHONG_PHAI_SINH_VIEN")
    return ma


def quan_tri(
    x_admin_key: str | None = Header(None),
    x_remote_groups: str | None = Header(None),
) -> bool:
    if config.AUTH_MODE == "header" and x_remote_groups and config.ADMIN_GROUP in x_remote_groups.split(","):
        return True
    if config.ADMIN_KEY and x_admin_key == config.ADMIN_KEY:
        return True
    raise HTTPException(403, "CAN_QUYEN_QUAN_TRI")


class YeuCauKiemTraTrung(BaseModel):
    ten_de_tai: str = Field(min_length=5, max_length=300)
    tom_tat: str = Field(default="", max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)


class YeuCauDangKy(BaseModel):
    ma_gv: str = Field(min_length=2, max_length=20)
    ten_de_tai: str = Field(min_length=5, max_length=300)
    tom_tat: str = Field(min_length=10, max_length=2000)
    tu_khoa: str = Field(default="", max_length=300)
    nganh: str = Field(min_length=2, max_length=120)


class YeuCauHoiQuyDinh(BaseModel):
    cau_hoi: str = Field(min_length=3, max_length=500)


@app.get("/api/suc-khoe")
def suc_khoe():
    """Kiểm tra máy chủ sống và chế độ mô hình (ollama/offline)."""
    return {"ok": True, "llm": "ollama" if llm.co_ollama() else "offline"}


@app.get("/api/giang-vien")
def ds_giang_vien(db=Depends(lay_db)):
    return {"giang_vien": dang_ky.danh_sach_giang_vien(db)}


@app.get("/api/de-tai")
def ds_de_tai(nganh: str | None = None, db=Depends(lay_db)):
    return {"de_tai": dang_ky.danh_sach_de_tai(db, nganh)}


@app.post("/api/de-tai/kiem-tra-trung")
def api_kiem_tra_trung(body: YeuCauKiemTraTrung, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return trung_lap.kiem_tra_trung(db, body.ten_de_tai, body.tom_tat, body.tu_khoa)


@app.post("/api/de-tai/dang-ky", status_code=201)
def api_dang_ky(body: YeuCauDangKy, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return dang_ky.dang_ky(
        db, ma_sv, body.ma_gv, body.ten_de_tai, body.tom_tat, body.tu_khoa, body.nganh
    )


@app.delete("/api/de-tai/{ma_dt}")
def api_huy_de_tai(ma_dt: str, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return dang_ky.huy_de_tai(db, ma_sv, ma_dt)


@app.post("/api/bao-cao/kiem-tra")
async def api_kiem_tra_docx(tep: UploadFile = File(...), ma_sv: str = Depends(nguoi_dung)):
    noi_dung = await tep.read()
    return kiem_tra_docx.kiem_tra_docx(noi_dung, tep.filename or "bao_cao.docx")


@app.post("/api/quy-dinh/hoi")
def api_hoi_quy_dinh(body: YeuCauHoiQuyDinh, ma_sv: str = Depends(nguoi_dung)):
    return rag.hoi(body.cau_hoi)
