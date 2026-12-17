/**
 * Defense Councils, Reviewer Assignment (GVPB != GVHD), Clean 6-Column Table & Smart Grading Modal (20/30/50%).
 */
import { $, $$, apiFetch, apiFetchBlob, esc, statusTag, store } from "../api.js";
import { closeAllFormDrawers, openConfirmModal, paginateRows, renderPager, showToast, withLoading } from "../ui.js";
import { xemTaiLieuNopBai } from "./docViewer.js";

let activePc = null;
let onDefenseChanged = null;
let uvPage = 1;
const UV_PAGE_SIZE = 8;
let hdPage = 1;
const HD_PAGE_SIZE = 4;

function capNhatDropdownPhanBien() {
  const dtSel = $("#pc-dt");
  const gvSel = $("#pc-gvpb");
  if (!dtSel || !gvSel) return;
  const maDt = dtSel.value;
  const uv = store.ungVienBaoVe.find((u) => u.ma_de_tai === maDt);
  const gvhd = uv?.ma_gv || "";
  const candidates = store.giangVien.filter((g) => g.ma_gv !== gvhd);
  gvSel.innerHTML = candidates.length
    ? candidates
        .map((g) => `<option value="${esc(g.ma_gv)}">${esc(g.ma_gv)} · ${esc(g.ho_ten)} (${esc(g.nganh)})</option>`)
        .join("")
    : `<option value="">Không có giảng viên hợp lệ</option>`;
}

function renderPhanCongForm() {
  const hdSel = $("#pc-hd");
  const dtSel = $("#pc-dt");
  if (!hdSel || !dtSel) return;
  hdSel.innerHTML = store.hoiDong.length
    ? store.hoiDong
        .map((h) => `<option value="${esc(h.ma_hd)}">${esc(h.ma_hd)} · ${esc(h.ten_hoi_dong)} (${esc(h.ngay_bao_ve)})</option>`)
        .join("")
    : `<option value="">Chưa có tiểu ban hội đồng nào</option>`;

  const eligible = store.ungVienBaoVe.filter((u) => u.du_dieu_kien_bao_ve && !u.da_phan_cong);
  dtSel.innerHTML = eligible.length
    ? eligible
        .map((u) => `<option value="${esc(u.ma_de_tai)}">${esc(u.ma_de_tai)} · ${esc(u.ma_sv)} (GVHD: ${esc(u.ma_gv)})</option>`)
        .join("")
    : `<option value="">Chưa có ứng viên đủ Điều 8 chờ phân công</option>`;
  capNhatDropdownPhanBien();
}

