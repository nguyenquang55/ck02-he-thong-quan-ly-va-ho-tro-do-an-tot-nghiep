"""Phân hệ Hội đồng Bảo vệ, Phân công Phản biện (GVPB != GVHD) và Chấm điểm cuối khóa [Điều 8].

Quy tắc bất biến:
- Tuyệt đối không dùng AI để chấm điểm hay xếp loại ([Điều 7, Khoản 3]).
- Sinh viên chỉ được phân công vào hội đồng khi đủ điều kiện bảo vệ ([Điều 8, Khoản 1]).
- Giảng viên phản biện KHÔNG ĐƯỢC trùng Giảng viên hướng dẫn (cưỡng chế 2 lớp: Python + SQLite CHECK).
- Chốt điểm là bất biến (`da_chot`), mọi quyết định đều ghi vào `nhat_ky_he_thong`.
"""
import csv
import io
import json
import random
import sqlite3
import time
from datetime import datetime, timezone

from . import config, db, nhac_moc, thong_ke


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tinh_diem_va_xep_loai(diem_gvhd: float, diem_gvpb: float, diem_hoi_dong: float) -> tuple[float, str]:
    """Công thức xác định: 20% GVHD + 30% GVPB + 50% Hội đồng."""
    tong = round(0.2 * float(diem_gvhd) + 0.3 * float(diem_gvpb) + 0.5 * float(diem_hoi_dong), 2)
    if tong >= 9.0:
        xl = "Xuất sắc"
    elif tong >= 8.0:
        xl = "Giỏi"
    elif tong >= 7.0:
        xl = "Khá"
    elif tong >= 5.5:
        xl = "Trung bình"
    else:
        xl = "Không đạt"
    return tong, xl


def tao_hoi_dong(
    ten_hoi_dong: str,
    nganh: str,
    ngay_bao_ve: str,
    phong: str,
    chu_tich: str,
    thu_ky_hd: str,
    uy_vien: list[str],
    nguoi_tao: str,
    db_path: str | None = None,
) -> dict:
    """Tạo tiểu ban Hội đồng bảo vệ mới."""
    ngay_tao = _now_iso()
    uy_vien_sach = [u.strip() for u in (uy_vien or []) if u and u.strip()]
    chu_tich_thuc = (chu_tich or nguoi_tao).strip()

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                so_tiep = conn.execute("SELECT COUNT(*) + 1 FROM hoi_dong").fetchone()[0]
                ma_hd = f"HD{so_tiep:02d}"
                while conn.execute("SELECT 1 FROM hoi_dong WHERE ma_hd = ?", (ma_hd,)).fetchone():
                    so_tiep += 1
                    ma_hd = f"HD{so_tiep:02d}"

                dot_ht = db.lay_dot_hien_tai(conn=conn)
                conn.execute(
                    "INSERT INTO hoi_dong "
                    "(ma_hd, ten_hoi_dong, nganh, ngay_bao_ve, phong, chu_tich, thu_ky_hd, uy_vien_json, trang_thai, dot, ngay_tao) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'du_kien', ?, ?)",
                    (
                        ma_hd,
                        ten_hoi_dong.strip(),
                        nganh.strip().upper(),
                        ngay_bao_ve.strip(),
                        phong.strip(),
                        chu_tich_thuc,
                        thu_ky_hd.strip(),
                        json.dumps(uy_vien_sach, ensure_ascii=False),
                        dot_ht,
                        ngay_tao,
                    ),
                )
                db.ghi_nhat_ky(
                    nguoi_tao,
                    "tao_hoi_dong",
                    ma_hd,
                    {"ten_hoi_dong": ten_hoi_dong.strip(), "nganh": nganh.strip().upper(), "ngay_bao_ve": ngay_bao_ve},
                    conn=conn,
                )
                row = dict(conn.execute("SELECT * FROM hoi_dong WHERE ma_hd = ?", (ma_hd,)).fetchone())
                conn.execute("COMMIT")
                row["uy_vien"] = uy_vien_sach
                row["phan_cong"] = []
                return row
            except Exception:
                conn.execute("ROLLBACK")
                raise
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and lan < 29:
                time.sleep(random.uniform(0.005, 0.03))
                continue
            raise
        finally:
            conn.close()

    raise db.LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")


