/**
 * Milestones Timeline + Master-Detail Extension Queue + AI Assistant Chat + Paginated Audit Log.
 */
import {
  $,
  $$,
  actionLabel,
  apiFetch,
  esc,
  formatAgentResult,
  formatAuditDetail,
  reminderTypeLabel,
  showBox,
  statusTag,
  store,
  targetLabel,
} from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";
import { closeAllFormDrawers, openConfirmModal, paginateRows, renderPager, showToast, withLoading } from "../ui.js";
import { taiVeMinhChung, taiVeTaiLieuNopBai, xemMinhChungGiaHan, xemTaiLieuNopBai } from "./docViewer.js";

let logPage = 1;
const LOG_PAGE_SIZE = 20;
let nbGvPage = 1;
const NB_GV_PAGE_SIZE = 6;
let ghPage = 1;
const GH_PAGE_SIZE = 6;
let nmPage = 1;
const NM_PAGE_SIZE = 8;
let dxPage = 1;
const DX_PAGE_SIZE = 6;
const AG_PLACEHOLDER_HTML = `<div id="ag-empty-placeholder" class="ck-chat-empty">Kết quả tra cứu dữ liệu hoặc đề xuất thao tác chờ xác nhận sẽ hiển thị tại đây.</div>`;

export function resetExtensionAgentView() {
  logPage = 1;
  nbGvPage = 1;
  ghPage = 1;
  nmPage = 1;
  dxPage = 1;
  for (const id of ["#log-q", "#log-action", "#filter-moc-gv", "#ag-prompt"]) {
    const el = $(id);
    if (el) el.value = "";
  }
  const thread = $("#ag-thread");
  if (thread) thread.innerHTML = AG_PLACEHOLDER_HTML;
  for (const id of ["#ag-result", "#nm-result"]) {
    const el = $(id);
    if (el) {
      el.innerHTML = "";
      el.classList.add("hidden");
    }
  }
}

