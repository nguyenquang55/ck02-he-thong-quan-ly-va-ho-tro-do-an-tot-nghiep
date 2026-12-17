/**
 * Role-Adaptive Action-First Home Views for Student (Đồ án của tôi) & Advisor (Bàn làm việc GVHD).
 */
import { $, $$, apiFetch, esc, statusTag, store } from "../api.js";
import { ICONS } from "../icons.js";
import { chonTab } from "../rbac.js";
import { openFormDrawer, paginateRows, renderPager } from "../ui.js";
import { moNopBaiChoMoc, renderSvNopBaiStrip } from "./docxRag.js";
import { xemTaiLieuNopBai } from "./docViewer.js";

let gvHomeDtPage = 1;
const GV_HOME_DT_PAGE_SIZE = 6;

async function renderStudentHome() {
  const hero = $("#sv-home-hero");
  const timeline = $("#sv-home-timeline");
  const badge = $("#sv-defense-badge");
  const detail = $("#sv-defense-detail");
  const quick = $("#sv-home-quick");
  if (!hero || !timeline) return;

  const data = await apiFetch("/api/bao-ve/dieu-kien");
  renderSvNopBaiStrip(data);
  const dt = data.de_tai;

  if (dt) {
    hero.innerHTML = `
      <div>
        <div class="ck-page-title-row">
          <span class="ck-mono-pill">${esc(dt.ma_de_tai)}</span>
          ${statusTag(dt.trang_thai)}
          <span class="ck-rule-tag">Ngành ${esc(dt.nganh)} · GVHD: ${esc(dt.ma_gv)}</span>
        </div>
        <h2 class="ck-home-hero__title">${esc(dt.ten_de_tai)}</h2>
        <div class="ck-home-hero__meta">Đăng ký ngày <span class="mono">${esc(dt.ngay_dang_ky)}</span> · Theo dõi tiến độ 5 mốc bên dưới và kiểm định báo cáo <code>.pdf</code> trước khi nộp.</div>
      </div>
      <div class="ck-btn-row">
        <button type="button" id="sv-hero-submit" class="ck-btn ck-btn--primary">Nộp báo cáo .pdf</button>
        <button type="button" id="sv-hero-ext" class="ck-btn">Xin gia hạn</button>
      </div>`;
    $("#sv-hero-submit")?.addEventListener("click", () => chonTab("tien-do", "nop-bai"));
    $("#sv-hero-ext")?.addEventListener("click", () => openFormDrawer("drawer-gia-han"));
  } else {
    hero.innerHTML = `
      <div>
        <span class="ck-tag ck-tag--warn">Chưa có đề tài hoạt động</span>
        <h2 class="ck-home-hero__title">Bắt đầu Đồ án Tốt nghiệp của bạn</h2>
        <div class="ck-home-hero__meta">Xem trước danh sách <b>Ngân hàng Đề tài gợi ý từ GVHD</b> (đã có sẵn mô tả &amp; kỹ năng) hoặc tự đề xuất đề tài mới.</div>
      </div>
      <div class="ck-btn-row">
        <button type="button" id="sv-hero-bank" class="ck-btn ck-btn--primary">Xem Ngân hàng Đề tài gợi ý</button>
        <button type="button" id="sv-hero-reg" class="ck-btn">+ Tự đăng ký đề tài</button>
      </div>`;
    $("#sv-hero-bank")?.addEventListener("click", () => chonTab("dang-ky", "goi-y"));
    $("#sv-hero-reg")?.addEventListener("click", () => openFormDrawer("drawer-dang-ky"));
  }

  if (data.du_dieu_kien_bao_ve) {
    badge.className = "ck-tag ck-tag--ok";
    badge.textContent = "Đủ điều kiện ra hội đồng (Điều 8)";
    detail.textContent = "Tất cả mốc M1–M4 đã hoàn thành, bản thảo đạt chuẩn và không có yêu cầu chỉnh sửa từ GVHD.";
  } else {
    badge.className = "ck-tag ck-tag--warn";
    badge.textContent = `Chưa đủ điều kiện (${data.ly_do_thieu.length} mục)`;
    detail.textContent = data.ly_do_thieu.join(" · ");
  }

  timeline.innerHTML = (data.cac_moc || [])
    .map((m) => {
      const cls =
        m.danh_gia_gv === "yeu_cau_sua"
          ? "ck-step--err"
          : m.trang_thai === "da_nop"
            ? "ck-step--ok"
            : m.trang_thai === "nop_tre"
              ? "ck-step--err"
              : m.han_hieu_luc !== m.han_goc
                ? "ck-step--warn"
                : "";
      const extNote = m.han_hieu_luc !== m.han_goc ? ` (gia hạn từ ${m.han_goc})` : "";
      const gvReview =
        m.danh_gia_gv && m.danh_gia_gv !== "chua_danh_gia"
          ? `<div class="ck-step__meta" style="margin-top:4px">${statusTag(m.danh_gia_gv)}${m.nhan_xet_gv ? ` · ${esc(m.nhan_xet_gv)}` : ""}</div>`
          : "";
      const canSubmit = dt && dt.trang_thai === "da_duyet" && (m.trang_thai !== "da_nop" || m.danh_gia_gv === "yeu_cau_sua");
      const hasDoc = Boolean(m.nop_bai_id && m.co_tep_luu);
      const footBtns = [];
      if (hasDoc) {
        footBtns.push(`<button type="button" class="ck-btn ck-btn--sm sv-step-view" data-id="${m.nop_bai_id}">Xem bài</button>`);
      }
      if (canSubmit) {
        footBtns.push(`<button type="button" class="ck-btn ck-btn--sm sv-step-submit" data-moc="${esc(m.ma_moc)}">Nộp .pdf</button>`);
      }
      const btnSubmit = footBtns.length ? `<div class="ck-step__foot ck-btn-row">${footBtns.join("")}</div>` : "";
      return `
        <div class="ck-step ${cls}">
          <div class="ck-step__top">
            <span class="ck-mono-pill">${esc(m.ma_moc)}</span>
            ${statusTag(m.trang_thai)}
          </div>
          <div class="ck-step__title">${esc(m.ten_moc)}</div>
          <div class="ck-step__meta">Hạn: <span class="mono">${esc(m.han_hieu_luc)}</span>${esc(extNote)}</div>
          ${m.ten_tep ? `<div class="ck-step__meta">${esc(m.ten_tep)} (${m.dat_chuan_docx ? "Đạt" : `${m.tong_loi_docx} lỗi`})</div>` : ""}
          ${gvReview}
          ${btnSubmit}
        </div>`;
    })
    .join("");

  $$(".sv-step-submit").forEach((b) => {
    b.addEventListener("click", () => moNopBaiChoMoc(b.dataset.moc));
  });
  $$(".sv-step-view").forEach((b) => {
    b.addEventListener("click", () => xemTaiLieuNopBai(Number(b.dataset.id), b));
  });

  if (quick) {
    const hdCount = store.hoiDong.reduce((acc, h) => acc + (h.phan_cong?.length || 0), 0);
    const openKn = store.khieuNai.filter((k) => ["moi_tiep_nhan", "dang_xu_ly"].includes(k.trang_thai)).length;
    const cards = [
      { tab: "tien-do", sub: "nhac-moc", icon: ICONS.bell(17), num: store.nhacMoc.length, title: "Thông báo nhắc mốc", subText: "Xem lịch sử nhắc hạn của bạn" },
      { tab: "tien-do", sub: "gia-han", icon: ICONS.clock(17), num: store.giaHan.length, title: "Đơn xin gia hạn", subText: "Theo dõi trạng thái & ý kiến GVHD" },
      { tab: "hoi-dong", sub: "lich", icon: ICONS.gavel(17), num: hdCount, title: "Lịch Hội đồng & Điểm", subText: hdCount ? "Đã phân công hội đồng bảo vệ" : "Chưa phân công hội đồng" },
      { tab: "khieu-nai", sub: null, icon: ICONS.alert(17), num: openKn, title: "Khiếu nại đang mở", subText: "Cam kết phản hồi trong 48 giờ làm việc" },
    ];
    quick.innerHTML = cards
      .map(
        (c) => `
        <button type="button" class="ck-action-card home-jump" data-tab="${esc(c.tab)}" data-sub="${esc(c.sub || "")}">
          <div class="ck-action-card__top">
            <span class="ck-kpi-icon ck-kpi-icon--crimson">${c.icon}</span>
            <span class="ck-action-card__num">${c.num}</span>
          </div>
          <div class="ck-action-card__title">${esc(c.title)}</div>
          <div class="ck-action-card__sub">${esc(c.subText)}</div>
        </button>`
      )
      .join("");
    quick.querySelectorAll(".home-jump").forEach((b) => {
      b.addEventListener("click", () => chonTab(b.dataset.tab, b.dataset.sub || null));
    });
  }
}

