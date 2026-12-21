"""Router Trang Quản trị Hệ thống (Admin Console): KPI hạ tầng, CRUD Tài khoản, GVHD & Hạn mức, Phiên & Sao lưu SQLite."""
from datetime import datetime, timezone
from pathlib import Path
import platform
import sqlite3
import tempfile

from fastapi import APIRouter, Cookie, Depends, Header, Response

from .. import auth, config, db, llm
from ..schemas import (
    CapNhatGiangVienIn,
    CapNhatTaiKhoanIn,
    DatLaiMatKhauIn,
    TaoGiangVienIn,
    TaoTaiKhoanIn,
)

router = APIRouter()


def _thu_muc_size_and_count(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    total_bytes = 0
    count = 0
    for f in path.rglob("*"):
        if f.is_file():
            try:
                total_bytes += f.stat().st_size
                count += 1
            except OSError:
                pass
    return total_bytes, count


@router.get("/api/admin/tong-quan")
def api_admin_tong_quan(
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    db_path = Path(config.lay_db_path())
    db_bytes = db_path.stat().st_size if db_path.is_file() else 0
    wal_path = Path(f"{db_path}-wal")
    wal_bytes = wal_path.stat().st_size if wal_path.is_file() else 0
    uploads_bytes, uploads_count = _thu_muc_size_and_count(config.lay_uploads_dir())

    with db.ket_noi() as conn:
        vai_tro_rows = conn.execute(
            "SELECT vai_tro, COUNT(*) AS so_luong FROM tai_khoan GROUP BY vai_tro"
        ).fetchall()
        tai_khoan_theo_vai_tro = {r["vai_tro"]: int(r["so_luong"]) for r in vai_tro_rows}
        tong_tai_khoan = sum(tai_khoan_theo_vai_tro.values())
        tai_khoan_bi_khoa = conn.execute(
            "SELECT COUNT(*) FROM tai_khoan WHERE trang_thai = 'khoa'"
        ).fetchone()[0]
        phien_hoat_dong = conn.execute(
            "SELECT COUNT(*) FROM phien_dang_nhap WHERE da_thu_hoi = 0 AND het_han_luc > ?",
            (now_iso,),
        ).fetchone()[0]
        tong_phien = conn.execute("SELECT COUNT(*) FROM phien_dang_nhap").fetchone()[0]
        tong_gv = conn.execute("SELECT COUNT(*) FROM giang_vien").fetchone()[0]
        tong_slot_gv = conn.execute("SELECT COALESCE(SUM(han_muc), 0) FROM giang_vien").fetchone()[0]
        da_dung_slot_gv = conn.execute("SELECT COALESCE(SUM(so_sv_hien_tai), 0) FROM giang_vien").fetchone()[0]
        tong_nhat_ky = conn.execute("SELECT COUNT(*) FROM nhat_ky_he_thong").fetchone()[0]
        so_chan_tiem = conn.execute(
            "SELECT COUNT(*) FROM nhat_ky_he_thong WHERE hanh_dong = 'agent_chan_tiem_chi_thi'"
        ).fetchone()[0]
        dot_hien_tai = db.lay_dot_hien_tai(conn=conn)

    return {
        "tai_khoan": {
            "tong": int(tong_tai_khoan),
            "bi_khoa": int(tai_khoan_bi_khoa),
            "theo_vai_tro": tai_khoan_theo_vai_tro,
        },
        "phien": {
            "hoat_dong": int(phien_hoat_dong),
            "tong": int(tong_phien),
        },
        "giang_vien": {
            "tong": int(tong_gv),
            "da_dung_slot": int(da_dung_slot_gv),
            "tong_slot": int(tong_slot_gv),
        },
        "bao_mat": {
            "tong_nhat_ky": int(tong_nhat_ky),
            "so_chan_tiem_chi_thi": int(so_chan_tiem),
        },
        "ha_tang": {
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "auth_mode": config.lay_auth_mode(),
            "dot_hien_tai": dot_hien_tai,
            "db_path": str(db_path.name),
            "db_bytes": int(db_bytes),
            "wal_bytes": int(wal_bytes),
            "uploads_bytes": int(uploads_bytes),
            "uploads_count": int(uploads_count),
            "session_ttl_hours": config.SESSION_TTL_HOURS,
            "login_max_fails": config.LOGIN_MAX_FAILS,
            "nguong_canh_bao_trung": config.NGUONG_CANH_BAO_TRUNG,
            "nguong_chan_trung": config.NGUONG_CHAN_TRUNG,
            "nguong_rag_lien_quan": config.NGUONG_RAG_LIEN_QUAN,
        },
        "llm": llm.thong_tin_llm(),
    }


@router.post("/api/admin/tai-khoan", status_code=201)
def api_tao_tai_khoan(
    body: TaoTaiKhoanIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    return auth.tao_tai_khoan(
        ten_dang_nhap=body.ten_dang_nhap,
        mat_khau=body.mat_khau,
        ho_ten=body.ho_ten,
        vai_tro=body.vai_tro,
        ma_lien_ket=body.ma_lien_ket,
        ty_le_tin_chi=body.ty_le_tin_chi,
        bi_ky_luat=1 if body.bi_ky_luat else 0,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )


@router.post("/api/admin/tai-khoan/{ten_dang_nhap}")
def api_sua_tai_khoan(
    ten_dang_nhap: str,
    body: CapNhatTaiKhoanIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    return auth.cap_nhat_tai_khoan(
        ten_dang_nhap=ten_dang_nhap,
        ho_ten=body.ho_ten,
        vai_tro=body.vai_tro,
        ma_lien_ket=body.ma_lien_ket,
        ty_le_tin_chi=body.ty_le_tin_chi,
        bi_ky_luat=None if body.bi_ky_luat is None else (1 if body.bi_ky_luat else 0),
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )


@router.post("/api/admin/tai-khoan/{ten_dang_nhap}/dat-lai-mat-khau")
def api_dat_lai_mat_khau(
    ten_dang_nhap: str,
    body: DatLaiMatKhauIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    return auth.dat_lai_mat_khau_admin(
        ten_dang_nhap=ten_dang_nhap,
        mat_khau_moi=body.mat_khau_moi,
        nguoi_thuc_hien=user["ten_dang_nhap"],
    )


@router.get("/api/admin/phien")
def api_danh_sach_phien(
    chi_hoat_dong: bool = False,
    limit: int = 200,
    _user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
    authorization: str | None = Header(default=None),
    ck02_session: str | None = Cookie(default=None),
):
    db.nap_du_lieu_mau_neu_trong()
    raw_token = auth.lay_token_tu_header_hoac_cookie(authorization, ck02_session)
    current_hash = auth._hash_token(raw_token) if raw_token else None
    ds = auth.lay_danh_sach_phien(chi_hoat_dong=chi_hoat_dong, limit=limit)
    for item in ds:
        item["la_phien_hien_tai"] = bool(current_hash and item["token_hash"] == current_hash)
    return {"danh_sach": ds}


@router.post("/api/admin/phien/don-dep")
def api_don_dep_phien(
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    da_xoa = auth.don_phien_het_han()
    db.ghi_nhat_ky(user["ten_dang_nhap"], "don_dep_phien", "phien_dang_nhap", {"so_phien_da_xoa": da_xoa})
    return {"ok": True, "so_phien_da_xoa": da_xoa}


@router.post("/api/admin/phien/{token_hash}/thu-hoi")
def api_thu_hoi_phien(
    token_hash: str,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
    authorization: str | None = Header(default=None),
    ck02_session: str | None = Cookie(default=None),
):
    db.nap_du_lieu_mau_neu_trong()
    raw_token = auth.lay_token_tu_header_hoac_cookie(authorization, ck02_session)
    current_hash = auth._hash_token(raw_token) if raw_token else None
    return auth.thu_hoi_phien_admin(
        token_hash=token_hash,
        nguoi_thuc_hien=user["ten_dang_nhap"],
        token_hash_hien_tai=current_hash,
    )


@router.post("/api/admin/giang-vien", status_code=201)
def api_tao_giang_vien(
    body: TaoGiangVienIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma_gv = body.ma_gv.strip().upper()
    with db.ket_noi() as conn:
        if conn.execute("SELECT 1 FROM giang_vien WHERE ma_gv = ?", (ma_gv,)).fetchone():
            raise db.LoiNghiepVu(409, "GV_DA_TON_TAI", f"Mã giảng viên '{ma_gv}' đã tồn tại.")
        conn.execute(
            "INSERT INTO giang_vien (ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email) "
            "VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
            (
                ma_gv,
                body.ho_ten.strip(),
                body.hoc_vi.strip(),
                body.nganh.strip().upper(),
                body.chuyen_mon.strip(),
                int(body.han_muc),
                body.email.strip(),
            ),
        )
        db.ghi_nhat_ky(
            user["ten_dang_nhap"],
            "tao_giang_vien",
            ma_gv,
            {"ho_ten": body.ho_ten.strip(), "nganh": body.nganh.strip().upper(), "han_muc": int(body.han_muc)},
            conn=conn,
        )
        row = conn.execute(
            "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
            "FROM giang_vien WHERE ma_gv = ?",
            (ma_gv,),
        ).fetchone()
    return dict(row)


@router.post("/api/admin/giang-vien/{ma_gv}")
def api_sua_giang_vien(
    ma_gv: str,
    body: CapNhatGiangVienIn,
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    ma = ma_gv.strip().upper()
    with db.ket_noi() as conn:
        gv = conn.execute(
            "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
            "FROM giang_vien WHERE ma_gv = ?",
            (ma,),
        ).fetchone()
        if gv is None:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên {ma}.")
        new_han_muc = int(body.han_muc) if body.han_muc is not None else int(gv["han_muc"])
        if new_han_muc < int(gv["so_sv_hien_tai"]):
            raise db.LoiNghiepVu(
                409,
                "HAN_MUC_THAP_HON_SO_SV",
                f"Không thể giảm hạn mức xuống {new_han_muc} khi GVHD đang hướng dẫn {gv['so_sv_hien_tai']} sinh viên.",
            )
        new_ho_ten = body.ho_ten.strip() if body.ho_ten is not None and body.ho_ten.strip() else gv["ho_ten"]
        new_hoc_vi = body.hoc_vi.strip() if body.hoc_vi is not None and body.hoc_vi.strip() else gv["hoc_vi"]
        new_nganh = body.nganh.strip().upper() if body.nganh is not None and body.nganh.strip() else gv["nganh"]
        new_cm = body.chuyen_mon.strip() if body.chuyen_mon is not None else gv["chuyen_mon"]
        new_email = body.email.strip() if body.email is not None else gv["email"]

        conn.execute(
            "UPDATE giang_vien SET ho_ten = ?, hoc_vi = ?, nganh = ?, chuyen_mon = ?, han_muc = ?, email = ? WHERE ma_gv = ?",
            (new_ho_ten, new_hoc_vi, new_nganh, new_cm, new_han_muc, new_email, ma),
        )
        db.ghi_nhat_ky(
            user["ten_dang_nhap"],
            "cap_nhat_giang_vien",
            ma,
            {"han_muc": new_han_muc, "nganh": new_nganh},
            conn=conn,
        )
        sau = conn.execute(
            "SELECT ma_gv, ho_ten, hoc_vi, nganh, chuyen_mon, han_muc, so_sv_hien_tai, email "
            "FROM giang_vien WHERE ma_gv = ?",
            (ma,),
        ).fetchone()
    return dict(sau)


@router.get("/api/admin/sao-luu-db")
def api_sao_luu_db(
    user: dict = Depends(auth.yeu_cau_vai_tro("admin")),
):
    db.nap_du_lieu_mau_neu_trong()
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"ck02_backup_{ts}.db"
    src_path = config.lay_db_path()
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        src_conn = sqlite3.connect(src_path, timeout=30.0)
        dst_conn = sqlite3.connect(str(tmp_path))
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()
        data = tmp_path.read_bytes()
    finally:
        tmp_path.unlink(missing_ok=True)
    db.ghi_nhat_ky(user["ten_dang_nhap"], "sao_luu_csdl", filename, {"kich_thuoc_bytes": len(data)})
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
