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
  nopBaiGv: [],
  hoiDong: [],
  ungVienBaoVe: [],
  dotDoAn: [],
  dotHienTai: "",
  khieuNai: [],
  nganHangDeTai: [],
  selectedDeTaiMa: null,
  selectedGiaHanId: null,
  selectedDeXuatMa: null,
  selectedKhieuNaiMa: null,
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
    da_nhan: ["GV đã nhận", "ck-tag--ok"],
    dat: ["GV: Đạt", "ck-tag--ok"],
    dong_thuan: ["GV đồng thuận", "ck-tag--ok"],
    da_chot: ["Đã chốt điểm", "ck-tag--ok"],
    dang_mo: ["Đang mở", "ck-tag--ok"],
    da_giai_quyet: ["Đã giải quyết", "ck-tag--ok"],
    mo: ["Đang mở", "ck-tag--ok"],
    hoan_tat_doc: ["Hoàn tất đọc", "ck-tag--info"],
    da_phan_cong: ["Đã phân công", "ck-tag--info"],
    da_cham: ["Đang chấm", "ck-tag--info"],
    du_kien: ["Dự kiến", "ck-tag--info"],
    da_dong: ["Đã đóng lưu trữ", "ck-tag--info"],
    luu_tru: ["Lưu trữ", "ck-tag--info"],
    da_du: ["Đã đủ suất", "ck-tag--info"],
    dong: ["Đã đóng", "ck-tag--info"],
    chua_danh_gia: ["Chưa đánh giá", "ck-tag--info"],
    chua_co_y_kien: ["Chưa có ý kiến GV", "ck-tag--info"],
    cho_duyet: ["Chờ duyệt", "ck-tag--warn"],
    cho_xac_nhan: ["Chờ xác nhận", "ck-tag--warn"],
    chua_nop: ["Chưa nộp", "ck-tag--warn"],
    moi_tiep_nhan: ["Mới tiếp nhận", "ck-tag--warn"],
    dang_xu_ly: ["Đang xử lý", "ck-tag--warn"],
    yeu_cau_sua: ["GV: Yêu cầu sửa", "ck-tag--err"],
    khong_dong_thuan: ["GV không đồng thuận", "ck-tag--err"],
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
