/**
 * Defense Councils, Independent Reviewer Assignment (GVPB != GVHD), Role-scoped Grading & CSV Export.
 */
import { $, $$, apiFetch, esc, statusTag, store } from "../api.js";
import { openConfirmModal, showToast, withLoading } from "../ui.js";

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
  tbody.innerHTML = store.ungVienBaoVe.length
    ? store.ungVienBaoVe
        .slice(0, 60)
        .map((u) => {
          const dkTag = u.du_dieu_kien_bao_ve
            ? `<span class="ck-tag ck-tag--ok">Đủ điều kiện</span>`
            : `<span class="ck-tag ck-tag--warn" title="${esc((u.ly_do_thieu || []).join(" · "))}">Chưa đủ (${(u.ly_do_thieu || []).length} mục)</span>`;
          const pcTag = u.da_phan_cong
            ? `<span class="ck-mono-pill">${esc(u.ma_hd)}</span> · PB: <span class="mono">${esc(u.ma_gv_phan_bien)}</span>`
            : `<span class="ck-hint" style="margin:0">Chưa phân công</span>`;
          return `<tr><td class="mono">${esc(u.ma_sv)}</td><td><span class="ck-mono-pill">${esc(u.ma_de_tai)}</span> ${esc(u.ten_de_tai)}</td><td>${esc(u.nganh)}</td><td class="mono">${esc(u.ma_gv)}</td><td>${dkTag}</td><td>${pcTag}</td></tr>`;
        })
        .join("")
    : `<tr><td colspan="6" class="ck-empty-state">Chưa có đề tài đã duyệt trong đợt hiện tại.</td></tr>`;
}

