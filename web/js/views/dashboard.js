/**
 * Thesis Management Dashboard View: 3-tier KPI Cards, Charts & CSV Export.
 */
import { $, $$, apiFetch, apiFetchBlob, esc } from "../api.js";
import { ICONS } from "../icons.js";
import { showToast, withLoading } from "../ui.js";

let currentChart = "giang_vien";
let lastChartObjectUrl = "";

async function taiAnhBieuDo() {
  const img = $("#chart-img");
  if (!img) return;
  const dot = $("#filter-dot-tk")?.value || "";
  const qs = new URLSearchParams({ t: String(Date.now()) });
  if (dot) qs.set("dot", dot);
  try {
    const blob = await apiFetchBlob(`/api/thong-ke/bieu-do/${encodeURIComponent(currentChart)}?${qs.toString()}`);
    if (lastChartObjectUrl) URL.revokeObjectURL(lastChartObjectUrl);
    lastChartObjectUrl = URL.createObjectURL(blob);
    img.src = lastChartObjectUrl;
  } catch {
    // Ignore transient chart load error if logged out
  }
}

export function resetDashboardView() {
  currentChart = "giang_vien";
  if (lastChartObjectUrl) {
    URL.revokeObjectURL(lastChartObjectUrl);
    lastChartObjectUrl = "";
  }
  const img = $("#chart-img");
  if (img) img.removeAttribute("src");
  const dotSel = $("#filter-dot-tk");
  if (dotSel) dotSel.value = "";
  $$(".chart-btn").forEach((b) => b.classList.toggle("ck-btn--primary", b.dataset.chart === "giang_vien"));
}

export async function taiThongKe() {
  const dot = $("#filter-dot-tk")?.value || "";
  const url = dot ? `/api/thong-ke/tong-quan?dot=${encodeURIComponent(dot)}` : "/api/thong-ke/tong-quan";
  const data = await apiFetch(url);
  const tq = data.tong_quan;

  const cards = [
    {
      icon: ICONS.users(17),
      iconCls: "ck-kpi-icon--crimson",
      title: "Hạn mức GVHD",
      code: "HẠN MỨC",
      tier: tq.giang_vien_da_day > 0 ? `${tq.giang_vien_da_day} GV đầy` : "Còn chỗ",
      tierCls: tq.giang_vien_da_day > 0 ? "ck-kpi-tier--info" : "ck-kpi-tier--ok",
      value: `${tq.tong_giang_vien}`,
      unit: "giảng viên",
      foot: "Khóa giao dịch nguyên tử",
      ref: "[Điều 3]",
    },
    {
      icon: ICONS.book(17),
      iconCls: "ck-kpi-icon--blue",
      title: "Đề tài hoạt động",
      code: "ĐỀ TÀI",
      tier: `${tq.de_tai_cho_duyet} chờ duyệt`,
      tierCls: tq.de_tai_cho_duyet > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.de_tai_hoat_dong}`,
      unit: `/ ${tq.tong_de_tai_kho} kho`,
      foot: "Chống trùng TF-IDF ≥ 0.72",
      ref: "[Điều 2]",
    },
    {
      icon: ICONS.check(17),
      iconCls: "ck-kpi-icon--green",
      title: "Hoàn thành mốc M1–M5",
      code: "TIẾN ĐỘ",
      tier: `${tq.luot_nop_tre} nộp trễ`,
      tierCls: tq.luot_nop_tre > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.ty_le_hoan_thanh_moc_pct}%`,
      unit: "đã nộp",
      foot: "Tính trung thực từ CSDL",
      ref: "[Điều 4]",
    },
    {
      icon: ICONS.alert(17),
      iconCls: "ck-kpi-icon--amber",
      title: "Hàng đợi chờ xử lý",
      code: "CHỜ XỬ LÝ",
      tier: tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan > 0 ? "Cần xác nhận" : "Thông thoáng",
      tierCls: tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan > 0 ? "ck-kpi-tier--warn" : "ck-kpi-tier--ok",
      value: `${tq.gia_han_cho_duyet + tq.de_xuat_ai_cho_xac_nhan}`,
      unit: `(${tq.gia_han_cho_duyet} GH · ${tq.de_xuat_ai_cho_xac_nhan} AI)`,
      foot: "Cổng xác nhận con người",
      ref: "Cổng xác nhận",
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

  await taiAnhBieuDo();
}

export function bindDashboardEvents() {
  $$(".chart-btn").forEach((b) => {
    b.addEventListener("click", () => {
      currentChart = b.dataset.chart;
      $$(".chart-btn").forEach((x) => x.classList.remove("ck-btn--primary"));
      b.classList.add("ck-btn--primary");
      taiAnhBieuDo();
    });
  });

  $("#filter-dot-tk")?.addEventListener("change", () => taiThongKe());

  $("#btn-refresh-stats")?.addEventListener("click", async (ev) => {
    await withLoading(ev.currentTarget, "Đang tải...", async () => {
      await taiThongKe();
      showToast("Đã cập nhật số liệu thống kê mới nhất.", "ok");
    });
  });

  $("#btn-export-csv")?.addEventListener("click", async (ev) => {
    const loai = $("#csv-type-select")?.value || "giang_vien";
    const dot = $("#filter-dot-tk")?.value || "";
    const qs = new URLSearchParams({ loai });
    if (dot) qs.set("dot", dot);
    await withLoading(ev.currentTarget, "Đang xuất...", async () => {
      try {
        const blob = await apiFetchBlob(`/api/thong-ke/xuat-csv?${qs.toString()}`);
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `bao_cao_${loai}${dot ? `_${dot}` : ""}.csv`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        const csvNames = { giang_vien: "Giảng viên", nganh: "Theo Ngành", moc: "Theo Mốc", de_tai: "Danh sách Đề tài" };
        showToast(`Đã tải xuống báo cáo CSV (${csvNames[loai] || loai}${dot ? ` · Đợt ${dot}` : ""}).`, "ok");
      } catch (e) {
        showToast(e.message || "Không thể xuất báo cáo CSV.", "err");
      }
    });
  });
}
