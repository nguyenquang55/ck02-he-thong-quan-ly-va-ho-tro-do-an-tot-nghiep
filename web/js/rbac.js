/**
 * 4-Role RBAC matrix: navigation, titles, role banners, form locking & pending counters.
 */
import { $, $$, esc, store } from "./api.js";
import { ICONS } from "./icons.js";

export const ROLE_LABELS = {
  sinh_vien: "Sinh viên",
  giang_vien: "Giảng viên",
  thu_ky_khoa: "Thư ký khoa",
  chu_tich_hd: "Chủ tịch HĐ",
};

const ROLE_TAB_TITLES = {
  sinh_vien: {
    "dang-ky": "Đăng ký đề tài",
    "nhac-moc": "Gia hạn & Nhắc mốc",
    agent: "Trợ lý Agent của tôi",
  },
  giang_vien: {
    "dang-ky": "Đề tài phụ trách & Duyệt",
    "nhac-moc": "Gia hạn SV phụ trách",
  },
  chu_tich_hd: {
    "dang-ky": "Danh sách Đề tài (Chỉ đọc)",
    agent: "Nhật ký kiểm toán",
  },
  thu_ky_khoa: {
    "dang-ky": "Đề tài & Chống trùng",
    "nhac-moc": "Nhắc mốc & Duyệt Gia hạn",
    agent: "Agent M8 & Nhật ký",
  },
};

const ROLE_BANNERS = {
  sinh_vien: (u) =>
    `<b>Không gian Sinh viên (${esc(u.ma_lien_ket)}):</b> Đăng ký đề tài cho chính bạn (ẩn danh SV khác), kiểm định .docx, hỏi đáp RAG, xin gia hạn và tra cứu Agent cá nhân.`,
  giang_vien: (u) =>
    `<b>Không gian Giảng viên hướng dẫn (${esc(u.ma_lien_ket)}):</b> Xem tiến độ, duyệt đề tài <code>cho_duyet</code> thuộc phụ trách và theo dõi đơn gia hạn của sinh viên mình hướng dẫn.`,
  thu_ky_khoa: () =>
    `<b>Không gian Thư ký khoa (Quản trị):</b> Toàn quyền điều phối 6 phân hệ — chạy nhắc mốc, duyệt đề tài/gia hạn, xác nhận cổng Agent M8 và xem Nhật ký kiểm toán.`,
  chu_tich_hd: () =>
    `<b>Không gian Chủ tịch Hội đồng (Chỉ đọc):</b> Giám sát 4 phân hệ — Dashboard KPI, danh sách đề tài toàn khoa, hỏi đáp quy định và Nhật ký kiểm toán.`,
};

export function chonTab(tabName) {
  store.activeTab = tabName;
  $$(".ck-nav-item").forEach((b) => b.classList.toggle("is-active", b.dataset.tab === tabName));
  $$(".ck-panel-view").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  const activeBtn = $(`.ck-nav-item[data-tab="${tabName}"]`);
  const bc = $("#bc-current");
  if (bc && activeBtn) {
    bc.textContent = activeBtn.querySelector(".ck-nav-item__label")?.textContent || tabName;
  }
  $("#app-sider")?.classList.remove("is-mobile-open");
}

