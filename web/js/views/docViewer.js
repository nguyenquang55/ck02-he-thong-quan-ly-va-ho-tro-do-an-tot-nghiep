/**
 * In-Browser PDF.js Canvas Preview & Secure Download Viewer (All 4 Roles).
 */
import { $, $$, apiFetch, apiFetchBlob, docxErrorLabel, esc, statusTag } from "../api.js";
import { closeAllFormDrawers, showToast, withLoading } from "../ui.js";

let activeMediaBlobUrl = "";
let activeDownloadHandler = null;
let activePdfDoc = null;
let renderSeq = 0;
let pdfjsPromise = null;

async function getPdfJs() {
  if (!pdfjsPromise) {
    pdfjsPromise = import("/static/vendor/pdfjs/pdf.min.js").then((lib) => {
      lib.GlobalWorkerOptions.workerSrc = "/static/vendor/pdfjs/pdf.worker.min.js";
      return lib;
    });
  }
  return pdfjsPromise;
}

function revokeMediaBlob() {
  renderSeq += 1;
  if (activePdfDoc) {
    try {
      activePdfDoc.destroy();
    } catch {
      /* ignore cleanup errors */
    }
    activePdfDoc = null;
  }
  if (activeMediaBlobUrl) {
    URL.revokeObjectURL(activeMediaBlobUrl);
    activeMediaBlobUrl = "";
  }
}

export function closeDocPreviewModal() {
  revokeMediaBlob();
  activeDownloadHandler = null;
  const docPane = $("#dp-pane-doc");
  if (docPane) docPane.innerHTML = "";
  const media = $("#dp-pane-media");
  if (media) media.innerHTML = "";
  $("#doc-preview-modal")?.classList.add("hidden");
  const anyOtherOpen = [
    "#notif-drawer",
    "#quick-search-modal",
    "#confirm-modal",
    "#citation-modal",
    "#password-modal",
    "#grading-modal",
  ].some((sel) => {
    const el = $(sel);
    return el && !el.classList.contains("hidden");
  });
  const anyDrawerOpen = Array.from($$(".ck-drawer--form")).some((el) => !el.classList.contains("hidden"));
  if (!anyOtherOpen && !anyDrawerOpen) {
    $("#overlay-backdrop")?.classList.add("hidden");
  }
}

function setActiveModalTab(tab) {
  $$("#doc-preview-modal .ck-subtab").forEach((b) => {
    b.classList.toggle("is-active", b.dataset.dpTab === tab);
  });
  $("#dp-pane-doc")?.classList.toggle("hidden", tab !== "doc");
  $("#dp-pane-spec")?.classList.toggle("hidden", tab !== "spec");
  $("#dp-pane-media")?.classList.toggle("hidden", tab !== "media");
}

