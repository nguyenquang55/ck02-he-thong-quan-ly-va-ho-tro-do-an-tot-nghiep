"""Máy chủ FastAPI cho dự án CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp.

Chạy: uvicorn app.main:app --reload    → http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import agent, bien_ban, config, dang_ky, db as csdl, goi_y_gvhd, kiem_tra_docx, llm, phan_tich, rag, trung_lap, tu_dong


@asynccontextmanager
async def khoi_dong(_app):
    db = csdl.ket_noi()
    if db.execute("SELECT COUNT(*) FROM sinh_vien").fetchone()[0] == 0:
        csdl.nap_du_lieu(db)
    db.close()
    yield


app = FastAPI(lifespan=khoi_dong, title="CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp", version="1.0.0")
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


class YeuCauNhacMoc(BaseModel):
    ngay_kiem_tra: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class YeuCauGiaHan(BaseModel):
    ma_moc: str = Field(min_length=2, max_length=40)
    ly_do: str = Field(min_length=5, max_length=500)
    han_de_xuat: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class YeuCauDuyetGiaHan(BaseModel):
    trang_thai: str = Field(pattern=r"^(da_duyet|tu_choi)$")
    ghi_chu: str = Field(default="", max_length=500)


class YeuCauTroChuyen(BaseModel):
    tin_nhan: str = Field(min_length=2, max_length=800)


class YeuCauXacNhanAgent(BaseModel):
    id: str = Field(min_length=4, max_length=32)
    dong_y: bool


class YeuCauGoiYGV(BaseModel):
    mo_ta: str = Field(min_length=5, max_length=1500)
    nganh: str | None = None


class YeuCauBienBan(BaseModel):
    ma_dt: str = Field(min_length=3, max_length=20)
    chu_tich: str = Field(min_length=2, max_length=120)
    thu_ky: str = Field(min_length=2, max_length=120)
    uy_vien: str = Field(min_length=2, max_length=120)
    nhan_xet: str = Field(min_length=5, max_length=1000)
    ket_luan: str = Field(min_length=3, max_length=500)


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


@app.post("/api/tu-dong/nhac-moc")
def api_nhac_moc(body: YeuCauNhacMoc | None = None, _=Depends(quan_tri), db=Depends(lay_db)):
    ngay = body.ngay_kiem_tra if body else None
    return tu_dong.chay_nhac_moc(db, ngay)


@app.get("/api/tu-dong/nop-tre")
def api_nop_tre(_=Depends(quan_tri), db=Depends(lay_db)):
    return {"nop_tre": tu_dong.danh_sach_nop_tre(db)}


@app.post("/api/gia-han", status_code=201)
def api_gui_gia_han(body: YeuCauGiaHan, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return tu_dong.gui_gia_han(db, ma_sv, body.ma_moc, body.ly_do, body.han_de_xuat)


@app.get("/api/gia-han")
def api_ds_gia_han(trang_thai: str | None = None, _=Depends(quan_tri), db=Depends(lay_db)):
    return {"yeu_cau": tu_dong.danh_sach_gia_han(db, trang_thai)}


@app.post("/api/gia-han/{id_don}/duyet")
def api_duyet_gia_han(id_don: str, body: YeuCauDuyetGiaHan, _=Depends(quan_tri), db=Depends(lay_db)):
    return tu_dong.duyet_gia_han(db, id_don, body.trang_thai, ghi_chu=body.ghi_chu)


@app.get("/api/thong-ke/ho-so")
def api_ho_so_du_lieu(_=Depends(quan_tri), db=Depends(lay_db)):
    return phan_tich.ho_so(db)


@app.get("/api/thong-ke/chi-so")
def api_chi_so(_=Depends(quan_tri), db=Depends(lay_db)):
    return phan_tich.chi_so(db)


@app.get("/api/thong-ke/tien-do")
def api_tien_do(_=Depends(quan_tri), db=Depends(lay_db)):
    return {
        "theo_nganh": phan_tich.theo_nganh(db),
        "theo_giang_vien": phan_tich.theo_giang_vien(db),
    }


@app.get("/api/thong-ke/bieu-do")
def api_bieu_do(_=Depends(quan_tri), db=Depends(lay_db)):
    tep = phan_tich.ve_bieu_do(db)
    return FileResponse(tep, media_type="image/png", filename="bieu_do_tien_do.png")


@app.post("/api/agent/tro-chuyen")
def api_agent_tro_chuyen(body: YeuCauTroChuyen, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return agent.tro_chuyen(db, ma_sv, body.tin_nhan)


@app.post("/api/agent/xac-nhan")
def api_agent_xac_nhan(body: YeuCauXacNhanAgent, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return agent.xac_nhan(db, ma_sv, body.id, body.dong_y)


@app.post("/api/mo-rong/goi-y-gvhd")
def api_goi_y_gvhd(body: YeuCauGoiYGV, ma_sv: str = Depends(nguoi_dung), db=Depends(lay_db)):
    return {"goi_y": goi_y_gvhd.goi_y(db, body.mo_ta, body.nganh)}


@app.post("/api/mo-rong/bien-ban")
def api_xuat_bien_ban(body: YeuCauBienBan, _=Depends(quan_tri), db=Depends(lay_db)):
    du_lieu = bien_ban.tao_bien_ban_docx(
        db, body.ma_dt, body.chu_tich, body.thu_ky, body.uy_vien, body.nhan_xet, body.ket_luan
    )
    return Response(
        content=du_lieu,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="bien_ban_{body.ma_dt}.docx"'},
    )


if (config.GOC / "web").exists():
    app.mount("/", StaticFiles(directory=config.GOC / "web", html=True), name="web")
