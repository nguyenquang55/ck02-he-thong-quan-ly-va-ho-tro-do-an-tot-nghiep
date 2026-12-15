/**
 * Header Overlays: Ctrl+K Quick Search Modal, Notification Drawer & User Profile Menu.
 */
import { $, esc, statusTag, store } from "../api.js";
import { chonTab } from "../rbac.js";

function closeAllOverlays() {
  $("#overlay-backdrop")?.classList.add("hidden");
  $("#notif-drawer")?.classList.add("hidden");
  $("#quick-search-modal")?.classList.add("hidden");
  $("#user-dropdown")?.classList.add("hidden");
}

function renderNotifDrawer() {
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  const items = [];

  const dtPending = store.deTai.filter(
    (d) => d.trang_thai === "cho_duyet" && (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk))
  );
  for (const d of dtPending.slice(0, 8)) {
    items.push({
      tab: "dang-ky",
      code: d.ma_de_tai,
      title: `Đề tài chờ duyệt: ${d.ten_de_tai}`,
      meta: `SV ${d.ma_sv} · GV ${d.ma_gv} · Trùng ${Number(d.diem_trung_max || 0).toFixed(2)}`,
      tag: d.trang_thai,
    });
  }

  if (role === "thu_ky_khoa") {
    for (const g of store.giaHan.filter((x) => x.trang_thai === "cho_duyet").slice(0, 8)) {
      items.push({
        tab: "nhac-moc",
        code: `#${g.id}`,
        title: `Xin gia hạn ${g.ma_moc} (+${g.so_ngay_xin} ngày)`,
        meta: `SV ${g.ma_sv} · ${g.ly_do}`,
        tag: g.trang_thai,
      });
    }
    for (const a of store.deXuat.filter((x) => x.trang_thai === "cho_xac_nhan").slice(0, 8)) {
      items.push({
        tab: "agent",
        code: a.ma_xac_nhan,
        title: `Cổng Trợ lý AI: ${a.hanh_dong}`,
        meta: a.mo_ta,
        tag: a.trang_thai,
      });
    }
  } else if (role === "sinh_vien") {
    for (const n of store.nhacMoc.slice(0, 8)) {
      items.push({
        tab: "nhac-moc",
        code: n.ma_moc,
        title: n.noi_dung,
        meta: `${n.loai_nhac} · ${n.ngay_gui}`,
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
      <button type="button" class="ck-inbox__item notif-jump" data-tab="${esc(it.tab)}">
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
      chonTab(btn.dataset.tab);
      closeAllOverlays();
    });
  });
}

function renderQuickSearchResults(raw) {
  const q = raw.trim().toLowerCase();
  const resEl = $("#quick-search-results");
  if (!resEl) return;

  const hits = [];
  for (const d of store.deTai) {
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
      chonTab(btn.dataset.tab);
      closeAllOverlays();
    });
  });
}

export function bindOverlayEvents() {
  $("#overlay-backdrop")?.addEventListener("click", closeAllOverlays);
  $("#btn-close-drawer")?.addEventListener("click", closeAllOverlays);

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