async function xuLyChamDiem(pcId, rowEl, chotDiem, onChanged) {
  const role = store.user?.vai_tro;
  const readNum = (sel) => {
    const inp = rowEl.querySelector(sel);
    if (!inp || inp.disabled || inp.value === "") return null;
    const v = Number(inp.value);
    return Number.isNaN(v) ? null : v;
  };
  const payload = {
    diem_gvhd: readNum(".pc-d-gvhd"),
    diem_gvpb: readNum(".pc-d-gvpb"),
    diem_hoi_dong: readNum(".pc-d-hd"),
    nhan_xet_hd: rowEl.querySelector(".pc-nx")?.value?.trim() || null,
    chot_diem: Boolean(chotDiem),
  };

  if (chotDiem) {
    const resModal = await openConfirmModal({
      title: `Chốt điểm bảo vệ #${pcId}`,
      message: "Sau khi chốt chính thức, bảng điểm bảo vệ sẽ bị khóa bất biến và đồng bộ hoàn thành mốc M5 cho sinh viên. Xác nhận chốt?",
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
    showToast(
      chotDiem
        ? `Đã chốt điểm chính thức cho phân công #${pcId}.`
        : role === "giang_vien"
          ? `Đã lưu điểm thành phần của giảng viên.`
          : `Đã lưu bảng điểm bảo vệ #${pcId}.`,
      "ok"
    );
    await onChanged();
  } catch (e) {
    showToast(e.message, "err");
  }
}

function renderHoiDongList(onChanged) {
  const container = $("#hd-list-container");
  if (!container) return;
  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;

  if (!store.hoiDong.length) {
    container.innerHTML = `<div class="ck-empty-state">${
      role === "sinh_vien"
        ? "Bạn chưa được phân công vào tiểu ban Hội đồng bảo vệ nào."
        : role === "giang_vien"
          ? "Chưa có sinh viên hướng dẫn hoặc phản biện nào của bạn được phân công bảo vệ."
          : "Chưa có tiểu ban Hội đồng bảo vệ nào. Hãy tạo tiểu ban ở biểu mẫu phía trên."
    }</div>`;
    return;
  }

  container.innerHTML = store.hoiDong
    .map((hd) => {
      const uyVien = (hd.uy_vien || []).join(", ") || "-";
      const rowsHtml = (hd.phan_cong || []).length
        ? hd.phan_cong
            .map((pc) => {
              const locked = pc.trang_thai === "da_chot";
              const isCt = role === "chu_tich_hd";
              const isGvhd = role === "giang_vien" && maLk === pc.ma_gv_huong_dan;
              const isGvpb = role === "giang_vien" && maLk === pc.ma_gv_phan_bien;

              const cellInput = (cls, val, canEdit) =>
                canEdit && !locked
                  ? `<input type="number" step="0.1" min="0" max="10" class="ck-inline-input ${cls}" style="width:68px" value="${val ?? ""}" placeholder="0–10" />`
                  : `<span class="mono">${val ?? "-"}</span>`;

              let actionHtml = "-";
              if (!locked && (isCt || isGvhd || isGvpb)) {
                actionHtml = `<div class="ck-btn-row">
                  <button type="button" class="ck-btn ck-btn--sm pc-save-btn" data-id="${pc.id}" data-chot="0">Lưu điểm</button>
                  ${isCt ? `<button type="button" class="ck-btn ck-btn--success ck-btn--sm pc-save-btn" data-id="${pc.id}" data-chot="1">Chốt điểm</button>` : ""}
                </div>`;
              } else if (locked) {
                actionHtml = `<span class="ck-tag ck-tag--ok">Đã khóa</span>`;
              }

              const nxCell =
                !locked && (isCt || isGvhd || isGvpb)
                  ? `<input type="text" class="ck-inline-input pc-nx" style="width:140px" value="${esc(pc.nhan_xet_hd || "")}" placeholder="Nhận xét..." />`
                  : esc(pc.nhan_xet_hd || "-");

              return `
                <tr data-pc-id="${pc.id}">
                  <td><span class="ck-mono-pill">${esc(pc.ma_de_tai)}</span><div class="ck-hint" style="margin:2px 0 0">${esc(pc.ma_sv)} · ${esc(pc.ho_ten_sv)}</div></td>
                  <td><div>HD: <span class="mono">${esc(pc.ma_gv_huong_dan)}</span></div><div>PB: <span class="mono">${esc(pc.ma_gv_phan_bien)}</span></div></td>
                  <td>${cellInput("pc-d-gvhd", pc.diem_gvhd, isCt || isGvhd)}</td>
                  <td>${cellInput("pc-d-gvpb", pc.diem_gvpb, isCt || isGvpb)}</td>
                  <td>${cellInput("pc-d-hd", pc.diem_hoi_dong, isCt)}</td>
                  <td class="mono"><b>${pc.diem_tong_ket ?? "-"}</b>${pc.xep_loai ? `<div class="ck-hint" style="margin:2px 0 0">${esc(pc.xep_loai)}</div>` : ""}</td>
                  <td>${nxCell}</td>
                  <td>${statusTag(pc.trang_thai)}</td>
                  <td>${actionHtml}</td>
                </tr>`;
            })
            .join("")
        : `<tr><td colspan="9" class="ck-empty-state">Chưa phân công đề tài nào vào hội đồng này.</td></tr>`;

      return `
        <div class="ck-card" style="margin-bottom:14px;background:var(--ck-surface-subtle, #fafbfc)">
          <div class="ck-card__head">
            <div>
              <span class="ck-mono-pill">${esc(hd.ma_hd)}</span>
              <strong style="margin-left:8px">${esc(hd.ten_hoi_dong)}</strong>
              <span class="ck-hint" style="margin-left:10px">${esc(hd.nganh)} · Ngày ${esc(hd.ngay_bao_ve)} · Phòng ${esc(hd.phong || "-")}</span>
            </div>
            ${statusTag(hd.trang_thai)}
          </div>
          <p class="ck-hint" style="margin:0 0 10px"><b>Chủ tịch:</b> ${esc(hd.chu_tich)} · <b>Thư ký HĐ:</b> ${esc(hd.thu_ky_hd || "-")} · <b>Ủy viên:</b> ${esc(uyVien)}</p>
          <div class="ck-table-wrap">
            <table class="ck-table">
              <thead><tr><th>Đề tài / SV</th><th>GVHD / GVPB</th><th>GVHD (20%)</th><th>GVPB (30%)</th><th>HĐ (50%)</th><th>Tổng kết</th><th>Nhận xét</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </div>`;
    })
    .join("");

  $$(".pc-save-btn").forEach((b) => {
    b.addEventListener("click", () => {
      const rowEl = b.closest("tr");
      xuLyChamDiem(Number(b.dataset.id), rowEl, b.dataset.chot === "1", onChanged);
    });
  });
}

export async function taiHoiDong(onChanged) {
  const role = store.user?.vai_tro;
  const hdRes = await apiFetch("/api/hoi-dong");
  store.hoiDong = hdRes.danh_sach || [];

  if (role === "chu_tich_hd" || role === "thu_ky_khoa") {
    const uvRes = await apiFetch("/api/hoi-dong/ung-vien");
    store.ungVienBaoVe = uvRes.danh_sach || [];
    renderUngVienTable();
    renderPhanCongForm();
  }
  renderHoiDongList(onChanged);
}

export function bindDefenseEvents(onChanged) {
  $("#pc-dt")?.addEventListener("change", capNhatDropdownPhanBien);
  $("#btn-reload-hd")?.addEventListener("click", () => taiHoiDong(onChanged));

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
        showToast(`Đã phân công ${maDt} vào ${maHd} (GVPB: ${maGvpb}).`, "ok");
        await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#btn-export-hd-csv")?.addEventListener("click", () => {
    window.open("/api/hoi-dong/xuat-csv", "_blank", "noopener");
  });
}