function renderUngVienTable() {
  const tbody = $("#tbl-ung-vien tbody");
  if (!tbody) return;
  const { rows, page, maxPage, total } = paginateRows(store.ungVienBaoVe, uvPage, UV_PAGE_SIZE);
  uvPage = page;
  tbody.innerHTML = rows.length
    ? rows
        .map((u) => {
          const dkTag = u.du_dieu_kien_bao_ve
            ? `<span class="ck-tag ck-tag--ok">Đủ điều kiện</span>`
            : `<span class="ck-tag ck-tag--warn" title="${esc((u.ly_do_thieu || []).join(" · "))}">Chưa đủ (${(u.ly_do_thieu || []).length} mục)</span>`;
          const pcTag = u.da_phan_cong
            ? `<span class="ck-mono-pill">${esc(u.ma_hd)}</span> · PB: <span class="mono">${esc(u.ma_gv_phan_bien)}</span>`
            : `<span class="ck-hint" style="margin:0">Chưa phân công</span>`;
          const docBtn = u.tai_lieu_chinh
            ? `<div style="margin-top:4px"><button type="button" class="ck-btn ck-btn--xs hd-view-doc" data-id="${u.tai_lieu_chinh.nop_bai_id}">Xem ${esc(u.tai_lieu_chinh.ma_moc)} · ${esc(u.tai_lieu_chinh.ten_tep)}</button></div>`
            : "";
          return `<tr><td class="mono">${esc(u.ma_sv)}</td><td><span class="ck-mono-pill">${esc(u.ma_de_tai)}</span> ${esc(u.ten_de_tai)}${docBtn}</td><td>${esc(u.nganh)}</td><td class="mono">${esc(u.ma_gv)}</td><td>${dkTag}</td><td>${pcTag}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="6" class="ck-empty-state">Chưa có đề tài đã duyệt trong đợt hiện tại.</td></tr>`;

  $$("#tbl-ung-vien .hd-view-doc").forEach((b) => {
    b.addEventListener("click", () => xemTaiLieuNopBai(Number(b.dataset.id), b));
  });

  renderPager("#uv-pager", {
    total,
    page,
    maxPage,
    unit: "ứng viên",
    onPageChange: (next) => {
      uvPage = next;
      renderUngVienTable();
    },
  });
}

function capNhatPreviewDiem() {
  const parse = (id) => {
    const v = $(id)?.value;
    if (v === "" || v == null) return null;
    const n = Number(v);
    return Number.isNaN(n) ? null : n;
  };
  const d1 = parse("#gm-gvhd");
  const d2 = parse("#gm-gvpb");
  const d3 = parse("#gm-hd");
  const numEl = $("#gm-preview-num");
  const xlEl = $("#gm-preview-xl");
  if (!numEl || !xlEl) return;

  if (d1 === null || d2 === null || d3 === null) {
    numEl.textContent = "-";
    xlEl.textContent = "Chưa đủ cả 3 đầu điểm để tính tổng kết";
    return;
  }
  const tong = Math.round((0.2 * d1 + 0.3 * d2 + 0.5 * d3) * 100) / 100;
  const xl = tong >= 9 ? "Xuất sắc" : tong >= 8 ? "Giỏi" : tong >= 7 ? "Khá" : tong >= 5.5 ? "Trung bình" : "Không đạt";
  numEl.textContent = tong.toFixed(2);
  xlEl.textContent = `Xếp loại dự kiến: ${xl}`;
}

function moModalChamDiem(pc) {
  activePc = pc;
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  const isCt = role === "chu_tich_hd";
  const isGvhd = role === "giang_vien" && maLk === pc.ma_gv_huong_dan;
  const isGvpb = role === "giang_vien" && maLk === pc.ma_gv_phan_bien;

  $("#gm-title").textContent = `Chấm điểm ${pc.ma_de_tai} · ${pc.ma_sv}`;
  $("#gm-meta").textContent = `${pc.ten_de_tai} | GVHD: ${pc.ma_gv_huong_dan} (${pc.ten_gv_huong_dan}) · Phản biện: ${pc.ma_gv_phan_bien} (${pc.ten_gv_phan_bien})`;

  const setField = (id, val, editable) => {
    const el = $(id);
    if (!el) return;
    el.value = val ?? "";
    el.disabled = !editable;
  };
  setField("#gm-gvhd", pc.diem_gvhd, isCt || isGvhd);
  setField("#gm-gvpb", pc.diem_gvpb, isCt || isGvpb);
  setField("#gm-hd", pc.diem_hoi_dong, isCt);
  const nxEl = $("#gm-nx");
  if (nxEl) {
    nxEl.value = pc.nhan_xet_hd || "";
    nxEl.disabled = !(isCt || isGvhd || isGvpb);
  }
  $("#gm-btn-chot")?.classList.toggle("hidden", !isCt);
  capNhatPreviewDiem();

  closeAllFormDrawers();
  $("#overlay-backdrop")?.classList.remove("hidden");
  $("#grading-modal")?.classList.remove("hidden");
}

async function submitChamDiem(chotDiem) {
  if (!activePc) return;
  const pcId = activePc.id;
  const readNum = (id) => {
    const el = $(id);
    if (!el || el.disabled || el.value === "") return null;
    const n = Number(el.value);
    return Number.isNaN(n) ? null : n;
  };
  const payload = {
    diem_gvhd: readNum("#gm-gvhd"),
    diem_gvpb: readNum("#gm-gvpb"),
    diem_hoi_dong: readNum("#gm-hd"),
    nhan_xet_hd: $("#gm-nx")?.value?.trim() || null,
    chot_diem: Boolean(chotDiem),
  };

  if (chotDiem) {
    $("#grading-modal")?.classList.add("hidden");
    const resModal = await openConfirmModal({
      title: `Chốt điểm chính thức cho ${activePc.ma_de_tai}`,
      message: "Sau khi chốt, bảng điểm sẽ bị khóa bất biến và đồng bộ hoàn thành mốc M5 cho sinh viên. Xác nhận chốt?",
      requireReason: false,
      confirmText: "Chốt điểm chính thức",
    });
    if (!resModal.ok) return;
  }

  try {
    await apiFetch(`/api/hoi-dong/phan-cong/${pcId}/cham-diem`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    closeAllFormDrawers();
    showToast(chotDiem ? `Đã chốt điểm chính thức cho ${activePc.ma_de_tai}.` : `Đã lưu bảng điểm cho ${activePc.ma_de_tai}.`, "ok");
    if (onDefenseChanged) await onDefenseChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

function renderHoiDongList() {
  const container = $("#hd-list-container");
  const pager = $("#hd-pager");
  if (!container) return;
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;

  if (!store.hoiDong.length) {
    pager?.classList.add("hidden");
    container.innerHTML = `<div class="ck-card"><div class="ck-empty-state">${
      role === "sinh_vien"
        ? "Bạn chưa được phân công vào tiểu ban Hội đồng bảo vệ nào."
        : role === "giang_vien"
          ? "Chưa có sinh viên hướng dẫn hoặc phản biện nào của bạn được phân công bảo vệ."
          : "Chưa có tiểu ban Hội đồng bảo vệ nào. Bấm '+ Tạo Hội đồng' ở góc trên phải để khởi tạo."
    }</div></div>`;
    return;
  }

  const { rows: hdRows, page, maxPage, total } = paginateRows(store.hoiDong, hdPage, HD_PAGE_SIZE);
  hdPage = page;
  const pcLookup = new Map();
  container.innerHTML = hdRows
    .map((hd) => {
      const uyVien = (hd.uy_vien || []).join(", ") || "-";
      const rowsHtml = (hd.phan_cong || []).length
        ? hd.phan_cong
            .map((pc) => {
              pcLookup.set(pc.id, pc);
              const locked = pc.trang_thai === "da_chot";
              const isCt = role === "chu_tich_hd";
              const isGvhd = role === "giang_vien" && maLk === pc.ma_gv_huong_dan;
              const isGvpb = role === "giang_vien" && maLk === pc.ma_gv_phan_bien;
              const canGrade = !locked && (isCt || isGvhd || isGvpb);

              const docBtn = pc.tai_lieu_chinh
                ? `<button type="button" class="ck-btn ck-btn--xs hd-view-doc" data-id="${pc.tai_lieu_chinh.nop_bai_id}" title="${esc(pc.tai_lieu_chinh.ten_tep)}">Xem ${esc(pc.tai_lieu_chinh.ma_moc)}</button>`
                : "";
              const actionBtns = [];
              if (docBtn) actionBtns.push(docBtn);
              if (canGrade) {
                actionBtns.push(`<button type="button" class="ck-btn ck-btn--xs ck-btn--primary pc-open-grade" data-id="${pc.id}">Chấm điểm</button>`);
              } else if (locked) {
                actionBtns.push(`<span class="ck-tag ck-tag--ok">Đã khóa</span>`);
              }
              const actionHtml = actionBtns.length ? `<div class="ck-btn-row--compact">${actionBtns.join("")}</div>` : "-";
              const scorePill = `HD: <b>${pc.diem_gvhd ?? "-"}</b> · PB: <b>${pc.diem_gvpb ?? "-"}</b> · HĐ: <b>${pc.diem_hoi_dong ?? "-"}</b>`;
              const totalCell = pc.diem_tong_ket != null
                ? `<span class="mono" style="font-size:14px;font-weight:700;color:var(--ck-primary)">${pc.diem_tong_ket}</span> <span class="ck-tag ck-tag--ok">${esc(pc.xep_loai)}</span>`
                : `<span class="ck-hint" style="margin:0">Chưa đủ 3 điểm</span>`;

              return `
                <tr>
                  <td><span class="ck-mono-pill">${esc(pc.ma_de_tai)}</span> <b>${esc(pc.ma_sv)}</b><div class="ck-hint" style="margin:2px 0 0">${esc(pc.ho_ten_sv)} · ${esc(pc.ten_de_tai)}</div></td>
                  <td><div class="mono">HD: ${esc(pc.ma_gv_huong_dan)}</div><div class="mono">PB: ${esc(pc.ma_gv_phan_bien)}</div></td>
                  <td class="mono">${scorePill}${pc.nhan_xet_hd ? `<div class="ck-hint" style="margin:2px 0 0">${esc(pc.nhan_xet_hd)}</div>` : ""}</td>
                  <td>${totalCell}</td>
                  <td>${statusTag(pc.trang_thai)}</td>
                  <td>${actionHtml}</td>
                </tr>`;
            })
            .join("")
        : `<tr><td colspan="6" class="ck-empty-state">Chưa phân công đề tài nào vào hội đồng này.</td></tr>`;

      return `
        <div class="ck-card">
          <div class="ck-card__head">
            <div>
              <span class="ck-mono-pill">${esc(hd.ma_hd)}</span>
              <strong style="margin-left:8px">${esc(hd.ten_hoi_dong)}</strong>
              <span class="ck-hint" style="margin-left:10px">${esc(hd.nganh)} · Ngày ${esc(hd.ngay_bao_ve)} · Phòng ${esc(hd.phong || "-")}</span>
            </div>
            <div class="ck-btn-row">
              ${role === "chu_tich_hd" || role === "thu_ky_khoa" ? `<button type="button" class="ck-btn ck-btn--sm hd-export-one" data-hd="${esc(hd.ma_hd)}">Xuất CSV</button>` : ""}
              ${statusTag(hd.trang_thai)}
            </div>
          </div>
          <p class="ck-hint" style="margin:0 0 10px"><b>Chủ tịch:</b> ${esc(hd.chu_tich)} · <b>Thư ký HĐ:</b> ${esc(hd.thu_ky_hd || "-")} · <b>Ủy viên:</b> ${esc(uyVien)}</p>
          <div class="ck-table-scroll ck-table-scroll--md">
            <table class="ck-table">
              <thead><tr><th>Đề tài &amp; Sinh viên</th><th>GVHD / Phản biện</th><th>Điểm thành phần</th><th>Tổng kết &amp; Xếp loại</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </div>`;
    })
    .join("");

  $$(".pc-open-grade").forEach((b) => {
    b.addEventListener("click", () => {
      const pc = pcLookup.get(Number(b.dataset.id));
      if (pc) moModalChamDiem(pc);
    });
  });
  $$(".hd-export-one").forEach((b) => {
    b.addEventListener("click", () => xuatCsvHoiDong(b.dataset.hd, b));
  });
  $$("#hd-list-container .hd-view-doc").forEach((b) => {
    b.addEventListener("click", () => xemTaiLieuNopBai(Number(b.dataset.id), b));
  });

  pager?.classList.toggle("hidden", total <= HD_PAGE_SIZE);
  renderPager(pager, {
    total,
    page,
    maxPage,
    unit: "hội đồng",
    onPageChange: (next) => {
      hdPage = next;
      renderHoiDongList();
    },
  });
}

async function xuatCsvHoiDong(maHd = "", btnEl = null) {
  const qs = maHd ? `?ma_hd=${encodeURIComponent(maHd)}` : "";
  const runner = async () => {
    try {
      const blob = await apiFetchBlob(`/api/hoi-dong/xuat-csv${qs}`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = maHd ? `bang_diem_${maHd}.csv` : "bang_diem_hoi_dong.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast(maHd ? `Đã tải bảng điểm hội đồng ${maHd}.` : "Đã tải bảng điểm toàn bộ hội đồng.", "ok");
    } catch (e) {
      showToast(e.message || "Không thể xuất CSV hội đồng.", "err");
    }
  };
  if (btnEl) await withLoading(btnEl, "Đang xuất...", runner);
  else await runner();
}

export async function taiHoiDong(onChanged) {
  onDefenseChanged = onChanged;
  const role = store.user?.vai_tro;
  const hdRes = await apiFetch("/api/hoi-dong");
  store.hoiDong = hdRes.danh_sach || [];

  if (role === "chu_tich_hd" || role === "thu_ky_khoa") {
    const uvRes = await apiFetch("/api/hoi-dong/ung-vien");
    store.ungVienBaoVe = uvRes.danh_sach || [];
    renderUngVienTable();
    renderPhanCongForm();
  }
  renderHoiDongList();
}

export function bindDefenseEvents(onChanged) {
  onDefenseChanged = onChanged;
  $("#pc-dt")?.addEventListener("change", capNhatDropdownPhanBien);
  $("#btn-reload-hd")?.addEventListener("click", () => taiHoiDong(onChanged));

  ["#gm-gvhd", "#gm-gvpb", "#gm-hd"].forEach((id) => {
    $(id)?.addEventListener("input", capNhatPreviewDiem);
  });
  $("#gm-btn-save")?.addEventListener("click", () => submitChamDiem(false));
  $("#gm-btn-chot")?.addEventListener("click", () => submitChamDiem(true));

  $("#form-tao-hd")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-tao-hd"), "Đang tạo...", async () => {
      try {
        const uyVien = ($("#hd-uyvien")?.value || "")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
        const res = await apiFetch("/api/hoi-dong", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ten_hoi_dong: $("#hd-ten").value.trim(),
            nganh: $("#hd-nganh").value,
            ngay_bao_ve: $("#hd-ngay").value,
            phong: $("#hd-phong").value.trim(),
            thu_ky_hd: $("#hd-thuky").value.trim(),
            uy_vien: uyVien,
          }),
        });
        $("#hd-ten").value = "";
        closeAllFormDrawers();
        showToast(`Đã tạo tiểu ban hội đồng ${res.ma_hd}.`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#form-phan-cong")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const maHd = $("#pc-hd")?.value;
    const maDt = $("#pc-dt")?.value;
    const maGvpb = $("#pc-gvpb")?.value;
    if (!maHd || !maDt || !maGvpb) {
      showToast("Vui lòng chọn đủ Hội đồng, Đề tài đủ Điều 8 và Giảng viên phản biện.", "warn");
      return;
    }
    await withLoading($("#btn-phan-cong"), "Đang phân công...", async () => {
      try {
        await apiFetch(`/api/hoi-dong/${encodeURIComponent(maHd)}/phan-cong`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ma_de_tai: maDt, ma_gv_phan_bien: maGvpb }),
        });
        closeAllFormDrawers();
        showToast(`Đã phân công ${maDt} vào ${maHd} (GVPB: ${maGvpb}).`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#btn-export-hd-csv")?.addEventListener("click", (ev) => {
    xuatCsvHoiDong("", ev.currentTarget);
  });
}