function triggerBlobDownload(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName || "tai_lieu.pdf";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

async function renderPdfIntoContainer(container, pdfBlob, fileName = "tai_lieu.pdf") {
  if (!container) return;
  const currentSeq = ++renderSeq;
  container.innerHTML = `
    <div class="ck-pdf-toolbar">
      <div class="ck-pdf-toolbar__group">
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="prev">Trang trước</button>
        <span data-pdf-page-info class="mono">Đang tải PDF...</span>
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="next">Trang sau</button>
      </div>
      <div class="ck-pdf-toolbar__group">
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="zoom-out">−</button>
        <span data-pdf-zoom-label class="mono">Vừa khung</span>
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="zoom-in">+</button>
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="fit">Vừa khung</button>
        <button type="button" class="ck-pdf-toolbar__btn" data-pdf-act="open-tab">Mở tab mới</button>
      </div>
    </div>
    <div id="dp-pdf-pages" class="ck-pdf-pages"></div>
  `;

  const pagesHost = container.querySelector("#dp-pdf-pages");
  const pageInfoEl = container.querySelector("[data-pdf-page-info]");
  const zoomLabelEl = container.querySelector("[data-pdf-zoom-label]");

  try {
    const pdfjsLib = await getPdfJs();
    if (currentSeq !== renderSeq) return;
    const rawBuffer = await pdfBlob.arrayBuffer();
    if (currentSeq !== renderSeq) return;

    const loadingTask = pdfjsLib.getDocument({ data: new Uint8Array(rawBuffer) });
    const pdfDoc = await loadingTask.promise;
    if (currentSeq !== renderSeq) {
      pdfDoc.destroy();
      return;
    }
    activePdfDoc = pdfDoc;
    const totalPages = pdfDoc.numPages;
    let zoomFactor = null; // null = fit container width
    let currentPage = 1;

    const updateNavLabels = (effectiveScale) => {
      if (pageInfoEl) pageInfoEl.textContent = `Trang ${currentPage} / ${totalPages}`;
      if (zoomLabelEl) zoomLabelEl.textContent = zoomFactor ? `${Math.round(effectiveScale * 100)}%` : "Vừa khung";
    };

    const drawAllPages = async () => {
      const drawSeq = renderSeq;
      if (!pagesHost) return;
      pagesHost.innerHTML = "";
      const availWidth = Math.max(360, (pagesHost.clientWidth || container.clientWidth || 880) - 44);
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      let shownScale = zoomFactor || 1.25;

      for (let num = 1; num <= totalPages; num += 1) {
        if (drawSeq !== renderSeq) return;
        const page = await pdfDoc.getPage(num);
        const baseVp = page.getViewport({ scale: 1 });
        const fitScale = Math.min(1.6, Math.max(0.75, availWidth / baseVp.width));
        const scale = zoomFactor || fitScale;
        shownScale = scale;
        const vp = page.getViewport({ scale });

        const wrap = document.createElement("div");
        wrap.className = "ck-pdf-page-wrap";
        wrap.dataset.pageNumber = String(num);

        const canvas = document.createElement("canvas");
        canvas.className = "ck-pdf-page-canvas";
        canvas.width = Math.floor(vp.width * dpr);
        canvas.height = Math.floor(vp.height * dpr);
        canvas.style.width = `${Math.floor(vp.width)}px`;
        canvas.style.height = `${Math.floor(vp.height)}px`;

        const caption = document.createElement("div");
        caption.className = "ck-pdf-page-caption";
        caption.textContent = `${fileName} · Trang ${num}/${totalPages}`;

        wrap.appendChild(canvas);
        wrap.appendChild(caption);
        pagesHost.appendChild(wrap);

        const ctx = canvas.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        await page.render({ canvasContext: ctx, viewport: vp }).promise;
      }
      updateNavLabels(shownScale);
    };

    const scrollToPage = (targetPage) => {
      currentPage = Math.max(1, Math.min(totalPages, targetPage));
      const wrap = pagesHost?.querySelector(`[data-page-number="${currentPage}"]`);
      if (wrap) wrap.scrollIntoView({ behavior: "smooth", block: "start" });
      if (pageInfoEl) pageInfoEl.textContent = `Trang ${currentPage} / ${totalPages}`;
    };

    container.querySelectorAll("[data-pdf-act]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const act = btn.dataset.pdfAct;
        if (act === "prev") scrollToPage(currentPage - 1);
        else if (act === "next") scrollToPage(currentPage + 1);
        else if (act === "zoom-in") {
          zoomFactor = Math.min(2.5, (zoomFactor || 1.2) + 0.2);
          await drawAllPages();
        } else if (act === "zoom-out") {
          zoomFactor = Math.max(0.6, (zoomFactor || 1.2) - 0.2);
          await drawAllPages();
        } else if (act === "fit") {
          zoomFactor = null;
          await drawAllPages();
        } else if (act === "open-tab" && activeMediaBlobUrl) {
          window.open(activeMediaBlobUrl, "_blank", "noopener");
        }
      });
    });

    await drawAllPages();
  } catch (err) {
    if (pagesHost) {
      pagesHost.innerHTML = `<div class="ck-empty-state" style="background:#fff;border-radius:8px;padding:24px;max-width:520px">Không thể dựng trang PDF trong trình duyệt (${esc(err.message || err)}). Vui lòng bấm <b>Tải tệp gốc</b> ở góc trên phải.</div>`;
    }
  }
}

