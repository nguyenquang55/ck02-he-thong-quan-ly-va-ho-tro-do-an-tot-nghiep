"""Xác thực người dùng (Login/Logout) và phân quyền RBAC 4 vai trò cho CK02."""
import hashlib
import hmac
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, Header, HTTPException

from . import config, db

VAI_TRO_HOP_LE = {"sinh_vien", "giang_vien", "thu_ky_khoa", "chu_tich_hd", "admin"}
_login_fails: dict[tuple[str, str], list[float]] = {}
_login_lock = threading.Lock()


def xoa_bo_dem_rate_limit() -> None:
    with _login_lock:
        _login_fails.clear()


def _kiem_tra_rate_limit(khoa: tuple[str, str]) -> None:
    now = time.time()
    cua_so = config.LOGIN_WINDOW_SECONDS
    with _login_lock:
        moc_list = [t for t in _login_fails.get(khoa, []) if now - t < cua_so]
        _login_fails[khoa] = moc_list
        if len(moc_list) >= config.LOGIN_MAX_FAILS:
            raise db.LoiNghiepVu(
                429,
                "QUA_NHIEU_LAN_THU",
                f"Thử đăng nhập sai quá {config.LOGIN_MAX_FAILS} lần. Vui lòng thử lại sau ít phút.",
            )


def _ghi_lan_sai(khoa: tuple[str, str]) -> None:
    now = time.time()
    cua_so = config.LOGIN_WINDOW_SECONDS
    with _login_lock:
        moc_list = [t for t in _login_fails.get(khoa, []) if now - t < cua_so]
        moc_list.append(now)
        _login_fails[khoa] = moc_list


def _xoa_lan_sai(khoa: tuple[str, str]) -> None:
    with _login_lock:
        _login_fails.pop(khoa, None)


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


def dang_nhap(
    ten_dang_nhap: str,
    mat_khau: str,
    db_path: str | None = None,
    client_ip: str = "local",
) -> tuple[dict, str]:
    """Xác thực tài khoản (kèm rate-limit trượt) và tạo phiên mới trong phien_dang_nhap."""
    ten = ten_dang_nhap.strip()
    khoa_rl = (client_ip or "local", ten.lower())
    _kiem_tra_rate_limit(khoa_rl)

    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai "
            "FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten,),
        ).fetchone()
        ten_chuan = tk["ten_dang_nhap"] if tk is not None else (ten or "an_danh")
        if tk is None or not kiem_tra_mat_khau(mat_khau, tk["mat_khau_hash"]):
            _ghi_lan_sai(khoa_rl)
            db.ghi_nhat_ky(ten_chuan, "dang_nhap_that_bai", "tai_khoan", {"ly_do": "SAI_THONG_TIN", "ip": client_ip}, conn=conn)
            raise db.LoiNghiepVu(401, "SAI_THONG_TIN_DANG_NHAP", "Tên đăng nhập hoặc mật khẩu không đúng.")
        if tk["trang_thai"] != "hoat_dong":
            db.ghi_nhat_ky(ten_chuan, "dang_nhap_bi_chan", "tai_khoan", {"trang_thai": tk["trang_thai"]}, conn=conn)
            raise db.LoiNghiepVu(403, "TAI_KHOAN_BI_KHOA", "Tài khoản hiện đang bị khóa.")

        _xoa_lan_sai(khoa_rl)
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


def doi_mat_khau(
    ten_dang_nhap: str,
    mat_khau_cu: str,
    mat_khau_moi: str,
    raw_token_hien_tai: str | None = None,
    db_path: str | None = None,
) -> dict:
    """Đổi mật khẩu người dùng và thu hồi các phiên cũ khác."""
    if len(mat_khau_moi or "") < 8:
        raise db.LoiNghiepVu(422, "MAT_KHAU_YEU", "Mật khẩu mới phải có tối thiểu 8 ký tự.")
    hash_hien_tai = _hash_token(raw_token_hien_tai) if raw_token_hien_tai else None
    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap, mat_khau_hash FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten_dang_nhap,),
        ).fetchone()
        if tk is None or not kiem_tra_mat_khau(mat_khau_cu, tk["mat_khau_hash"]):
            raise db.LoiNghiepVu(401, "SAI_MAT_KHAU_CU", "Mật khẩu hiện tại không đúng.")
        moi_hash = bam_mat_khau(mat_khau_moi)
        conn.execute("UPDATE tai_khoan SET mat_khau_hash = ? WHERE id = ?", (moi_hash, tk["id"]))
        if hash_hien_tai:
            conn.execute(
                "UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE tai_khoan_id = ? AND token_hash != ?",
                (tk["id"], hash_hien_tai),
            )
        else:
            conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE tai_khoan_id = ?", (tk["id"],))
        db.ghi_nhat_ky(tk["ten_dang_nhap"], "doi_mat_khau", "tai_khoan", {}, conn=conn)
    return {"ok": True, "thong_bao": "Đã đổi mật khẩu và thu hồi các phiên đăng nhập khác."}