def lay_ung_vien_bao_ve(nganh: str | None = None, db_path: str | None = None) -> list[dict]:
    """Liệt kê sinh viên có đề tài đã duyệt trong đợt hiện tại kèm kết quả xét Điều 8 và trạng thái phân công."""
    with db.ket_noi(db_path) as conn:
        dot_ht = db.lay_dot_hien_tai(conn=conn)
        if nganh:
            dt_rows = conn.execute(
                "SELECT dt.ma_de_tai, dt.ten_de_tai, dt.nganh, dt.ma_sv, dt.ho_ten_sv, dt.ma_gv, gv.ho_ten AS ten_gv "
                "FROM de_tai dt JOIN giang_vien gv ON gv.ma_gv = dt.ma_gv "
                "WHERE dt.trang_thai = 'da_duyet' AND dt.dot = ? AND dt.nganh = ? ORDER BY dt.ma_sv ASC",
                (dot_ht, nganh.strip().upper()),
            ).fetchall()
        else:
            dt_rows = conn.execute(
                "SELECT dt.ma_de_tai, dt.ten_de_tai, dt.nganh, dt.ma_sv, dt.ho_ten_sv, dt.ma_gv, gv.ho_ten AS ten_gv "
                "FROM de_tai dt JOIN giang_vien gv ON gv.ma_gv = dt.ma_gv "
                "WHERE dt.trang_thai = 'da_duyet' AND dt.dot = ? ORDER BY dt.ma_sv ASC",
                (dot_ht,),
            ).fetchall()

        pc_map = {
            r["ma_de_tai"]: dict(r)
            for r in conn.execute("SELECT ma_de_tai, ma_hd, ma_gv_phan_bien, trang_thai FROM phan_cong_bao_ve").fetchall()
        }
        doc_rows = conn.execute(
            """
            SELECT id AS nop_bai_id, ma_de_tai, ma_moc, ten_tep, dat_chuan_docx, tong_loi_docx
              FROM nop_bai
             WHERE COALESCE(duong_dan_tep, '') != ''
             ORDER BY CASE ma_moc WHEN 'M5' THEN 5 WHEN 'M4' THEN 4 WHEN 'M3' THEN 3 WHEN 'M2' THEN 2 ELSE 1 END DESC, id DESC
            """
        ).fetchall()

    doc_map: dict[str, dict] = {}
    for dr in doc_rows:
        if dr["ma_de_tai"] not in doc_map:
            doc_map[dr["ma_de_tai"]] = dict(dr)

    ket_qua = []
    for r in dt_rows:
        td = nhac_moc.lay_tien_do_sv(r["ma_sv"], db_path=db_path)
        pc = pc_map.get(r["ma_de_tai"])
        ket_qua.append({
            "ma_de_tai": r["ma_de_tai"],
            "ten_de_tai": r["ten_de_tai"],
            "nganh": r["nganh"],
            "ma_sv": r["ma_sv"],
            "ho_ten_sv": r["ho_ten_sv"],
            "ma_gv": r["ma_gv"],
            "ten_gv": r["ten_gv"],
            "du_dieu_kien_bao_ve": td["du_dieu_kien_bao_ve"],
            "ly_do_thieu": td["ly_do_thieu"],
            "da_phan_cong": pc is not None,
            "ma_hd": pc["ma_hd"] if pc else "",
            "ma_gv_phan_bien": pc["ma_gv_phan_bien"] if pc else "",
            "trang_thai_bao_ve": pc["trang_thai"] if pc else "",
            "tai_lieu_chinh": doc_map.get(r["ma_de_tai"]),
        })
    ket_qua.sort(key=lambda x: (not x["du_dieu_kien_bao_ve"], x["da_phan_cong"], x["ma_sv"]))
    return ket_qua