export async function taiVeTaiLieuNopBai(nopBaiId, fileName = "bao_cao.pdf", btnEl = null) {
  const run = async () => {
    try {
      const blob = await apiFetchBlob(`/api/nop-bai/${encodeURIComponent(nopBaiId)}/tai-ve`);
      triggerBlobDownload(blob, fileName || `bai_nop_${nopBaiId}.pdf`);
      showToast(`Đã tải xuống tệp ${fileName || "báo cáo PDF"}.`, "ok");
    } catch (e) {
      showToast(e.message || "Không thể tải tệp PDF.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang tải...", run);
  else await run();
}

export async function taiVeMinhChung(yeuCauId, fileName = "minh_chung.pdf", btnEl = null) {
  const run = async () => {
    try {
      const blob = await apiFetchBlob(`/api/gia-han/${encodeURIComponent(yeuCauId)}/minh-chung?download=true`);
      triggerBlobDownload(blob, fileName || `minh_chung_${yeuCauId}.pdf`);
      showToast(`Đã tải xuống minh chứng ${fileName}.`, "ok");
    } catch (e) {
      showToast(e.message || "Không thể tải minh chứng.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang tải...", run);
  else await run();
}

async function renderPdfModal(data, pdfBlob, onDownload) {
  closeAllFormDrawers();
  revokeMediaBlob();
  activeDownloadHandler = onDownload;

  const typedBlob = new Blob([pdfBlob], { type: "application/pdf" });
  activeMediaBlobUrl = URL.createObjectURL(typedBlob);

  $("#dp-title").textContent = data.ten_tep || "Xem tài liệu PDF";
  const kd = data.kiem_dinh_docx || {};
  const specBadge = kd.dat_chuan
    ? `<span class="ck-tag ck-tag--ok">Đạt chuẩn Điều 6 (0 lỗi)</span>`
    : `<span class="ck-tag ck-tag--err">Phát hiện ${kd.tong_loi || 0} lỗi Điều 6</span>`;
  $("#dp-badges").innerHTML = [
    data.ma_moc ? `<span class="ck-mono-pill">${esc(data.ma_moc)}</span>` : "",
    data.ma_de_tai ? `<span class="ck-mono-pill">${esc(data.ma_de_tai)}</span>` : "",
    data.trang_thai ? statusTag(data.trang_thai) : "",
    data.danh_gia_gv ? statusTag(data.danh_gia_gv) : "",
    specBadge,
  ]
    .filter(Boolean)
    .join(" ");

  const svLine = data.ma_sv ? `<b>Sinh viên:</b> ${esc(data.ho_ten_sv || "")} (<span class="mono">${esc(data.ma_sv)}</span>) · ` : "";
  const dtLine = data.ten_de_tai ? `<b>Đề tài:</b> ${esc(data.ten_de_tai)} · ` : "";
  $("#dp-meta").innerHTML = `
    <div>${svLine}${dtLine}<b>Ngày nộp:</b> <span class="mono">${esc(data.ngay_nop || "-")}</span></div>
    <div style="margin-top:4px"><b>Thông số PDF:</b> ${data.tong_trang || 1} trang · ${data.tong_tu || 0} từ · <b>SHA-256:</b> <code style="word-break:break-all">${esc(data.sha256 || "")}</code></div>
    ${data.nhan_xet_gv ? `<div style="margin-top:4px"><b>Nhận xét GVHD:</b> ${esc(data.nhan_xet_gv)}</div>` : ""}
  `;

  $("#dp-tabs")?.classList.remove("hidden");
  setActiveModalTab("doc");

  const errs = kd.chi_tiet_loi || [];
  const specPane = $("#dp-pane-spec");
  specPane.innerHTML = errs.length
    ? `
      <div class="ck-table-scroll ck-table-scroll--md">
        <table class="ck-table">
          <thead><tr><th>Loại lỗi</th><th>Vị trí</th><th>Hiện tại</th><th>Yêu cầu</th><th>Điều khoản</th></tr></thead>
          <tbody>${errs
            .map(
              (l) =>
                `<tr><td><span class="ck-tag ck-tag--err">${esc(docxErrorLabel(l.loai_loi))}</span></td><td>${esc(l.vi_tri)}</td><td>${esc(l.hien_tai)}</td><td>${esc(l.yeu_cau)}</td><td>${esc(l.dieu_khoan)}</td></tr>`
            )
            .join("")}</tbody>
        </table>
      </div>`
    : `<div class="ck-result-box ck-result-ok" style="margin-top:0"><b>Đạt chuẩn hoàn toàn:</b> Tài liệu PDF đáp ứng đầy đủ 5 nhóm quy chuẩn Điều 6 (Khổ A4 &amp; Lề trang, Phông Times New Roman 13pt, Giãn dòng 1.5, 6 mục bắt buộc và Trích dẫn khớp Tài liệu tham khảo).</div>`;

  $("#overlay-backdrop")?.classList.remove("hidden");
  $("#doc-preview-modal")?.classList.remove("hidden");

  await renderPdfIntoContainer($("#dp-pane-doc"), typedBlob, data.ten_tep || "bao_cao.pdf");
}

export async function xemTaiLieuNopBai(nopBaiId, btnEl = null) {
  const run = async () => {
    try {
      const [data, pdfBlob] = await Promise.all([
        apiFetch(`/api/nop-bai/${encodeURIComponent(nopBaiId)}/xem`),
        apiFetchBlob(`/api/nop-bai/${encodeURIComponent(nopBaiId)}/tai-ve?inline=true`),
      ]);
      await renderPdfModal(data, pdfBlob, (dlBtn) => taiVeTaiLieuNopBai(nopBaiId, data.ten_tep, dlBtn));
    } catch (e) {
      showToast(e.message || "Không thể mở trình xem PDF.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang mở...", run);
  else await run();
}

export async function xemMinhChungGiaHan(yeuCauId, fileName = "minh_chung.pdf", btnEl = null) {
  const lower = (fileName || "").toLowerCase();
  const run = async () => {
    try {
      closeAllFormDrawers();
      revokeMediaBlob();
      activeDownloadHandler = (dlBtn) => taiVeMinhChung(yeuCauId, fileName, dlBtn);

      const rawBlob = await apiFetchBlob(`/api/gia-han/${encodeURIComponent(yeuCauId)}/minh-chung`);
      const typedBlob = lower.endsWith(".pdf") ? new Blob([rawBlob], { type: "application/pdf" }) : rawBlob;
      activeMediaBlobUrl = URL.createObjectURL(typedBlob);

      $("#dp-title").textContent = fileName || `Minh chứng #${yeuCauId}`;
      $("#dp-badges").innerHTML = `<span class="ck-mono-pill">Đơn gia hạn #${esc(yeuCauId)}</span> <span class="ck-tag ck-tag--info">Minh chứng đính kèm</span>`;
      $("#dp-meta").innerHTML = `<div><b>Tệp minh chứng:</b> ${esc(fileName)} · Xem trực tiếp an toàn theo phân quyền.</div>`;
      $("#dp-tabs")?.classList.add("hidden");
      setActiveModalTab("media");

      $("#overlay-backdrop")?.classList.remove("hidden");
      $("#doc-preview-modal")?.classList.remove("hidden");

      const media = $("#dp-pane-media");
      if (lower.endsWith(".pdf")) {
        await renderPdfIntoContainer(media, typedBlob, fileName);
      } else if (lower.endsWith(".png") || lower.endsWith(".jpg") || lower.endsWith(".jpeg")) {
        media.innerHTML = `<img class="ck-doc-media__img" src="${activeMediaBlobUrl}" alt="${esc(fileName)}" />`;
      } else {
        media.innerHTML = `<div class="ck-empty-state" style="background:#fff;margin:auto;border-radius:8px;padding:24px">Định dạng tệp không hỗ trợ xem trực tiếp, vui lòng bấm <b>Tải tệp gốc</b> ở góc trên phải.</div>`;
      }
    } catch (e) {
      showToast(e.message || "Không thể mở xem minh chứng.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang mở...", run);
  else await run();
}

export function bindDocViewerEvents() {
  $("#dp-btn-close")?.addEventListener("click", closeDocPreviewModal);
  $("#dp-btn-download")?.addEventListener("click", (ev) => {
    if (activeDownloadHandler) activeDownloadHandler(ev.currentTarget);
  });
  $$("#doc-preview-modal .ck-subtab").forEach((b) => {
    b.addEventListener("click", () => setActiveModalTab(b.dataset.dpTab));
  });
  window.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") closeDocPreviewModal();
  });
}
