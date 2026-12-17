/**
 * Thesis Management System — Entry Script (Enterprise Shell + 4-Role Adaptive Home + Sub-tabs + Form Drawers).
 */
import { $, $$, apiFetch, esc, showBox, store } from "./js/api.js";
import { ICONS } from "./js/icons.js";
import { initLoginCanvas } from "./js/loginCanvas.js";
import { apDungPhanQuyen, chonSubTab, chonTab } from "./js/rbac.js";
import { closeAllFormDrawers, openFormDrawer } from "./js/ui.js";
import { bindDashboardEvents, taiThongKe } from "./js/views/dashboard.js";
import { bindDefenseEvents, taiHoiDong } from "./js/views/defense.js";
import { bindDocxRagEvents, taiBaoCaoMau } from "./js/views/docxRag.js";
import {
  bindExtensionAgentEvents,
  taiAgentDeXuat,
  taiNhacMocVaGiaHan,
  taiNhatKy,
} from "./js/views/extensionsAgent.js";
import { taiTrangChuTheoVaiTro } from "./js/views/home.js";
import { bindOperationEvents, taiVanHanhVaNganHang } from "./js/views/operations.js";
import { bindOverlayEvents, taiDanhSachTaiKhoan } from "./js/views/overlays.js";
import { bindTopicEvents, taiDeTai, taiGiangVien } from "./js/views/topics.js";

function ganIconShell() {
  $("#login-logo-holder").innerHTML = ICONS.cap(22);
  $("#header-logo-badge").innerHTML = ICONS.cap(19);
  $("#btn-toggle-sider").innerHTML = ICONS.panel(17);
  $("#bc-home-icon").innerHTML = ICONS.home(13);
  $("#header-search-icon").innerHTML = ICONS.search(15);
  $("#modal-search-icon").innerHTML = ICONS.search(16);
  $("#header-bell-icon").innerHTML = ICONS.bell(17);
  $("#dd-logout-icon").innerHTML = ICONS.logout(15);

  $$(".ck-nav-item__icon[data-icon]").forEach((el) => {
    const fn = ICONS[el.dataset.icon];
    if (fn) el.innerHTML = fn(17);
  });
}

function hienThiManHinhDangNhap(thongBao = "") {
  store.user = null;
  closeAllFormDrawers();
  $("#auth-view").classList.remove("hidden");
  $("#app-shell").classList.add("hidden");
  $("#user-dropdown")?.classList.add("hidden");
  $("#chart-img")?.removeAttribute("src");
  if (thongBao) {
    showBox($("#login-error"), esc(thongBao), "ck-result-err");
  } else {
    $("#login-error").classList.add("hidden");
  }
  redrawCanvas?.();
}

store.onSessionExpired = hienThiManHinhDangNhap;

async function taiSucKhoe() {
  const apiDot = $("#health-api-dot");
  const apiPill = $("#health-api-pill");
  const llmDot = $("#health-llm-dot");
  const llmPill = $("#health-llm-pill");
  try {
    const data = await apiFetch("/api/suc-khoe");
    apiDot.className = "ck-live-dot ck-live-dot--up";
    apiPill.className = "ck-health-pill ck-health-pill--up";
    apiPill.textContent = "UP";
    const isOllama = data.llm === "ollama";
    llmDot.className = `ck-live-dot ${isOllama ? "ck-live-dot--up" : "ck-live-dot--warn"}`;
    llmPill.className = `ck-health-pill ${isOllama ? "ck-health-pill--up" : "ck-health-pill--warn"}`;
    const shortModel = (data.mo_hinh_sinh || "OLLAMA").split(":")[0].slice(0, 12);
    llmPill.textContent = isOllama ? shortModel : "OFFLINE";
    llmPill.title = isOllama
      ? `Sinh: ${data.mo_hinh_sinh || "?"} | Nhúng: ${data.co_nhung ? data.mo_hinh_nhung : "BM25/TF-IDF cục bộ"}`
      : "Chế độ offline an toàn";
  } catch {
    apiDot.className = "ck-live-dot ck-live-dot--down";
    apiPill.className = "ck-health-pill ck-health-pill--down";
    apiPill.textContent = "DOWN";
    llmDot.className = "ck-live-dot ck-live-dot--down";
    llmPill.className = "ck-health-pill ck-health-pill--down";
    llmPill.textContent = "ERR";
  }
}