async function xuLyDuyetGiaHan(id, chapNhan, onChanged) {
  const resModal = chapNhan
    ? await openConfirmModal({
        title: `Phê duyệt gia hạn #${id}`,
        message: "Khi duyệt, hạn nộp hiệu lực của sinh viên sẽ tự động được cộng thêm số ngày đã xin.",
        requireReason: false,
        confirmText: "Phê duyệt & Cộng hạn",
      })
    : await openConfirmModal({
        title: `Từ chối gia hạn #${id}`,
        message: "Vui lòng nhập lý do từ chối để sinh viên nắm rõ theo Điều 10:",
        requireReason: true,
        confirmText: "Từ chối đơn",
        danger: true,
      });
  if (!resModal.ok) return;

  try {
    await apiFetch(`/api/gia-han/${id}/duyet`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chap_nhan: chapNhan,
        nguoi_duyet: store.user?.ten_dang_nhap || "thuky",
        ghi_chu: resModal.reason || "Đã duyệt gia hạn",
      }),
    });
    showToast(chapNhan ? `Đã duyệt đơn #${id} và nới hạn nộp.` : `Đã từ chối đơn #${id}.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

async function xuLyDanhGiaNopBai(id, danhGia, onChanged) {
  const isOk = danhGia === "dat";
  const resModal = await openConfirmModal({
    title: isOk ? `Đánh giá ĐẠT bài nộp #${id}` : `Yêu cầu chỉnh sửa bài nộp #${id}`,
    message: isOk
      ? "Ghi nhận nhận xét chuyên môn (tùy chọn) cho sinh viên:"
      : "Sinh viên sẽ chưa đủ điều kiện ra hội đồng cho đến khi nộp lại bản sửa. Vui lòng nhập nhận xét chi tiết:",
    requireReason: !isOk,
    confirmText: isOk ? "Xác nhận Đạt" : "Gửi yêu cầu sửa",
    danger: !isOk,
  });
  if (!resModal.ok) return;
  try {
    await apiFetch(`/api/nop-bai/${id}/danh-gia`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        danh_gia: danhGia,
        nhan_xet: resModal.reason || (isOk ? "Đạt yêu cầu chuyên môn" : ""),
      }),
    });
    showToast(isOk ? `Đã chấm Đạt cho bài nộp #${id}.` : `Đã gửi yêu cầu sửa cho bài nộp #${id}.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

async function xuLyYKienGvGiaHan(id, dongThuan, onChanged) {
  const resModal = await openConfirmModal({
    title: dongThuan ? `GVHD đồng thuận gia hạn #${id}` : `GVHD không đồng thuận gia hạn #${id}`,
    message: dongThuan
      ? "Ghi chú thêm về tiến độ sinh viên (tùy chọn) để Thư ký/Chủ tịch HĐ tham khảo:"
      : "Vui lòng nêu rõ lý do không đồng thuận:",
    requireReason: !dongThuan,
    confirmText: dongThuan ? "Gửi ý kiến Đồng thuận" : "Gửi ý kiến Không đồng thuận",
    danger: !dongThuan,
  });
  if (!resModal.ok) return;
  try {
    await apiFetch(`/api/gia-han/${id}/y-kien-gv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        dong_thuan: dongThuan,
        ghi_chu: resModal.reason || (dongThuan ? "GVHD xác nhận tiến độ, đồng thuận gia hạn" : ""),
      }),
    });
    showToast(`Đã ghi nhận ý kiến GVHD cho đơn #${id}.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

function renderBaiNopPhuTrachTable(onChanged) {
  const role = store.user?.vai_tro;
  const canGrade = role === "giang_vien" || role === "thu_ky_khoa";
  const { rows, page, maxPage, total } = paginateRows(store.nopBaiGv, nbGvPage, NB_GV_PAGE_SIZE);
  nbGvPage = page;

  $("#tbl-nop-bai-gv tbody").innerHTML = rows.length
    ? rows
        .map((n) => {
          const btns = [];
          if (n.co_tep_luu) {
            btns.push(`<button type="button" class="ck-btn ck-btn--xs nb-view-doc" data-id="${n.id}" title="Xem trước PDF">Xem PDF</button>`);
            btns.push(`<button type="button" class="ck-btn ck-btn--xs nb-dl-doc" data-id="${n.id}" data-name="${esc(n.ten_tep)}" title="Tải tệp PDF gốc">Tải</button>`);
          }
          if (canGrade) {
            btns.push(`<button type="button" class="ck-btn ck-btn--success ck-btn--xs nb-gv-act" data-id="${n.id}" data-dg="dat" title="Chấm đạt mốc">Đạt</button>`);
            btns.push(`<button type="button" class="ck-btn ck-btn--danger ck-btn--xs nb-gv-act" data-id="${n.id}" data-dg="yeu_cau_sua" title="Yêu cầu chỉnh sửa">Sửa</button>`);
          }
          const actionHtml = btns.length ? `<div class="ck-btn-row--compact">${btns.join("")}</div>` : "-";
          return `
          <tr>
            <td class="mono">${esc(n.ma_sv)}<div class="ck-hint" style="margin:0">${esc(n.ho_ten_sv)}</div></td>
            <td><span class="ck-mono-pill">${esc(n.ma_de_tai)}</span> ${esc(n.ten_de_tai)}</td>
            <td><span class="ck-mono-pill">${esc(n.ma_moc)}</span> ${statusTag(n.trang_thai)}</td>
            <td>${n.ten_tep ? `${esc(n.ten_tep)} (${n.dat_chuan_docx ? "Đạt" : `${n.tong_loi_docx} lỗi`})` : esc(n.ghi_chu || "-")}</td>
            <td>${statusTag(n.danh_gia_gv)}${n.nhan_xet_gv ? `<div class="ck-hint" style="margin:2px 0 0">${esc(n.nhan_xet_gv)}</div>` : ""}</td>
            <td>${actionHtml}</td>
          </tr>`;
        })
        .join("")
    : `<tr><td colspan="6" class="ck-empty-state">Chưa có bài nộp mốc nào trong phạm vi phụ trách.</td></tr>`;

  $$(".nb-gv-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDanhGiaNopBai(Number(b.dataset.id), b.dataset.dg, onChanged));
  });
  $$(".nb-view-doc").forEach((b) => {
    b.addEventListener("click", () => xemTaiLieuNopBai(Number(b.dataset.id), b));
  });
  $$(".nb-dl-doc").forEach((b) => {
    b.addEventListener("click", () => taiVeTaiLieuNopBai(Number(b.dataset.id), b.dataset.name, b));
  });

  renderPager("#nb-gv-pager", {
    total,
    page,
    maxPage,
    unit: "bài nộp",
    onPageChange: (next) => {
      nbGvPage = next;
      renderBaiNopPhuTrachTable(onChanged);
    },
  });
}

export async function taiBaiNopPhuTrach(onChanged) {
  const card = $("#gv-submissions-card");
  const role = store.user?.vai_tro;
  if (!card || !["giang_vien", "thu_ky_khoa", "chu_tich_hd"].includes(role)) {
    card?.classList.add("hidden");
    return;
  }
  card.classList.remove("hidden");
  const moc = $("#filter-moc-gv")?.value || "";
  const url = moc ? `/api/nop-bai/phu-trach?ma_moc=${encodeURIComponent(moc)}` : "/api/nop-bai/phu-trach";
  const data = await apiFetch(url);
  store.nopBaiGv = data.danh_sach || [];
  renderBaiNopPhuTrachTable(onChanged);
}

function renderGiaHanInbox(onChanged) {
  const box = $("#gh-inbox-card");
  if (!box) return;
  const role = store.user?.vai_tro;
  if (role !== "thu_ky_khoa" && role !== "chu_tich_hd") {
    box.classList.add("hidden");
    return;
  }
  const pending = store.giaHan.filter((g) => g.trang_thai === "cho_duyet");
  box.classList.remove("hidden");

  const listEl = $("#gh-inbox-list");
  const detailEl = $("#gh-inbox-detail");
  if (!pending.length) {
    listEl.innerHTML = `<div class="ck-empty-state">Hàng đợi gia hạn trống.</div>`;
    detailEl.innerHTML = `<div class="ck-empty-state">Không còn đơn xin gia hạn nào đang chờ phê duyệt.</div>`;
    return;
  }
  if (!pending.some((g) => g.id === store.selectedGiaHanId)) {
    store.selectedGiaHanId = pending[0].id;
  }
  listEl.innerHTML = pending
    .map(
      (g) => `
      <button type="button" class="ck-inbox__item ${g.id === store.selectedGiaHanId ? "is-selected" : ""}" data-id="${g.id}">
        <div class="ck-inbox__item-top">
          <span class="ck-mono-pill">#${g.id} · ${esc(g.ma_moc)}</span>
          <span class="ck-tag ck-tag--warn">+${g.so_ngay_xin} ngày</span>
        </div>
        <div class="ck-inbox__item-title">Sinh viên ${esc(g.ma_sv)}</div>
        <div class="ck-inbox__item-meta">${esc(g.ly_do)}</div>
      </button>`
    )
    .join("");

  const cur = pending.find((g) => g.id === store.selectedGiaHanId) || pending[0];
  const mcHtml = cur.tep_minh_chung
    ? `<div class="ck-hint" style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
         <span><b>Minh chứng đính kèm:</b> ${esc(cur.tep_minh_chung)} · <code>SHA256: ${esc((cur.sha256_minh_chung || "").slice(0, 12))}...</code></span>
         ${cur.co_minh_chung ? `<button type="button" class="ck-btn ck-btn--sm gh-view-mc" data-id="${cur.id}" data-name="${esc(cur.tep_minh_chung)}">Xem minh chứng</button><button type="button" class="ck-btn ck-btn--sm gh-dl-mc" data-id="${cur.id}" data-name="${esc(cur.tep_minh_chung)}">Tải về</button>` : ""}
       </div>`
    : "";
  const gvOpHtml = `<p class="ck-hint"><b>Ý kiến GVHD:</b> ${statusTag(cur.y_kien_gv || "chua_co_y_kien")} ${cur.ghi_chu_gv ? `· "${esc(cur.ghi_chu_gv)}"` : ""}</p>`;
  detailEl.innerHTML = `
    <div class="ck-card__head">
      <div><span class="ck-mono-pill">#${cur.id}</span> <strong style="margin-left:8px">${esc(cur.ma_sv)} · Mốc ${esc(cur.ma_moc)}</strong></div>
      ${statusTag(cur.trang_thai)}
    </div>
    <p class="ck-hint"><b>Mã đề tài:</b> <span class="mono">${esc(cur.ma_de_tai)}</span> · <b>Số ngày xin:</b> ${cur.so_ngay_xin} ngày (quy định 1–7 ngày)</p>
    <p style="font-size:13px;margin:8px 0"><b>Lý do chính đáng:</b> ${esc(cur.ly_do)}</p>
    ${mcHtml}
    ${gvOpHtml}
    <div class="ck-btn-row" style="margin-top:12px">
      <button type="button" class="ck-btn ck-btn--success gh-inbox-act" data-id="${cur.id}" data-ok="1">Phê duyệt &amp; Cộng +${cur.so_ngay_xin} ngày</button>
      <button type="button" class="ck-btn ck-btn--danger gh-inbox-act" data-id="${cur.id}" data-ok="0">Từ chối</button>
    </div>`;

  $$("#gh-inbox-list .ck-inbox__item").forEach((b) => {
    b.addEventListener("click", () => {
      store.selectedGiaHanId = Number(b.dataset.id);
      renderGiaHanInbox(onChanged);
    });
  });
  $$(".gh-inbox-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDuyetGiaHan(Number(b.dataset.id), b.dataset.ok === "1", onChanged));
  });
  $$(".gh-view-mc").forEach((b) => {
    b.addEventListener("click", () => xemMinhChungGiaHan(Number(b.dataset.id), b.dataset.name, b));
  });
  $$(".gh-dl-mc").forEach((b) => {
    b.addEventListener("click", () => taiVeMinhChung(Number(b.dataset.id), b.dataset.name, b));
  });
}

