/**
 * Group C Operations View:
 * 1) Lecturer Topic Bank (Ngân hàng Đề tài gợi ý)
 * 2) Appeals & 48h Working-Hours SLA (Khiếu nại Điều 10)
 * 3) Term Lifecycle & 5 Milestones Configuration (Quản trị Đợt & Đóng học kỳ)
 */
import { $, $$, apiFetch, appealTypeLabel, esc, statusLabel, statusTag, store, targetLabel } from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";
import { closeAllFormDrawers, openConfirmModal, paginateRows, renderPager, showToast, withLoading } from "../ui.js";

let tbPage = 1;
const TB_PAGE_SIZE = 8;
let knPage = 1;
const KN_PAGE_SIZE = 6;
let dotPage = 1;
const DOT_PAGE_SIZE = 5;

function slaBadge(k) {
  if (!["moi_tiep_nhan", "dang_xu_ly"].includes(k.trang_thai)) {
    return `<span class="ck-tag ck-tag--ok">Đã kết thúc</span>`;
  }
  if (k.qua_han_sla) {
    return `<span class="ck-tag ck-tag--err">Quá hạn 48h</span>`;
  }
  const h = Number(k.con_lai_gio ?? 0).toFixed(1);
  const cls = Number(h) <= 12 ? "ck-tag--warn" : "ck-tag--info";
  return `<span class="ck-tag ${cls}">Còn ${h}h làm việc</span>`;
}

