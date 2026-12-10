"""Đánh giá phát hiện cặp đề tài trùng ngữ nghĩa (F1): 10 cặp trùng cài sẵn + 20 cặp không trùng."""
import json
import os
import tempfile

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "eval_trung.db"))
import _goc  # noqa: E402,F401
from app import config, db, trung_lap  # noqa: E402


if __name__ == "__main__":
    k = db.ket_noi()
    db.nap_du_lieu(k)
    cap_trung = json.loads((config.DATA / "cap_trung_nhan.json").read_text(encoding="utf-8"))

    dung = 0
    diem_trung = []
    print("=== 10 cặp đề tài trùng cài sẵn ===")
    for cap in cap_trung:
        kq = trung_lap.kiem_tra_trung(
            k,
            cap["ten_trung"],
            cap["tom_tat_trung"],
            cap["tu_khoa_trung"],
            top_k=5,
            loai_tru_ma_dt={cap["ma_dt_trung"]},
        )
        top_ids = [r["ma_dt"] for r in kq["ket_qua"]]
        tim_thay_goc = cap["ma_dt_goc"] in top_ids
        vuot_nguong = kq["muc_do"] in ("canh_bao", "chan")
        ok = tim_thay_goc and vuot_nguong
        dung += int(ok)
        diem_trung.append(kq["diem_cao_nhat"])
        print(
            f"{'✓' if ok else '✕'} Cặp {cap['cap_id']:02d} | max={kq['diem_cao_nhat']:.4f} ({kq['muc_do']}) "
            f"| top1={kq['ket_qua'][0]['ma_dt']} (gốc={cap['ma_dt_goc']})"
        )

    # Kiểm tra 20 đề tài phân biệt (không trùng)
    khong_trung = k.execute(
        "SELECT ma_dt, ten_de_tai, tom_tat, tu_khoa FROM de_tai WHERE CAST(SUBSTR(ma_dt, 3) AS INTEGER) BETWEEN 20 AND 39"
    ).fetchall()
    diem_am = []
    bao_nham = 0
    for row in khong_trung:
        kq = trung_lap.kiem_tra_trung(
            k,
            row["ten_de_tai"],
            row["tom_tat"],
            row["tu_khoa"],
            top_k=3,
            loai_tru_ma_dt={row["ma_dt"]},
        )
        diem_am.append(kq["diem_cao_nhat"])
        if kq["muc_do"] == "chan":
            bao_nham += 1

    print("\n=== Tổng hợp ===")
    print(f"Chế độ: {trung_lap.nguong_hien_tai()[2]} | Ngưỡng cảnh báo/chặn: {trung_lap.nguong_hien_tai()[:2]}")
    print(f"Phát hiện cặp trùng cài sẵn: {dung}/{len(cap_trung)} (KPI >= 9/10)")
    print(f"Điểm cặp trùng: min={min(diem_trung):.4f}, max={max(diem_trung):.4f}")
    print(f"Điểm đề tài phân biệt (20 mẫu): min={min(diem_am):.4f}, max={max(diem_am):.4f} | Chặn nhầm: {bao_nham}/{len(khong_trung)}")
    k.close()