function renderAdvisorHome() {
  const grid = $("#gv-action-grid");
  const tbody = $("#tbl-gv-home-dt tbody");
  const maLk = store.user?.ma_lien_ket;
  if (!grid || !maLk) return;

  const dtSource = store.deTaiAll.length ? store.deTaiAll : store.deTai;
  const myTopics = dtSource.filter((d) => d.ma_gv === maLk);
  const dtPending = myTopics.filter(
    (d) => d.trang_thai === "cho_duyet" || (d.trang_thai === "da_duyet" && d.xac_nhan_gv === "cho_xac_nhan")
  ).length;
  const nbPending = store.nopBaiGv.filter((n) => n.danh_gia_gv === "chua_danh_gia").length;
  const ghPending = store.giaHan.filter((g) => g.trang_thai === "cho_duyet" && g.y_kien_gv === "chua_co_y_kien").length;
  const hdPending = store.hoiDong.reduce(
    (acc, h) => acc + (h.phan_cong || []).filter((pc) => pc.trang_thai !== "da_chot").length,
    0
  );

  const cards = [
    { tab: "dang-ky", sub: "duyet", icon: ICONS.book(17), cls: "ck-kpi-icon--crimson", num: dtPending, title: "Đề tài chờ nhận / duyệt", subText: "Xác nhận nhận HD hoặc duyệt cảnh báo trùng" },
    { tab: "tien-do", sub: "nop-bai", icon: ICONS.fileCheck(17), cls: "ck-kpi-icon--blue", num: nbPending, title: "Bài nộp M1–M5 chờ chấm", subText: "Đánh giá Đạt / Yêu cầu sửa kèm nhận xét" },
    { tab: "tien-do", sub: "gia-han", icon: ICONS.clock(17), cls: "ck-kpi-icon--amber", num: ghPending, title: "Gia hạn chờ ý kiến GV", subText: "Cho ý kiến đồng thuận 2 cấp" },
    { tab: "hoi-dong", sub: "lich", icon: ICONS.gavel(17), cls: "ck-kpi-icon--green", num: hdPending, title: "Bảo vệ chờ nhập điểm", subText: "Nhập điểm GVHD hoặc Giảng viên Phản biện" },
  ];

  grid.innerHTML = cards
    .map(
      (c) => `
      <button type="button" class="ck-action-card gv-home-jump" data-tab="${esc(c.tab)}" data-sub="${esc(c.sub)}">
        <div class="ck-action-card__top">
          <span class="ck-kpi-icon ${c.cls}">${c.icon}</span>
          <span class="ck-action-card__num">${c.num}</span>
        </div>
        <div class="ck-action-card__title">${esc(c.title)}</div>
        <div class="ck-action-card__sub">${esc(c.subText)}</div>
      </button>`
    )
    .join("");

  grid.querySelectorAll(".gv-home-jump").forEach((b) => {
    b.addEventListener("click", () => chonTab(b.dataset.tab, b.dataset.sub));
  });

  const renderGvHomeTopics = () => {
    if (!tbody) return;
    const { rows, page, maxPage, total } = paginateRows(myTopics, gvHomeDtPage, GV_HOME_DT_PAGE_SIZE);
    gvHomeDtPage = page;
    tbody.innerHTML = rows.length
      ? rows
          .map(
            (d) =>
              `<tr><td><span class="ck-mono-pill">${esc(d.ma_de_tai)}</span></td><td>${esc(d.ten_de_tai)}</td><td class="mono">${esc(d.ma_sv)} · ${esc(d.ho_ten_sv)}</td><td>${statusTag(d.trang_thai)} ${d.xac_nhan_gv ? statusTag(d.xac_nhan_gv) : ""}</td></tr>`
          )
          .join("")
      : `<tr><td colspan="4" class="ck-empty-state">Bạn chưa có đề tài hướng dẫn nào trong đợt hiện tại.</td></tr>`;

    renderPager("#gv-home-dt-pager", {
      total,
      page,
      maxPage,
      unit: "đề tài",
      onPageChange: (next) => {
        gvHomeDtPage = next;
        renderGvHomeTopics();
      },
    });
  };
  renderGvHomeTopics();
}

export async function taiTrangChuTheoVaiTro() {
  const role = store.user?.vai_tro;
  if (role === "sinh_vien") {
    await renderStudentHome();
  } else if (role === "giang_vien") {
    renderAdvisorHome();
  }
}
