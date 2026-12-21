"""Router xác thực phiên, sức khỏe hệ thống và quản trị tài khoản."""
from fastapi import APIRouter, Cookie, Depends, Header, Request, Response

from .. import auth, config, db, llm
from ..schemas import CapNhatTrangThaiTkIn, DoiMatKhauIn, LoginIn

router = APIRouter()


@router.get("/api/suc-khoe")
def suc_khoe():
    """Kiểm tra máy chủ sống và thông tin mô hình AI (ollama/offline)."""
    return {"ok": True, **llm.thong_tin_llm()}


@router.post("/api/auth/login")
def api_login(body: LoginIn, request: Request, response: Response):
    db.nap_du_lieu_mau_neu_trong()
    client_ip = request.client.host if request.client else "local"
    user, raw_token = auth.dang_nhap(body.ten_dang_nhap, body.mat_khau, client_ip=client_ip)
    response.set_cookie(
        key=config.COOKIE_NAME,
        value=raw_token,
        httponly=True,
        samesite="lax",
        max_age=config.SESSION_TTL_HOURS * 3600,
        path="/",
    )
    return {"ok": True, "access_token": raw_token, "nguoi_dung": user}


@router.post("/api/auth/logout")
def api_logout(
    response: Response,
    authorization: str | None = Header(default=None),
    ck02_session: str | None = Cookie(default=None),
):
    db.nap_du_lieu_mau_neu_trong()
    raw_token = auth.lay_token_tu_header_hoac_cookie(authorization, ck02_session)
    auth.dang_xuat(raw_token)
    response.delete_cookie(key=config.COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/api/auth/me")
def api_me(user: dict = Depends(auth.nguoi_dung_hien_tai)):
    return user


@router.post("/api/auth/change-password")
def api_change_password(
    body: DoiMatKhauIn,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
    authorization: str | None = Header(default=None),
    ck02_session: str | None = Cookie(default=None),
):
    db.nap_du_lieu_mau_neu_trong()
    raw_token = auth.lay_token_tu_header_hoac_cookie(authorization, ck02_session)
    return auth.doi_mat_khau(
        ten_dang_nhap=user["ten_dang_nhap"],
        mat_khau_cu=body.mat_khau_cu,
        mat_khau_moi=body.mat_khau_moi,
        raw_token_hien_tai=raw_token,
    )


@router.get("/api/admin/tai-khoan")
def api_danh_sach_tai_khoan(
    q: str | None = None,
    vai_tro: str | None = None,
    limit: int = 300,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return {"danh_sach": auth.lay_danh_sach_tai_khoan(q=q, vai_tro=vai_tro, limit=limit)}


@router.post("/api/admin/tai-khoan/{ten_dang_nhap}/trang-thai")
def api_cap_nhat_tai_khoan(
    ten_dang_nhap: str,
    body: CapNhatTrangThaiTkIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    return auth.cap_nhat_trang_thai_tai_khoan(
        ten_dang_nhap=ten_dang_nhap,
        trang_thai=body.trang_thai,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        vai_tro_nguoi_thuc_hien=user["vai_tro"],
    )
