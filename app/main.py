"""Máy chủ FastAPI cho hệ thống CK02 · Quản lý và hỗ trợ đồ án tốt nghiệp.

Chạy: uvicorn app.main:app --reload    → http://localhost:8000/ (giao diện) · /docs (OpenAPI)
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import auth, config, db
from .routers import (
    admin_router,
    agent_router,
    appeals_router,
    auth_router,
    defense_router,
    docx_router,
    milestones_router,
    rag_router,
    stats_router,
    terms_router,
    topic_bank_router,
    topics_router,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.nap_du_lieu_mau_neu_trong()
    auth.don_phien_het_han()
    yield


app = FastAPI(
    title="CK02 · Hệ thống quản lý và hỗ trợ đồ án tốt nghiệp",
    version="1.2.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "X-Admin-Key", "X-Remote-User", "X-Remote-Groups"],
)


@app.middleware("http")
async def _khong_cache_static(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(db.LoiNghiepVu)
def _xu_ly_loi_nghiep_vu(_request: Request, exc: db.LoiNghiepVu):
    return JSONResponse(
        status_code=exc.status_code,
        content={"ma_loi": exc.ma_loi, "thong_bao": exc.thong_bao, "chi_tiet": exc.chi_tiet},
    )


for _r in (
    auth_router.router,
    admin_router.router,
    topics_router.router,
    topic_bank_router.router,
    docx_router.router,
    rag_router.router,
    milestones_router.router,
    defense_router.router,
    terms_router.router,
    appeals_router.router,
    stats_router.router,
    agent_router.router,
):
    app.include_router(_r)

# --- Phục vụ giao diện web tĩnh ---
WEB_DIR = Path(__file__).resolve().parent.parent / "web"
if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def trang_chu():
        return FileResponse(WEB_DIR / "index.html")