function renderNhacMocTable() {
  const { rows, page, maxPage, total } = paginateRows(store.nhacMoc, nmPage, NM_PAGE_SIZE);
  nmPage = page;
  $("#tbl-nhac-moc tbody").innerHTML = rows.length
    ? rows
        .map(
          (x) =>
            `<tr><td class="mono">${esc(x.ma_sv)}</td><td><span class="ck-mono-pill">${esc(x.ma_moc)}</span></td><td>${esc(reminderTypeLabel(x.loai_nhac))}</td><td class="mono">${esc(x.ngay_gui)}</td><td>${esc(x.noi_dung)}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Chưa có lịch sử nhắc mốc nào.</td></tr>`;

  renderPager("#nm-pager", {
    total,
    page,
    maxPage,
    unit: "lượt nhắc",
    onPageChange: (next) => {
      nmPage = next;
      renderNhacMocTable();
    },
  });
}

function renderGiaHanTable(onChanged) {
  const { rows, page, maxPage, total } = paginateRows(store.giaHan, ghPage, GH_PAGE_SIZE);
  ghPage = page;
  $("#tbl-gia-han tbody").innerHTML = rows.length
    ? rows
        .map((g) => {
          const role = store.user?.vai_tro;
          const canReview = g.trang_thai === "cho_duyet" && (role === "thu_ky_khoa" || role === "chu_tich_hd");
          const canGvOpine = g.trang_thai === "cho_duyet" && role === "giang_vien";
          let actions = esc(g.nguoi_duyet || (g.trang_thai === "cho_duyet" ? "Chờ phê duyệt" : "-"));
          if (canReview) {
            actions = `<div class="ck-btn-row--compact"><button class="ck-btn ck-btn--success ck-btn--xs gh-act" data-id="${g.id}" data-ok="1">Duyệt</button><button class="ck-btn ck-btn--danger ck-btn--xs gh-act" data-id="${g.id}" data-ok="0">Từ chối</button></div>`;
          } else if (canGvOpine) {
            actions = `<div class="ck-btn-row--compact"><button class="ck-btn ck-btn--success ck-btn--xs gh-gv-op" data-id="${g.id}" data-ok="1">Đồng thuận</button><button class="ck-btn ck-btn--danger ck-btn--xs gh-gv-op" data-id="${g.id}" data-ok="0">Không ĐT</button></div>`;
          }
          const mcBtn = g.co_minh_chung
            ? ` <button type="button" class="ck-btn ck-btn--xs gh-view-mc" data-id="${g.id}" data-name="${esc(g.tep_minh_chung)}">Xem MC</button>`
            : "";
          const mcNote = g.tep_minh_chung ? `<div class="ck-hint" style="margin:2px 0 0">Minh chứng: ${esc(g.tep_minh_chung)}${mcBtn}</div>` : "";
          const gvNote = g.y_kien_gv && g.y_kien_gv !== "chua_co_y_kien" ? `<div style="margin-top:4px">${statusTag(g.y_kien_gv)}</div>` : "";
          return `<tr><td class="mono">#${g.id}</td><td class="mono">${esc(g.ma_sv)}</td><td><span class="ck-mono-pill">${esc(g.ma_moc)}</span></td><td>${g.so_ngay_xin} ngày</td><td>${esc(g.ly_do)}${mcNote}${gvNote}</td><td>${statusTag(g.trang_thai)}</td><td>${actions}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="7" class="ck-empty-state">Chưa có đơn xin gia hạn nào.</td></tr>`;

  $$(".gh-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDuyetGiaHan(Number(b.dataset.id), b.dataset.ok === "1", onChanged));
  });
  $$(".gh-gv-op").forEach((b) => {
    b.addEventListener("click", () => xuLyYKienGvGiaHan(Number(b.dataset.id), b.dataset.ok === "1", onChanged));
  });
  $$("#tbl-gia-han .gh-view-mc").forEach((b) => {
    b.addEventListener("click", () => xemMinhChungGiaHan(Number(b.dataset.id), b.dataset.name, b));
  });

  renderPager("#gh-pager", {
    total,
    page,
    maxPage,
    unit: "đơn gia hạn",
    onPageChange: (next) => {
      ghPage = next;
      renderGiaHanTable(onChanged);
    },
  });
}

export async function taiNhacMocVaGiaHan(onChanged) {
  const [ls, gh] = await Promise.all([apiFetch("/api/nhac-moc/lich-su?limit=200"), apiFetch("/api/gia-han")]);
  store.nhacMoc = ls.danh_sach || [];
  store.giaHan = gh.danh_sach || [];

  renderNhacMocTable();
  renderGiaHanTable(onChanged);
  renderGiaHanInbox(onChanged);
  await taiBaiNopPhuTrach(onChanged);
  capNhatSoDemThongBao();
}

function renderDeXuatTable(onChanged) {
  const { rows, page, maxPage, total } = paginateRows(store.deXuat, dxPage, DX_PAGE_SIZE);
  dxPage = page;

  $("#tbl-de-xuat tbody").innerHTML = rows.length
    ? rows
        .map((d) => {
          const role = store.user?.vai_tro;
          const maLk = store.user?.ma_lien_ket;
          const canSvConfirm =
            role === "sinh_vien" &&
            d.nguoi_yeu_cau === maLk &&
            ["xin_gia_han", "dang_ky_de_tai"].includes(d.hanh_dong);
          const canConfirm = d.trang_thai === "cho_xac_nhan" && (role === "thu_ky_khoa" || canSvConfirm);
          const btn = canConfirm
            ? `<div class="ck-btn-row--compact"><button class="ck-btn ck-btn--success ck-btn--xs ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="1">Xác nhận</button><button class="ck-btn ck-btn--danger ck-btn--xs ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="0">Hủy</button></div>`
            : esc(d.nguoi_xu_ly || (d.trang_thai === "cho_xac_nhan" ? "Chờ xác nhận" : "-"));
          return `<tr><td><span class="ck-mono-pill">${esc(d.ma_xac_nhan)}</span></td><td>${esc(actionLabel(d.hanh_dong))}</td><td>${esc(d.mo_ta)}</td><td>${statusTag(d.trang_thai)}</td><td>${btn}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Chưa có đề xuất thao tác nào.</td></tr>`;

  $$(".ag-cfm").forEach((b) => {
    b.addEventListener("click", async () => {
      const ok = b.dataset.ok === "1";
      const resModal = await openConfirmModal({
        title: ok ? `Xác nhận thực thi ${b.dataset.id}` : `Hủy đề xuất ${b.dataset.id}`,
        message: ok
          ? "Thao tác ghi sẽ được thực thi vào dữ liệu chính thức ngay bây giờ."
          : "Đề xuất này sẽ bị hủy và không làm thay đổi dữ liệu hệ thống.",
        requireReason: false,
        confirmText: ok ? "Thực thi ngay" : "Hủy đề xuất",
        danger: !ok,
      });
      if (!resModal.ok) return;
      try {
        await apiFetch(`/api/agent/xac-nhan/${encodeURIComponent(b.dataset.id)}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: ok, nguoi_xac_nhan: store.user?.ten_dang_nhap || "thuky" }),
        });
        showToast(ok ? `Đã thực thi ${b.dataset.id}.` : `Đã hủy ${b.dataset.id}.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  renderPager("#dx-pager", {
    total,
    page,
    maxPage,
    unit: "đề xuất",
    onPageChange: (next) => {
      dxPage = next;
      renderDeXuatTable(onChanged);
    },
  });
}

export async function taiAgentDeXuat(onChanged) {
  const dx = await apiFetch("/api/agent/de-xuat");
  store.deXuat = dx.danh_sach || [];
  renderDeXuatTable(onChanged);
  capNhatSoDemThongBao();
}

export async function taiNhatKy() {
  const qVal = $("#log-q")?.value.trim() || "";
  const act = $("#log-action")?.value || "";
  const params = new URLSearchParams({ page: String(logPage), page_size: String(LOG_PAGE_SIZE) });
  if (qVal) params.set("q", qVal);
  if (act) params.set("hanh_dong", act);

  const log = await apiFetch(`/api/nhat-ky?${params.toString()}`);
  const rows = log.danh_sach || [];
  const tongSo = log.tong_so ?? rows.length;
  const maxPage = Math.max(1, Math.ceil(tongSo / LOG_PAGE_SIZE));
  if (logPage > maxPage) logPage = maxPage;

  $("#tbl-nhat-ky tbody").innerHTML = rows.length
    ? rows
        .map(
          (l) =>
            `<tr><td class="mono">${esc(l.thoi_gian)}</td><td><b>${esc(targetLabel(l.nguoi_thuc_hien))}</b></td><td><span class="ck-tag ck-tag--info">${esc(actionLabel(l.hanh_dong))}</span></td><td>${esc(targetLabel(l.doi_tuong))}</td><td><span class="ck-cell-code">${esc(formatAuditDetail(l.chi_tiet_json))}</span></td></tr>`
        )
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Không có bản ghi nhật ký phù hợp.</td></tr>`;

  renderPager("#log-pager", {
    total: tongSo,
    page: logPage,
    maxPage,
    unit: "sự kiện",
    onPageChange: (next) => {
      logPage = next;
      taiNhatKy();
    },
  });
}

function appendAgentMessage(role, html) {
  const thread = $("#ag-thread");
  $("#ag-empty-placeholder")?.remove();
  thread.classList.remove("hidden");
  const msg = document.createElement("div");
  msg.className = `ck-chat-msg ck-chat-msg--${role}`;
  msg.innerHTML = html;
  thread.appendChild(msg);
  thread.scrollTop = thread.scrollHeight;
}

export function bindExtensionAgentEvents(onChanged) {
  $("#form-nhac-moc")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#nm-result");
    const btn = ev.currentTarget.querySelector('button[type="submit"]');
    await withLoading(btn, "Đang quét...", async () => {
      try {
        const res = await apiFetch("/api/nhac-moc/chay", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ngay_tham_chieu: $("#nm-ngay").value,
            so_ngay_truoc: Number($("#nm-truoc").value),
          }),
        });
        showBox(
          box,
          `<b>Ngày ${esc(res.ngay_tham_chieu)}:</b> Gửi mới <b>${res.so_gui_moi}</b> thông báo · Bỏ qua trùng: <b>${res.so_bo_qua_trung}</b> (sắp đến hạn: ${res.so_sap_den_han}, nộp trễ: ${res.so_nop_tre}).`,
          "ck-result-ok"
        );
        showToast(`Đã quét nhắc mốc ngày ${res.ngay_tham_chieu}.`, "ok");
        await onChanged();
      } catch (e) {
        showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
      }
    });
  });

  $("#filter-moc-gv")?.addEventListener("change", () => { nbGvPage = 1; taiBaiNopPhuTrach(onChanged); });

  $("#form-gia-han")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const btn = ev.currentTarget.querySelector('button[type="submit"]');
    await withLoading(btn, "Đang gửi...", async () => {
      try {
        const fileInput = $("#gh-file");
        const f = fileInput?.files?.[0];
        const ngayXin = $("#gh-ngay-xin")?.value || "";
        if (f) {
          const fd = new FormData();
          fd.append("ma_sv", $("#gh-sv").value.trim());
          fd.append("ma_moc", $("#gh-moc").value);
          fd.append("so_ngay_xin", String(Number($("#gh-ngay").value)));
          fd.append("ly_do", $("#gh-ly-do").value.trim());
          if (ngayXin) fd.append("ngay_xin_tham_chieu", ngayXin);
          fd.append("file", f);
          await apiFetch("/api/gia-han", { method: "POST", body: fd });
        } else {
          const payload = {
            ma_sv: $("#gh-sv").value.trim(),
            ma_moc: $("#gh-moc").value,
            so_ngay_xin: Number($("#gh-ngay").value),
            ly_do: $("#gh-ly-do").value.trim(),
          };
          if (ngayXin) payload.ngay_xin_tham_chieu = ngayXin;
          await apiFetch("/api/gia-han", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
        }
        $("#gh-ly-do").value = "";
        if (fileInput) fileInput.value = "";
        closeAllFormDrawers();
        showToast("Đã gửi yêu cầu gia hạn vào hàng đợi chờ duyệt.", "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $$(".agent-sample").forEach((b) => {
    b.addEventListener("click", () => {
      $("#ag-prompt").value = b.dataset.q;
      $("#form-agent").dispatchEvent(new Event("submit"));
    });
  });

  $("#form-agent")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const q = $("#ag-prompt").value.trim();
    if (!q) return;
    $("#ag-prompt").value = "";
    appendAgentMessage("user", esc(q));
    await withLoading($("#btn-agent-submit"), "Đang xử lý...", async () => {
      try {
        const res = await apiFetch("/api/agent/nhiem-vu", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            yeu_cau: q,
            nguoi_yeu_cau: $("#ag-user").value.trim(),
          }),
        });
        const badge = res.bi_chan
          ? `<span class="ck-tag ck-tag--err">Đã chặn an toàn</span>`
          : res.can_xac_nhan
            ? `<span class="ck-tag ck-tag--warn">Chờ xác nhận</span>`
            : `<span class="ck-tag ck-tag--ok">Hoàn tất đọc</span>`;
        const formatted = res.ket_qua ? formatAgentResult(res.ket_qua) : "";
        const extra = formatted ? `<div class="ck-hint" style="margin:6px 0 0;white-space:pre-wrap;color:var(--ck-text-strong)">${esc(formatted)}</div>` : "";
        appendAgentMessage("bot", `<div style="margin-bottom:4px">${badge}</div><div>${esc(res.thong_bao)}</div>${extra}`);
        await onChanged();
      } catch (e) {
        appendAgentMessage("bot", `<span style="color:var(--ck-status-err)"><b>Lỗi:</b> ${esc(e.message)}</span>`);
      }
    });
  });

  $("#btn-reload-agent")?.addEventListener("click", () => taiAgentDeXuat(onChanged));
  $("#btn-reload-log")?.addEventListener("click", taiNhatKy);
  $("#log-action")?.addEventListener("change", () => { logPage = 1; taiNhatKy(); });
  let tLog = null;
  $("#log-q")?.addEventListener("input", () => {
    clearTimeout(tLog);
    tLog = setTimeout(() => { logPage = 1; taiNhatKy(); }, 250);
  });
}
