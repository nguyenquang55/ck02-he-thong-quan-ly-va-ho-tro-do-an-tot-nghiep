/**
 * Docx Format Validation + Milestone Submission (Custom Dropzone, Live Điều 6 Checklist, History Strip) & RAG Chat.
 */
import { $, $$, apiFetch, docxErrorLabel, esc, showBox, statusLabel, statusTag, store } from "../api.js";
import { ICONS } from "../icons.js";
import { chonTab } from "../rbac.js";
import { openCitationModal, openConfirmModal, paginateRows, renderPager, showToast, withLoading } from "../ui.js";
import { taiVeTaiLieuNopBai, xemTaiLieuNopBai } from "./docViewer.js";

let docxErrList = [];
let docxErrPage = 1;
const DOCX_ERR_PAGE_SIZE = 6;

const RAG_PLACEHOLDER_HTML = `<div id="rag-empty-placeholder" class="ck-chat-empty">Chọn một câu hỏi gợi ý ở trên hoặc nhập câu hỏi bất kỳ về quy chế đồ án tốt nghiệp. Mọi câu trả lời đều kèm nút trích dẫn <code>[Điều/Khoản]</code> để kiểm chứng.</div>`;

const SPEC_ERROR_MAP = {
  le_trang: ["le_trang", "kho_giay"],
  phong_co: ["phong_chu", "co_chu"],
  gian_dong: ["gian_dong"],
  thieu_muc: ["thieu_muc"],
  trich_dan: ["trich_dan_thieu_nguon", "khong_co_trich_dan"],
};

