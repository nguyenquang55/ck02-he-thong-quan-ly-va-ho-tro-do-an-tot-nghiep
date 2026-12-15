/**
 * Shared HTTP client, state store, escaping, and semantic status badges.
 */
export const $ = (sel) => document.querySelector(sel);
export const $$ = (sel) => Array.from(document.querySelectorAll(sel));

export const store = {
  user: null,
  activeTab: "tong-quan",
  deTai: [],
  giangVien: [],
  giaHan: [],
  deXuat: [],
  nhacMoc: [],
  selectedDeTaiMa: null,
  selectedGiaHanId: null,
  selectedDeXuatMa: null,
  onSessionExpired: null,
};

export function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export function showBox(el, html, kind = "") {
  if (!el) return;
  el.classList.remove("hidden", "ck-result-ok", "ck-result-warn", "ck-result-err");
  if (kind) el.classList.add(kind);
  el.innerHTML = html;
}

export function statusTag(tt) {
  const map = {
    da_duyet: ["Đã duyệt", "ck-tag--ok"],
    da_thuc_thi: ["Đã thực thi", "ck-tag--ok"],
    da_nop: ["Đã nộp", "ck-tag--ok"],
    hoan_tat_doc: ["Hoàn tất đọc", "ck-tag--info"],
    cho_duyet: ["Chờ duyệt", "ck-tag--warn"],
    cho_xac_nhan: ["Chờ xác nhận", "ck-tag--warn"],
    chua_nop: ["Chưa nộp", "ck-tag--warn"],
    nop_tre: ["Nộp trễ", "ck-tag--err"],
    tu_choi: ["Từ chối", "ck-tag--err"],
    tu_choi_an_toan: ["Đã chặn", "ck-tag--err"],
    da_huy: ["Đã hủy", "ck-tag--err"],
  };
  const [label, cls] = map[tt] || [tt, "ck-tag--info"];
  return `<span class="ck-tag ${cls}">${esc(label)}</span>`;
}

export async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: { ...(options.headers || {}) },
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    if (res.status === 401 && !url.startsWith("/api/auth/login") && !url.startsWith("/api/auth/me")) {
      store.onSessionExpired?.("Phiên đăng nhập đã hết hạn hoặc bị thu hồi. Vui lòng đăng nhập lại.");
    }
    const msg = data?.thong_bao || data?.detail || `Lỗi HTTP ${res.status}`;
    const err = new Error(msg);
    err.status = res.status;
    err.payload = data;
    throw err;
  }
  return data;
}
