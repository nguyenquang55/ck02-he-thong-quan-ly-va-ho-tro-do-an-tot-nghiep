/**
 * F05: DORA-inspired 3-tier KPI Cards, Charts & Progress Tables.
 */
import { $, $$, apiFetch, esc } from "../api.js";
import { ICONS } from "../icons.js";

let currentChart = "giang_vien";

export async function taiThongKe() {
  const data = await apiFetch("/api/thong-ke/tong-quan");
  const tq = data.tong_quan;

  const cards = [
    {
      icon: ICONS.users(17),
      iconCls: "ck-kpi-icon--crimson",
      title: "Hạn mức GVHD",
      code: "F01 · QUOTA",
      tier: tq.giang_vien_da_day > 0 ? `${tq.giang_vien_da_day} GV đầy` : "Còn chỗ",
      tierCls: tq.giang_vien_da_day > 0 ? "ck-kpi-tier--info" : "ck-kpi-tier--ok",
      value: `${tq.tong_giang_vien}`,
      unit: "giảng viên",
      foot: "Khóa nguyên tử SQLite",
      ref: "[Điều 2]",
    },
    {
      icon: ICONS.book(17),
      iconCls: "ck-kpi-icon--blue",
      title: "Đề tài hoạt động",
      code: "F01 · TOPICS",
      tier: `${tq.de_tai_cho_duyet} chờ duyệt`,
      tierCls: tq.de_tai_cho_duyet > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.de_tai_hoat_dong}`,
      unit: `/ ${tq.tong_de_tai_kho} kho`,
      foot: "Chống trùng TF-IDF ≥ 0.72",
      ref: "[Điều 3]",
    },
    {
      icon: ICONS.check(17),
      iconCls: "ck-kpi-icon--green",
      title: "Hoàn thành mốc M1–M5",
      code: "F04 · PROGRESS",
      tier: `${tq.luot_nop_tre} nộp trễ`,
      tierCls: tq.luot_nop_tre > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.ty_le_hoan_thanh_moc_pct}%`,
      unit: "đã nộp",
      foot: "Tính trung thực từ SQLite",
      ref: "[Điều 5]",
    },
    {
      icon: ICONS.alert(17),
      iconCls: "ck-kpi-icon--amber",
      title: "Hàng đợi chờ xử lý",
      code: "F04/F06 · GATE",
      tier: tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan > 0 ? "Cần xác nhận" : "Thông thoáng",
      tierCls: tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan}`,
      unit: `(${tq.gia_han_cho_duyet} GH · ${tq.de_xuat_ai_cho_xac_nhan} AI)`,
      foot: "Cổng xác nhận con người",
      ref: "[M8 Gate]",
    },
  ];

  $("#kpi-cards").innerHTML = cards
    .map(
      (c) => `
      <div class="ck-kpi-card">
        <div class="ck-kpi-head">
          <div class="ck-kpi-head__left">
            <span class="ck-kpi-icon ${c.iconCls}">${c.icon}</span>
            <div>
              <div class="ck-kpi-title">${esc(c.title)}</div>
              <div class="ck-kpi-code">${esc(c.code)}</div>
            </div>
          </div>
          <span class="ck-kpi-tier ${c.tierCls}">${esc(c.tier)}</span>
        </div>
        <div class="ck-kpi-metric">
          <span class="ck-kpi-value">${esc(c.value)}</span>
          <span class="ck-kpi-unit">${esc(c.unit)}</span>
        </div>
        <div class="ck-kpi-foot">
          <span>${esc(c.foot)}</span>
          <span class="mono">${esc(c.ref)}</span>
        </div>
      </div>`
    )
    .join("");

  $("#tbl-nganh tbody").innerHTML = data.theo_nganh
    .map(
      (r) =>
        `<tr><td><b>${esc(r.nganh)}</b></td><td>${r.so_de_tai_hoat_dong}</td><td>${r.da_nop}</td><td>${r.nop_tre}</td><td>${r.chua_nop}</td><td><b>${r.ty_le_hoan_thanh_pct}%</b></td></tr>`
    )
    .join("");

  $("#tbl-moc tbody").innerHTML = data.theo_moc
    .map(
      (r) =>
        `<tr><td><span class="ck-mono-pill">${esc(r.ma_moc)}</span> ${esc(r.ten_moc)}</td><td class="mono">${esc(r.han_nop)}</td><td>${r.da_nop}</td><td>${r.nop_tre}</td><td>${r.chua_nop}</td><td><b>${r.ty_le_da_nop_pct}%</b></td></tr>`
    )
    .join("");

  $("#chart-img").src = `/api/thong-ke/bieu-do/${currentChart}?t=${Date.now()}`;
}

export function bindDashboardEvents() {
  $$(".chart-btn").forEach((b) => {
    b.addEventListener("click", () => {
      currentChart = b.dataset.chart;
      $$(".chart-btn").forEach((x) => x.classList.remove("ck-btn--primary"));
      b.classList.add("ck-btn--primary");
      $("#chart-img").src = `/api/thong-ke/bieu-do/${currentChart}?t=${Date.now()}`;
    });
  });
  $("#btn-refresh-stats")?.addEventListener("click", taiThongKe);
}