export function moNopBaiChoMoc(maMoc) {
  chonTab("tien-do", "nop-bai");
  const sel = $("#nop-moc-select");
  if (sel && maMoc) sel.value = maMoc;
  $("#docx-dropzone")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

export function renderSvNopBaiStrip(data) {
  const tbody = $("#tbl-sv-nop-bai tbody");
  const tag = $("#sv-strip-defense-tag");
  if (!tbody || !data) return;

  if (tag) {
    tag.className = data.du_dieu_kien_bao_ve ? "ck-tag ck-tag--ok" : "ck-tag ck-tag--warn";
    tag.textContent = data.du_dieu_kien_bao_ve
      ? "Đủ điều kiện bảo vệ (Điều 8)"
      : `Còn thiếu ${data.ly_do_thieu?.length || 0} mục (Điều 8)`;
  }

  const dt = data.de_tai;
  const rows = data.cac_moc || [];
  tbody.innerHTML = rows.length
    ? rows
        .map((m) => {
          const ext = m.han_hieu_luc !== m.han_goc ? `<div class="ck-hint" style="margin:2px 0 0">Gia hạn từ ${esc(m.han_goc)}</div>` : "";
          const fileCell = m.ten_tep
            ? `<b>${esc(m.ten_tep)}</b> <span class="ck-tag ${m.dat_chuan_docx ? "ck-tag--ok" : "ck-tag--err"}">${m.dat_chuan_docx ? "Đạt chuẩn" : `${m.tong_loi_docx} lỗi`}</span>${m.sha256_tep ? `<div class="ck-hint mono" style="margin:2px 0 0">SHA: ${esc(m.sha256_tep.slice(0, 12))}…</div>` : ""}`
            : `<span class="ck-hint" style="margin:0">Chưa có tệp</span>`;
          const gvCell =
            m.danh_gia_gv && m.danh_gia_gv !== "chua_danh_gia"
              ? `${statusTag(m.danh_gia_gv)}${m.nhan_xet_gv ? `<div class="ck-hint" style="margin:2px 0 0">${esc(m.nhan_xet_gv)}</div>` : ""}`
              : `<span class="ck-hint" style="margin:0">-</span>`;
          const canPick = dt && dt.trang_thai === "da_duyet";
          const hasDoc = Boolean(m.nop_bai_id && m.co_tep_luu);
          const actionBtns = [];
          if (hasDoc) {
            actionBtns.push(`<button type="button" class="ck-btn ck-btn--xs sv-view-doc" data-id="${m.nop_bai_id}" title="Xem trước PDF">Xem PDF</button>`);
            actionBtns.push(`<button type="button" class="ck-btn ck-btn--xs sv-dl-doc" data-id="${m.nop_bai_id}" data-name="${esc(m.ten_tep)}" title="Tải tệp PDF gốc">Tải</button>`);
          }
          if (canPick) {
            actionBtns.push(`<button type="button" class="ck-btn ck-btn--xs sv-pick-moc" data-moc="${esc(m.ma_moc)}">${m.trang_thai === "da_nop" ? "Nộp lại" : "Chọn nộp"}</button>`);
          }
          const btn = actionBtns.length
            ? `<div class="ck-btn-row--compact">${actionBtns.join("")}</div>`
            : `<span class="ck-hint" style="margin:0">Cần có ĐT duyệt</span>`;
          return `
            <tr>
              <td><span class="ck-mono-pill">${esc(m.ma_moc)}</span></td>
              <td><b>${esc(m.ten_moc)}</b></td>
              <td class="mono">${esc(m.han_hieu_luc)}${ext}</td>
              <td>${statusTag(m.trang_thai)}</td>
              <td>${fileCell}</td>
              <td>${gvCell}</td>
              <td>${btn}</td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="7" class="ck-empty-state">Chưa có dữ liệu mốc tiến độ.</td></tr>`;

  $$(".sv-pick-moc").forEach((b) => {
    b.addEventListener("click", () => {
      const sel = $("#nop-moc-select");
      if (sel) sel.value = b.dataset.moc;
      $("#docx-dropzone")?.scrollIntoView({ behavior: "smooth", block: "center" });
      showToast(`Đã chọn mốc ${b.dataset.moc}. Hãy chọn tệp .pdf để nộp.`, "info");
    });
  });
  $$(".sv-view-doc").forEach((b) => {
    b.addEventListener("click", () => xemTaiLieuNopBai(Number(b.dataset.id), b));
  });
  $$(".sv-dl-doc").forEach((b) => {
    b.addEventListener("click", () => taiVeTaiLieuNopBai(Number(b.dataset.id), b.dataset.name, b));
  });
}

function laTepPdfHopLe(file) {
  return Boolean(file && file.name && file.name.toLowerCase().endsWith(".pdf"));
}

function capNhatFileChip(file) {
  const chip = $("#docx-file-chip");
  if (!chip) return;
  if (!file) {
    chip.classList.add("hidden");
    return;
  }
  const kb = Math.max(1, Math.round(file.size / 1024));
  $("#docx-file-name").textContent = file.name;
  $("#docx-file-size").textContent = `${kb} KB · PDF sẵn sàng kiểm định hoặc nộp mốc`;
  chip.classList.remove("hidden");
}

function capNhatChecklistDieu6(loiList) {
  const errorTypes = new Set((loiList || []).map((l) => l.loai_loi));
  $$("#docx-spec-grid .ck-spec-item").forEach((el) => {
    const key = el.dataset.spec;
    const matchTypes = SPEC_ERROR_MAP[key] || [];
    const hasErr = matchTypes.some((t) => errorTypes.has(t));
    el.classList.remove("ck-spec-item--ok", "ck-spec-item--err");
    el.classList.add(hasErr ? "ck-spec-item--err" : "ck-spec-item--ok");
    const badge = el.querySelector(".ck-spec-badge");
    if (badge) badge.textContent = hasErr ? "✕ Lỗi" : "✓ Đạt";
  });
}

function renderDocxErrorTable() {
  const wrap = $("#docx-errors-wrap");
  const pager = $("#docx-errors-pager");
  const { rows, page, maxPage, total } = paginateRows(docxErrList, docxErrPage, DOCX_ERR_PAGE_SIZE);
  docxErrPage = page;
  $("#tbl-docx-errors tbody").innerHTML = rows
    .map(
      (l) =>
        `<tr><td><span class="ck-tag ck-tag--err">${esc(docxErrorLabel(l.loai_loi))}</span></td><td>${esc(l.vi_tri)}</td><td>${esc(l.hien_tai)}</td><td>${esc(l.yeu_cau)}</td><td>${esc(l.dieu_khoan)}</td></tr>`
    )
    .join("");
  if (wrap) wrap.scrollTop = 0;
  pager?.classList.toggle("hidden", total === 0);
  renderPager(pager, {
    total,
    page,
    maxPage,
    unit: "lỗi",
    onPageChange: (next) => {
      docxErrPage = next;
      renderDocxErrorTable();
    },
  });
}

function renderDocxResult(res, extraMsg = "") {
  const box = $("#docx-summary");
  const pill = $("#docx-status-pill");
  const wrap = $("#docx-errors-wrap");
  const pager = $("#docx-errors-pager");
  const emptyHint = $("#docx-empty-hint");
  const loiList = res.chi_tiet_loi || [];
  docxErrList = loiList;
  docxErrPage = 1;

  capNhatChecklistDieu6(loiList);
  if (pill) {
    pill.className = res.dat_chuan ? "ck-tag ck-tag--ok" : "ck-tag ck-tag--err";
    pill.textContent = res.dat_chuan ? "Đạt chuẩn (0 lỗi)" : `Phát hiện ${res.tong_loi} lỗi`;
  }

  const kind = res.dat_chuan ? "ck-result-ok" : "ck-result-warn";
  showBox(
    box,
    `${extraMsg}<b>Tệp:</b> ${esc(res.ten_tep)} · <b>Kết luận:</b> ${res.dat_chuan ? "ĐẠT CHUẨN (0 lỗi)" : `CẦN SỬA (${res.tong_loi} lỗi)`}\n<b>SHA-256 (không sửa tệp gốc):</b> <code>${esc(res.sha256)}</code>`,
    kind
  );

  if (loiList.length) {
    emptyHint?.classList.add("hidden");
    wrap?.classList.remove("hidden");
    renderDocxErrorTable();
  } else {
    wrap?.classList.add("hidden");
    pager?.classList.add("hidden");
    if (emptyHint) {
      emptyHint.classList.remove("hidden");
      emptyHint.innerHTML = `<span><span class="ck-tag ck-tag--ok">Tuyệt vời</span> Báo cáo đạt đủ 5 nhóm tiêu chuẩn Điều 6, sẵn sàng nộp mốc!</span>`;
    }
  }
}

export async function taiBaoCaoMau() {
  const data = await apiFetch("/api/bao-cao/mau");
  const iconHolder = $("#docx-dropzone-icon");
  if (iconHolder) iconHolder.innerHTML = ICONS.fileCheck(22);

  $("#sample-docx-list").innerHTML = (data.danh_sach || [])
    .map(
      (item) =>
        `<button type="button" class="ck-btn ck-btn--sm sample-docx-btn" data-file="${esc(item.ten_tep)}" title="${esc(item.mo_ta || "")}">${esc(item.ten_tep.replace(/\.(pdf|docx)$/i, ""))}</button>`
    )
    .join("");
  $$(".sample-docx-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      $$(".sample-docx-btn").forEach((x) => x.classList.remove("is-selected"));
      b.classList.add("is-selected");
      try {
        const res = await apiFetch(`/api/bao-cao/kiem-tra-mau/${encodeURIComponent(b.dataset.file)}`, { method: "POST" });
        renderDocxResult(res);
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });
}

function appendRagMessage(role, html) {
  const thread = $("#rag-thread");
  if (!thread) return;
  $("#rag-empty-placeholder")?.remove();
  thread.classList.remove("hidden");
  const msg = document.createElement("div");
  msg.className = `ck-chat-msg ck-chat-msg--${role}`;
  msg.innerHTML = html;
  thread.appendChild(msg);
  thread.scrollTop = thread.scrollHeight;
  return msg;
}

function renderRagAnswerEntry(res) {
  const refs = res.nguon_tham_chieu || [];
  const citeHtml = refs.length
    ? `<div style="margin-top:8px">${refs
        .map(
          (n, i) =>
            `<button type="button" class="ck-cite-btn" data-idx="${i}">${esc(n.trich_dan)}</button>`
        )
        .join("")}</div>`
    : "";
  const modeLabel = res.che_do === "ollama" ? "Trợ lý AI" : "Tra cứu chuẩn";
  const msgEl = appendRagMessage(
    "bot",
    `<div style="font-size:11px;color:#64748b;margin-bottom:4px"><b>${esc(modeLabel)}</b> · Độ liên quan: ${res.diem_lien_quan_max}</div><div>${esc(res.tra_loi)}</div>${citeHtml}`
  );
  msgEl?.querySelectorAll(".ck-cite-btn").forEach((cBtn) => {
    cBtn.addEventListener("click", () => {
      const item = refs[Number(cBtn.dataset.idx)];
      if (item) openCitationModal(`${item.trich_dan} · ${item.tieu_de_dieu}`, item.noi_dung);
    });
  });
}

export async function taiLichSuRag() {
  const thread = $("#rag-thread");
  if (!thread) return;
  thread.innerHTML = "";
  try {
    const data = await apiFetch("/api/rag/lich-su?limit=30");
    const items = data.danh_sach || [];
    if (!items.length) {
      thread.innerHTML = RAG_PLACEHOLDER_HTML;
      return;
    }
    for (const item of items) {
      appendRagMessage("user", esc(item.cau_hoi));
      renderRagAnswerEntry(item);
    }
  } catch {
    thread.innerHTML = RAG_PLACEHOLDER_HTML;
  }
}

export function resetDocxRagView() {
  const fileInp = $("#docx-file");
  if (fileInp) fileInp.value = "";
  capNhatFileChip(null);
  const nopSv = $("#nop-sv-input");
  if (nopSv) nopSv.value = "";
  $$(".sample-docx-btn").forEach((x) => x.classList.remove("is-selected"));
  $$("#docx-spec-grid .ck-spec-item").forEach((el) => {
    el.classList.remove("ck-spec-item--ok", "ck-spec-item--err");
    const badge = el.querySelector(".ck-spec-badge");
    if (badge) badge.textContent = "•";
  });
  const pill = $("#docx-status-pill");
  if (pill) {
    pill.className = "ck-tag ck-tag--info";
    pill.textContent = "Chờ kiểm tra tệp";
  }
  const summary = $("#docx-summary");
  if (summary) {
    summary.innerHTML = "";
    summary.classList.add("hidden");
  }
  docxErrList = [];
  docxErrPage = 1;
  $("#docx-errors-wrap")?.classList.add("hidden");
  $("#docx-errors-pager")?.classList.add("hidden");
  const errBody = $("#tbl-docx-errors tbody");
  if (errBody) errBody.innerHTML = "";
  const emptyHint = $("#docx-empty-hint");
  if (emptyHint) {
    emptyHint.classList.remove("hidden");
    emptyHint.innerHTML = `<span>Chọn một tệp <code>.pdf</code> hoặc bấm thử một tệp mẫu <code>BC01–BC10</code> bên trái để xem báo cáo kiểm định chi tiết kèm mã băm SHA-256.</span>`;
  }
  const thread = $("#rag-thread");
  if (thread) thread.innerHTML = RAG_PLACEHOLDER_HTML;
  const ragInp = $("#rag-input");
  if (ragInp) ragInp.value = "";
  const ragAns = $("#rag-answer");
  if (ragAns) {
    ragAns.innerHTML = "";
    ragAns.classList.add("hidden");
  }
}

export function bindDocxRagEvents(onChanged) {
  const drop = $("#docx-dropzone");
  const fileInp = $("#docx-file");
  if (drop && fileInp) {
    fileInp.addEventListener("change", () => {
      const f = fileInp.files?.[0] || null;
      if (f && !laTepPdfHopLe(f)) {
        fileInp.value = "";
        capNhatFileChip(null);
        showToast("Bắt buộc chọn tệp định dạng PDF (.pdf).", "warn");
        return;
      }
      capNhatFileChip(f);
    });
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("is-dragover"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("is-dragover"));
    drop.addEventListener("drop", (e) => {
      e.preventDefault();
      drop.classList.remove("is-dragover");
      if (e.dataTransfer?.files?.length) {
        const f = e.dataTransfer.files[0];
        if (!laTepPdfHopLe(f)) {
          showToast("Bắt buộc chọn tệp định dạng PDF (.pdf).", "warn");
          return;
        }
        fileInp.files = e.dataTransfer.files;
        capNhatFileChip(f);
        showToast(`Đã chọn tệp PDF: ${f.name}`, "info");
      }
    });
  }

  $("#btn-clear-docx")?.addEventListener("click", () => {
    if (fileInp) fileInp.value = "";
    capNhatFileChip(null);
    fileInp?.click();
  });

  $("#btn-check-docx")?.addEventListener("click", async (ev) => {
    const file = $("#docx-file").files[0];
    if (!file) {
      showToast("Vui lòng chọn hoặc kéo thả một tệp .pdf trước.", "warn");
      return;
    }
    if (!laTepPdfHopLe(file)) {
      showToast("Hệ thống bắt buộc kiểm định tệp định dạng .pdf.", "warn");
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    await withLoading(ev.currentTarget, "Đang kiểm định...", async () => {
      try {
        const res = await apiFetch("/api/bao-cao/kiem-tra", { method: "POST", body: fd });
        renderDocxResult(res);
      } catch (e) {
        showBox($("#docx-summary"), `<b>Lỗi kiểm tra:</b> ${esc(e.message)}`, "ck-result-err");
      }
    });
  });

  $("#btn-submit-docx")?.addEventListener("click", async (ev) => {
    const file = $("#docx-file").files[0];
    const maMoc = $("#nop-moc-select")?.value || "M4";
    if (!file) {
      showToast("Vui lòng chọn hoặc kéo thả tệp .pdf trước khi nộp mốc.", "warn");
      return;
    }
    if (!laTepPdfHopLe(file)) {
      showToast("Hệ thống bắt buộc nộp tệp định dạng .pdf.", "warn");
      return;
    }
    const fd = new FormData();
    fd.append("ma_moc", maMoc);
    fd.append("file", file);
    if (store.user?.vai_tro === "thu_ky_khoa") {
      const maSv = ($("#nop-sv-input")?.value || "").trim().toUpperCase();
      if (!maSv) {
        showToast("Thư ký nộp hộ cần nhập Mã sinh viên trước khi nộp mốc.", "warn");
        $("#nop-sv-input")?.focus();
        return;
      }
      fd.append("ma_sv", maSv);
    }
    await withLoading(ev.currentTarget, "Đang nộp mốc...", async () => {
      try {
        const res = await apiFetch("/api/nop-bai", { method: "POST", body: fd });
        if (res.kiem_dinh_docx) {
          renderDocxResult(
            res.kiem_dinh_docx,
            `<span class="ck-tag ck-tag--ok">Đã lưu bài nộp mốc ${esc(maMoc)} (${esc(statusLabel(res.trang_thai))})</span>\n`
          );
        }
        showToast(`Đã nộp ${maMoc} (${statusLabel(res.trang_thai)}) và lưu kết quả kiểm định.`, "ok");
        if (onChanged) await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $$(".rag-sample").forEach((b) => {
    b.addEventListener("click", () => {
      $("#rag-input").value = b.dataset.q;
      $("#form-rag").dispatchEvent(new Event("submit"));
    });
  });

  $("#btn-clear-rag")?.addEventListener("click", async () => {
    const resModal = await openConfirmModal({
      title: "Xóa lịch sử hỏi đáp Quy chế",
      message: "Xóa toàn bộ hội thoại hỏi đáp Quy chế của riêng tài khoản hiện tại? Thao tác này không ảnh hưởng đến tài khoản khác.",
      requireReason: false,
      confirmText: "Xóa hội thoại",
      danger: true,
    });
    if (!resModal.ok) return;
    try {
      await apiFetch("/api/rag/lich-su", { method: "DELETE" });
      const thread = $("#rag-thread");
      if (thread) thread.innerHTML = RAG_PLACEHOLDER_HTML;
      showToast("Đã xóa lịch sử hỏi đáp của tài khoản hiện tại.", "ok");
    } catch (e) {
      showToast(e.message, "err");
    }
  });

  $("#form-rag")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const q = $("#rag-input").value.trim();
    if (!q) return;
    $("#rag-input").value = "";
    appendRagMessage("user", esc(q));
    const btn = $("#btn-rag-submit");

    await withLoading(btn, "Đang tra cứu...", async () => {
      try {
        const res = await apiFetch("/api/rag/hoi", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ cau_hoi: q }),
        });
        renderRagAnswerEntry(res);
      } catch (e) {
        appendRagMessage("bot", `<span style="color:var(--ck-status-err)"><b>Lỗi:</b> ${esc(e.message)}</span>`);
      }
    });
  });
}
