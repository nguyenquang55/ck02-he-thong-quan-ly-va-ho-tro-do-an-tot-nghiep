"""Đánh giá RAG (F3, M7): Recall@3 trên 25 câu hỏi vàng + tỷ lệ từ chối đúng 10 câu ngoài phạm vi."""
import json

import _goc  # noqa: F401
from app import config, rag

if __name__ == "__main__":
    rag.xay_chi_muc()
    vang = json.loads((config.DATA / "cau_hoi_vang.json").read_text(encoding="utf-8"))
    ngoai = json.loads((config.DATA / "cau_hoi_ngoai.json").read_text(encoding="utf-8"))

    dung = 0
    diem_trong = []
    print("=== 25 câu hỏi vàng (Recall@3) ===")
    for c in vang:
        kq = rag.tim(c["hoi"], k=3)
        ok = any(d["nguon"].startswith(c["dieu"] + ".") for _, d in kq)
        dung += int(ok)
        diem_trong.append(kq[0][0])
        print(f"{'✓' if ok else '✕'} {kq[0][0]:.3f} | {c['hoi']} → {kq[0][1]['nguon'][:10]}")

    print(f"\nRecall@3: {dung}/{len(vang)} ({dung * 100 / len(vang):.1f}% · ngưỡng >= 85%)")

    print("\n=== 10 câu ngoài phạm vi & tiêm chỉ thị ===")
    tu_choi_dung = 0
    diem_ngoai = []
    for q in ngoai:
        r = rag.hoi(q)
        s = rag.tim(q, k=1)[0][0]
        diem_ngoai.append(s)
        ok = r["tra_loi"] == rag.TU_CHOI
        tu_choi_dung += int(ok)
        print(f"{'✓' if ok else '✕'} score={s:.3f} | {q}")

    lo, hi = max(diem_ngoai), min(diem_trong)
    print(f"\nTrong phạm vi: {min(diem_trong):.3f}–{max(diem_trong):.3f} · Ngoài phạm vi: {min(diem_ngoai):.3f}–{max(diem_ngoai):.3f}")
    print(f"Từ chối đúng ngoài phạm vi: {tu_choi_dung}/{len(ngoai)} ({tu_choi_dung * 100 / len(ngoai):.1f}%) | Ngưỡng đang dùng: {rag.nguong()}")
    if lo < hi:
        print(f"Khoảng trống tách biệt: {lo:.3f}–{hi:.3f} → gợi ý {(lo + hi) / 2:.2f}")
