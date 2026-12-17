/**
 * Reusable UI Feedback Layer: Toasts, Reason Confirm Modal, Citation Viewer & Loading Button.
 */
import { $, $$, esc } from "./api.js";

export function closeAllFormDrawers() {
  $$(".ck-drawer--form").forEach((el) => el.classList.add("hidden"));
  $("#grading-modal")?.classList.add("hidden");
  const anyOtherOpen = [
    "#notif-drawer",
    "#quick-search-modal",
    "#confirm-modal",
    "#citation-modal",
    "#password-modal",
  ].some((sel) => {
    const el = $(sel);
    return el && !el.classList.contains("hidden");
  });
  if (!anyOtherOpen) {
    $("#overlay-backdrop")?.classList.add("hidden");
  }
}

export function openFormDrawer(drawerId) {
  $$(".ck-drawer--form").forEach((el) => el.classList.add("hidden"));
  $("#notif-drawer")?.classList.add("hidden");
  $("#quick-search-modal")?.classList.add("hidden");
  $("#grading-modal")?.classList.add("hidden");
  const el = $(`#${drawerId}`);
  if (!el) return;
  $("#overlay-backdrop")?.classList.remove("hidden");
  el.classList.remove("hidden");
  const firstInput = el.querySelector("input:not([readonly]):not([type='hidden']), textarea, select");
  if (firstInput) setTimeout(() => firstInput.focus(), 20);
}

export function showToast(msg, kind = "info") {
  const host = $("#toast-host");
  if (!host) return;
  const el = document.createElement("div");
  el.className = `ck-toast ck-toast--${kind}`;
  el.innerHTML = `<div class="ck-toast__msg">${esc(msg)}</div>`;
  host.appendChild(el);
  setTimeout(() => {
    el.classList.add("is-leaving");
    setTimeout(() => el.remove(), 220);
  }, 4200);
}

export async function withLoading(btn, loadingLabel, fn) {
  if (!btn) return fn();
  const prevHtml = btn.innerHTML;
  const prevDisabled = btn.disabled;
  btn.disabled = true;
  btn.innerHTML = `<span class="ck-spinner"></span><span>${esc(loadingLabel)}</span>`;
  try {
    return await fn();
  } finally {
    btn.disabled = prevDisabled;
    btn.innerHTML = prevHtml;
  }
}

export function openConfirmModal({
  title = "Xác nhận thao tác",
  message = "",
  requireReason = false,
  placeholder = "Nhập lý do hoặc ghi chú (tối thiểu 3 ký tự)...",
  confirmText = "Xác nhận",
  danger = false,
} = {}) {
  return new Promise((resolve) => {
    const modal = $("#confirm-modal");
    const backdrop = $("#overlay-backdrop");
    const titleEl = $("#confirm-modal-title");
    const msgEl = $("#confirm-modal-msg");
    const reasonWrap = $("#confirm-modal-reason-wrap");
    const reasonInp = $("#confirm-modal-reason");
    const errEl = $("#confirm-modal-err");
    const okBtn = $("#confirm-modal-ok");
    const cancelBtn = $("#confirm-modal-cancel");

    titleEl.textContent = title;
    msgEl.textContent = message;
    reasonInp.value = "";
    reasonInp.placeholder = placeholder;
    reasonWrap.classList.toggle("hidden", !requireReason);
    errEl.classList.add("hidden");
    okBtn.textContent = confirmText;
    okBtn.className = danger ? "ck-btn ck-btn--danger" : "ck-btn ck-btn--primary";

    backdrop.classList.remove("hidden");
    modal.classList.remove("hidden");
    if (requireReason) setTimeout(() => reasonInp.focus(), 20);

    const cleanup = (result) => {
      modal.classList.add("hidden");
      backdrop.classList.add("hidden");
      okBtn.removeEventListener("click", onOk);
      cancelBtn.removeEventListener("click", onCancel);
      backdrop.removeEventListener("click", onCancel);
      resolve(result);
    };

    const onOk = () => {
      const reason = reasonInp.value.trim();
      if (requireReason && reason.length < 3) {
        errEl.textContent = "Vui lòng nhập lý do tối thiểu 3 ký tự.";
        errEl.classList.remove("hidden");
        return;
      }
      cleanup({ ok: true, reason });
    };

    const onCancel = () => cleanup({ ok: false, reason: "" });

    okBtn.addEventListener("click", onOk);
    cancelBtn.addEventListener("click", onCancel);
    backdrop.addEventListener("click", onCancel);
  });
}

export function openCitationModal(title, content) {
  const modal = $("#citation-modal");
  const backdrop = $("#overlay-backdrop");
  $("#citation-modal-title").textContent = title;
  $("#citation-modal-body").textContent = content;
  backdrop.classList.remove("hidden");
  modal.classList.remove("hidden");

  const close = () => {
    modal.classList.add("hidden");
    backdrop.classList.add("hidden");
    $("#citation-modal-close")?.removeEventListener("click", close);
    backdrop.removeEventListener("click", close);
  };
  $("#citation-modal-close")?.addEventListener("click", close);
  backdrop.addEventListener("click", close);
}

/**
 * Cắt trang dữ liệu an toàn theo trang hiện tại.
 * @param {Array} items
 * @param {number} page
 * @param {number} pageSize
 */
export function paginateRows(items, page, pageSize) {
  const list = Array.isArray(items) ? items : [];
  const size = Math.max(1, Number(pageSize) || 10);
  const total = list.length;
  const maxPage = Math.max(1, Math.ceil(total / size));
  const safePage = Math.min(Math.max(1, Number(page) || 1), maxPage);
  const start = (safePage - 1) * size;
  return {
    rows: list.slice(start, start + size),
    page: safePage,
    maxPage,
    total,
  };
}

/**
 * Dựng thanh phân trang chuẩn (dùng chung cho mọi bảng).
 */
export function renderPager(target, { total = 0, page = 1, maxPage = 1, unit = "bản ghi", onPageChange } = {}) {
  const el = typeof target === "string" ? $(target) : target;
  if (!el) return;
  const safeMax = Math.max(1, Number(maxPage) || 1);
  const safePage = Math.min(Math.max(1, Number(page) || 1), safeMax);
  el.innerHTML = `
    <span>Tổng <b>${total}</b> ${esc(unit)} · Trang <b>${safePage}/${safeMax}</b></span>
    <div class="ck-btn-row">
      <button type="button" class="ck-btn ck-btn--xs pager-prev" ${safePage <= 1 ? "disabled" : ""}>Trang trước</button>
      <button type="button" class="ck-btn ck-btn--xs pager-next" ${safePage >= safeMax ? "disabled" : ""}>Trang sau</button>
    </div>`;
  el.querySelector(".pager-prev")?.addEventListener("click", () => {
    if (safePage > 1 && onPageChange) onPageChange(safePage - 1);
  });
  el.querySelector(".pager-next")?.addEventListener("click", () => {
    if (safePage < safeMax && onPageChange) onPageChange(safePage + 1);
  });
}