def phan_cong_bao_ve(
    ma_hd: str,
    ma_de_tai: str,
    ma_gv_phan_bien: str,
    nguoi_phan_cong: str,
    db_path: str | None = None,
) -> dict:
    """Phân công sinh viên đủ Điều 8 vào Hội đồng và gán GVPB khác GVHD."""
    hd_code = ma_hd.strip().upper()
    dt_code = ma_de_tai.strip().upper()
    gvpb_code = ma_gv_phan_bien.strip().upper()

    # Đọc thông tin đề tài & xét Điều 8 trước khi mở transaction ghi để tránh SQLite self-lock
    with db.ket_noi(db_path) as conn:
        dt_pre = conn.execute(
            "SELECT ma_de_tai, ma_sv, ma_gv, trang_thai FROM de_tai WHERE ma_de_tai = ?",
            (dt_code,),
        ).fetchone()
        if not dt_pre:
            raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_DE_TAI", f"Không tìm thấy đề tài {dt_code}.")
        if dt_pre["trang_thai"] != "da_duyet":
            raise db.LoiNghiepVu(409, "DE_TAI_CHUA_DUYET", f"Đề tài {dt_code} chưa ở trạng thái 'da_duyet'.")

    tien_do = nhac_moc.lay_tien_do_sv(dt_pre["ma_sv"], db_path=db_path)
    if not tien_do["du_dieu_kien_bao_ve"]:
        raise db.LoiNghiepVu(
            409,
            "CHUA_DU_DIEU_KIEN_BAO_VE",
            f"Sinh viên {dt_pre['ma_sv']} chưa đủ điều kiện ra hội đồng theo [Điều 8, Khoản 1].",
            {"ly_do_thieu": tien_do["ly_do_thieu"]},
        )

    ngay_tao = _now_iso()
    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                hd = conn.execute("SELECT * FROM hoi_dong WHERE ma_hd = ?", (hd_code,)).fetchone()
                if not hd:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_HOI_DONG", f"Không tìm thấy hội đồng {hd_code}.")
                if hd["trang_thai"] == "da_chot":
                    raise db.LoiNghiepVu(409, "HOI_DONG_DA_CHOT", f"Hội đồng {hd_code} đã chốt kết quả, không thể phân công thêm.")

                gvpb = conn.execute("SELECT ma_gv, ho_ten FROM giang_vien WHERE ma_gv = ?", (gvpb_code,)).fetchone()
                if not gvpb:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_GV", f"Không tìm thấy giảng viên phản biện {gvpb_code}.")

                if gvpb_code == dt_pre["ma_gv"]:
                    raise db.LoiNghiepVu(
                        409,
                        "XUNG_DOT_LOI_ICH",
                        f"Giảng viên phản biện ({gvpb_code}) không được trùng Giảng viên hướng dẫn ({dt_pre['ma_gv']}).",
                    )

                ton_tai = conn.execute("SELECT ma_hd FROM phan_cong_bao_ve WHERE ma_de_tai = ?", (dt_code,)).fetchone()
                if ton_tai:
                    raise db.LoiNghiepVu(
                        409,
                        "DA_PHAN_CONG",
                        f"Đề tài {dt_code} đã được phân công vào hội đồng {ton_tai['ma_hd']}.",
                    )

                cur = conn.execute(
                    "INSERT INTO phan_cong_bao_ve "
                    "(ma_hd, ma_de_tai, ma_sv, ma_gv_huong_dan, ma_gv_phan_bien, trang_thai, nguoi_phan_cong, ngay_tao) "
                    "VALUES (?, ?, ?, ?, ?, 'da_phan_cong', ?, ?)",
                    (hd_code, dt_code, dt_pre["ma_sv"], dt_pre["ma_gv"], gvpb_code, nguoi_phan_cong, ngay_tao),
                )
                pc_id = cur.lastrowid
                db.ghi_nhat_ky(
                    nguoi_phan_cong,
                    "phan_cong_bao_ve",
                    dt_code,
                    {"ma_hd": hd_code, "ma_sv": dt_pre["ma_sv"], "ma_gv_huong_dan": dt_pre["ma_gv"], "ma_gv_phan_bien": gvpb_code},
                    conn=conn,
                )
                sau = dict(conn.execute("SELECT * FROM phan_cong_bao_ve WHERE id = ?", (pc_id,)).fetchone())
                conn.execute("COMMIT")
                return sau
            except Exception:
                conn.execute("ROLLBACK")
                raise
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and lan < 29:
                time.sleep(random.uniform(0.005, 0.03))
                continue
            raise
        except sqlite3.IntegrityError as exc:
            msg = str(exc)
            if "ma_gv_phan_bien" in msg:
                raise db.LoiNghiepVu(409, "XUNG_DOT_LOI_ICH", "Giảng viên phản biện không được trùng GVHD.") from exc
            raise db.LoiNghiepVu(409, "DA_PHAN_CONG", f"Đề tài {dt_code} đã được phân công trước đó.") from exc
        finally:
            conn.close()

    raise db.LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")


