/**
 * F02 (.docx Format Check) & F03 (RAG Regulation Q&A).
 */
import { $, $$, apiFetch, esc, showBox } from "../api.js";

function renderDocxResult(res) {
  const box = $("#docx-summary");
  const kind = res.dat_chuan ? "ck-result-ok" : "ck-result-warn";
  showBox(
    box,
    `<b>Tệp:</b> ${esc(res.ten_tep)} · <b>Kết luận:</b> ${res.dat_chuan ? "ĐẠT CHUẨN (0 lỗi)" : `CẦN SỬA (${res.tong_loi} lỗi)`}\n<b>SHA-256 (không sửa tệp gốc):</b> <code>${esc(res.sha256)}</code>`,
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
        showBox($("#docx-summary"), `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
      }
    });
  });
}

export function bindDocxRagEvents() {
  $("#btn-check-docx")?.addEventListener("click", async () => {
    const file = $("#docx-file").files[0];
    if (!file) {
      showBox($("#docx-summary"), "Vui lòng chọn một tệp .docx trước.", "ck-result-err");
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await apiFetch("/api/bao-cao/kiem-tra", { method: "POST", body: fd });
      renderDocxResult(res);
    } catch (e) {
      showBox($("#docx-summary"), `<b>Lỗi kiểm tra:</b> ${esc(e.message)}`, "ck-result-err");
    }
  });

  $$(".rag-sample").forEach((b) => {
    b.addEventListener("click", () => {
      $("#rag-input").value = b.dataset.q;
      $("#form-rag").dispatchEvent(new Event("submit"));
    });
  });

  $("#form-rag")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#rag-result");
    try {
      const res = await apiFetch("/api/rag/hoi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cau_hoi: $("#rag-input").value }),
      });
      const kind = res.ngoai_pham_vi ? "ck-result-warn" : "ck-result-ok";
      const cites = (res.trich_dan || []).length
        ? `\n\n<b>Trích dẫn quy chế:</b> ${res.trich_dan.map((c) => `<span class="ck-mono-pill">${esc(c)}</span>`).join(" ")}`
        : "";
      showBox(box, `<b>Chế độ:</b> ${esc(res.che_do)} · <b>Độ liên quan:</b> ${res.diem_lien_quan_max}\n\n${esc(res.tra_loi)}${cites}`, kind);
    } catch (e) {
      showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
    }
  });
}
