/**
 * F01: Topic Registration, Similarity Check, GVHD Quotas & Master-Detail Approval Inbox.
 */
import { $, $$, apiFetch, esc, showBox, statusTag, store } from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";

export async function taiGiangVien() {
  const data = await apiFetch("/api/giang-vien");
  store.giangVien = data.danh_sach || [];
  const select = $("#dk-gv");
  const prev = select.value;
  select.innerHTML = store.giangVien
    .map((g) => `<option value="${esc(g.ma_gv)}">${esc(g.ma_gv)} · ${esc(g.ho_ten)} (${g.nganh} · ${g.so_sv_hien_tai}/${g.han_muc})</option>`)
    .join("");
  if (prev) select.value = prev;

  $("#tbl-gv tbody").innerHTML = store.giangVien
    .map((g) => {
      const full = g.so_sv_hien_tai >= g.han_muc;
      const badge = full
        ? `<span class="ck-tag ck-tag--err">Đã đầy</span>`
        : `<span class="ck-tag ck-tag--ok">Còn ${g.han_muc - g.so_sv_hien_tai}</span>`;
      return `<tr><td><span class="ck-mono-pill">${esc(g.ma_gv)}</span></td><td>${esc(g.ho_ten)}</td><td>${esc(g.nganh)}</td><td class="mono">${g.so_sv_hien_tai} / ${g.han_muc}</td><td>${badge}</td></tr>`;
    })
    .join("");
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
  const pending = store.deTai.filter(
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
      <button type="button" class="ck-btn ck-btn--danger dt-inbox-act" data-ma="${esc(cur.ma_de_tai)}" data-ok="0">Từ chối (nhả slot GV)</button>
    </div>`;

  $$("#dt-inbox-list .ck-inbox__item").forEach((b) => {
    b.addEventListener("click", () => {
      store.selectedDeTaiMa = b.dataset.ma;
      renderTopicInbox(onChanged);
    });
  });

  $$(".dt-inbox-act").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/de-tai/${encodeURIComponent(b.dataset.ma)}/duyet`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", ghi_chu: "Duyệt từ Master-Detail Inbox" }),
        });
        await onChanged();
      } catch (e) {
        alert(e.message);
      }
    });
  });
}

export async function taiDeTai(onChanged) {
  const nganh = $("#filter-nganh-dt").value;
  const q = nganh ? `?nganh=${encodeURIComponent(nganh)}&limit=100` : "?limit=100";
  const data = await apiFetch(`/api/de-tai${q}`);
  store.deTai = data.danh_sach || [];

  const role = store.user?.vai_tro;
  const maLk = store.user?.ma_lien_ket;
  $("#tbl-de-tai tbody").innerHTML = store.deTai
    .map((d) => {
      const canApprove =
        d.trang_thai === "cho_duyet" &&
        (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk));
      const actions = canApprove
        ? `<div class="ck-btn-row"><button class="ck-btn ck-btn--success ck-btn--sm dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="1">Duyệt</button><button class="ck-btn ck-btn--danger ck-btn--sm dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="0">Từ chối</button></div>`
        : "-";
      return `<tr><td><span class="ck-mono-pill">${esc(d.ma_de_tai)}</span></td><td>${esc(d.ten_de_tai)}</td><td>${esc(d.nganh)}</td><td class="mono">${esc(d.ma_sv)}</td><td class="mono">${esc(d.ma_gv)}</td><td>${statusTag(d.trang_thai)}</td><td class="mono">${Number(d.diem_trung_max || 0).toFixed(2)}</td><td>${actions}</td></tr>`;
    })
    .join("");

  $$(".dt-act").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/de-tai/${encodeURIComponent(b.dataset.ma)}/duyet`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", ghi_chu: "Duyệt từ bảng đề tài" }),
        });
        await onChanged();
      } catch (e) {
        alert(e.message);
      }
    });
  });

  renderTopicInbox(onChanged);
  capNhatSoDemThongBao();
}

export function bindTopicEvents(onChanged) {
  $("#btn-reload-gv")?.addEventListener("click", taiGiangVien);
  $("#filter-nganh-dt")?.addEventListener("change", () => taiDeTai(onChanged));

  $("#btn-check-dup")?.addEventListener("click", async () => {
    const box = $("#dk-result");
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
      showBox(box, `<b>Kết quả (${esc(res.muc_do)}):</b> ${esc(res.thong_bao)}\n\n<b>Top tương đồng gần nhất:</b>\n${topHtml}`, kind);
    } catch (e) {
      showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
    }
  });

  $("#form-dang-ky")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#dk-result");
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
        }),
      });
      const kind = res.trang_thai === "cho_duyet" ? "ck-result-warn" : "ck-result-ok";
      showBox(
        box,
        `<b>Đăng ký thành công:</b> <span class="ck-mono-pill">${esc(res.ma_de_tai)}</span> · Trạng thái: <b>${esc(res.trang_thai)}</b> · GVHD ${esc(res.ma_gv)} (${res.gv_so_sv_hien_tai}/${res.gv_han_muc}).`,
        kind
      );
      await onChanged();
    } catch (e) {
      showBox(box, `<b>Từ chối đăng ký (${esc(e.payload?.ma_loi || e.status)}):</b> ${esc(e.message)}`, "ck-result-err");
    }
  });
}