def lay_danh_sach_hoi_dong(user: dict | None = None, db_path: str | None = None) -> list[dict]:
    """Trả danh sách hội đồng kèm phân công bảo vệ, lọc chặt theo vai trò người dùng."""
    role = user.get("vai_tro") if user else "thu_ky_khoa"
    ma_lk = user.get("ma_lien_ket", "") if user else ""

    with db.ket_noi(db_path) as conn:
        hd_rows = conn.execute("SELECT * FROM hoi_dong ORDER BY ngay_bao_ve ASC, ma_hd ASC").fetchall()
        pc_rows = conn.execute(
            """
            SELECT pc.*, dt.ten_de_tai, dt.ho_ten_sv, dt.nganh,
                   g1.ho_ten AS ten_gv_huong_dan,
                   g2.ho_ten AS ten_gv_phan_bien
            FROM phan_cong_bao_ve pc
            JOIN de_tai dt ON dt.ma_de_tai = pc.ma_de_tai
            JOIN giang_vien g1 ON g1.ma_gv = pc.ma_gv_huong_dan
            JOIN giang_vien g2 ON g2.ma_gv = pc.ma_gv_phan_bien
            ORDER BY pc.id ASC
            """
        ).fetchall()
        doc_rows = conn.execute(
            """
            SELECT id AS nop_bai_id, ma_de_tai, ma_moc, ten_tep, dat_chuan_docx, tong_loi_docx
              FROM nop_bai
             WHERE COALESCE(duong_dan_tep, '') != ''
             ORDER BY CASE ma_moc WHEN 'M5' THEN 5 WHEN 'M4' THEN 4 WHEN 'M3' THEN 3 WHEN 'M2' THEN 2 ELSE 1 END DESC, id DESC
            """
        ).fetchall()

    doc_map: dict[str, dict] = {}
    for dr in doc_rows:
        if dr["ma_de_tai"] not in doc_map:
            doc_map[dr["ma_de_tai"]] = dict(dr)

    pc_theo_hd: dict[str, list[dict]] = {}
    for r in pc_rows:
        item = dict(r)
        if role == "sinh_vien" and item["ma_sv"] != ma_lk:
            continue
        if role == "giang_vien" and ma_lk not in (item["ma_gv_huong_dan"], item["ma_gv_phan_bien"]):
            continue
        item["tai_lieu_chinh"] = doc_map.get(item["ma_de_tai"])
        pc_theo_hd.setdefault(item["ma_hd"], []).append(item)

    ket_qua = []
    for h in hd_rows:
        hd = dict(h)
        try:
            hd["uy_vien"] = json.loads(hd.get("uy_vien_json") or "[]")
        except json.JSONDecodeError:
            hd["uy_vien"] = []
        hd["phan_cong"] = pc_theo_hd.get(hd["ma_hd"], [])
        if role in ("sinh_vien", "giang_vien") and not hd["phan_cong"]:
            continue
        ket_qua.append(hd)
    return ket_qua


