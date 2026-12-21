/**
 * Thesis Management System — Entry Script (Enterprise Shell + 4-Role Adaptive Home + Sub-tabs + Form Drawers).
 */
import {
  $,
  $$,
  apiFetch,
  clearSessionToken,
  esc,
  getSessionToken,
  resetStore,
  setSessionToken,
  showBox,
  store,
} from "./js/api.js";
import { ICONS } from "./js/icons.js";
import { initLoginCanvas } from "./js/loginCanvas.js";
import { apDungPhanQuyen, chonSubTab, chonTab } from "./js/rbac.js";
import { closeAllFormDrawers, openFormDrawer, showToast } from "./js/ui.js";
import { bindAdminEvents, resetAdminView, taiTrangAdmin } from "./js/views/admin.js";
import { bindDashboardEvents, resetDashboardView, taiThongKe } from "./js/views/dashboard.js";
import { bindDefenseEvents, taiHoiDong } from "./js/views/defense.js";
import { bindDocViewerEvents, closeDocPreviewModal } from "./js/views/docViewer.js";
import { bindDocxRagEvents, resetDocxRagView, taiBaoCaoMau, taiLichSuRag } from "./js/views/docxRag.js";
import {
  bindExtensionAgentEvents,
  resetExtensionAgentView,
  taiAgentDeXuat,
  taiNhacMocVaGiaHan,
  taiNhatKy,
} from "./js/views/extensionsAgent.js";
import { taiTrangChuTheoVaiTro } from "./js/views/home.js";
import { bindOperationEvents, resetOperationFilters, taiVanHanhVaNganHang } from "./js/views/operations.js";
import { bindOverlayEvents, resetOverlayFilters, taiDanhSachTaiKhoan } from "./js/views/overlays.js";
import { bindTopicEvents, resetTopicFilters, taiDeTai, taiGiangVien } from "./js/views/topics.js";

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

function resetClientSessionState() {
  closeDocPreviewModal();
  resetStore();
  resetDocxRagView();
  resetExtensionAgentView();
  resetDashboardView();
  resetAdminView();
  resetTopicFilters();
  resetOperationFilters();
  resetOverlayFilters();

  for (const sel of [
    "#tbl-gv-home-dt tbody",
    "#tbl-nganh tbody",
    "#tbl-moc tbody",
    "#tbl-topic-bank tbody",
    "#tbl-de-tai tbody",
    "#tbl-gv tbody",
    "#tbl-nop-bai-gv tbody",
    "#tbl-sv-nop-bai tbody",
    "#tbl-gia-han tbody",
    "#tbl-nhac-moc tbody",
    "#tbl-ung-vien tbody",
    "#tbl-de-xuat tbody",
    "#tbl-khieu-nai tbody",
    "#tbl-dot-do-an tbody",
    "#tbl-cau-hinh-moc tbody",
    "#tbl-nhat-ky tbody",
    "#tbl-accounts tbody",
    "#hd-list-container",
    "#sv-home-hero",
    "#sv-home-timeline",
    "#sv-home-quick",
    "#gv-action-grid",
    "#kpi-cards",
    "#dt-inbox-list",
    "#dt-inbox-detail",
    "#gh-inbox-list",
    "#gh-inbox-detail",
    "#kn-inbox-list",
    "#kn-inbox-detail",
    "#notif-drawer-body",
  ]) {
    const el = $(sel);
    if (el) el.innerHTML = "";
  }
}

function hienThiManHinhDangNhap(thongBao = "") {
  clearSessionToken();
  resetClientSessionState();
  closeAllFormDrawers();
  $("#auth-view").classList.remove("hidden");
  $("#app-shell").classList.add("hidden");
  $("#user-dropdown")?.classList.add("hidden");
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
    apiPill.textContent = "Hoạt động";
    const isOllama = data.llm === "ollama";
    llmDot.className = `ck-live-dot ${isOllama ? "ck-live-dot--up" : "ck-live-dot--warn"}`;
    llmPill.className = `ck-health-pill ${isOllama ? "ck-health-pill--up" : "ck-health-pill--warn"}`;
    llmPill.textContent = isOllama ? "Trực tuyến" : "Cục bộ";
    llmPill.title = isOllama
      ? `Mô hình: ${data.mo_hinh_sinh || "?"} | Nhúng: ${data.co_nhung ? data.mo_hinh_nhung : "Tìm kiếm cục bộ"}`
      : "Chế độ cục bộ an toàn";
  } catch {
    apiDot.className = "ck-live-dot ck-live-dot--down";
    apiPill.className = "ck-health-pill ck-health-pill--down";
    apiPill.textContent = "Ngừng";
    llmDot.className = "ck-live-dot ck-live-dot--down";
    llmPill.className = "ck-health-pill ck-health-pill--down";
    llmPill.textContent = "Lỗi";
  }
}

async function taiDuLieuSauDangNhap() {
  if (!store.user) return;
  const r = store.user.vai_tro;
  const jobs = [taiGiangVien()];
  if (r === "admin") {
    jobs.push(taiTrangAdmin(taiDuLieuSauDangNhap), taiThongKe(), taiNhatKy(), taiVanHanhVaNganHang(taiDuLieuSauDangNhap));
    await Promise.all(jobs);
    return;
  }
  jobs.push(
    taiDeTai(taiDuLieuSauDangNhap),
    taiNhacMocVaGiaHan(taiDuLieuSauDangNhap),
    taiHoiDong(taiDuLieuSauDangNhap),
    taiVanHanhVaNganHang(taiDuLieuSauDangNhap),
    taiLichSuRag()
  );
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
  let data;
  try {
    data = await apiFetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ten_dang_nhap: $("#login-user").value.trim(),
        mat_khau: $("#login-pass").value,
      }),
    });
  } catch (e) {
    showBox($("#login-error"), `<b>Đăng nhập thất bại:</b> ${esc(e.message)}`, "ck-result-err");
    return;
  }
  resetClientSessionState();
  setSessionToken(data.access_token || "");
  apDungPhanQuyen(data.nguoi_dung);
  try {
    await taiDuLieuSauDangNhap();
  } catch (e) {
    console.error("Lỗi tải dữ liệu sau đăng nhập:", e);
    showToast(`Không thể tải đầy đủ dữ liệu: ${e.message || e}`, "err");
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
bindAdminEvents(taiDuLieuSauDangNhap);
bindTopicEvents(taiDuLieuSauDangNhap);
bindDocxRagEvents(taiDuLieuSauDangNhap);
bindExtensionAgentEvents(taiDuLieuSauDangNhap);
bindDefenseEvents(taiDuLieuSauDangNhap);
bindOperationEvents(taiDuLieuSauDangNhap);
bindOverlayEvents();
bindDocViewerEvents();

(async () => {
  await taiSucKhoe();
  // Chỉ tự khôi phục phiên khi CHÍNH tab này đang giữ token trong sessionStorage
  // (Mở tab mới sẽ luôn bắt đầu ở màn đăng nhập sạch, tuyệt đối không mượn/đè cookie tab khác)
  if (!getSessionToken()) {
    hienThiManHinhDangNhap();
    return;
  }
  try {
    const me = await apiFetch("/api/auth/me");
    apDungPhanQuyen(me);
    await taiDuLieuSauDangNhap();
  } catch {
    hienThiManHinhDangNhap();
  }
})();
