/**
 * F04 (Reminders & Extension Queue) + F06 (Agent M8 Confirmation Gate & Audit Log).
 */
import { $, $$, apiFetch, esc, showBox, statusTag, store } from "../api.js";
import { capNhatSoDemThongBao } from "../rbac.js";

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
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/gia-han/${b.dataset.id}/duyet`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", nguoi_duyet: store.user?.ten_dang_nhap || "thuky" }),
        });
        await onChanged();
      } catch (e) {
        alert(e.message);
      }
    });
  });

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
      try {
        await apiFetch(`/api/agent/xac-nhan/${encodeURIComponent(b.dataset.id)}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", nguoi_xac_nhan: store.user?.ten_dang_nhap || "thuky" }),
        });
        await onChanged();
      } catch (e) {
        alert(e.message);
      }
    });
  });

  capNhatSoDemThongBao();
}

export async function taiNhatKy() {
  const log = await apiFetch("/api/nhat-ky?limit=40");
  $("#tbl-nhat-ky tbody").innerHTML = log.danh_sach
    .map(
      (l) =>
        `<tr><td class="mono">${esc(l.thoi_gian)}</td><td><b>${esc(l.nguoi_thuc_hien)}</b></td><td><span class="ck-mono-pill">${esc(l.hanh_dong)}</span></td><td>${esc(l.doi_tuong)}</td><td><code>${esc(l.chi_tiet_json)}</code></td></tr>`
    )
    .join("");
}

export function bindExtensionAgentEvents(onChanged) {
  $("#form-nhac-moc")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#nm-result");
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
      await onChanged();
    } catch (e) {
      showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
    }
  });

  $("#form-gia-han")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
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
      await onChanged();
    } catch (e) {
      alert(e.message);
    }
  });

  $$(".agent-sample").forEach((b) => {
    b.addEventListener("click", () => {
      $("#ag-prompt").value = b.dataset.q;
      $("#form-agent").dispatchEvent(new Event("submit"));
    });
  });

  $("#form-agent")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const box = $("#ag-result");
    try {
      const res = await apiFetch("/api/agent/nhiem-vu", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          yeu_cau: $("#ag-prompt").value.trim(),
          nguoi_yeu_cau: $("#ag-user").value.trim(),
        }),
      });
      const kind = res.bi_chan ? "ck-result-err" : res.can_xac_nhan ? "ck-result-warn" : "ck-result-ok";
      const chiTiet = res.ket_qua ? `\n\n${esc(JSON.stringify(res.ket_qua, null, 2))}` : "";
      showBox(box, `<b>Trạng thái:</b> ${esc(res.trang_thai)}\n${esc(res.thong_bao)}${chiTiet}`, kind);
      await onChanged();
    } catch (e) {
      showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "ck-result-err");
    }
  });

  $("#btn-reload-agent")?.addEventListener("click", () => taiAgentDeXuat(onChanged));
  $("#btn-reload-log")?.addEventListener("click", taiNhatKy);
}