export function apDungPhanQuyen(user) {
  store.user = user;
  $("#auth-view").classList.add("hidden");
  $("#app-shell").classList.remove("hidden");

  const label = ROLE_LABELS[user.vai_tro] || user.vai_tro;
  const lk = user.ma_lien_ket ? ` · ${user.ma_lien_ket}` : "";
  $("#user-btn-name").textContent = user.ho_ten;
  $("#user-btn-role").textContent = `${label.toUpperCase()}${lk}`;
  $("#user-avatar").textContent = (user.ma_lien_ket || user.ten_dang_nhap || "CK").slice(0, 2).toUpperCase();
  $("#dd-user-name").textContent = user.ho_ten;
  $("#dd-user-sub").textContent = `${user.ten_dang_nhap} · ${label}`;

  const banner = $("#role-banner");
  banner.className = `ck-role-banner role-${user.vai_tro}`;
  banner.innerHTML = `${ICONS.shield(16)}<div>${(ROLE_BANNERS[user.vai_tro] || (() => esc(label)))(user)}</div>`;

  const tabTitles = ROLE_TAB_TITLES[user.vai_tro] || {};
  $$(".ck-nav-item").forEach((btn) => {
    const lbl = btn.querySelector(".ck-nav-item__label");
    if (lbl) {
      if (!btn.dataset.defaultLabel) btn.dataset.defaultLabel = lbl.textContent;
      lbl.textContent = tabTitles[btn.dataset.tab] || btn.dataset.defaultLabel;
    }
  });

  $("#title-nhac-moc").textContent =
    user.vai_tro === "sinh_vien" ? "Lịch sử nhắc mốc của bạn (F04)" : "Chạy nhắc mốc tự động — Idempotent (F04)";
  $("#title-gia-han").textContent =
    user.vai_tro === "thu_ky_khoa"
      ? "Hàng đợi Duyệt gia hạn (Master-Detail)"
      : user.vai_tro === "giang_vien"
        ? "Đơn gia hạn của sinh viên phụ trách"
        : "Xin gia hạn & Theo dõi trạng thái đơn";

  $$("[data-roles]").forEach((el) => {
    const allowed = el.dataset.roles.split(",").map((s) => s.trim());
    el.classList.toggle("hidden", !allowed.includes(user.vai_tro));
  });

  // Hide entire Sider group if all children inside it are hidden for this role
  $$(".ck-sider-group").forEach((grp) => {
    const visibleItems = Array.from(grp.querySelectorAll(".ck-nav-item")).filter(
      (item) => !item.classList.contains("hidden")
    );
    grp.classList.toggle("hidden", visibleItems.length === 0);
  });

  const dkSv = $("#dk-ma-sv");
  const dkTen = $("#dk-ten-sv");
  const ghSv = $("#gh-sv");
  const agUser = $("#ag-user");
  if (user.vai_tro === "sinh_vien") {
    dkSv.value = user.ma_lien_ket;
    dkSv.readOnly = true;
    dkTen.value = user.ho_ten;
    ghSv.value = user.ma_lien_ket;
    ghSv.readOnly = true;
    agUser.value = user.ma_lien_ket;
    agUser.readOnly = true;
    chonTab("dang-ky");
  } else if (user.vai_tro === "giang_vien") {
    dkSv.readOnly = false;
    ghSv.readOnly = false;
    agUser.value = user.ma_lien_ket || user.ten_dang_nhap;
    agUser.readOnly = true;
    chonTab("dang-ky");
  } else {
    dkSv.readOnly = false;
    ghSv.readOnly = false;
    agUser.value = user.ma_lien_ket || user.ten_dang_nhap;
    agUser.readOnly = true;
    chonTab("tong-quan");
  }
}

export function capNhatSoDemThongBao() {
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  if (!role) return;

  const dtPending = store.deTai.filter(
    (d) =>
      d.trang_thai === "cho_duyet" &&
      (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk))
  ).length;
  const ghPending = role === "thu_ky_khoa" ? store.giaHan.filter((g) => g.trang_thai === "cho_duyet").length : 0;
  const agPending = role === "thu_ky_khoa" ? store.deXuat.filter((x) => x.trang_thai === "cho_xac_nhan").length : 0;

  const setCount = (id, n) => {
    const el = $(id);
    if (!el) return;
    el.textContent = String(n);
    el.classList.toggle("hidden", n <= 0);
  };
  setCount("#nav-count-dt", dtPending);
  setCount("#nav-count-gh", ghPending);
  setCount("#nav-count-ag", agPending);

  const total =
    role === "sinh_vien"
      ? store.nhacMoc.length
      : dtPending + ghPending + agPending;
  setCount("#notif-badge", total);
}