def cham_diem_bao_ve(
    pc_id: int,
    user: dict,
    diem_gvhd: float | None = None,
    diem_gvpb: float | None = None,
    diem_hoi_dong: float | None = None,
    nhan_xet_hd: str | None = None,
    chot_diem: bool = False,
    db_path: str | None = None,
) -> dict:
    """Nhập điểm theo đúng vai trò (GVHD/GVPB/Chủ tịch HĐ) và chốt kết quả bất biến [Điều 8]."""
    role = user["vai_tro"]
    ma_lk = user.get("ma_lien_ket", "")
    nguoi = user["ten_dang_nhap"]

    if role not in ("chu_tich_hd", "giang_vien"):
        raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Giảng viên phụ trách/phản biện hoặc Chủ tịch Hội đồng mới được chấm điểm.")

    ngay_xl = _now_iso()
    ngay_hom_nay = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for lan in range(30):
        conn = db._mo_ket_noi(db_path, autocommit=True)
        try:
            conn.execute("BEGIN IMMEDIATE")
            try:
                pc = conn.execute("SELECT * FROM phan_cong_bao_ve WHERE id = ?", (pc_id,)).fetchone()
                if not pc:
                    raise db.LoiNghiepVu(404, "KHONG_TIM_THAY_PHAN_CONG", f"Không tìm thấy phân công bảo vệ #{pc_id}.")
                if pc["trang_thai"] == "da_chot":
                    raise db.LoiNghiepVu(409, "DA_CHOT_DIEM", f"Kết quả bảo vệ cho {pc['ma_de_tai']} đã chốt chính thức, không thể chỉnh sửa.")

                d_hd = pc["diem_gvhd"]
                d_pb = pc["diem_gvpb"]
                d_council = pc["diem_hoi_dong"]
                nx = pc["nhan_xet_hd"]

                if role == "giang_vien":
                    if chot_diem or diem_hoi_dong is not None:
                        raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Chủ tịch Hội đồng mới được nhập điểm Hội đồng và chốt kết quả.")
                    la_gvhd = ma_lk == pc["ma_gv_huong_dan"]
                    la_gvpb = ma_lk == pc["ma_gv_phan_bien"]
                    if not la_gvhd and not la_gvpb:
                        raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Bạn không phải GVHD hay GVPB của đề tài này.")
                    if diem_gvhd is not None:
                        if not la_gvhd:
                            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Giảng viên hướng dẫn mới được nhập điểm GVHD.")
                        d_hd = round(float(diem_gvhd), 2)
                    if diem_gvpb is not None:
                        if not la_gvpb:
                            raise db.LoiNghiepVu(403, "KHONG_CO_QUYEN", "Chỉ Giảng viên phản biện mới được nhập điểm phản biện.")
                        d_pb = round(float(diem_gvpb), 2)
                    if nhan_xet_hd is not None:
                        nx = nhan_xet_hd.strip()
                else:
                    # chu_tich_hd
                    if diem_gvhd is not None:
                        d_hd = round(float(diem_gvhd), 2)
                    if diem_gvpb is not None:
                        d_pb = round(float(diem_gvpb), 2)
                    if diem_hoi_dong is not None:
                        d_council = round(float(diem_hoi_dong), 2)
                    if nhan_xet_hd is not None:
                        nx = nhan_xet_hd.strip()

                diem_tong = None
                xep_loai = ""
                if d_hd is not None and d_pb is not None and d_council is not None:
                    diem_tong, xep_loai = tinh_diem_va_xep_loai(d_hd, d_pb, d_council)

                if chot_diem:
                    if diem_tong is None:
                        raise db.LoiNghiepVu(
                            422,
                            "THIEU_DIEM_CHOT",
                            "Cần đủ cả 3 đầu điểm (GVHD, Phản biện, Hội đồng) trước khi chốt kết quả bảo vệ.",
                        )
                    tt_moi = "da_chot"
                    ngay_chot = ngay_xl
                else:
                    tt_moi = "da_cham" if (d_hd is not None or d_pb is not None or d_council is not None) else pc["trang_thai"]
                    ngay_chot = ""

                conn.execute(
                    "UPDATE phan_cong_bao_ve SET diem_gvhd = ?, diem_gvpb = ?, diem_hoi_dong = ?, "
                    "diem_tong_ket = ?, xep_loai = ?, nhan_xet_hd = ?, trang_thai = ?, ngay_chot = ? "
                    "WHERE id = ?",
                    (d_hd, d_pb, d_council, diem_tong, xep_loai, nx, tt_moi, ngay_chot, pc_id),
                )

                if chot_diem:
                    # Đồng bộ đánh dấu hoàn thành mốc M5 cho sinh viên khi đã chốt kết quả bảo vệ
                    conn.execute(
                        "INSERT INTO nop_bai (ma_sv, ma_de_tai, ma_moc, trang_thai, ngay_nop, ghi_chu) "
                        "VALUES (?, ?, 'M5', 'da_nop', ?, ?) "
                        "ON CONFLICT(ma_sv, ma_moc) DO UPDATE SET "
                        "trang_thai = CASE WHEN nop_bai.trang_thai = 'chua_nop' THEN 'da_nop' ELSE nop_bai.trang_thai END, "
                        "ngay_nop = CASE WHEN nop_bai.ngay_nop = '' THEN excluded.ngay_nop ELSE nop_bai.ngay_nop END",
                        (pc["ma_sv"], pc["ma_de_tai"], ngay_hom_nay, f"Đã bảo vệ ({diem_tong} - {xep_loai})"),
                    )

                db.ghi_nhat_ky(
                    nguoi,
                    "chot_diem_bao_ve" if chot_diem else "cham_diem_bao_ve",
                    pc["ma_de_tai"],
                    {
                        "pc_id": pc_id,
                        "ma_hd": pc["ma_hd"],
                        "diem_gvhd": d_hd,
                        "diem_gvpb": d_pb,
                        "diem_hoi_dong": d_council,
                        "diem_tong_ket": diem_tong,
                        "xep_loai": xep_loai,
                        "trang_thai": tt_moi,
                    },
                    conn=conn,
                )
                sau = dict(conn.execute("SELECT * FROM phan_cong_bao_ve WHERE id = ?", (pc_id,)).fetchone())
                conn.execute("COMMIT")
                return sau
            except Exception:
                conn.execute("ROLLBACK")
                raise
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower() and lan < 29:
                time.sleep(random.uniform(0.005, 0.03))
                continue
            raise
        finally:
            conn.close()

    raise db.LoiNghiepVu(503, "CSDL_BAN", "Cơ sở dữ liệu đang bận, vui lòng thử lại.")


