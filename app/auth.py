"""Xác thực người dùng (Login/Logout) và phân quyền RBAC 4 vai trò cho CK02."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, Header, HTTPException

from . import config, db

VAI_TRO_HOP_LE = {"sinh_vien", "giang_vien", "thu_ky_khoa", "chu_tich_hd"}


def bam_mat_khau(mat_khau: str, salt: bytes | None = None) -> str:
    """Băm mật khẩu bằng scrypt (stdlib) kèm muối ngẫu nhiên."""
    muoi = salt if salt is not None else secrets.token_bytes(16)
    dk = hashlib.scrypt(mat_khau.encode("utf-8"), salt=muoi, n=8192, r=8, p=1, dklen=32)
    return f"scrypt${muoi.hex()}${dk.hex()}"


def kiem_tra_mat_khau(mat_khau: str, mat_khau_hash: str) -> bool:
    try:
        alg, salt_hex, hash_hex = mat_khau_hash.split("$", 2)
        if alg != "scrypt":
            return False
        muoi = bytes.fromhex(salt_hex)
        dk = hashlib.scrypt(mat_khau.encode("utf-8"), salt=muoi, n=8192, r=8, p=1, dklen=32)
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


def _hash_token(raw_token: str) -> str:
    return hmac.new(
        config.lay_session_secret().encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def dang_nhap(ten_dang_nhap: str, mat_khau: str, db_path: str | None = None) -> tuple[dict, str]:
    """Xác thực tài khoản và tạo phiên mới trong phien_dang_nhap."""
    ten = ten_dang_nhap.strip()
    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai "
            "FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten,),
        ).fetchone()
        ten_chuan = tk["ten_dang_nhap"] if tk is not None else (ten or "an_danh")
        if tk is None or not kiem_tra_mat_khau(mat_khau, tk["mat_khau_hash"]):
            db.ghi_nhat_ky(ten_chuan, "dang_nhap_that_bai", "tai_khoan", {"ly_do": "SAI_THONG_TIN"}, conn=conn)
            raise db.LoiNghiepVu(401, "SAI_THONG_TIN_DANG_NHAP", "Tên đăng nhập hoặc mật khẩu không đúng.")
        if tk["trang_thai"] != "hoat_dong":
            db.ghi_nhat_ky(ten_chuan, "dang_nhap_bi_chan", "tai_khoan", {"trang_thai": tk["trang_thai"]}, conn=conn)
            raise db.LoiNghiepVu(403, "TAI_KHOAN_BI_KHOA", "Tài khoản hiện đang bị khóa.")

        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        now = _now_utc()
        het_han = (now + timedelta(hours=config.SESSION_TTL_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            "INSERT INTO phien_dang_nhap (token_hash, tai_khoan_id, het_han_luc, da_thu_hoi, tao_luc) "
            "VALUES (?, ?, ?, 0, ?)",
            (token_hash, tk["id"], het_han, now.strftime("%Y-%m-%dT%H:%M:%SZ")),
        )
        db.ghi_nhat_ky(ten_chuan, "dang_nhap_thanh_cong", tk["vai_tro"], {"ma_lien_ket": tk["ma_lien_ket"]}, conn=conn)

    user_info = {
        "ten_dang_nhap": tk["ten_dang_nhap"],
        "ho_ten": tk["ho_ten"],
        "vai_tro": tk["vai_tro"],
        "ma_lien_ket": tk["ma_lien_ket"],
    }
    return user_info, raw_token


def dang_xuat(raw_token: str | None, db_path: str | None = None) -> None:
    if not raw_token:
        return
    token_hash = _hash_token(raw_token)
    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            """
            SELECT t.ten_dang_nhap, t.vai_tro
              FROM phien_dang_nhap p
              JOIN tai_khoan t ON t.id = p.tai_khoan_id
             WHERE p.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE token_hash = ?", (token_hash,))
        if row:
            db.ghi_nhat_ky(row["ten_dang_nhap"], "dang_xuat", row["vai_tro"], {}, conn=conn)


def xac_thuc_token(raw_token: str, db_path: str | None = None) -> dict | None:
    token_hash = _hash_token(raw_token)
    now_iso = _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            """
            SELECT t.ten_dang_nhap, t.ho_ten, t.vai_tro, t.ma_lien_ket, t.trang_thai,
                   p.het_han_luc, p.da_thu_hoi
              FROM phien_dang_nhap p
              JOIN tai_khoan t ON t.id = p.tai_khoan_id
             WHERE p.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    if row["da_thu_hoi"] != 0 or row["trang_thai"] != "hoat_dong" or row["het_han_luc"] <= now_iso:
        return None
    return {
        "ten_dang_nhap": row["ten_dang_nhap"],
        "ho_ten": row["ho_ten"],
        "vai_tro": row["vai_tro"],
        "ma_lien_ket": row["ma_lien_ket"],
    }


def lay_token_tu_header_hoac_cookie(
    authorization: str | None,
    session_cookie: str | None,
) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    if session_cookie:
        return session_cookie.strip()
    return None


def nguoi_dung_hien_tai(
    authorization: str | None = Header(default=None),
    ck02_session: str | None = Cookie(default=None),
    x_admin_key: str | None = Header(default=None),
    x_remote_user: str | None = Header(default=None),
    x_remote_groups: str | None = Header(default=None),
) -> dict:
    """Xác định danh tính người dùng đã đăng nhập; trả 401 nếu thiếu/hết hạn phiên."""
    db.nap_du_lieu_mau_neu_trong()

    khoa_admin = config.lay_admin_key()
    if khoa_admin and x_admin_key and hmac.compare_digest(x_admin_key, khoa_admin):
        return {
            "ten_dang_nhap": "thu_ky_khoa",
            "ho_ten": "Thư ký khoa (Admin Key)",
            "vai_tro": "thu_ky_khoa",
            "ma_lien_ket": "thu_ky_khoa",
        }

    if config.lay_auth_mode() == "header" and x_remote_user:
        groups = [g.strip() for g in (x_remote_groups or "").split(",") if g.strip()]
        vai_tro = "thu_ky_khoa" if config.ADMIN_GROUP in groups else "sinh_vien"
        return {
            "ten_dang_nhap": x_remote_user.strip(),
            "ho_ten": x_remote_user.strip(),
            "vai_tro": vai_tro,
            "ma_lien_ket": x_remote_user.strip(),
        }

    raw_token = lay_token_tu_header_hoac_cookie(authorization, ck02_session)
    if not raw_token:
        raise HTTPException(status_code=401, detail="Chưa đăng nhập hoặc thiếu phiên xác thực.")

    user = xac_thuc_token(raw_token)
    if user is None:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập không hợp lệ hoặc đã đăng xuất.")
    return user


def yeu_cau_vai_tro(*cac_vai_tro: str):
    """Dependency kiểm tra vai trò RBAC."""
    tap_hop = set(cac_vai_tro)

    def _kiem_tra(user: dict = Depends(nguoi_dung_hien_tai)) -> dict:
        if user["vai_tro"] not in tap_hop:
            raise HTTPException(
                status_code=403,
                detail=f"Vai trò '{user['vai_tro']}' không có quyền thực hiện thao tác này.",
            )
        return user

    return _kiem_tra
