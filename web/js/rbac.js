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
    "dang-ky": "Đăng ký & Đề tài gợi ý",
    "nhac-moc": "Tiến độ & Gia hạn",
    "hoi-dong": "Bảo vệ & Kết quả",
    "van-hanh": "Khiếu nại (SLA 48h)",
    agent: "Trợ lý Agent của tôi",
  },
  giang_vien: {
    "dang-ky": "Đề tài & Ngân hàng gợi ý",
    "nhac-moc": "Chấm mốc & Ý kiến Gia hạn",
    "hoi-dong": "Chấm điểm & Phản biện",
    "van-hanh": "Khiếu nại (SLA 48h)",
    agent: "Trợ lý AI (Tra cứu)",
  },
  chu_tich_hd: {
    "dang-ky": "Danh sách Đề tài (Chỉ đọc)",
    "nhac-moc": "Duyệt Gia hạn (Điều 5)",
    "hoi-dong": "Hội đồng & Chấm điểm",
    "van-hanh": "Khiếu nại & Học kỳ",
    agent: "Nhật ký kiểm toán",
  },
  thu_ky_khoa: {
    "dang-ky": "Đề tài & Ngân hàng gợi ý",
    "nhac-moc": "Nhắc mốc & Duyệt Gia hạn",
    "hoi-dong": "Hội đồng & Bảo vệ",
    "van-hanh": "Học kỳ & Khiếu nại (48h)",
    agent: "Trợ lý AI & Nhật ký",
  },
};

const ROLE_BANNERS = {
  sinh_vien: (u) =>
    `<b>Không gian Sinh viên (${esc(u.ma_lien_ket)}):</b> Đăng ký đề tài (Điều 1 ≥85% TC), kiểm định & nộp .docx, theo dõi nhận xét GVHD, xin gia hạn có minh chứng, tự xác nhận đề xuất Agent cá nhân và xem kết quả bảo vệ.`,
  giang_vien: (u) =>
    `<b>Không gian Giảng viên hướng dẫn (${esc(u.ma_lien_ket)}):</b> Xác nhận nhận hướng dẫn, duyệt đề tài trùng, chấm Đạt/Yêu cầu sửa mốc M1–M4, góp ý gia hạn 2 cấp và chấm điểm GVHD/Phản biện.`,
  thu_ky_khoa: () =>
    `<b>Không gian Thư ký khoa (Quản trị):</b> Điều phối 7 phân hệ — duyệt đề tài/ngoại lệ, quét nhắc mốc, duyệt gia hạn, hỗ trợ lập hội đồng, xác nhận cổng AI và quản trị tài khoản/nhật ký.`,
  chu_tich_hd: () =>
    `<b>Không gian Chủ tịch Hội đồng:</b> Giám sát KPI & Nhật ký kiểm toán, duyệt đơn gia hạn theo Điều 5, lập Hội đồng bảo vệ, phân công Phản biện (GVPB ≠ GVHD) và chốt bảng điểm cuối khóa (Điều 8).`,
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
    user.vai_tro === "sinh_vien"
      ? "Lịch sử nhắc mốc của bạn"
      : user.vai_tro === "giang_vien"
        ? "Lịch sử nhắc mốc SV phụ trách"
        : "Chạy nhắc mốc tự động";
  $("#title-gia-han").textContent =
    user.vai_tro === "thu_ky_khoa" || user.vai_tro === "chu_tich_hd"
      ? "Hàng đợi Duyệt gia hạn (Điều 5)"
      : user.vai_tro === "giang_vien"
        ? "Đơn gia hạn SV phụ trách (Cho ý kiến)"
        : "Xin gia hạn (có minh chứng) & Theo dõi đơn";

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
      (d.trang_thai === "cho_duyet" || (role === "giang_vien" && d.xac_nhan_gv === "cho_xac_nhan" && d.trang_thai === "da_duyet")) &&
      (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk))
  ).length;
  const ghPending =
    role === "thu_ky_khoa" || role === "chu_tich_hd"
      ? store.giaHan.filter((g) => g.trang_thai === "cho_duyet").length
      : role === "giang_vien"
        ? store.giaHan.filter((g) => g.trang_thai === "cho_duyet" && g.y_kien_gv === "chua_co_y_kien").length
        : 0;
  const agPending =
    role === "thu_ky_khoa"
      ? store.deXuat.filter((x) => x.trang_thai === "cho_xac_nhan").length
      : role === "sinh_vien"
        ? store.deXuat.filter(
            (x) =>
              x.trang_thai === "cho_xac_nhan" &&
              x.nguoi_yeu_cau === maLk &&
              ["xin_gia_han", "dang_ky_de_tai"].includes(x.hanh_dong)
          ).length
        : 0;

  const knPending =
    role === "thu_ky_khoa" || role === "chu_tich_hd"
      ? store.khieuNai.filter((k) => ["moi_tiep_nhan", "dang_xu_ly"].includes(k.trang_thai)).length
      : 0;

  const setCount = (id, n) => {
    const el = $(id);
    if (!el) return;
    el.textContent = String(n);
    el.classList.toggle("hidden", n <= 0);
  };
  setCount("#nav-count-dt", dtPending);
  setCount("#nav-count-gh", ghPending);
  setCount("#nav-count-ag", agPending);
  setCount("#nav-count-vh", knPending);

  const total =
    role === "sinh_vien"
      ? store.nhacMoc.length
      : dtPending + ghPending + agPending + knPending;
  setCount("#notif-badge", total);
}
