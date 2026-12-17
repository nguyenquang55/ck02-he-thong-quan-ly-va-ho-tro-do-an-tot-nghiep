/**
 * Milestones Timeline + Master-Detail Extension Queue + AI Assistant Chat + Paginated Audit Log.
 */
import { $, $$, apiFetch, esc, showBox, statusTag, store } from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";
import { openConfirmModal, showToast, withLoading } from "../ui.js";

let logPage = 1;
const LOG_PAGE_SIZE = 20;

export async function taiTienDoSinhVien() {
  const card = $("#sv-timeline-card");
  if (!card || store.user?.vai_tro !== "sinh_vien") {
    card?.classList.add("hidden");
    return;
  }
  card.classList.remove("hidden");
  const data = await apiFetch("/api/bao-ve/dieu-kien");
  const badge = $("#sv-defense-badge");
  const detail = $("#sv-defense-detail");
  if (data.du_dieu_kien_bao_ve) {
    badge.className = "ck-tag ck-tag--ok";
    badge.textContent = "Đủ điều kiện ra hội đồng (Điều 8)";
    detail.textContent = "Tất cả mốc M1–M4 đã hoàn thành và báo cáo đạt chuẩn.";
  } else {
    badge.className = "ck-tag ck-tag--warn";
    badge.textContent = `Chưa đủ điều kiện (${data.ly_do_thieu.length} mục)`;
    detail.textContent = data.ly_do_thieu.join(" · ");
  }

  $("#sv-timeline").innerHTML = (data.cac_moc || [])
    .map((m) => {
      const cls =
        m.trang_thai === "da_nop"
          ? "ck-step--ok"
          : m.trang_thai === "nop_tre"
            ? "ck-step--err"
            : m.han_hieu_luc !== m.han_goc
              ? "ck-step--warn"
              : "";
      const extNote = m.han_hieu_luc !== m.han_goc ? ` (gia hạn từ ${m.han_goc})` : "";
      return `
        <div class="ck-step ${cls}">
          <div class="ck-step__top">
            <span class="ck-mono-pill">${esc(m.ma_moc)}</span>
            ${statusTag(m.trang_thai)}
          </div>
          <div class="ck-step__title">${esc(m.ten_moc)}</div>
          <div class="ck-step__meta">Hạn: <span class="mono">${esc(m.han_hieu_luc)}</span>${esc(extNote)}</div>
          ${m.ten_tep ? `<div class="ck-step__meta">${esc(m.ten_tep)} (${m.dat_chuan_docx ? "Đạt" : `${m.tong_loi_docx} lỗi`})</div>` : ""}
        </div>`;
    })
    .join("");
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

function renderGiaHanInbox(onChanged) {
  const box = $("#gh-inbox-card");
  if (!box) return;
  if (store.user?.vai_tro !== "thu_ky_khoa") {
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
  detailEl.innerHTML = `
    <div class="ck-card__head">
      <div><span class="ck-mono-pill">#${cur.id}</span> <strong style="margin-left:8px">${esc(cur.ma_sv)} · Mốc ${esc(cur.ma_moc)}</strong></div>
      ${statusTag(cur.trang_thai)}
    </div>
    <p class="ck-hint"><b>Mã đề tài:</b> <span class="mono">${esc(cur.ma_de_tai)}</span> · <b>Số ngày xin:</b> ${cur.so_ngay_xin} ngày (quy định 1–7 ngày)</p>
    <p style="font-size:13px;margin:8px 0"><b>Lý do chính đáng:</b> ${esc(cur.ly_do)}</p>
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
}

export async function taiNhacMocVaGiaHan(onChanged) {
  const [ls, gh] = await Promise.all([apiFetch("/api/nhac-moc/lich-su?limit=30"), apiFetch("/api/gia-han")]);
  store.nhacMoc = ls.danh_sach || [];
  store.giaHan = gh.danh_sach || [];

  $("#tbl-nhac-moc tbody").innerHTML = store.nhacMoc
    .map(
      (x) =>
        `<tr><td class="mono">${esc(x.ma_sv)}</td><td><span class="ck-mono-pill">${esc(x.ma_moc)}</span></td><td>${esc(x.loai_nhac)}</td><td class="mono">${esc(x.ngay_gui)}</td><td>${esc(x.noi_dung)}</td></tr>`
    )
    .join("");

  $("#tbl-gia-han tbody").innerHTML = store.giaHan
    .map((g) => {
      const canReview = g.trang_thai === "cho_duyet" && store.user?.vai_tro === "thu_ky_khoa";
      const actions = canReview
        ? `<div class="ck-btn-row"><button class="ck-btn ck-btn--success ck-btn--sm gh-act" data-id="${g.id}" data-ok="1">Duyệt</button><button class="ck-btn ck-btn--danger ck-btn--sm gh-act" data-id="${g.id}" data-ok="0">Từ chối</button></div>`
        : esc(g.nguoi_duyet || (g.trang_thai === "cho_duyet" ? "Chờ Thư ký" : "-"));
      return `<tr><td class="mono">#${g.id}</td><td class="mono">${esc(g.ma_sv)}</td><td><span class="ck-mono-pill">${esc(g.ma_moc)}</span></td><td>${g.so_ngay_xin} ngày</td><td>${esc(g.ly_do)}</td><td>${statusTag(g.trang_thai)}</td><td>${actions}</td></tr>`;
    })
    .join("");

  $$(".gh-act").forEach((b) => {
    b.addEventListener("click", () => xuLyDuyetGiaHan(Number(b.dataset.id), b.dataset.ok === "1", onChanged));
  });

  renderGiaHanInbox(onChanged);
  await taiTienDoSinhVien();
  capNhatSoDemThongBao();
}

