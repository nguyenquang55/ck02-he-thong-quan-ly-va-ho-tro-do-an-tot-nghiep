/**
 * Header Overlays: Ctrl+K Quick Search, Notification Drawer, User Menu, Change Password & Accounts Admin.
 */
import { $, $$, actionLabel, apiFetch, esc, reminderTypeLabel, statusTag, store } from "../api.js";
import { chonTab, ROLE_LABELS } from "../rbac.js";
import { closeAllFormDrawers, paginateRows, renderPager, showToast, withLoading } from "../ui.js";

import { closeDocPreviewModal } from "./docViewer.js";

let accPage = 1;
const ACC_PAGE_SIZE = 10;
let cachedAccounts = [];

function closeAllOverlays() {
  $("#overlay-backdrop")?.classList.add("hidden");
  $("#notif-drawer")?.classList.add("hidden");
  $("#quick-search-modal")?.classList.add("hidden");
  $("#user-dropdown")?.classList.add("hidden");
  $("#password-modal")?.classList.add("hidden");
  $("#confirm-modal")?.classList.add("hidden");
  $("#citation-modal")?.classList.add("hidden");
  closeDocPreviewModal();
  closeAllFormDrawers();
}

function renderNotifDrawer() {
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  const items = [];

  const dtSource = store.deTaiAll.length ? store.deTaiAll : store.deTai;
  const dtPending = dtSource.filter(
    (d) =>
      (d.trang_thai === "cho_duyet" || (role === "giang_vien" && d.xac_nhan_gv === "cho_xac_nhan" && d.trang_thai === "da_duyet")) &&
      (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk))
  );
  for (const d of dtPending.slice(0, 8)) {
    items.push({
      tab: "dang-ky",
      sub: "duyet",
      code: d.ma_de_tai,
      title: d.trang_thai === "cho_duyet" ? `Đề tài chờ duyệt: ${d.ten_de_tai}` : `Chờ GV xác nhận HD: ${d.ten_de_tai}`,
      meta: `SV ${d.ma_sv} · GV ${d.ma_gv} · Trùng ${Number(d.diem_trung_max || 0).toFixed(2)}`,
      tag: d.trang_thai === "cho_duyet" ? d.trang_thai : d.xac_nhan_gv,
    });
  }

  if (role === "thu_ky_khoa" || role === "chu_tich_hd") {
    for (const k of store.khieuNai.filter((x) => ["moi_tiep_nhan", "dang_xu_ly"].includes(x.trang_thai)).slice(0, 8)) {
      items.push({
        tab: "khieu-nai",
        sub: "",
        code: k.ma_khieu_nai,
        title: `Khiếu nại (${k.qua_han_sla ? "QUÁ HẠN 48h" : `còn ${Number(k.con_lai_gio || 0).toFixed(1)}h`}): ${k.tieu_de}`,
        meta: `${k.nguoi_gui} · Hạn: ${k.han_phan_hoi.slice(0, 16).replace("T", " ")}`,
        tag: k.qua_han_sla ? "nop_tre" : k.trang_thai,
      });
    }
    for (const g of store.giaHan.filter((x) => x.trang_thai === "cho_duyet").slice(0, 8)) {
      items.push({
        tab: "tien-do",
        sub: "gia-han",
        code: `#${g.id}`,
        title: `Xin gia hạn ${g.ma_moc} (+${g.so_ngay_xin} ngày)`,
        meta: `SV ${g.ma_sv} · ${g.ly_do}`,
        tag: g.trang_thai,
      });
    }
  } else if (role === "giang_vien") {
    for (const n of store.nopBaiGv.filter((x) => x.danh_gia_gv === "chua_danh_gia").slice(0, 6)) {
      items.push({
        tab: "tien-do",
        sub: "nop-bai",
        code: `${n.ma_sv} · ${n.ma_moc}`,
        title: `Bài nộp chờ chấm: ${n.ten_tep || n.ten_moc || n.ma_moc}`,
        meta: `Đề tài ${n.ma_de_tai} · ${n.ho_ten_sv}`,
        tag: n.danh_gia_gv,
      });
    }
    for (const g of store.giaHan.filter((x) => x.trang_thai === "cho_duyet" && x.y_kien_gv === "chua_co_y_kien").slice(0, 6)) {
      items.push({
        tab: "tien-do",
        sub: "gia-han",
        code: `#${g.id}`,
        title: `Xin gia hạn ${g.ma_moc} chờ ý kiến GVHD (+${g.so_ngay_xin} ngày)`,
        meta: `SV ${g.ma_sv} · ${g.ly_do}`,
        tag: g.y_kien_gv,
      });
    }
  }

  if (role === "thu_ky_khoa") {
    for (const a of store.deXuat.filter((x) => x.trang_thai === "cho_xac_nhan").slice(0, 8)) {
      items.push({
        tab: "tro-ly-ai",
        sub: "agent",
        code: a.ma_xac_nhan,
        title: `Cổng Trợ lý AI: ${actionLabel(a.hanh_dong)}`,
        meta: a.mo_ta,
        tag: a.trang_thai,
      });
    }
  } else if (role === "sinh_vien") {
    for (const a of store.deXuat.filter((x) => x.trang_thai === "cho_xac_nhan" && x.nguoi_yeu_cau === maLk && ["xin_gia_han", "dang_ky_de_tai"].includes(x.hanh_dong)).slice(0, 6)) {
      items.push({
        tab: "tro-ly-ai",
        sub: "agent",
        code: a.ma_xac_nhan,
        title: `Đề xuất AI chờ xác nhận: ${actionLabel(a.hanh_dong)}`,
        meta: a.mo_ta,
        tag: a.trang_thai,
      });
    }
    for (const n of store.nhacMoc.slice(0, 8)) {
      items.push({
        tab: "tien-do",
        sub: "nhac-moc",
        code: n.ma_moc,
        title: n.noi_dung,
        meta: `${reminderTypeLabel(n.loai_nhac)} · ${n.ngay_gui}`,
        tag: "chua_nop",
      });
    }
  }

  const body = $("#notif-drawer-body");
  if (!items.length) {
    body.innerHTML = `<div class="ck-empty-state">Không có thông báo hoặc mục chờ xử lý mới.</div>`;
    return;
  }
  body.innerHTML = items
    .map(
      (it) => `
      <button type="button" class="ck-inbox__item notif-jump" data-tab="${esc(it.tab)}" data-sub="${esc(it.sub || "")}">
        <div class="ck-inbox__item-top">
          <span class="ck-mono-pill">${esc(it.code)}</span>
          ${statusTag(it.tag)}
        </div>
        <div class="ck-inbox__item-title">${esc(it.title)}</div>
        <div class="ck-inbox__item-meta">${esc(it.meta)}</div>
      </button>`
    )
    .join("");

  body.querySelectorAll(".notif-jump").forEach((btn) => {
    btn.addEventListener("click", () => {
      chonTab(btn.dataset.tab, btn.dataset.sub || null);
      closeAllOverlays();
    });
  });
}

