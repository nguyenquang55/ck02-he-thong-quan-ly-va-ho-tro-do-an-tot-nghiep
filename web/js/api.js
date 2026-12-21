/**
 * Shared HTTP client, state store, escaping, and semantic status badges.
 */
export const $ = (sel) => document.querySelector(sel);
export const $$ = (sel) => Array.from(document.querySelectorAll(sel));

const TAB_TOKEN_KEY = "ck_tab_session_token";

export function getSessionToken() {
  try {
    return window.sessionStorage.getItem(TAB_TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function setSessionToken(token) {
  try {
    if (token) window.sessionStorage.setItem(TAB_TOKEN_KEY, token);
    else window.sessionStorage.removeItem(TAB_TOKEN_KEY);
  } catch {
    // Ignore storage quota / private mode restrictions
  }
}

export function clearSessionToken() {
  setSessionToken("");
}

export const store = {
  user: null,
  activeTab: "tong-quan",
  deTai: [],
  deTaiAll: [],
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
  adminStats: null,
  adminAccounts: [],
  adminSessions: [],
  selectedDeTaiMa: null,
  selectedGiaHanId: null,
  selectedDeXuatMa: null,
  selectedKhieuNaiMa: null,
  onSessionExpired: null,
};

export function resetStore() {
  store.user = null;
  store.activeTab = "tong-quan";
  store.deTai = [];
  store.deTaiAll = [];
  store.giangVien = [];
  store.giaHan = [];
  store.deXuat = [];
  store.nhacMoc = [];
  store.nopBaiGv = [];
  store.hoiDong = [];
  store.ungVienBaoVe = [];
  store.dotDoAn = [];
  store.dotHienTai = "";
  store.khieuNai = [];
  store.nganHangDeTai = [];
  store.adminStats = null;
  store.adminAccounts = [];
  store.adminSessions = [];
  store.selectedDeTaiMa = null;
  store.selectedGiaHanId = null;
  store.selectedDeXuatMa = null;
  store.selectedKhieuNaiMa = null;
}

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

const STATUS_MAP = {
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
  hoat_dong: ["Hoạt động", "ck-tag--ok"],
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
  khoa: ["Đã khóa", "ck-tag--err"],
};

const DOCX_ERROR_LABELS = {
  kho_giay: "Khổ giấy",
  le_trang: "Lề trang",
  phong_chu: "Phông chữ",
  co_chu: "Cỡ chữ",
  gian_dong: "Giãn dòng",
  thieu_muc: "Thiếu mục bắt buộc",
  khong_co_trich_dan: "Thiếu trích dẫn",
  trich_dan_thieu_nguon: "Trích dẫn thiếu nguồn",
};

const REMINDER_TYPE_LABELS = {
  sap_den_han: "Sắp đến hạn",
  nop_tre: "Quá hạn / Nộp trễ",
  qua_han: "Quá hạn",
};

const APPEAL_TYPE_LABELS = {
  trung_de_tai: "Cảnh báo / Chặn trùng đề tài",
  gia_han: "Đơn xin gia hạn",
  danh_gia_moc: "Đánh giá mốc tiến độ",
  hoi_dong: "Phân công / Hội đồng bảo vệ",
  khac: "Nội dung học vụ khác",
};

const ACTION_LABELS = {
  xin_gia_han: "Xin gia hạn mốc nộp",
  chay_nhac_moc: "Quét nhắc mốc tự động",
  dang_ky_de_tai: "Đăng ký đề tài",
  tra_cuu_quy_dinh: "Tra cứu quy chế",
  xem_han_muc_gv: "Tra cứu hạn mức GVHD",
  xem_tien_do_sv: "Tra cứu tiến độ sinh viên",
  kiem_tra_trung_de_tai: "Kiểm tra trùng đề tài",
  goi_y_gvhd_con_cho: "Gợi ý GVHD còn chỉ tiêu",
  kiem_tra_dieu_kien_bao_ve: "Kiểm tra điều kiện bảo vệ",
  dang_nhap_thanh_cong: "Đăng nhập thành công",
  dang_nhap_that_bai: "Đăng nhập thất bại",
  dang_nhap_bi_chan: "Đăng nhập bị chặn",
  dang_xuat: "Đăng xuất phiên",
  doi_mat_khau: "Đổi mật khẩu",
  cap_nhat_trang_thai_tai_khoan: "Khóa / Mở tài khoản",
  nap_du_lieu_mau: "Khởi tạo dữ liệu mẫu",
  duyet_de_tai: "Phê duyệt đề tài",
  huy_de_tai: "Hủy đề tài",
  gv_xac_nhan_de_tai: "GVHD xác nhận hướng dẫn",
  nop_bai_moc: "Nộp bài theo mốc",
  danh_gia_nop_bai: "GVHD đánh giá bài nộp",
  tao_yeu_cau_gia_han: "Gửi đơn xin gia hạn",
  y_kien_gv_gia_han: "GVHD cho ý kiến gia hạn",
  duyet_gia_han: "Phê duyệt đơn gia hạn",
  ai_de_xuat_ghi: "Trợ lý AI tạo đề xuất ghi",
  xac_nhan_de_xuat_ai: "Xác nhận đề xuất AI",
  huy_de_xuat_ai: "Hủy đề xuất AI",
  agent_chan_tiem_chi_thi: "Chặn tiêm chỉ thị an toàn",
  tao_hoi_dong: "Tạo tiểu ban hội đồng",
  phan_cong_bao_ve: "Phân công hội đồng & phản biện",
  cham_diem_bao_ve: "Lưu điểm bảo vệ",
  chot_diem_bao_ve: "Chốt điểm bảo vệ chính thức",
  tao_khieu_nai: "Gửi khiếu nại mới",
  xu_ly_khieu_nai: "Xử lý & Phản hồi khiếu nại",
  tao_de_tai_goi_y: "Đăng đề tài gợi ý",
  cap_nhat_de_tai_goi_y: "Đóng / Mở đề tài gợi ý",
  chon_de_tai_goi_y: "Chọn đăng ký đề tài gợi ý",
  tao_dot_do_an: "Tạo đợt đồ án mới",
  kich_hoat_dot: "Kích hoạt đợt đồ án",
  cap_nhat_moc_tien_do: "Cập nhật hạn mốc tiến độ",
  dong_hoc_ky: "Đóng học kỳ & Lưu trữ",
  tao_tai_khoan: "Tạo tài khoản mới",
  cap_nhat_tai_khoan: "Cập nhật thông tin tài khoản",
  dat_lai_mat_khau_admin: "Admin đặt lại mật khẩu",
  thu_hoi_phien_admin: "Admin thu hồi phiên",
  don_dep_phien: "Dọn dẹp phiên hết hạn",
  tao_giang_vien: "Thêm giảng viên mới",
  cap_nhat_giang_vien: "Cập nhật giảng viên / hạn mức",
  sao_luu_csdl: "Sao lưu cơ sở dữ liệu",
};

const TARGET_LABELS = {
  csdl: "Cơ sở dữ liệu",
  tai_khoan: "Tài khoản",
  phien_dang_nhap: "Phiên đăng nhập",
  agent_m8: "Trợ lý AI",
  he_thong: "Hệ thống",
  sinh_vien: "Sinh viên",
  giang_vien: "Giảng viên",
  thu_ky_khoa: "Thư ký khoa",
  chu_tich_hd: "Chủ tịch HĐ",
  admin: "Quản trị viên",
};

const DUP_LEVEL_LABELS = {
  chan: "Chặn đăng ký",
  canh_bao: "Cảnh báo trùng",
  an_toan: "Hợp lệ (Không trùng)",
};

const FIELD_KEY_LABELS = {
  ma_lien_ket: "Mã liên kết",
  ma_sv: "Mã SV",
  ho_ten_sv: "Họ tên SV",
  ma_gv: "Mã GVHD",
  ho_ten: "Họ tên",
  hoc_vi: "Học vị",
  nganh: "Ngành",
  han_muc: "Hạn mức",
  so_sv_hien_tai: "Đang hướng dẫn",
  con_trong: "Còn trống",
  ma_de_tai: "Mã đề tài",
  ten_de_tai: "Tên đề tài",
  ma_moc: "Mốc",
  ma_hd: "Hội đồng",
  ma_goi_y: "Mã gợi ý",
  ma_xac_nhan: "Mã xác nhận",
  ten_hoi_dong: "Tên hội đồng",
  ngay_bao_ve: "Ngày bảo vệ",
  ten_dot: "Tên đợt",
  dat_lam_hien_tai: "Đặt làm đợt hiện tại",
  so_luu_tru: "Số đề tài lưu trữ",
  so_huy_cho_duyet: "Số đề tài hủy chờ duyệt",
  so_gui_moi: "Gửi mới",
  so_bo_qua_trung: "Bỏ qua trùng",
  so_sap_den_han: "Sắp đến hạn",
  so_nop_tre: "Nộp trễ",
  so_ngay_xin: "Số ngày xin",
  so_suat: "Số suất",
  chap_nhan: "Chấp nhận",
  dong_y: "Đồng ý",
  dong_thuan: "Đồng thuận",
  trang_thai: "Trạng thái",
  trang_thai_moi: "Trạng thái mới",
  xac_nhan_gv: "Xác nhận GVHD",
  y_kien_gv: "Ý kiến GVHD",
  danh_gia_gv: "Đánh giá GVHD",
  hanh_dong: "Hành động",
  tham_so: "Tham số",
  doi_tuong: "Đối tượng",
  loai: "Phân loại",
  ly_do: "Lý do",
  ghi_chu: "Ghi chú",
  ghi_chu_gv: "Ghi chú GVHD",
  phan_hoi: "Phản hồi",
  han_phan_hoi: "Hạn phản hồi",
  han_cu: "Hạn cũ",
  han_moi: "Hạn mới",
  ten_tep: "Tệp",
  nguon: "Nguồn",
  ip: "Địa chỉ IP",
  vai_tro: "Vai trò",
  yeu_cau: "Yêu cầu",
  ok: "Kết quả",
  du_dieu_kien_bao_ve: "Đủ điều kiện bảo vệ",
  ly_do_thieu: "Các mục còn thiếu",
  ten_dang_nhap: "Tên đăng nhập",
  pc_id: "Mã phân công",
  nop_bai_id: "Mã bài nộp",
};

export function statusLabel(tt) {
  return STATUS_MAP[tt]?.[0] || TARGET_LABELS[tt] || ACTION_LABELS[tt] || tt || "-";
}

export function docxErrorLabel(loai) {
  return DOCX_ERROR_LABELS[loai] || loai || "-";
}

export function reminderTypeLabel(loai) {
  return REMINDER_TYPE_LABELS[loai] || statusLabel(loai);
}

export function appealTypeLabel(loai) {
  return APPEAL_TYPE_LABELS[loai] || loai || "-";
}

export function actionLabel(act) {
  return ACTION_LABELS[act] || act || "-";
}

export function targetLabel(val) {
  return TARGET_LABELS[val] || val || "-";
}

export function dupLevelLabel(mucDo) {
  return DUP_LEVEL_LABELS[mucDo] || mucDo || "-";
}

function formatReadableValue(val) {
  if (val === null || val === undefined || val === "") return "-";
  if (typeof val === "boolean") return val ? "Có" : "Không";
  if (typeof val === "string") {
    return (
      STATUS_MAP[val]?.[0] ||
      ACTION_LABELS[val] ||
      APPEAL_TYPE_LABELS[val] ||
      TARGET_LABELS[val] ||
      REMINDER_TYPE_LABELS[val] ||
      val
    );
  }
  if (Array.isArray(val)) {
    return val.length ? val.map((item) => formatReadableValue(item)).join(", ") : "Không có";
  }
  if (typeof val === "object") {
    return Object.entries(val)
      .map(([k, v]) => `${FIELD_KEY_LABELS[k] || k}: ${formatReadableValue(v)}`)
      .join("; ");
  }
  return String(val);
}

export function formatAuditDetail(raw) {
  if (!raw || raw === "{}") return "—";
  try {
    const obj = typeof raw === "string" ? JSON.parse(raw) : raw;
    if (!obj || typeof obj !== "object") return String(raw);
    const parts = Object.entries(obj)
      .filter(([, v]) => v !== null && v !== undefined && v !== "")
      .map(([k, v]) => `${FIELD_KEY_LABELS[k] || k}: ${formatReadableValue(v)}`);
    return parts.length ? parts.join(" · ") : "—";
  } catch {
    return String(raw);
  }
}

export function formatAgentResult(obj) {
  if (!obj || typeof obj !== "object") return "";
  if (Array.isArray(obj)) {
    return obj.map((item, idx) => `${idx + 1}. ${formatReadableValue(item)}`).join("\n");
  }
  return Object.entries(obj)
    .filter(([, v]) => v !== null && v !== undefined && v !== "")
    .map(([k, v]) => `• ${FIELD_KEY_LABELS[k] || k}: ${formatReadableValue(v)}`)
    .join("\n");
}

export function statusTag(tt) {
  const [label, cls] = STATUS_MAP[tt] || [statusLabel(tt), "ck-tag--info"];
  return `<span class="ck-tag ${cls}">${esc(label)}</span>`;
}

function authHeaders(extra = {}) {
  const headers = { ...extra };
  const token = getSessionToken();
  if (token && !headers.Authorization && !headers.authorization) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: authHeaders(options.headers || {}),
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

export async function apiFetchBlob(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: authHeaders(options.headers || {}),
  });
  if (!res.ok) {
    if (res.status === 401) {
      store.onSessionExpired?.("Phiên đăng nhập đã hết hạn hoặc bị thu hồi. Vui lòng đăng nhập lại.");
    }
    let msg = `Lỗi HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data?.thong_bao || data?.detail || msg;
    } catch {
      // keep default status text
    }
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  return res.blob();
}