def lay_danh_sach_tai_khoan(
    q: str | None = None,
    vai_tro: str | None = None,
    limit: int = 100,
    db_path: str | None = None,
) -> list[dict]:
    conds, params = [], []
    if vai_tro:
        conds.append("t.vai_tro = ?")
        params.append(vai_tro)
    if q and q.strip():
        like = f"%{q.strip()}%"
        conds.append("(t.ten_dang_nhap LIKE ? OR t.ho_ten LIKE ? OR t.ma_lien_ket LIKE ?)")
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(conds)}" if conds else ""
    now_iso = _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    params.insert(0, now_iso)
    params.append(max(1, min(limit, 500)))
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT t.ten_dang_nhap, t.ho_ten, t.vai_tro, t.ma_lien_ket, t.trang_thai,
                   t.ty_le_tin_chi, t.bi_ky_luat, t.ngay_tao,
                   (SELECT COUNT(*) FROM phien_dang_nhap p
                     WHERE p.tai_khoan_id = t.id AND p.da_thu_hoi = 0 AND p.het_han_luc > ?) AS so_phien_hoat_dong
              FROM tai_khoan t
              {where}
             ORDER BY t.id ASC LIMIT ?
            """,
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def cap_nhat_trang_thai_tai_khoan(
    ten_dang_nhap: str,
    trang_thai: str,
    nguoi_thuc_hien: str,
    vai_tro_nguoi_thuc_hien: str = "admin",
    db_path: str | None = None,
) -> dict:
    if trang_thai not in ("hoat_dong", "khoa"):
        raise db.LoiNghiepVu(422, "TRANG_THAI_KHONG_HOP_LE", "Trạng thái phải là 'hoat_dong' hoặc 'khoa'.")
    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap, ho_ten, vai_tro, ma_lien_ket, trang_thai "
            "FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten_dang_nhap.strip(),),
        ).fetchone()
        if tk is None:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_TAI_KHOAN", f"Không tìm thấy tài khoản {ten_dang_nhap}.")
        if tk["vai_tro"] == "admin" and vai_tro_nguoi_thuc_hien != "admin":
            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Quản trị viên hệ thống mới được thay đổi trạng thái tài khoản admin.")
        if trang_thai == "khoa" and tk["ten_dang_nhap"].lower() == nguoi_thuc_hien.lower():
            raise db.LoiNghiepVu(400, "KHONG_THE_TU_KHOA", "Không thể tự khóa tài khoản đang sử dụng.")
        conn.execute("UPDATE tai_khoan SET trang_thai = ? WHERE id = ?", (trang_thai, tk["id"]))
        if trang_thai == "khoa":
            conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE tai_khoan_id = ?", (tk["id"],))
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "cap_nhat_trang_thai_tai_khoan",
            tk["ten_dang_nhap"],
            {"trang_thai_moi": trang_thai},
            conn=conn,
        )
        sau = dict(
            conn.execute(
                "SELECT ten_dang_nhap, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao "
                "FROM tai_khoan WHERE id = ?",
                (tk["id"],),
            ).fetchone()
        )
    return sau


def tao_tai_khoan(
    ten_dang_nhap: str,
    mat_khau: str,
    ho_ten: str,
    vai_tro: str,
    ma_lien_ket: str = "",
    ty_le_tin_chi: float = 90.0,
    bi_ky_luat: int = 0,
    nguoi_thuc_hien: str = "admin",
    db_path: str | None = None,
) -> dict:
    ten = ten_dang_nhap.strip()
    if vai_tro not in VAI_TRO_HOP_LE:
        raise db.LoiNghiepVu(422, "VAI_TRO_KHONG_HOP_LE", f"Vai trò không hợp lệ: {vai_tro}.")
    if len(mat_khau or "") < 8:
        raise db.LoiNghiepVu(422, "MAT_KHAU_YEU", "Mật khẩu phải có tối thiểu 8 ký tự.")
    ma_lk = ma_lien_ket.strip() or (ten if vai_tro in ("sinh_vien", "giang_vien") else vai_tro)
    ngay_tao = _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    pw_hash = bam_mat_khau(mat_khau)
    with db.ket_noi(db_path) as conn:
        exists = conn.execute(
            "SELECT 1 FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten,),
        ).fetchone()
        if exists:
            raise db.LoiNghiepVu(409, "TAI_KHOAN_DA_TON_TAI", f"Tài khoản '{ten}' đã tồn tại.")
        cur = conn.execute(
            "INSERT INTO tai_khoan "
            "(ten_dang_nhap, mat_khau_hash, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao) "
            "VALUES (?, ?, ?, ?, ?, 'hoat_dong', ?, ?, ?)",
            (ten, pw_hash, ho_ten.strip(), vai_tro, ma_lk, float(ty_le_tin_chi), 1 if bi_ky_luat else 0, ngay_tao),
        )
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "tao_tai_khoan",
            ten,
            {"vai_tro": vai_tro, "ma_lien_ket": ma_lk},
            conn=conn,
        )
        row = conn.execute(
            "SELECT ten_dang_nhap, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao "
            "FROM tai_khoan WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    return dict(row)


def cap_nhat_tai_khoan(
    ten_dang_nhap: str,
    ho_ten: str | None = None,
    vai_tro: str | None = None,
    ma_lien_ket: str | None = None,
    ty_le_tin_chi: float | None = None,
    bi_ky_luat: int | None = None,
    nguoi_thuc_hien: str = "admin",
    db_path: str | None = None,
) -> dict:
    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap, ho_ten, vai_tro, ma_lien_ket, ty_le_tin_chi, bi_ky_luat "
            "FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten_dang_nhap.strip(),),
        ).fetchone()
        if tk is None:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_TAI_KHOAN", f"Không tìm thấy tài khoản {ten_dang_nhap}.")
        new_ho_ten = ho_ten.strip() if ho_ten is not None and ho_ten.strip() else tk["ho_ten"]
        new_vai_tro = vai_tro if vai_tro is not None else tk["vai_tro"]
        if new_vai_tro not in VAI_TRO_HOP_LE:
            raise db.LoiNghiepVu(422, "VAI_TRO_KHONG_HOP_LE", f"Vai trò không hợp lệ: {new_vai_tro}.")
        if tk["ten_dang_nhap"].lower() == nguoi_thuc_hien.lower() and new_vai_tro != "admin":
            raise db.LoiNghiepVu(400, "KHONG_THE_HA_QUYEN", "Không thể tự đổi vai trò của tài khoản admin đang đăng nhập.")
        new_ma_lk = ma_lien_ket.strip() if ma_lien_ket is not None else tk["ma_lien_ket"]
        new_tc = float(ty_le_tin_chi) if ty_le_tin_chi is not None else float(tk["ty_le_tin_chi"])
        new_kl = (1 if bi_ky_luat else 0) if bi_ky_luat is not None else int(tk["bi_ky_luat"])

        conn.execute(
            "UPDATE tai_khoan SET ho_ten = ?, vai_tro = ?, ma_lien_ket = ?, ty_le_tin_chi = ?, bi_ky_luat = ? WHERE id = ?",
            (new_ho_ten, new_vai_tro, new_ma_lk, new_tc, new_kl, tk["id"]),
        )
        if new_vai_tro != tk["vai_tro"]:
            conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE tai_khoan_id = ?", (tk["id"],))
        db.ghi_nhat_ky(
            nguoi_thuc_hien,
            "cap_nhat_tai_khoan",
            tk["ten_dang_nhap"],
            {
                "ho_ten": new_ho_ten,
                "vai_tro": new_vai_tro,
                "ma_lien_ket": new_ma_lk,
                "ty_le_tin_chi": new_tc,
                "bi_ky_luat": new_kl,
            },
            conn=conn,
        )
        sau = conn.execute(
            "SELECT ten_dang_nhap, ho_ten, vai_tro, ma_lien_ket, trang_thai, ty_le_tin_chi, bi_ky_luat, ngay_tao "
            "FROM tai_khoan WHERE id = ?",
            (tk["id"],),
        ).fetchone()
    return dict(sau)


def dat_lai_mat_khau_admin(
    ten_dang_nhap: str,
    mat_khau_moi: str,
    nguoi_thuc_hien: str = "admin",
    db_path: str | None = None,
) -> dict:
    if len(mat_khau_moi or "") < 8:
        raise db.LoiNghiepVu(422, "MAT_KHAU_YEU", "Mật khẩu mới phải có tối thiểu 8 ký tự.")
    with db.ket_noi(db_path) as conn:
        tk = conn.execute(
            "SELECT id, ten_dang_nhap FROM tai_khoan WHERE LOWER(ten_dang_nhap) = LOWER(?)",
            (ten_dang_nhap.strip(),),
        ).fetchone()
        if tk is None:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_TAI_KHOAN", f"Không tìm thấy tài khoản {ten_dang_nhap}.")
        conn.execute("UPDATE tai_khoan SET mat_khau_hash = ? WHERE id = ?", (bam_mat_khau(mat_khau_moi), tk["id"]))
        conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE tai_khoan_id = ?", (tk["id"],))
        db.ghi_nhat_ky(nguoi_thuc_hien, "dat_lai_mat_khau_admin", tk["ten_dang_nhap"], {}, conn=conn)
    return {"ok": True, "ten_dang_nhap": tk["ten_dang_nhap"], "thong_bao": f"Đã đặt lại mật khẩu và thu hồi toàn bộ phiên cũ của {tk['ten_dang_nhap']}."}


def lay_danh_sach_phien(
    chi_hoat_dong: bool = False,
    limit: int = 200,
    db_path: str | None = None,
) -> list[dict]:
    now_iso = _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    where = "WHERE p.da_thu_hoi = 0 AND p.het_han_luc > ?" if chi_hoat_dong else ""
    params = (now_iso, max(1, min(limit, 500))) if chi_hoat_dong else (max(1, min(limit, 500)),)
    with db.ket_noi(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT p.token_hash, t.ten_dang_nhap, t.ho_ten, t.vai_tro,
                   p.tao_luc, p.het_han_luc, p.da_thu_hoi
              FROM phien_dang_nhap p
              JOIN tai_khoan t ON t.id = p.tai_khoan_id
              {where}
             ORDER BY p.tao_luc DESC LIMIT ?
            """,
            params,
        ).fetchall()
    ket_qua = []
    for r in rows:
        item = dict(r)
        item["con_hieu_luc"] = item["da_thu_hoi"] == 0 and item["het_han_luc"] > now_iso
        item["token_rut_gon"] = f"{item['token_hash'][:10]}…"
        ket_qua.append(item)
    return ket_qua


