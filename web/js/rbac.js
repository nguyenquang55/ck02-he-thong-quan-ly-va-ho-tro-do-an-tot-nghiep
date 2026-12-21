/**
 * 4-Role RBAC matrix: 3-group navigation, horizontal sub-tabs, form locking & pending counters.
 */
import { $, $$, store } from "./api.js";

export const ROLE_LABELS = {
  sinh_vien: "Sinh viên",
  giang_vien: "Giảng viên",
  thu_ky_khoa: "Thư ký khoa",
  chu_tich_hd: "Chủ tịch HĐ",
  admin: "Quản trị viên",
};

const ROLE_TAB_TITLES = {
  sinh_vien: {
    "tong-quan": "Đồ án của tôi",
    "dang-ky": "Đề tài & Ngân hàng",
    "tien-do": "Tiến độ, .pdf & Gia hạn",
    "hoi-dong": "Bảo vệ & Kết quả",
    "tro-ly-ai": "Trợ lý AI",
    "khieu-nai": "Khiếu nại (Hạn 48h)",
  },
  giang_vien: {
    "tong-quan": "Bàn làm việc GVHD",
    "dang-ky": "Đề tài & Gợi ý",
    "tien-do": "Chấm mốc & Gia hạn",
    "hoi-dong": "Chấm điểm & Phản biện",
    "tro-ly-ai": "Trợ lý AI",
    "khieu-nai": "Khiếu nại (Hạn 48h)",
  },
  thu_ky_khoa: {
    "tong-quan": "Bảng điều khiển",
    "dang-ky": "Đề tài & Duyệt trùng",
    "tien-do": "Tiến độ, .pdf & Gia hạn",
    "hoi-dong": "Hội đồng & Bảo vệ",
    "tro-ly-ai": "Trợ lý AI & Cổng ghi",
    "khieu-nai": "Khiếu nại (Hạn 48h)",
    "quan-tri": "Quản trị & Kiểm toán",
  },
  chu_tich_hd: {
    "tong-quan": "Bảng giám sát",
    "dang-ky": "Kho Đề tài (Chỉ đọc)",
    "tien-do": "Bài nộp & Gia hạn",
    "hoi-dong": "Hội đồng & Chấm điểm",
    "tro-ly-ai": "Hỏi đáp Quy chế AI",
    "khieu-nai": "Khiếu nại (Hạn 48h)",
    "quan-tri": "Học kỳ & Nhật ký",
  },
  admin: {
    admin: "Trang Quản trị Admin",
    "tong-quan": "Thống kê & Biểu đồ",
    "quan-tri": "Học kỳ & Nhật ký",
  },
};

export function chonSubTab(tabName, subName = null) {
  const sec = $(`#tab-${tabName}`);
  if (!sec) return;
  const visibleBtns = Array.from(sec.querySelectorAll(".ck-subtab")).filter(
    (b) => !b.classList.contains("hidden")
  );
  if (!visibleBtns.length) return;

  let targetBtn = subName ? visibleBtns.find((b) => b.dataset.sub === subName) : null;
  if (!targetBtn) {
    const hasCount = (btn) => {
      const badge = btn?.querySelector(".ck-nav-count:not(.hidden)");
      return Boolean(badge && Number(badge.textContent) > 0);
    };
    const currentActive = visibleBtns.find((b) => b.classList.contains("is-active"));
    targetBtn = (hasCount(currentActive) ? currentActive : visibleBtns.find(hasCount)) || currentActive || visibleBtns[0];
  }
  const activeSub = targetBtn.dataset.sub;

  sec.querySelectorAll(".ck-subtab").forEach((b) => {
    b.classList.toggle("is-active", b.dataset.sub === activeSub);
  });
  sec.querySelectorAll(".ck-subpanel").forEach((p) => {
    p.classList.toggle("is-active", p.dataset.subpanel === activeSub);
  });
}

export function chonTab(tabName, subName = null) {
  store.activeTab = tabName;
  $$(".ck-nav-item").forEach((b) => b.classList.toggle("is-active", b.dataset.tab === tabName));
  $$(".ck-panel-view").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  const activeBtn = $(`.ck-nav-item[data-tab="${tabName}"]`);
  const bc = $("#bc-current");
  if (bc && activeBtn) {
    bc.textContent = activeBtn.querySelector(".ck-nav-item__label")?.textContent || tabName;
  }
  chonSubTab(tabName, subName);
  $("#app-sider")?.classList.remove("is-mobile-open");
}