async function taiDuLieuSauDangNhap() {
  if (!store.user) return;
  const r = store.user.vai_tro;
  const jobs = [
    taiGiangVien(),
    taiDeTai(taiDuLieuSauDangNhap),
    taiNhacMocVaGiaHan(taiDuLieuSauDangNhap),
    taiHoiDong(taiDuLieuSauDangNhap),
    taiVanHanhVaNganHang(taiDuLieuSauDangNhap),
  ];
  if (r === "thu_ky_khoa" || r === "chu_tich_hd") jobs.push(taiThongKe(), taiNhatKy());
  if (r === "thu_ky_khoa") jobs.push(taiDanhSachTaiKhoan());
  if (r !== "chu_tich_hd") jobs.push(taiBaoCaoMau());
  if (r === "sinh_vien" || r === "giang_vien" || r === "thu_ky_khoa") jobs.push(taiAgentDeXuat(taiDuLieuSauDangNhap));
  await Promise.all(jobs);
  await taiTrangChuTheoVaiTro();
}

// Sidebar & Sub-tab navigation
$$(".ck-nav-item").forEach((btn) => {
  btn.addEventListener("click", () => chonTab(btn.dataset.tab));
});

$$(".ck-subtab").forEach((btn) => {
  btn.addEventListener("click", () => {
    const sec = btn.closest(".ck-panel-view");
    if (!sec) return;
    chonSubTab(sec.id.replace(/^tab-/, ""), btn.dataset.sub);
  });
});

// Slide-over Form Drawer triggers
$$("[data-open-drawer]").forEach((btn) => {
  btn.addEventListener("click", () => openFormDrawer(btn.dataset.openDrawer));
});
$$("[data-close-drawer]").forEach((btn) => {
  btn.addEventListener("click", closeAllFormDrawers);
});

$("#btn-toggle-sider")?.addEventListener("click", () => {
  const sider = $("#app-sider");
  if (window.innerWidth <= 992) {
    sider.classList.toggle("is-mobile-open");
  } else {
    sider.classList.toggle("is-collapsed");
  }
});

// Login & Logout
$("#form-login").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("#login-error").classList.add("hidden");
  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ten_dang_nhap: $("#login-user").value.trim(),
        mat_khau: $("#login-pass").value,
      }),
    });
    apDungPhanQuyen(data.nguoi_dung);
    await taiDuLieuSauDangNhap();
  } catch (e) {
    showBox($("#login-error"), `<b>Đăng nhập thất bại:</b> ${esc(e.message)}`, "ck-result-err");
  }
});

$$(".demo-login-btn").forEach((b) => {
  b.addEventListener("click", () => {
    $("#login-user").value = b.dataset.user;
    $("#login-pass").value = b.dataset.pass;
    $("#form-login").dispatchEvent(new Event("submit"));
  });
});

$("#btn-logout").addEventListener("click", async () => {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } catch {
    // Ignore client cleanup network errors
  }
  hienThiManHinhDangNhap();
});

ganIconShell();
const redrawCanvas = initLoginCanvas();
bindDashboardEvents();
bindTopicEvents(taiDuLieuSauDangNhap);
bindDocxRagEvents(taiDuLieuSauDangNhap);
bindExtensionAgentEvents(taiDuLieuSauDangNhap);
bindDefenseEvents(taiDuLieuSauDangNhap);
bindOperationEvents(taiDuLieuSauDangNhap);
bindOverlayEvents();

(async () => {
  await taiSucKhoe();
  try {
    const me = await apiFetch("/api/auth/me");
    apDungPhanQuyen(me);
    await taiDuLieuSauDangNhap();
  } catch {
    hienThiManHinhDangNhap();
  }
})();