def thu_hoi_phien_admin(
    token_hash: str,
    nguoi_thuc_hien: str = "admin",
    token_hash_hien_tai: str | None = None,
    db_path: str | None = None,
) -> dict:
    if token_hash_hien_tai and hmac.compare_digest(token_hash, token_hash_hien_tai):
        raise db.LoiNghiepVu(400, "KHONG_THE_TU_THU_HOI", "Không thể tự thu hồi phiên đang sử dụng; hãy dùng nút Đăng xuất.")
    with db.ket_noi(db_path) as conn:
        row = conn.execute(
            """
            SELECT p.token_hash, t.ten_dang_nhap
              FROM phien_dang_nhap p
              JOIN tai_khoan t ON t.id = p.tai_khoan_id
             WHERE p.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        if row is None:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_PHIEN", "Không tìm thấy phiên đăng nhập.")
        conn.execute("UPDATE phien_dang_nhap SET da_thu_hoi = 1 WHERE token_hash = ?", (token_hash,))
        db.ghi_nhat_ky(nguoi_thuc_hien, "thu_hoi_phien_admin", row["ten_dang_nhap"], {"token_prefix": token_hash[:10]}, conn=conn)
    return {"ok": True, "token_hash": token_hash, "ten_dang_nhap": row["ten_dang_nhap"]}


def don_phien_het_han(db_path: str | None = None) -> int:
    """Dọn các phiên đã hết hạn quá 7 ngày để giữ bảng phien_dang_nhap gọn nhẹ."""
    cutoff = (_now_utc() - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with db.ket_noi(db_path) as conn:
        cur = conn.execute("DELETE FROM phien_dang_nhap WHERE het_han_luc < ?", (cutoff,))
    return cur.rowcount