function renderQuickSearchResults(raw) {
  const q = raw.trim().toLowerCase();
  const resEl = $("#quick-search-results");
  if (!resEl) return;

  const hits = [];
  const dtSource = store.deTaiAll.length ? store.deTaiAll : store.deTai;
  for (const d of dtSource) {
    if (
      !q ||
      d.ma_de_tai.toLowerCase().includes(q) ||
      d.ma_sv.toLowerCase().includes(q) ||
      d.ten_de_tai.toLowerCase().includes(q) ||
      d.ma_gv.toLowerCase().includes(q)
    ) {
      hits.push({ tab: "dang-ky", code: d.ma_de_tai, title: d.ten_de_tai, sub: `SV ${d.ma_sv} · GV ${d.ma_gv} · ${d.nganh}` });
    }
    if (hits.length >= 10) break;
  }

  for (const g of store.giangVien) {
    if (hits.length >= 14) break;
    if (!q || g.ma_gv.toLowerCase().includes(q) || g.ho_ten.toLowerCase().includes(q)) {
      hits.push({ tab: "dang-ky", code: g.ma_gv, title: `${g.ho_ten} (${g.nganh})`, sub: `Đang HD ${g.so_sv_hien_tai}/${g.han_muc}` });
    }
  }

  if (!hits.length) {
    resEl.innerHTML = `<div class="ck-empty-state">Không tìm thấy đề tài hoặc giảng viên khớp với "${esc(raw)}".</div>`;
    return;
  }

  resEl.innerHTML = hits
    .map(
      (h) => `
      <button type="button" class="ck-search-hit" data-tab="${esc(h.tab)}">
        <div>
          <div style="font-weight:600;font-size:13px">${esc(h.title)}</div>
          <div style="font-size:11.5px;color:#64748b">${esc(h.sub)}</div>
        </div>
        <span class="ck-mono-pill">${esc(h.code)}</span>
      </button>`
    )
    .join("");

  resEl.querySelectorAll(".ck-search-hit").forEach((btn) => {
    btn.addEventListener("click", () => {
      chonTab(btn.dataset.tab, "kho");
      closeAllOverlays();
    });
  });
}

export function resetOverlayFilters() {
  accPage = 1;
  cachedAccounts = [];
  for (const id of ["#acc-search", "#acc-role", "#quick-search-modal-input"]) {
    const el = $(id);
    if (el) el.value = "";
  }
}

