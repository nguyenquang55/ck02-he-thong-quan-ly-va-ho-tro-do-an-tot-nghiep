/**
 * In-Browser Document Preview & Secure Download Viewer (All 4 Roles).
 */
import { $, $$, apiFetch, apiFetchBlob, docxErrorLabel, esc, statusTag } from "../api.js";
import { closeAllFormDrawers, showToast, withLoading } from "../ui.js";

let activeMediaBlobUrl = "";
let activeDownloadHandler = null;

function revokeMediaBlob() {
  if (activeMediaBlobUrl) {
    URL.revokeObjectURL(activeMediaBlobUrl);
    activeMediaBlobUrl = "";
  }
}

export function closeDocPreviewModal() {
  revokeMediaBlob();
  activeDownloadHandler = null;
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
  a.download = fileName || "tai_lieu.docx";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function taiVeTaiLieuNopBai(nopBaiId, fileName = "bao_cao.docx", btnEl = null) {
  const run = async () => {
    try {
      const blob = await apiFetchBlob(`/api/nop-bai/${encodeURIComponent(nopBaiId)}/tai-ve`);
      triggerBlobDownload(blob, fileName || `bai_nop_${nopBaiId}.docx`);
      showToast(`Đã tải xuống tệp ${fileName || "báo cáo"}.`, "ok");
    } catch (e) {
      showToast(e.message || "Không thể tải tệp.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang tải...", run);
  else await run();
}

export async function taiVeMinhChung(yeuCauId, fileName = "minh_chung", btnEl = null) {
  const run = async () => {
    try {
      const blob = await apiFetchBlob(`/api/gia-han/${encodeURIComponent(yeuCauId)}/minh-chung?download=true`);
      triggerBlobDownload(blob, fileName || `minh_chung_${yeuCauId}`);
      showToast(`Đã tải xuống minh chứng ${fileName}.`, "ok");
    } catch (e) {
      showToast(e.message || "Không thể tải minh chứng.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang tải...", run);
  else await run();
}

function renderDocxContentModal(data, onDownload) {
  closeAllFormDrawers();
  revokeMediaBlob();
  activeDownloadHandler = onDownload;

  $("#dp-title").textContent = data.ten_tep || "Xem tài liệu";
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
    <div style="margin-top:4px"><b>Thống kê nội dung:</b> ${data.tong_doan || 0} đoạn · ${data.tong_bang || 0} bảng · ${data.tong_tu || 0} từ · <b>SHA-256:</b> <code style="word-break:break-all">${esc(data.sha256 || "")}</code></div>
    ${data.nhan_xet_gv ? `<div style="margin-top:4px"><b>Nhận xét GVHD:</b> ${esc(data.nhan_xet_gv)}</div>` : ""}
  `;

  $("#dp-tabs")?.classList.remove("hidden");
  setActiveModalTab("doc");

  const outlineEl = $("#dp-outline");
  const headings = data.muc_luc || [];
  outlineEl.innerHTML = headings.length
    ? `<div class="ck-doc-outline__title">Mục lục phát hiện (${headings.length})</div>` +
      headings
        .map(
          (h, idx) =>
            `<button type="button" class="ck-doc-outline__item" data-hidx="${idx}">${esc(h)}</button>`
        )
        .join("")
    : `<div class="ck-hint" style="margin:0">Không phát hiện tiêu đề mục lục riêng; hiển thị toàn bộ đoạn văn bên cạnh.</div>`;

  const pageEl = $("#dp-page");
  let hCounter = 0;
  const parasHtml = (data.doan_van || [])
    .map((p) => {
      if (p.la_tieu_de) {
        const hid = `dp-h-${hCounter++}`;
        return `<h4 id="${hid}" class="ck-doc-heading">${esc(p.noi_dung)}</h4>`;
      }
      return `<p class="ck-doc-para">${esc(p.noi_dung)}</p>`;
    })
    .join("");

  const tablesHtml = (data.bang_tom_tat || [])
    .map(
      (tbl, ti) => `
      <div class="ck-doc-table-wrap">
        <div class="ck-hint" style="margin:0 0 6px"><b>Bảng #${ti + 1} trong tài liệu</b></div>
        <table class="ck-table">
          <tbody>${tbl
            .map((row) => `<tr>${row.map((cell) => `<td>${esc(cell)}</td>`).join("")}</tr>`)
            .join("")}</tbody>
        </table>
      </div>`
    )
    .join("");

  const truncNote = data.bi_cat_bot
    ? `<div class="ck-result-box ck-result-warn" style="margin-top:14px">Đang hiển thị 120 đoạn đầu tiên (${data.tong_doan} đoạn tổng cộng). Bấm <b>Tải tệp gốc</b> ở góc trên phải để đọc toàn bộ tệp Word.</div>`
    : "";

  pageEl.innerHTML =
    (parasHtml || `<div class="ck-empty-state">Tệp báo cáo không có đoạn văn bản nào.</div>`) +
    tablesHtml +
    truncNote;
  pageEl.scrollTop = 0;

  outlineEl.querySelectorAll(".ck-doc-outline__item").forEach((btn, idx) => {
    btn.addEventListener("click", () => {
      const target = $(`#dp-h-${idx}`);
      target?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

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
    : `<div class="ck-result-box ck-result-ok" style="margin-top:0"><b>Đạt chuẩn hoàn toàn:</b> Tài liệu đáp ứng đầy đủ 5 nhóm quy chuẩn Điều 6 (Khổ A4 &amp; Lề trang, Phông Times New Roman 13pt, Giãn dòng 1.5, 6 mục bắt buộc và Trích dẫn khớp Tài liệu tham khảo).</div>`;

  $("#overlay-backdrop")?.classList.remove("hidden");
  $("#doc-preview-modal")?.classList.remove("hidden");
}

export async function xemTaiLieuNopBai(nopBaiId, btnEl = null) {
  const run = async () => {
    try {
      const data = await apiFetch(`/api/nop-bai/${encodeURIComponent(nopBaiId)}/xem`);
      renderDocxContentModal(data, (dlBtn) => taiVeTaiLieuNopBai(nopBaiId, data.ten_tep, dlBtn));
    } catch (e) {
      showToast(e.message || "Không thể mở xem tài liệu.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang mở...", run);
  else await run();
}

export async function xemMinhChungGiaHan(yeuCauId, fileName = "minh_chung", btnEl = null) {
  const lower = (fileName || "").toLowerCase();
  const run = async () => {
    try {
      if (lower.endsWith(".docx")) {
        const data = await apiFetch(`/api/gia-han/${encodeURIComponent(yeuCauId)}/minh-chung?preview=true`);
        renderDocxContentModal(data, (dlBtn) => taiVeMinhChung(yeuCauId, fileName, dlBtn));
        return;
      }

      closeAllFormDrawers();
      revokeMediaBlob();
      activeDownloadHandler = (dlBtn) => taiVeMinhChung(yeuCauId, fileName, dlBtn);

      const blob = await apiFetchBlob(`/api/gia-han/${encodeURIComponent(yeuCauId)}/minh-chung`);
      activeMediaBlobUrl = URL.createObjectURL(blob);

      $("#dp-title").textContent = fileName || `Minh chứng #${yeuCauId}`;
      $("#dp-badges").innerHTML = `<span class="ck-mono-pill">Đơn gia hạn #${esc(yeuCauId)}</span> <span class="ck-tag ck-tag--info">Minh chứng đính kèm</span>`;
      $("#dp-meta").innerHTML = `<div><b>Tệp minh chứng:</b> ${esc(fileName)} · Xem trực tiếp an toàn theo phân quyền.</div>`;
      $("#dp-tabs")?.classList.add("hidden");
      setActiveModalTab("media");

      const media = $("#dp-pane-media");
      if (lower.endsWith(".pdf")) {
        media.innerHTML = `<iframe class="ck-doc-media__frame" src="${activeMediaBlobUrl}" title="${esc(fileName)}"></iframe>`;
      } else if (lower.endsWith(".png") || lower.endsWith(".jpg") || lower.endsWith(".jpeg")) {
        media.innerHTML = `<img class="ck-doc-media__img" src="${activeMediaBlobUrl}" alt="${esc(fileName)}" />`;
      } else {
        media.innerHTML = `<div class="ck-empty-state">Định dạng tệp không hỗ trợ xem trực tiếp, vui lòng bấm <b>Tải tệp gốc</b> ở góc trên phải.</div>`;
      }

      $("#overlay-backdrop")?.classList.remove("hidden");
      $("#doc-preview-modal")?.classList.remove("hidden");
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
