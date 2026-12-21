"""Router F06 (M8): Trợ lý AI có cổng xác nhận & Nhật ký kiểm toán phân trang."""
from fastapi import APIRouter, Depends, HTTPException

from .. import agent, auth, db
from ..schemas import NhiemVuAgentIn, XacNhanAgentIn

router = APIRouter()


@router.post("/api/agent/nhiem-vu")
def api_agent_nhiem_vu(
    body: NhiemVuAgentIn,
    user: dict = Depends(auth.nguoi_dung_hien_tai),
):
    db.nap_du_lieu_mau_neu_trong()
    nguoi_yeu_cau = user["ma_lien_ket"] if user["vai_tro"] in ("sinh_vien", "giang_vien") else user["ten_dang_nhap"]
    if user["vai_tro"] == "sinh_vien" and body.tham_so_goi_y:
        ma_ts = body.tham_so_goi_y.get("ma_sv")
        if ma_ts and ma_ts != user["ma_lien_ket"]:
            raise HTTPException(status_code=403, detail="Sinh viên không được đề xuất thao tác cho người khác.")
    if user["vai_tro"] in ("chu_tich_hd", "giang_vien") and any(
        k in body.yeu_cau.lower() for k in ("gia hạn", "nhắc mốc", "đăng ký")
    ):
        raise HTTPException(status_code=403, detail=f"Vai trò '{user['vai_tro']}' chỉ được dùng Agent để tra cứu đọc.")

    return agent.chay_nhiem_vu(
        yeu_cau=body.yeu_cau,
        nguoi_yeu_cau=nguoi_yeu_cau,
        tham_so_goi_y=body.tham_so_goi_y,
        vai_tro=user["vai_tro"],
        ma_sv_bat_buoc=user["ma_lien_ket"] if user["vai_tro"] == "sinh_vien" else None,
    )


@router.get("/api/agent/de-xuat")
def api_agent_de_xuat(user: dict = Depends(auth.nguoi_dung_hien_tai)):
    db.nap_du_lieu_mau_neu_trong()
    ds = agent.lay_danh_sach_de_xuat()
    if user["vai_tro"] in ("sinh_vien", "giang_vien"):
        ds = [d for d in ds if d["nguoi_yeu_cau"] == user["ma_lien_ket"]]
    return {"danh_sach": ds}


@router.post("/api/agent/xac-nhan/{ma_xac_nhan}")
def api_agent_xac_nhan(
    ma_xac_nhan: str,
    body: XacNhanAgentIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("sinh_vien", "thu_ky_khoa")),
):
    db.nap_du_lieu_mau_neu_trong()
    if user["vai_tro"] == "sinh_vien":
        with db.ket_noi() as conn:
            row = conn.execute(
                "SELECT nguoi_yeu_cau, hanh_dong FROM de_xuat_ghi_ai WHERE ma_xac_nhan = ?",
                (ma_xac_nhan,),
            ).fetchone()
        if (
            row is None
            or row["nguoi_yeu_cau"] != user["ma_lien_ket"]
            or row["hanh_dong"] not in ("xin_gia_han", "dang_ky_de_tai")
        ):
            raise HTTPException(
                status_code=403,
                detail="Sinh viên chỉ được xác nhận đề xuất cá nhân thuộc thẩm quyền của mình.",
            )
        nguoi_xn = user["ma_lien_ket"]
    else:
        nguoi_xn = user["ten_dang_nhap"]

    return agent.xac_nhan_de_xuat(
        ma_xac_nhan=ma_xac_nhan,
        chap_nhan=body.chap_nhan,
        nguoi_xac_nhan=nguoi_xn,
    )


@router.get("/api/nhat-ky")
def api_nhat_ky(
    q: str | None = None,
    hanh_dong: str | None = None,
    page: int = 1,
    page_size: int | None = None,
    limit: int = 50,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin", "thu_ky_khoa", "chu_tich_hd")),
):
    db.nap_du_lieu_mau_neu_trong()
    dieu_kien, tham_so = [], []
    if hanh_dong:
        dieu_kien.append("hanh_dong = ?")
        tham_so.append(hanh_dong)
    if q and q.strip():
        like = f"%{q.strip()}%"
        dieu_kien.append("(nguoi_thuc_hien LIKE ? OR hanh_dong LIKE ? OR doi_tuong LIKE ? OR chi_tiet_json LIKE ?)")
        tham_so.extend([like, like, like, like])
    where_sql = f"WHERE {' AND '.join(dieu_kien)}" if dieu_kien else ""
    per_page = max(1, min(page_size if page_size is not None else limit, 300))
    cur_page = max(1, page)
    offset = (cur_page - 1) * per_page

    with db.ket_noi() as conn:
        tong_so = conn.execute(f"SELECT COUNT(*) FROM nhat_ky_he_thong {where_sql}", tuple(tham_so)).fetchone()[0]
        rows = conn.execute(
            f"SELECT id, thoi_gian, nguoi_thuc_hien, hanh_dong, doi_tuong, chi_tiet_json "
            f"FROM nhat_ky_he_thong {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            (*tham_so, per_page, offset),
        ).fetchall()
    return {"danh_sach": [dict(r) for r in rows], "tong_so": tong_so, "page": cur_page, "page_size": per_page}