function renderAccountsTable() {
  const tbody = $("#tbl-accounts tbody");
  if (!tbody) return;
  const { rows, page, maxPage, total } = paginateRows(cachedAccounts, accPage, ACC_PAGE_SIZE);
  accPage = page;
  tbody.innerHTML = rows.length
    ? rows
        .map((u) => {
          const active = u.trang_thai === "hoat_dong";
          const next = active ? "khoa" : "hoat_dong";
          const btnText = active ? "Khóa" : "Mở khóa";
          const btnCls = active ? "ck-btn--danger" : "ck-btn--success";
          const tag = active ? `<span class="ck-tag ck-tag--ok">Hoạt động</span>` : `<span class="ck-tag ck-tag--err">Đã khóa</span>`;
          const isMe = u.ten_dang_nhap === store.user?.ten_dang_nhap;
          const isAdminProtected = u.vai_tro === "admin" && store.user?.vai_tro !== "admin";
          return `<tr><td class="mono">${esc(u.ten_dang_nhap)}</td><td>${esc(u.ho_ten)}</td><td>${esc(ROLE_LABELS[u.vai_tro] || u.vai_tro)}</td><td>${tag}</td><td>${isMe || isAdminProtected ? "-" : `<button type="button" class="ck-btn ck-btn--xs ${btnCls} acc-toggle" data-user="${esc(u.ten_dang_nhap)}" data-next="${next}">${btnText}</button>`}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Không có tài khoản phù hợp bộ lọc.</td></tr>`;

  $$(".acc-toggle").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/admin/tai-khoan/${encodeURIComponent(b.dataset.user)}/trang-thai`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ trang_thai: b.dataset.next }),
        });
        showToast(`Đã cập nhật trạng thái tài khoản ${b.dataset.user}.`, "ok");
        await taiDanhSachTaiKhoan();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  renderPager("#acc-pager", {
    total,
    page,
    maxPage,
    unit: "tài khoản",
    onPageChange: (next) => {
      accPage = next;
      renderAccountsTable();
    },
  });
}

export async function taiDanhSachTaiKhoan() {
  const tbody = $("#tbl-accounts tbody");
  if (!tbody) return;
  const q = $("#acc-search")?.value.trim() || "";
  const vaiTro = $("#acc-role")?.value || "";
  const qs = new URLSearchParams({ limit: "300" });
  if (q) qs.set("q", q);
  if (vaiTro) qs.set("vai_tro", vaiTro);
  const url = `/api/admin/tai-khoan?${qs.toString()}`;
  const data = await apiFetch(url);
  cachedAccounts = data.danh_sach || [];
  renderAccountsTable();
}

export function bindOverlayEvents() {
  $("#overlay-backdrop")?.addEventListener("click", closeAllOverlays);
  $("#btn-close-drawer")?.addEventListener("click", closeAllOverlays);
  $("#pw-modal-close")?.addEventListener("click", closeAllOverlays);

  $("#btn-notifications")?.addEventListener("click", () => {
    closeAllOverlays();
    renderNotifDrawer();
    $("#overlay-backdrop").classList.remove("hidden");
    $("#notif-drawer").classList.remove("hidden");
  });

  const openSearch = () => {
    closeAllOverlays();
    $("#overlay-backdrop").classList.remove("hidden");
    $("#quick-search-modal").classList.remove("hidden");
    const inp = $("#quick-search-modal-input");
    inp.value = "";
    renderQuickSearchResults("");
    setTimeout(() => inp.focus(), 20);
  };

  $("#btn-open-search")?.addEventListener("click", openSearch);
  $("#quick-search-modal-input")?.addEventListener("input", (e) => renderQuickSearchResults(e.target.value));

  $("#btn-open-pw")?.addEventListener("click", () => {
    closeAllOverlays();
    $("#overlay-backdrop").classList.remove("hidden");
    $("#password-modal").classList.remove("hidden");
    $("#pw-old").value = "";
    $("#pw-new").value = "";
  });

  $("#form-change-pw")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-submit-pw"), "Đang lưu...", async () => {
      try {
        await apiFetch("/api/auth/change-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mat_khau_cu: $("#pw-old").value, mat_khau_moi: $("#pw-new").value }),
        });
        closeAllOverlays();
        showToast("Đã đổi mật khẩu thành công.", "ok");
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#btn-open-accounts")?.addEventListener("click", async () => {
    closeAllOverlays();
    if (store.user?.vai_tro === "admin") {
      chonTab("admin", "tai-khoan-admin");
    } else {
      chonTab("quan-tri", "tai-khoan");
      await taiDanhSachTaiKhoan();
    }
  });
  $("#btn-acc-refresh")?.addEventListener("click", () => { accPage = 1; taiDanhSachTaiKhoan(); });
  $("#acc-role")?.addEventListener("change", () => { accPage = 1; taiDanhSachTaiKhoan(); });
  let tAcc = null;
  $("#acc-search")?.addEventListener("input", () => {
    clearTimeout(tAcc);
    tAcc = setTimeout(() => { accPage = 1; taiDanhSachTaiKhoan(); }, 250);
  });

  window.addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k" && store.user) {
      ev.preventDefault();
      openSearch();
    } else if (ev.key === "Escape") {
      closeAllOverlays();
    }
  });

  $("#user-menu-btn")?.addEventListener("click", (ev) => {
    ev.stopPropagation();
    $("#user-dropdown").classList.toggle("hidden");
  });
  document.addEventListener("click", (ev) => {
    if (!ev.target.closest(".ck-user-wrap")) {
      $("#user-dropdown")?.classList.add("hidden");
    }
  });
}
