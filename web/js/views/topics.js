/**
 * Topic Registration, Similarity Check, GVHD Quotas, Master-Detail Inbox, Cancel & Pagination.
 */
import { $, $$, apiFetch, dupLevelLabel, esc, showBox, statusLabel, statusTag, store } from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";
import { closeAllFormDrawers, openConfirmModal, paginateRows, renderPager, showToast, withLoading } from "../ui.js";

let dtPage = 1;
const DT_PAGE_SIZE = 20;
let gvPage = 1;
const GV_PAGE_SIZE = 8;

export function resetTopicFilters() {
  dtPage = 1;
  gvPage = 1;
  for (const id of ["#filter-q-dt", "#filter-dot-dt", "#filter-tt-dt", "#filter-nganh-dt"]) {
    const el = $(id);
    if (el) el.value = "";
  }
  const dkRes = $("#dk-result");
  if (dkRes) {
    dkRes.innerHTML = "";
    dkRes.classList.add("hidden");
  }
  const chk = $("#dk-ngoai-le");
  if (chk) chk.checked = false;
}

function renderGiangVienTable() {
  const { rows, page, maxPage, total } = paginateRows(store.giangVien, gvPage, GV_PAGE_SIZE);
  gvPage = page;
  $("#tbl-gv tbody").innerHTML = rows.length
    ? rows
        .map((g) => {
          const full = g.so_sv_hien_tai >= g.han_muc;
          const badge = full
            ? `<span class="ck-tag ck-tag--err">Đã đầy</span>`
            : `<span class="ck-tag ck-tag--ok">Còn ${g.han_muc - g.so_sv_hien_tai}</span>`;
          return `<tr><td><span class="ck-mono-pill">${esc(g.ma_gv)}</span></td><td>${esc(g.ho_ten)}</td><td>${esc(g.nganh)}</td><td class="mono">${g.so_sv_hien_tai} / ${g.han_muc}</td><td>${badge}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Chưa có dữ liệu giảng viên.</td></tr>`;

  renderPager("#gv-pager", {
    total,
    page,
    maxPage,
    unit: "giảng viên",
    onPageChange: (next) => {
      gvPage = next;
      renderGiangVienTable();
    },
  });
}

export async function taiGiangVien() {
  const data = await apiFetch("/api/giang-vien");
  store.giangVien = data.danh_sach || [];
  const select = $("#dk-gv");
  const prev = select.value;
  select.innerHTML = store.giangVien
    .map((g) => `<option value="${esc(g.ma_gv)}">${esc(g.ma_gv)} · ${esc(g.ho_ten)} (${g.nganh} · ${g.so_sv_hien_tai}/${g.han_muc})</option>`)
    .join("");
  if (prev) select.value = prev;

  renderGiangVienTable();
}

async function xuLyDuyetDeTai(maDt, chapNhan, onChanged) {
  const resModal = chapNhan
    ? await openConfirmModal({
        title: `Phê duyệt đề tài ${maDt}`,
        message: "Xác nhận phê duyệt đề tài này để sinh viên tiến hành các mốc nộp bài?",
        requireReason: false,
        confirmText: "Phê duyệt",
      })
    : await openConfirmModal({
        title: `Từ chối đề tài ${maDt}`,
        message: "Từ chối sẽ giải phóng 1 chỉ tiêu cho GVHD. Vui lòng ghi rõ lý do minh bạch theo Điều 10:",
        requireReason: true,
        confirmText: "Từ chối đề tài",
        danger: true,
      });
  if (!resModal.ok) return;

  try {
    await apiFetch(`/api/de-tai/${encodeURIComponent(maDt)}/duyet`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chap_nhan: chapNhan,
        ghi_chu: resModal.reason || "Phê duyệt từ hệ thống",
      }),
    });
    showToast(chapNhan ? `Đã phê duyệt đề tài ${maDt}.` : `Đã từ chối đề tài ${maDt}.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

async function xuLyXacNhanGv(maDt, dongY, onChanged) {
  const resModal = dongY
    ? await openConfirmModal({
        title: `Xác nhận nhận hướng dẫn ${maDt}`,
        message: "Xác nhận tiếp nhận hướng dẫn sinh viên thực hiện đề tài này?",
        requireReason: false,
        confirmText: "Nhận hướng dẫn",
      })
    : await openConfirmModal({
        title: `Từ chối nhận hướng dẫn ${maDt}`,
        message: "Từ chối sẽ giải phóng 1 chỉ tiêu cho giảng viên. Vui lòng ghi rõ lý do cho sinh viên:",
        requireReason: true,
        confirmText: "Từ chối nhận HD",
        danger: true,
      });
  if (!resModal.ok) return;

  try {
    await apiFetch(`/api/de-tai/${encodeURIComponent(maDt)}/xac-nhan-gv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        dong_y: dongY,
        ghi_chu: resModal.reason || (dongY ? "GVHD đồng ý tiếp nhận" : ""),
      }),
    });
    showToast(dongY ? `Đã xác nhận tiếp nhận hướng dẫn ${maDt}.` : `Đã từ chối nhận hướng dẫn ${maDt}.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

async function xuLyHuyDeTai(maDt, onChanged) {
  const resModal = await openConfirmModal({
    title: `Hủy đề tài ${maDt} (trước mốc M2)`,
    message: "Theo Điều 1 Khoản 3, sinh viên chỉ được tự hủy khi chưa nộp mốc M2. Hủy xong có thể đăng ký đề tài mới.",
    requireReason: true,
    confirmText: "Xác nhận hủy đề tài",
    danger: true,
  });
  if (!resModal.ok) return;

  try {
    await apiFetch(`/api/de-tai/${encodeURIComponent(maDt)}/huy`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ly_do: resModal.reason }),
    });
    showToast(`Đã hủy đề tài ${maDt} và hoàn trả chỉ tiêu GVHD.`, "ok");
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

function renderTopicInbox(onChanged) {
  const box = $("#dt-inbox-card");
  if (!box) return;
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  if (role !== "thu_ky_khoa" && role !== "giang_vien") {
    box.classList.add("hidden");
    return;
  }
  const sourceList = store.deTaiAll.length ? store.deTaiAll : store.deTai;
  const pending = sourceList.filter(
    (d) => d.trang_thai === "cho_duyet" && (role === "thu_ky_khoa" || d.ma_gv === maLk)
  );
  box.classList.remove("hidden");

  const listEl = $("#dt-inbox-list");
  const detailEl = $("#dt-inbox-detail");
  if (!pending.length) {
    listEl.innerHTML = `<div class="ck-empty-state">Không còn đề tài nào ở trạng thái chờ duyệt.</div>`;
    detailEl.innerHTML = `<div class="ck-empty-state">Chọn một đề tài chờ duyệt bên trái (khi có) để xem tóm tắt, điểm trùng và ra quyết định.</div>`;
    return;
  }

  if (!pending.some((d) => d.ma_de_tai === store.selectedDeTaiMa)) {
    store.selectedDeTaiMa = pending[0].ma_de_tai;
  }

  listEl.innerHTML = pending
    .map(
      (d) => `
      <button type="button" class="ck-inbox__item ${d.ma_de_tai === store.selectedDeTaiMa ? "is-selected" : ""}" data-ma="${esc(d.ma_de_tai)}">
        <div class="ck-inbox__item-top">
          <span class="ck-mono-pill">${esc(d.ma_de_tai)}</span>
          <span class="ck-tag ck-tag--warn">Trùng ${Number(d.diem_trung_max || 0).toFixed(2)}</span>
        </div>
        <div class="ck-inbox__item-title">${esc(d.ten_de_tai)}</div>
        <div class="ck-inbox__item-meta">SV: ${esc(d.ma_sv)} · GV: ${esc(d.ma_gv)} · ${esc(d.nganh)}</div>
      </button>`
    )
    .join("");

  const cur = pending.find((d) => d.ma_de_tai === store.selectedDeTaiMa) || pending[0];
  detailEl.innerHTML = `
    <div class="ck-card__head">
      <div>
        <span class="ck-mono-pill">${esc(cur.ma_de_tai)}</span>
        <strong style="margin-left:8px">${esc(cur.ten_de_tai)}</strong>
      </div>
      ${statusTag(cur.trang_thai)}
    </div>
    <p class="ck-hint"><b>Sinh viên:</b> ${esc(cur.ho_ten_sv)} (${esc(cur.ma_sv)}) · <b>GVHD:</b> ${esc(cur.ma_gv)} · <b>Ngành:</b> ${esc(cur.nganh)}</p>
    <p style="font-size:13px;margin:8px 0"><b>Tóm tắt:</b> ${esc(cur.tom_tat)}</p>
    <p class="ck-hint"><b>Mức tương đồng cao nhất:</b> <span class="mono">${Number(cur.diem_trung_max || 0).toFixed(3)}</span> ${cur.de_tai_trung_ma ? `(gần với <code>${esc(cur.de_tai_trung_ma)}</code>)` : ""}</p>
    <div class="ck-btn-row" style="margin-top:12px">
      <button type="button" class="ck-btn ck-btn--success dt-inbox-act" data-ma="${esc(cur.ma_de_tai)}" data-ok="1">Phê duyệt đề tài</button>
      <button type="button" class="ck-btn ck-btn--danger dt-inbox-act" data-ma="${esc(cur.ma_de_tai)}" data-ok="0">Từ chối (hoàn trả chỉ tiêu GV)</button>
    </div>`;

  $$("#dt-inbox-list .ck-inbox__item").forEach((b) => {
    b.addEventListener("click", () => {
      store.selectedDeTaiMa = b.dataset.ma;
      renderTopicInbox(onChanged);
    });
  });

  $$(".dt-inbox-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDuyetDeTai(b.dataset.ma, b.dataset.ok === "1", onChanged));
  });
}

export async function taiDeTai(onChanged, refreshCatalog = true) {
  const nganh = $("#filter-nganh-dt")?.value || "";
  const dot = $("#filter-dot-dt")?.value || "";
  const tt = $("#filter-tt-dt")?.value || "";
  const qVal = $("#filter-q-dt")?.value.trim() || "";
  const params = new URLSearchParams({ page: String(dtPage), page_size: String(DT_PAGE_SIZE) });
  if (nganh) params.set("nganh", nganh);
  if (dot) params.set("dot", dot);
  if (tt) params.set("trang_thai", tt);
  if (qVal) params.set("q", qVal);

  const [data, allData] = await Promise.all([
    apiFetch(`/api/de-tai?${params.toString()}`),
    refreshCatalog ? apiFetch("/api/de-tai?limit=500") : Promise.resolve(null),
  ]);
  store.deTai = data.danh_sach || [];
  if (allData) store.deTaiAll = allData.danh_sach || [];
  const tongSo = data.tong_so ?? store.deTai.length;
  const maxPage = Math.max(1, Math.ceil(tongSo / DT_PAGE_SIZE));
  if (dtPage > maxPage) dtPage = maxPage;

  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  $("#tbl-de-tai tbody").innerHTML = store.deTai.length
    ? store.deTai
        .map((d) => {
          const canApprove =
            d.trang_thai === "cho_duyet" &&
            (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk));
          const canGvConfirm =
            d.trang_thai === "da_duyet" &&
            d.xac_nhan_gv === "cho_xac_nhan" &&
            (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk));
          const canCancel =
            ["da_duyet", "cho_duyet"].includes(d.trang_thai) &&
            (role === "thu_ky_khoa" || (role === "sinh_vien" && d.ma_sv === maLk));
          const btns = [];
          if (canApprove) {
            btns.push(`<button class="ck-btn ck-btn--success ck-btn--xs dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="1">Duyệt</button>`);
            btns.push(`<button class="ck-btn ck-btn--danger ck-btn--xs dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="0">Từ chối</button>`);
          }
          if (canGvConfirm) {
            btns.push(`<button class="ck-btn ck-btn--success ck-btn--xs dt-gv-cfm" data-ma="${esc(d.ma_de_tai)}" data-ok="1">Nhận HD</button>`);
            btns.push(`<button class="ck-btn ck-btn--danger ck-btn--xs dt-gv-cfm" data-ma="${esc(d.ma_de_tai)}" data-ok="0">Từ chối</button>`);
          }
          if (canCancel) {
            btns.push(`<button class="ck-btn ck-btn--xs dt-cancel" data-ma="${esc(d.ma_de_tai)}">Hủy ĐT</button>`);
          }
          const actions = btns.length ? `<div class="ck-btn-row--compact">${btns.join("")}</div>` : "-";
          const gvTag = d.xac_nhan_gv && d.trang_thai === "da_duyet" ? `<div style="margin-top:4px">${statusTag(d.xac_nhan_gv)}</div>` : "";
          return `<tr><td><span class="ck-mono-pill">${esc(d.ma_de_tai)}</span></td><td>${esc(d.ten_de_tai)}</td><td>${esc(d.nganh)}</td><td class="mono">${esc(d.ma_sv)}</td><td class="mono">${esc(d.ma_gv)}</td><td>${statusTag(d.trang_thai)}${gvTag}</td><td class="mono">${Number(d.diem_trung_max || 0).toFixed(2)}</td><td>${actions}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="8" class="ck-empty-state">Không có đề tài phù hợp bộ lọc.</td></tr>`;

  renderPager("#dt-pager", {
    total: tongSo,
    page: dtPage,
    maxPage,
    unit: "đề tài",
    onPageChange: (next) => {
      dtPage = next;
      taiDeTai(onChanged, false);
    },
  });

  $$(".dt-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDuyetDeTai(b.dataset.ma, b.dataset.ok === "1", onChanged));
  });
  $$(".dt-gv-cfm").forEach((b) => {
    b.addEventListener("click", () => xuLyXacNhanGv(b.dataset.ma, b.dataset.ok === "1", onChanged));
  });
  $$(".dt-cancel").forEach((b) => {
    b.addEventListener("click", () => xuLyHuyDeTai(b.dataset.ma, onChanged));
  });

  renderTopicInbox(onChanged);
  capNhatSoDemThongBao();
}

