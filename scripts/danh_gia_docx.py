"""Đánh giá kiểm tra định dạng báo cáo .docx (F2) trên 10 báo cáo mẫu trong data/bao_cao_mau/."""
import json

import _goc  # noqa: F401
from app import config, kiem_tra_docx

if __name__ == "__main__":
    nhan_ds = json.loads((config.DATA / "bao_cao_nhan.json").read_text(encoding="utf-8"))
    tong_loi_cai = 0
    phat_hien_dung = 0
    tep_chuan_dung = 0
    tong_tep_chuan = 0

    for item in nhan_ds:
        tep = config.DATA / "bao_cao_mau" / item["tep"]
        kq = kiem_tra_docx.kiem_tra_docx(tep.read_bytes(), item["tep"])
        loai_tim_duoc = {e["loai_loi"] for e in kq["loi_phat_hien"]}
        loi_cai = set(item["loi_cai_san"])

        if item["hop_le"]:
            tong_tep_chuan += 1
            tep_chuan_dung += int(kq["hop_le"])
        else:
            tong_loi_cai += len(loi_cai)
            khop = len(loi_cai & loai_tim_duoc)
            phat_hien_dung += khop
        print(
            f"{item['tep']} | kỳ vọng={sorted(loi_cai) or ['chuan']} | "
            f"phát hiện={sorted(loai_tim_duoc) or ['chuan']} | số lỗi chi tiết={kq['so_loi']}"
        )

    ty_le = (phat_hien_dung * 100.0 / tong_loi_cai) if tong_loi_cai else 0.0
    print(f"\nTổng hợp F2: phát hiện đúng {phat_hien_dung}/{tong_loi_cai} nhóm lỗi ({ty_le:.1f}% · KPI >= 90%)")
    print(f"Tệp chuẩn không báo nhầm: {tep_chuan_dung}/{tong_tep_chuan}")
