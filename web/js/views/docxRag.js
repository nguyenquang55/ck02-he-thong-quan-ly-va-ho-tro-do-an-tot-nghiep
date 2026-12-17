/**
 * Docx Format Validation + Milestone Submission & RAG Conversation Thread with Clickable Citations.
 */
import { $, $$, apiFetch, esc, showBox } from "../api.js";
import { chonTab } from "../rbac.js";
import { openCitationModal, showToast, withLoading } from "../ui.js";

export function moNopBaiChoMoc(maMoc) {
  chonTab("tien-do", "nop-bai");
  const sel = $("#nop-moc-select");
  if (sel && maMoc) sel.value = maMoc;
  $("#docx-file")?.focus();
}

function renderDocxResult(res, extraMsg = "") {
  const box = $("#docx-summary");
  const kind = res.dat_chuan ? "ck-result-ok" : "ck-result-warn";
  showBox(
    box,
    `${extraMsg}<b>Tệp:</b> ${esc(res.ten_tep)} · <b>Kết luận:</b> ${res.dat_chuan ? "ĐẠT CHUẨN (0 lỗi)" : `CẦN SỬA (${res.tong_loi} lỗi)`}\n<b>SHA-256 (không sửa tệp gốc):</b> <code>${esc(res.sha256)}</code>`,
    kind
  );
  $("#tbl-docx-errors tbody").innerHTML = (res.chi_tiet_loi || []).length
    ? res.chi_tiet_loi
        .map(
          (l) =>
            `<tr><td><span class="ck-mono-pill">${esc(l.loai_loi)}</span></td><td>${esc(l.vi_tri)}</td><td>${esc(l.hien_tai)}</td><td>${esc(l.yeu_cau)}</td><td>${esc(l.dieu_khoan)}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="5">Không phát hiện lỗi định dạng nào.</td></tr>`;
}

export async function taiBaoCaoMau() {
  const data = await apiFetch("/api/bao-cao/mau");
  $("#sample-docx-list").innerHTML = (data.danh_sach || [])
    .map(
      (item) =>
        `<button type="button" class="ck-btn ck-btn--sm sample-docx-btn" data-file="${esc(item.ten_tep)}" title="${esc(item.mo_ta || "")}">${esc(item.ten_tep)}</button>`
    )
    .join("");
  $$(".sample-docx-btn").forEach((b) => {
    b.addEventListener("click", async () => {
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
  thread.classList.remove("hidden");
  const msg = document.createElement("div");
  msg.className = `ck-chat-msg ck-chat-msg--${role}`;
  msg.innerHTML = html;
  thread.appendChild(msg);
  thread.scrollTop = thread.scrollHeight;
}

export function bindDocxRagEvents(onChanged) {
  const drop = $("#docx-dropzone");
  const fileInp = $("#docx-file");
  if (drop && fileInp) {
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("is-dragover"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("is-dragover"));
    drop.addEventListener("drop", (e) => {
      e.preventDefault();
      drop.classList.remove("is-dragover");
      if (e.dataTransfer?.files?.length) {
        fileInp.files = e.dataTransfer.files;
        showToast(`Đã chọn tệp: ${e.dataTransfer.files[0].name}`, "info");
      }
    });
  }

  $("#btn-check-docx")?.addEventListener("click", async (ev) => {
    const file = $("#docx-file").files[0];
    if (!file) {
      showBox($("#docx-summary"), "Vui lòng chọn một tệp .docx trước.", "ck-result-err");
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
      showToast("Vui lòng chọn hoặc kéo thả tệp .docx trước khi nộp mốc.", "warn");
      return;
    }
    const fd = new FormData();
    fd.append("ma_moc", maMoc);
    fd.append("file", file);
    await withLoading(ev.currentTarget, "Đang nộp mốc...", async () => {
      try {
        const res = await apiFetch("/api/nop-bai", { method: "POST", body: fd });
        if (res.kiem_dinh_docx) {
          renderDocxResult(
            res.kiem_dinh_docx,
            `<span class="ck-tag ck-tag--ok">Đã lưu bài nộp mốc ${esc(maMoc)} (${esc(res.trang_thai)})</span>\n`
          );
        }
        showToast(`Đã nộp ${maMoc} (${res.trang_thai}) và lưu kết quả kiểm định.`, "ok");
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
        const refs = res.nguon_tham_chieu || [];
        const citeHtml = refs.length
          ? `<div style="margin-top:8px">${refs
              .map(
                (n, i) =>
                  `<button type="button" class="ck-cite-btn" data-idx="${i}">${esc(n.trich_dan)}</button>`
              )
              .join("")}</div>`
          : "";
        const modeLabel = res.che_do === "ollama" ? "Ollama AI" : "Tra cứu chuẩn";
        appendRagMessage(
          "bot",
          `<div style="font-size:11px;color:#64748b;margin-bottom:4px"><b>${esc(modeLabel)}</b> · Liên quan: ${res.diem_lien_quan_max}</div><div>${esc(res.tra_loi)}</div>${citeHtml}`
        );
        const lastMsg = $("#rag-thread").lastElementChild;
        lastMsg?.querySelectorAll(".ck-cite-btn").forEach((cBtn) => {
          cBtn.addEventListener("click", () => {
            const item = refs[Number(cBtn.dataset.idx)];
            if (item) openCitationModal(`${item.trich_dan} · ${item.tieu_de_dieu}`, item.noi_dung);
          });
        });
      } catch (e) {
        appendRagMessage("bot", `<span style="color:var(--ck-status-err)"><b>Lỗi:</b> ${esc(e.message)}</span>`);
      }
    });
  });
}