export async function taiAgentDeXuat(onChanged) {
  const dx = await apiFetch("/api/agent/de-xuat");
  store.deXuat = dx.danh_sach || [];

  $("#tbl-de-xuat tbody").innerHTML = store.deXuat
    .map((d) => {
      const canConfirm = d.trang_thai === "cho_xac_nhan" && store.user?.vai_tro === "thu_ky_khoa";
      const btn = canConfirm
        ? `<div class="ck-btn-row"><button class="ck-btn ck-btn--success ck-btn--sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="1">Xác nhận ghi</button><button class="ck-btn ck-btn--danger ck-btn--sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="0">Hủy</button></div>`
        : esc(d.nguoi_xu_ly || (d.trang_thai === "cho_xac_nhan" ? "Chờ Thư ký" : "-"));
      return `<tr><td><span class="ck-mono-pill">${esc(d.ma_xac_nhan)}</span></td><td>${esc(d.hanh_dong)}</td><td>${esc(d.mo_ta)}</td><td>${statusTag(d.trang_thai)}</td><td>${btn}</td></tr>`;
    })
    .join("");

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
            `<tr><td class="mono">${esc(l.thoi_gian)}</td><td><b>${esc(l.nguoi_thuc_hien)}</b></td><td><span class="ck-mono-pill">${esc(l.hanh_dong)}</span></td><td>${esc(l.doi_tuong)}</td><td><code>${esc(l.chi_tiet_json)}</code></td></tr>`
        )
        .join("")
    : `<tr><td colspan="5" class="ck-empty-state">Không có bản ghi nhật ký phù hợp.</td></tr>`;

  const pager = $("#log-pager");
  if (pager) {
    pager.innerHTML = `
      <span>Tổng <b>${tongSo}</b> sự kiện · Trang <b>${logPage}/${maxPage}</b></span>
      <div class="ck-btn-row">
        <button type="button" id="log-prev" class="ck-btn ck-btn--sm" ${logPage <= 1 ? "disabled" : ""}>Trang trước</button>
        <button type="button" id="log-next" class="ck-btn ck-btn--sm" ${logPage >= maxPage ? "disabled" : ""}>Trang sau</button>
      </div>`;
    $("#log-prev")?.addEventListener("click", () => { if (logPage > 1) { logPage--; taiNhatKy(); } });
    $("#log-next")?.addEventListener("click", () => { if (logPage < maxPage) { logPage++; taiNhatKy(); } });
  }
}

function appendAgentMessage(role, html) {
  const thread = $("#ag-thread");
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

  $("#form-gia-han")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const btn = ev.currentTarget.querySelector('button[type="submit"]');
    await withLoading(btn, "Đang gửi...", async () => {
      try {
        await apiFetch("/api/gia-han", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ma_sv: $("#gh-sv").value.trim(),
            ma_moc: $("#gh-moc").value,
            so_ngay_xin: Number($("#gh-ngay").value),
            ly_do: $("#gh-ly-do").value.trim(),
          }),
        });
        $("#gh-ly-do").value = "";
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
        const extra = res.ket_qua ? `<pre style="margin:6px 0 0;font-size:11.5px;overflow:auto">${esc(JSON.stringify(res.ket_qua, null, 2))}</pre>` : "";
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