export function bindTopicEvents(onChanged) {
  $("#btn-reload-gv")?.addEventListener("click", taiGiangVien);
  const resetAndReload = () => { dtPage = 1; taiDeTai(onChanged, false); };
  $("#filter-nganh-dt")?.addEventListener("change", resetAndReload);
  $("#filter-dot-dt")?.addEventListener("change", resetAndReload);
  $("#filter-tt-dt")?.addEventListener("change", resetAndReload);
  let tId = null;
  $("#filter-q-dt")?.addEventListener("input", () => {
    clearTimeout(tId);
    tId = setTimeout(resetAndReload, 250);
  });

  $("#btn-check-dup")?.addEventListener("click", async (ev) => {
    const box = $("#dk-result");
    await withLoading(ev.currentTarget, "Đang rà soát...", async () => {
      try {
        const res = await apiFetch("/api/de-tai/kiem-tra-trung", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ten_de_tai: $("#dk-ten").value,
            tom_tat: $("#dk-tom-tat").value,
            tu_khoa: $("#dk-tu-khoa").value,
          }),
        });
        const topHtml = (res.ket_qua_gan_nhat || [])
          .slice(0, 3)
          .map((x) => `- [${esc(x.ma_de_tai)}] (${Number(x.diem_tuong_dong).toFixed(3)}): ${esc(x.ten_de_tai)}`)
          .join("\n");
        const kind = res.muc_do === "chan" ? "ck-result-err" : res.muc_do === "canh_bao" ? "ck-result-warn" : "ck-result-ok";
        showBox(box, `<b>Kết quả (${esc(dupLevelLabel(res.muc_do))}):</b> ${esc(res.thong_bao)}\n\n<b>Các đề tài tương đồng gần nhất:</b>\n${topHtml}`, kind);
      } catch (e) {
        showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
      }
    });
  });

  $("#form-dang-ky")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#dk-result");
    await withLoading($("#btn-submit-dang-ky"), "Đang đăng ký...", async () => {
      try {
        const res = await apiFetch("/api/de-tai/dang-ky", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ten_de_tai: $("#dk-ten").value,
            tom_tat: $("#dk-tom-tat").value,
            tu_khoa: $("#dk-tu-khoa").value,
            nganh: $("#dk-nganh").value,
            ma_sv: $("#dk-ma-sv").value.trim(),
            ho_ten_sv: $("#dk-ten-sv").value.trim(),
            ma_gv: $("#dk-gv").value,
            duyet_ngoai_le_trung: Boolean(store.user?.vai_tro === "thu_ky_khoa" && $("#dk-ngoai-le")?.checked),
          }),
        });
        const kind = res.trang_thai === "cho_duyet" ? "ck-result-warn" : "ck-result-ok";
        showBox(
          box,
          `<b>Đăng ký thành công:</b> <span class="ck-mono-pill">${esc(res.ma_de_tai)}</span> · Trạng thái: <b>${esc(statusLabel(res.trang_thai))}</b> · GVHD ${esc(res.ma_gv)} (${res.gv_so_sv_hien_tai}/${res.gv_han_muc}).`,
          kind
        );
        showToast(`Đã đăng ký đề tài ${res.ma_de_tai} (${statusLabel(res.trang_thai)}).`, "ok");
        closeAllFormDrawers();
        await onChanged();
      } catch (e) {
        showBox(box, `<b>Từ chối đăng ký:</b> ${esc(e.message)}`, "ck-result-err");
        showToast(e.message, "err");
      }
    });
  });
}