def xuat_csv_hoi_dong(ma_hd: str | None = None, db_path: str | None = None) -> tuple[str, bytes]:
    """Xuất CSV bảng phân công & điểm bảo vệ hội đồng (UTF-8 BOM, chống CSV formula injection)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "ma_hd", "ten_hoi_dong", "ngay_bao_ve", "phong",
        "ma_de_tai", "ma_sv", "ho_ten_sv", "ten_de_tai",
        "ma_gv_huong_dan", "ma_gv_phan_bien",
        "diem_gvhd", "diem_gvpb", "diem_hoi_dong", "diem_tong_ket", "xep_loai", "trang_thai",
    ])
    with db.ket_noi(db_path) as conn:
        if ma_hd:
            rows = conn.execute(
                """
                SELECT hd.ma_hd, hd.ten_hoi_dong, hd.ngay_bao_ve, hd.phong,
                       pc.ma_de_tai, pc.ma_sv, dt.ho_ten_sv, dt.ten_de_tai,
                       pc.ma_gv_huong_dan, pc.ma_gv_phan_bien,
                       pc.diem_gvhd, pc.diem_gvpb, pc.diem_hoi_dong, pc.diem_tong_ket, pc.xep_loai, pc.trang_thai
                FROM phan_cong_bao_ve pc
                JOIN hoi_dong hd ON hd.ma_hd = pc.ma_hd
                JOIN de_tai dt ON dt.ma_de_tai = pc.ma_de_tai
                WHERE pc.ma_hd = ?
                ORDER BY pc.id ASC
                """,
                (ma_hd.strip().upper(),),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT hd.ma_hd, hd.ten_hoi_dong, hd.ngay_bao_ve, hd.phong,
                       pc.ma_de_tai, pc.ma_sv, dt.ho_ten_sv, dt.ten_de_tai,
                       pc.ma_gv_huong_dan, pc.ma_gv_phan_bien,
                       pc.diem_gvhd, pc.diem_gvpb, pc.diem_hoi_dong, pc.diem_tong_ket, pc.xep_loai, pc.trang_thai
                FROM phan_cong_bao_ve pc
                JOIN hoi_dong hd ON hd.ma_hd = pc.ma_hd
                JOIN de_tai dt ON dt.ma_de_tai = pc.ma_de_tai
                ORDER BY hd.ma_hd ASC, pc.id ASC
                """
            ).fetchall()

    cols = [
        "ma_hd", "ten_hoi_dong", "ngay_bao_ve", "phong",
        "ma_de_tai", "ma_sv", "ho_ten_sv", "ten_de_tai",
        "ma_gv_huong_dan", "ma_gv_phan_bien",
        "diem_gvhd", "diem_gvpb", "diem_hoi_dong", "diem_tong_ket", "xep_loai", "trang_thai",
    ]
    for r in rows:
        writer.writerow([thong_ke._an_toan_csv(r[k]) for k in cols])

    ten = f"bang_diem_hoi_dong_{ma_hd.strip().upper()}.csv" if ma_hd else "bang_diem_hoi_dong.csv"
    return ten, buf.getvalue().encode("utf-8-sig")