async function xuLyChonGoiY(maGy, tenDt, onChanged) {
  const resModal = await openConfirmModal({
    title: `Chọn đăng ký đề tài gợi ý ${maGy}`,
    message: `Hệ thống sẽ kiểm tra Điều 1 (≥85% tín chỉ), đối chiếu trùng ngữ nghĩa và giữ chỗ hạn mức GVHD nguyên tử cho đề tài: "${tenDt}". Tiếp tục?`,
    requireReason: false,
    confirmText: "Đăng ký ngay",
  });
  if (!resModal.ok) return;
  try {
    const res = await apiFetch(`/api/ngan-hang-de-tai/${encodeURIComponent(maGy)}/chon`, { method: "POST" });
    showToast(`Đăng ký thành công ${res.ma_de_tai} từ gợi ý ${maGy} (${statusLabel(res.trang_thai)}).`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

async function xuLyTrangThaiGoiY(maGy, ttMoi, onChanged) {
  try {
    await apiFetch(`/api/ngan-hang-de-tai/${encodeURIComponent(maGy)}/trang-thai`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ trang_thai: ttMoi }),
    });
    showToast(`Đã chuyển đề tài gợi ý ${maGy} sang trạng thái '${statusLabel(ttMoi)}'.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

export function resetOperationFilters() {
  for (const id of ["#filter-tb-q", "#filter-tb-nganh", "#filter-tb-tt"]) {
    const el = $(id);
    if (el) el.value = "";
  }
}

function renderTopicBankTable(onChanged) {
  const tbody = $("#tbl-topic-bank tbody");
  if (!tbody) return;
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  const { rows, page, maxPage, total } = paginateRows(store.nganHangDeTai, tbPage, TB_PAGE_SIZE);
  tbPage = page;

  tbody.innerHTML = rows.length
    ? rows
        .map((g) => {
          const canPick = role === "sinh_vien" && g.trang_thai === "mo" && g.da_nhan_suat < g.so_suat;
          const canManage = role === "thu_ky_khoa" || (role === "giang_vien" && g.ma_gv === maLk);
          const btns = [];
          if (canPick) {
            btns.push(`<button class="ck-btn ck-btn--success ck-btn--xs tb-pick" data-ma="${esc(g.ma_goi_y)}" data-ten="${esc(g.ten_de_tai)}">Chọn ĐK</button>`);
          }
          if (canManage && g.trang_thai === "mo") {
            btns.push(`<button class="ck-btn ck-btn--xs tb-toggle" data-ma="${esc(g.ma_goi_y)}" data-tt="dong">Đóng</button>`);
          } else if (canManage && g.trang_thai === "dong" && g.da_nhan_suat < g.so_suat) {
            btns.push(`<button class="ck-btn ck-btn--xs tb-toggle" data-ma="${esc(g.ma_goi_y)}" data-tt="mo">Mở lại</button>`);
          }
          const skills = g.yeu_cau_ky_nang ? `<div class="ck-hint" style="margin:2px 0 0">Kỹ năng: ${esc(g.yeu_cau_ky_nang)}</div>` : "";
          return `
            <tr>
              <td><span class="ck-mono-pill">${esc(g.ma_goi_y)}</span></td>
              <td><b>${esc(g.ten_de_tai)}</b>${skills}</td>
              <td>${esc(g.nganh)}</td>
              <td><span class="mono">${esc(g.ma_gv)}</span> (${g.gv_so_sv_hien_tai}/${g.gv_han_muc})<div class="ck-hint" style="margin:0">${esc(g.ten_gv)}</div></td>
              <td class="mono">${g.da_nhan_suat} / ${g.so_suat}</td>
              <td>${statusTag(g.trang_thai)}</td>
              <td>${btns.length ? `<div class="ck-btn-row--compact">${btns.join("")}</div>` : "-"}</td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="7" class="ck-empty-state">Chưa có đề tài gợi ý phù hợp bộ lọc.</td></tr>`;

  $$(".tb-pick").forEach((b) => {
    b.addEventListener("click", () => xuLyChonGoiY(b.dataset.ma, b.dataset.ten, onChanged));
  });
  $$(".tb-toggle").forEach((b) => {
    b.addEventListener("click", () => xuLyTrangThaiGoiY(b.dataset.ma, b.dataset.tt, onChanged));
  });

  renderPager("#tb-pager", {
    total,
    page,
    maxPage,
    unit: "đề tài gợi ý",
    onPageChange: (next) => {
      tbPage = next;
      renderTopicBankTable(onChanged);
    },
  });
}

export async function taiNganHangDeTai(onChanged) {
  const nganh = $("#filter-tb-nganh")?.value || "";
  const tt = $("#filter-tb-tt")?.value || "";
  const q = $("#filter-tb-q")?.value.trim() || "";
  const qs = new URLSearchParams();
  if (nganh) qs.set("nganh", nganh);
  if (tt) qs.set("trang_thai", tt);
  if (q) qs.set("q", q);
  const url = qs.toString() ? `/api/ngan-hang-de-tai?${qs.toString()}` : "/api/ngan-hang-de-tai";
  const res = await apiFetch(url);
  store.nganHangDeTai = res.danh_sach || [];
  renderTopicBankTable(onChanged);
}

async function xuLyKhieuNaiModal(maKn, trangThaiMoi, onChanged) {
  const labelMap = {
    dang_xu_ly: "Tiếp nhận đang xử lý",
    da_giai_quyet: "Giải quyết & Đóng khiếu nại",
    tu_choi: "Từ chối khiếu nại",
  };
  const resModal = await openConfirmModal({
    title: `${labelMap[trangThaiMoi] || trangThaiMoi}: ${maKn}`,
    message: "Nhập nội dung phản hồi chính thức gửi người khiếu nại (tối thiểu 5 ký tự theo Điều 10 Khoản 2):",
    requireReason: true,
    confirmText: labelMap[trangThaiMoi] || "Xác nhận",
    danger: trangThaiMoi === "tu_choi",
  });
  if (!resModal.ok) return;
  try {
    await apiFetch(`/api/khieu-nai/${encodeURIComponent(maKn)}/xu-ly`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ trang_thai: trangThaiMoi, phan_hoi: resModal.reason }),
    });
    showToast(`Đã cập nhật khiếu nại ${maKn} (${statusLabel(trangThaiMoi)}).`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

function renderKhieuNaiInbox(onChanged) {
  const box = $("#kn-inbox-card");
  if (!box) return;
  const role = store.user?.vai_tro;
  if (role !== "thu_ky_khoa" && role !== "chu_tich_hd") {
    box.classList.add("hidden");
    return;
  }
  box.classList.remove("hidden");
  const openItems = store.khieuNai.filter((k) => ["moi_tiep_nhan", "dang_xu_ly"].includes(k.trang_thai));
  const listEl = $("#kn-inbox-list");
  const detailEl = $("#kn-inbox-detail");

  if (!openItems.length) {
    listEl.innerHTML = `<div class="ck-empty-state">Không có khiếu nại nào đang chờ xử lý.</div>`;
    detailEl.innerHTML = `<div class="ck-empty-state">Tất cả khiếu nại đều đã được giải quyết trong hạn cam kết 48 giờ làm việc.</div>`;
    return;
  }

  if (!openItems.some((k) => k.ma_khieu_nai === store.selectedKhieuNaiMa)) {
    store.selectedKhieuNaiMa = openItems[0].ma_khieu_nai;
  }
  listEl.innerHTML = openItems
    .map(
      (k) => `
      <button type="button" class="ck-inbox__item ${k.ma_khieu_nai === store.selectedKhieuNaiMa ? "is-selected" : ""}" data-ma="${esc(k.ma_khieu_nai)}">
        <div class="ck-inbox__item-top">
          <span class="ck-mono-pill">${esc(k.ma_khieu_nai)}</span>
          ${slaBadge(k)}
        </div>
        <div class="ck-inbox__item-title">${esc(k.tieu_de)}</div>
        <div class="ck-inbox__item-meta">${esc(k.nguoi_gui)} · ${esc(appealTypeLabel(k.loai_khieu_nai))}${k.doi_tuong ? ` · ${esc(k.doi_tuong)}` : ""}</div>
      </button>`
    )
    .join("");

  const cur = openItems.find((k) => k.ma_khieu_nai === store.selectedKhieuNaiMa) || openItems[0];
  detailEl.innerHTML = `
    <div class="ck-card__head">
      <div><span class="ck-mono-pill">${esc(cur.ma_khieu_nai)}</span> <strong style="margin-left:8px">${esc(cur.tieu_de)}</strong></div>
      ${slaBadge(cur)}
    </div>
    <p class="ck-hint"><b>Người gửi:</b> ${esc(cur.nguoi_gui)} (${esc(targetLabel(cur.vai_tro_gui))}) · <b>Loại:</b> ${esc(appealTypeLabel(cur.loai_khieu_nai))} · <b>Đối tượng:</b> <span class="mono">${esc(cur.doi_tuong || "-")}</span></p>
    <p class="ck-hint"><b>Hạn phản hồi 48h:</b> <span class="mono">${esc(cur.han_phan_hoi)}</span></p>
    <p style="font-size:13px;margin:8px 0">${esc(cur.noi_dung)}</p>
    ${cur.phan_hoi ? `<p class="ck-hint"><b>Phản hồi gần nhất:</b> ${esc(cur.phan_hoi)}</p>` : ""}
    <div class="ck-btn-row" style="margin-top:12px">
      <button type="button" class="ck-btn ck-btn--sm kn-act" data-ma="${esc(cur.ma_khieu_nai)}" data-tt="dang_xu_ly">Đánh dấu Đang xử lý</button>
      <button type="button" class="ck-btn ck-btn--success kn-act" data-ma="${esc(cur.ma_khieu_nai)}" data-tt="da_giai_quyet">Giải quyết xong</button>
      <button type="button" class="ck-btn ck-btn--danger kn-act" data-ma="${esc(cur.ma_khieu_nai)}" data-tt="tu_choi">Từ chối</button>
    </div>`;

  $$("#kn-inbox-list .ck-inbox__item").forEach((b) => {
    b.addEventListener("click", () => {
      store.selectedKhieuNaiMa = b.dataset.ma;
      renderKhieuNaiInbox(onChanged);
    });
  });
  $$(".kn-act").forEach((b) => {
    b.addEventListener("click", () => xuLyKhieuNaiModal(b.dataset.ma, b.dataset.tt, onChanged));
  });
}

function renderKhieuNaiTable() {
  const tbody = $("#tbl-khieu-nai tbody");
  if (!tbody) return;
  const { rows, page, maxPage, total } = paginateRows(store.khieuNai, knPage, KN_PAGE_SIZE);
  knPage = page;
  tbody.innerHTML = rows.length
    ? rows
        .map(
          (k) => `
          <tr>
            <td><span class="ck-mono-pill">${esc(k.ma_khieu_nai)}</span></td>
            <td class="mono">${esc(k.nguoi_gui)}</td>
            <td><b>${esc(k.tieu_de)}</b><div class="ck-hint" style="margin:2px 0 0">${esc(appealTypeLabel(k.loai_khieu_nai))}${k.doi_tuong ? ` · ${esc(k.doi_tuong)}` : ""}</div></td>
            <td>${slaBadge(k)}<div class="ck-hint" style="margin:2px 0 0">${esc(k.han_phan_hoi.slice(0, 16).replace("T", " "))}</div></td>
            <td>${statusTag(k.trang_thai)}</td>
            <td>${esc(k.phan_hoi || "-")}</td>
          </tr>`
        )
        .join("")
    : `<tr><td colspan="6" class="ck-empty-state">Chưa có khiếu nại nào được ghi nhận.</td></tr>`;

  renderPager("#kn-pager", {
    total,
    page,
    maxPage,
    unit: "khiếu nại",
    onPageChange: (next) => {
      knPage = next;
      renderKhieuNaiTable();
    },
  });
}

export async function taiKhieuNai(onChanged) {
  const res = await apiFetch("/api/khieu-nai");
  store.khieuNai = res.danh_sach || [];

  renderKhieuNaiTable();
  renderKhieuNaiInbox(onChanged);
  capNhatSoDemThongBao();
}

function capNhatBoLocDot() {
  const opts =
    `<option value="">Tất cả đợt</option>` +
    store.dotDoAn
      .map((d) => `<option value="${esc(d.ma_dot)}">${esc(d.ma_dot)}${d.la_dot_hien_tai ? " (Hiện tại)" : ""}</option>`)
      .join("");
  for (const selId of ["#filter-dot-dt", "#filter-dot-tk"]) {
    const el = $(selId);
    if (!el) continue;
    const prev = el.value;
    el.innerHTML = opts;
    if (prev && store.dotDoAn.some((d) => d.ma_dot === prev)) {
      el.value = prev;
    }
  }
}

function renderDotDoAnTable(onChanged) {
  const role = store.user?.vai_tro;
  const isTk = role === "thu_ky_khoa";
  const tbodyDot = $("#tbl-dot-do-an tbody");
  if (!tbodyDot) return;
  const { rows, page, maxPage, total } = paginateRows(store.dotDoAn, dotPage, DOT_PAGE_SIZE);
  dotPage = page;
  tbodyDot.innerHTML = rows.length
    ? rows
        .map((d) => {
          const btns = [];
          if (isTk && d.trang_thai === "dang_mo" && !d.la_dot_hien_tai) {
            btns.push(`<button class="ck-btn ck-btn--xs dot-act-btn" data-ma="${esc(d.ma_dot)}">Kích hoạt</button>`);
          }
          if (isTk && d.trang_thai === "dang_mo") {
            btns.push(`<button class="ck-btn ck-btn--danger ck-btn--xs dot-close-btn" data-ma="${esc(d.ma_dot)}">Đóng học kỳ</button>`);
          }
          return `
            <tr>
              <td><span class="ck-mono-pill">${esc(d.ma_dot)}</span>${d.la_dot_hien_tai ? ` <span class="ck-tag ck-tag--ok">Hiện tại</span>` : ""}</td>
              <td class="mono">${esc(d.ngay_bat_dau)} → ${esc(d.ngay_ket_thuc)}</td>
              <td class="mono">${d.so_hoat_dong} hoạt động / ${d.so_luu_tru} lưu trữ</td>
              <td>${statusTag(d.trang_thai)}</td>
              <td>${btns.length ? `<div class="ck-btn-row--compact">${btns.join("")}</div>` : "-"}</td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Chưa có đợt đồ án nào.</td></tr>`;

  $$(".dot-act-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/dot-do-an/${encodeURIComponent(b.dataset.ma)}/kich-hoat`, { method: "POST" });
        showToast(`Đã đặt ${b.dataset.ma} làm đợt hiện tại.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $$(".dot-close-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      const maDot = b.dataset.ma;
      const resModal = await openConfirmModal({
        title: `Đóng học kỳ & Lưu trữ đợt ${maDot}`,
        message: "Thao tác này sẽ chuyển toàn bộ đề tài đã duyệt của đợt sang trạng thái 'Lưu trữ' (vẫn giữ lại để chống trùng 3 kỳ) và giải phóng hạn mức GVHD về đúng thực tế hoạt động. Ghi chú đóng đợt:",
        requireReason: false,
        confirmText: "Xác nhận Đóng học kỳ",
        danger: true,
      });
      if (!resModal.ok) return;
      try {
        const r = await apiFetch(`/api/dot-do-an/${encodeURIComponent(maDot)}/dong`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ghi_chu: resModal.reason || "Đóng tổng kết học kỳ" }),
        });
        showToast(`Đã đóng đợt ${maDot}: lưu trữ ${r.so_de_tai_luu_tru} đề tài và giải phóng hạn mức GVHD.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  renderPager("#dot-pager", {
    total,
    page,
    maxPage,
    unit: "đợt đồ án",
    onPageChange: (next) => {
      dotPage = next;
      renderDotDoAnTable(onChanged);
    },
  });
}

export async function taiQuanTriDot(onChanged) {
  const [dotRes, mocRes] = await Promise.all([apiFetch("/api/dot-do-an"), apiFetch("/api/moc-tien-do")]);
  store.dotDoAn = dotRes.danh_sach || [];
  store.dotHienTai = dotRes.dot_hien_tai || "";
  capNhatBoLocDot();

  const badge = $("#term-active-badge");
  if (badge) badge.textContent = `Đợt hiện tại: ${store.dotHienTai || "-"}`;
  const pill = $("#header-term-pill");
  if (pill) pill.textContent = `Đợt: ${store.dotHienTai || "-"}`;

  renderDotDoAnTable(onChanged);

  const tbodyMoc = $("#tbl-cau-hinh-moc tbody");
  if (tbodyMoc) {
    const isTk = store.user?.vai_tro === "thu_ky_khoa";
    const mocs = mocRes.danh_sach || [];
    tbodyMoc.innerHTML = mocs
      .map(
        (m) => `
        <tr data-moc="${esc(m.ma_moc)}">
          <td><span class="ck-mono-pill">${esc(m.ma_moc)}</span></td>
          <td>${esc(m.ten_moc)}</td>
          <td>${isTk ? `<input type="date" class="ck-inline-input moc-date-inp" value="${esc(m.han_nop)}" />` : `<span class="mono">${esc(m.han_nop)}</span>`}</td>
          <td>${isTk ? `<button type="button" class="ck-btn ck-btn--sm moc-save-btn" data-moc="${esc(m.ma_moc)}">Lưu</button>` : "-"}</td>
        </tr>`
      )
      .join("");

    $$(".moc-save-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const tr = b.closest("tr");
        const hanMoi = tr.querySelector(".moc-date-inp")?.value;
        if (!hanMoi) return;
        try {
          await apiFetch(`/api/moc-tien-do/${encodeURIComponent(b.dataset.moc)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ han_nop: hanMoi }),
          });
          showToast(`Đã cập nhật hạn mốc ${b.dataset.moc} thành ${hanMoi}.`, "ok");
          await onChanged();
        } catch (e) {
          showToast(e.message, "err");
        }
      });
    });
  }
}

export async function taiVanHanhVaNganHang(onChanged) {
  await Promise.all([taiNganHangDeTai(onChanged), taiKhieuNai(onChanged), taiQuanTriDot(onChanged)]);
}

export function bindOperationEvents(onChanged) {
  $("#filter-tb-nganh")?.addEventListener("change", () => { tbPage = 1; taiNganHangDeTai(onChanged); });
  $("#filter-tb-tt")?.addEventListener("change", () => { tbPage = 1; taiNganHangDeTai(onChanged); });
  let tTb = null;
  $("#filter-tb-q")?.addEventListener("input", () => {
    clearTimeout(tTb);
    tTb = setTimeout(() => { tbPage = 1; taiNganHangDeTai(onChanged); }, 250);
  });
  $("#btn-reload-kn")?.addEventListener("click", () => taiKhieuNai(onChanged));

  $("#form-tao-goi-y")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-tao-goi-y"), "Đang đăng...", async () => {
      try {
        const res = await apiFetch("/api/ngan-hang-de-tai", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ten_de_tai: $("#gy-ten").value.trim(),
            tom_tat: $("#gy-tom-tat").value.trim(),
            nganh: $("#gy-nganh").value,
            yeu_cau_ky_nang: $("#gy-ky-nang").value.trim(),
            so_suat: Number($("#gy-suat").value),
            ma_gv: $("#gy-gv")?.value.trim() || null,
          }),
        });
        $("#gy-ten").value = "";
        $("#gy-tom-tat").value = "";
        closeAllFormDrawers();
        showToast(`Đã đăng đề tài gợi ý ${res.ma_goi_y} vào Ngân hàng đề tài.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#form-khieu-nai")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-gui-kn"), "Đang gửi...", async () => {
      try {
        const res = await apiFetch("/api/khieu-nai", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            loai_khieu_nai: $("#kn-loai").value,
            doi_tuong: $("#kn-doi-tuong").value.trim(),
            tieu_de: $("#kn-tieu-de").value.trim(),
            noi_dung: $("#kn-noi-dung").value.trim(),
          }),
        });
        $("#kn-tieu-de").value = "";
        $("#kn-noi-dung").value = "";
        $("#kn-doi-tuong").value = "";
        closeAllFormDrawers();
        showToast(`Đã gửi khiếu nại ${res.ma_khieu_nai} (hạn phản hồi 48h: ${res.han_phan_hoi}).`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#form-tao-dot")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-tao-dot"), "Đang tạo...", async () => {
      try {
        const res = await apiFetch("/api/dot-do-an", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ma_dot: $("#dot-ma").value.trim(),
            ten_dot: $("#dot-ten").value.trim(),
            ngay_bat_dau: $("#dot-start").value,
            ngay_ket_thuc: $("#dot-end").value,
            dat_lam_hien_tai: true,
          }),
        });
        $("#dot-ma").value = "";
        $("#dot-ten").value = "";
        closeAllFormDrawers();
        showToast(`Đã tạo đợt mới ${res.ma_dot} và đặt làm đợt hiện tại.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });
}