export function apDungPhanQuyen(user) {
  store.user = user;
  $("#auth-view").classList.add("hidden");
  $("#app-shell").classList.remove("hidden");

  const label = ROLE_LABELS[user.vai_tro] || user.vai_tro;
  const lk = user.ma_lien_ket && user.ma_lien_ket !== user.vai_tro ? ` · ${user.ma_lien_ket}` : "";
  $("#user-btn-name").textContent = user.ho_ten;
  $("#user-btn-role").textContent = `${label.toUpperCase()}${lk}`;
  $("#user-avatar").textContent = (user.ma_lien_ket || user.ten_dang_nhap || "CK").slice(0, 2).toUpperCase();
  $("#dd-user-name").textContent = user.ho_ten;
  $("#dd-user-sub").textContent = `${user.ten_dang_nhap} · ${label}`;

  const tabTitles = ROLE_TAB_TITLES[user.vai_tro] || {};
  $$(".ck-nav-item").forEach((btn) => {
    const lbl = btn.querySelector(".ck-nav-item__label");
    if (lbl) {
      if (!btn.dataset.defaultLabel) btn.dataset.defaultLabel = lbl.textContent;
      lbl.textContent = tabTitles[btn.dataset.tab] || btn.dataset.defaultLabel;
    }
  });

  const titleNm = $("#title-nhac-moc");
  if (titleNm) {
    titleNm.textContent =
      user.vai_tro === "sinh_vien"
        ? "Lịch sử nhắc mốc của bạn"
        : user.vai_tro === "giang_vien"
          ? "Lịch sử nhắc mốc SV phụ trách"
          : "Chạy nhắc mốc tự động & Lịch sử";
  }

  $$("[data-roles]").forEach((el) => {
    const allowed = el.dataset.roles.split(",").map((s) => s.trim());
    el.classList.toggle("hidden", !allowed.includes(user.vai_tro));
  });

  $$(".ck-sider-group").forEach((grp) => {
    const visibleItems = Array.from(grp.querySelectorAll(".ck-nav-item")).filter(
      (item) => !item.classList.contains("hidden")
    );
    grp.classList.toggle("hidden", visibleItems.length === 0);
  });

  // Reset active sub-tab cho tất cả các section có sub-tabs theo đúng quyền vừa áp dụng
  $$(".ck-panel-view").forEach((sec) => {
    sec.querySelectorAll(".ck-subtab").forEach((b) => b.classList.remove("is-active"));
    const tabId = sec.id.replace(/^tab-/, "");
    chonSubTab(tabId);
  });

  const dkSv = $("#dk-ma-sv");
  const dkTen = $("#dk-ten-sv");
  const ghSv = $("#gh-sv");
  const agUser = $("#ag-user");
  const agSampleGh = $("#btn-agent-sample-gh");
  if (user.vai_tro === "sinh_vien") {
    if (dkSv) { dkSv.value = user.ma_lien_ket; dkSv.readOnly = true; }
    if (dkTen) dkTen.value = user.ho_ten;
    if (ghSv) { ghSv.value = user.ma_lien_ket; ghSv.readOnly = true; }
    if (agUser) { agUser.value = user.ma_lien_ket; agUser.readOnly = true; }
    if (agSampleGh) {
      agSampleGh.dataset.q = `Đề xuất xin gia hạn mốc M3 thêm 3 ngày cho ${user.ma_lien_ket} vì nhập viện điều trị`;
      agSampleGh.textContent = `Ghi qua cổng: Gia hạn ${user.ma_lien_ket}`;
    }
  } else {
    if (dkSv) dkSv.readOnly = false;
    if (ghSv) ghSv.readOnly = false;
    if (agUser) { agUser.value = (user.ma_lien_ket && user.ma_lien_ket !== user.vai_tro) ? user.ma_lien_ket : user.ten_dang_nhap; agUser.readOnly = true; }
    if (agSampleGh) {
      agSampleGh.dataset.q = "Đề xuất xin gia hạn mốc M3 thêm 3 ngày cho SV22001 vì nhập viện điều trị";
      agSampleGh.textContent = "Ghi qua cổng: Gia hạn SV22001";
    }
  }

  // Admin mở thẳng Trang Quản trị Hệ thống; các vai trò còn lại mở Trang chủ thích ứng riêng
  if (user.vai_tro === "admin") {
    chonTab("admin", "tong-quan-admin");
  } else {
    chonTab("tong-quan");
  }
}

export function capNhatSoDemThongBao() {
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  if (!role) return;

  const dtSource = store.deTaiAll.length ? store.deTaiAll : store.deTai;
  const dtPending = dtSource.filter(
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
  const nbPending =
    role === "giang_vien"
      ? store.nopBaiGv.filter((n) => n.danh_gia_gv === "chua_danh_gia").length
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
  setCount("#sub-count-dt-duyet", dtPending);
  setCount("#nav-count-td", ghPending + nbPending);
  setCount("#sub-count-td-nop-bai", nbPending);
  setCount("#sub-count-td-gia-han", ghPending);
  setCount("#nav-count-ai", agPending);
  setCount("#sub-count-ai-agent", agPending);
  setCount("#nav-count-kn", knPending);

  const total =
    role === "sinh_vien"
      ? store.nhacMoc.length + agPending
      : dtPending + ghPending + nbPending + agPending + knPending;
  setCount("#notif-badge", total);
}
