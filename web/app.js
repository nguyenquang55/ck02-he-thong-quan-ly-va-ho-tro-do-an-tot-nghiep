const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function getHeaders(extra = {}) {
  const key = $("#admin-key-input")?.value?.trim();
  const h = { ...extra };
  if (key) h["X-Admin-Key"] = key;
  return h;
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    ...options,
    headers: getHeaders(options.headers || {}),
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    const msg = data?.thong_bao || data?.detail || `Lỗi HTTP ${res.status}`;
    const err = new Error(msg);
    err.status = res.status;
    err.payload = data;
    throw err;
  }
  return data;
}

function showBox(el, html, kind = "") {
  el.classList.remove("hidden", "result-ok", "result-warn", "result-err");
  if (kind) el.classList.add(kind);
  el.innerHTML = html;
}

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function badgeTrangThai(tt) {
  if (["da_duyet", "da_thuc_thi", "da_nop", "hoan_tat_doc"].includes(tt)) return `<span class="pill pill-ok">${esc(tt)}</span>`;
  if (["cho_duyet", "cho_xac_nhan", "chua_nop"].includes(tt)) return `<span class="pill pill-warn">${esc(tt)}</span>`;
  return `<span class="pill pill-err">${esc(tt)}</span>`;
}

// --- Điều hướng tab ---
$$(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    $$(".tab").forEach((t) => t.classList.remove("active"));
    $$(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(`#tab-${btn.dataset.tab}`).classList.add("active");
  });
});

// --- Trạng thái máy chủ ---
async function taiSucKhoe() {
  const pill = $("#status-llm");
  try {
    const data = await apiFetch("/api/suc-khoe");
    pill.textContent = `Máy chủ: OK · LLM: ${data.llm}`;
    pill.className = "pill pill-ok";
  } catch {
    pill.textContent = "Mất kết nối API";
    pill.className = "pill pill-err";
  }
}

// --- Tab 1: Thống kê & Biểu đồ (F05) ---
let currentChart = "giang_vien";

async function taiThongKe() {
  const data = await apiFetch("/api/thong-ke/tong-quan");
  const tq = data.tong_quan;
  $("#kpi-cards").innerHTML = [
    ["GVHD / Đã đầy", `${tq.tong_giang_vien} (${tq.giang_vien_da_day} đầy)`],
    ["Đề tài hoạt động / Kho", `${tq.de_tai_hoat_dong} / ${tq.tong_de_tai_kho}`],
    ["Tỷ lệ đã nộp mốc", `${tq.ty_le_hoan_thanh_moc_pct}%`],
    ["Lượt nộp trễ", `${tq.luot_nop_tre}`],
    ["Gia hạn chờ duyệt", `${tq.gia_han_cho_duyet}`],
    ["Đề xuất AI chờ xác nhận", `${tq.de_xuat_ai_cho_xac_nhan}`],
  ]
    .map(([k, v]) => `<div class="kpi-card"><div class="kpi-label">${esc(k)}</div><div class="kpi-value">${esc(v)}</div></div>`)
    .join("");

  $("#tbl-nganh tbody").innerHTML = data.theo_nganh
    .map((r) => `<tr><td><b>${esc(r.nganh)}</b></td><td>${r.so_de_tai_hoat_dong}</td><td>${r.da_nop}</td><td>${r.nop_tre}</td><td>${r.chua_nop}</td><td>${r.ty_le_hoan_thanh_pct}%</td></tr>`)
    .join("");

  $("#tbl-moc tbody").innerHTML = data.theo_moc
    .map((r) => `<tr><td><b>${esc(r.ma_moc)}</b> · ${esc(r.ten_moc)}</td><td>${esc(r.han_nop)}</td><td>${r.da_nop}</td><td>${r.nop_tre}</td><td>${r.chua_nop}</td><td>${r.ty_le_da_nop_pct}%</td></tr>`)
    .join("");

  $("#chart-img").src = `/api/thong-ke/bieu-do/${currentChart}?t=${Date.now()}`;
}

$$(".chart-btn").forEach((b) => {
  b.addEventListener("click", () => {
    currentChart = b.dataset.chart;
    $$(".chart-btn").forEach((x) => {
      x.classList.remove("btn-primary");
      x.classList.add("btn-secondary");
    });
    b.classList.remove("btn-secondary");
    b.classList.add("btn-primary");
    $("#chart-img").src = `/api/thong-ke/bieu-do/${currentChart}?t=${Date.now()}`;
  });
});
$("#btn-refresh-stats").addEventListener("click", taiThongKe);

// --- Tab 2: Đăng ký & Chống trùng (F01) ---
async function taiGiangVien() {
  const data = await apiFetch("/api/giang-vien");
  const select = $("#dk-gv");
  const prev = select.value;
  select.innerHTML = data.danh_sach
    .map((g) => `<option value="${esc(g.ma_gv)}">${esc(g.ma_gv)} · ${esc(g.ho_ten)} (${g.nganh} · ${g.so_sv_hien_tai}/${g.han_muc})</option>`)
    .join("");
  if (prev) select.value = prev;

  $("#tbl-gv tbody").innerHTML = data.danh_sach
    .map((g) => {
      const full = g.so_sv_hien_tai >= g.han_muc;
      const badge = full ? `<span class="pill pill-err">Đã đầy</span>` : `<span class="pill pill-ok">Còn ${g.han_muc - g.so_sv_hien_tai}</span>`;
      return `<tr><td><b>${esc(g.ma_gv)}</b></td><td>${esc(g.ho_ten)}</td><td>${esc(g.nganh)}</td><td>${g.so_sv_hien_tai} / ${g.han_muc}</td><td>${badge}</td></tr>`;
    })
    .join("");
}

async function taiDeTai() {
  const nganh = $("#filter-nganh-dt").value;
  const q = nganh ? `?nganh=${encodeURIComponent(nganh)}&limit=100` : "?limit=100";
  const data = await apiFetch(`/api/de-tai${q}`);
  $("#tbl-de-tai tbody").innerHTML = data.danh_sach
    .map(
      (d) =>
        `<tr><td><b>${esc(d.ma_de_tai)}</b></td><td>${esc(d.ten_de_tai)}</td><td>${esc(d.nganh)}</td><td>${esc(d.ma_sv)}</td><td>${esc(d.ma_gv)}</td><td>${badgeTrangThai(d.trang_thai)}</td><td>${Number(d.diem_trung_max || 0).toFixed(2)}</td></tr>`
    )
    .join("");
}

$("#btn-reload-gv").addEventListener("click", taiGiangVien);
$("#filter-nganh-dt").addEventListener("change", taiDeTai);

$("#btn-check-dup").addEventListener("click", async () => {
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
      .map((x) => `- ${esc(x.ma_de_tai)} (${Number(x.diem_tuong_dong).toFixed(3)}): ${esc(x.ten_de_tai)}`)
      .join("\n");
    const kind = res.muc_do === "chan" ? "result-err" : res.muc_do === "canh_bao" ? "result-warn" : "result-ok";
    showBox(box, `<b>Kết quả (${esc(res.muc_do)}):</b> ${esc(res.thong_bao)}\n\n<b>Top tương đồng gần nhất:</b>\n${topHtml}`, kind);
  } catch (e) {
    showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "result-err");
  }
});

$("#form-dang-ky").addEventListener("submit", async (ev) => {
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
    const kind = res.trang_thai === "cho_duyet" ? "result-warn" : "result-ok";
    showBox(
      box,
      `<b>Đăng ký thành công:</b> ${esc(res.ma_de_tai)} · Trạng thái: <b>${esc(res.trang_thai)}</b> · GVHD ${esc(res.ma_gv)} (${res.gv_so_sv_hien_tai}/${res.gv_han_muc}).`,
      kind
    );
    await Promise.all([taiGiangVien(), taiDeTai(), taiThongKe(), taiNhatKy()]);
  } catch (e) {
    showBox(box, `<b>Từ chối đăng ký (${esc(e.payload?.ma_loi || e.status)}):</b> ${esc(e.message)}`, "result-err");
  }
});

// --- Tab 3: Kiểm tra .docx (F02) ---
function renderDocxResult(res) {
  const box = $("#docx-summary");
  const kind = res.dat_chuan ? "result-ok" : "result-warn";
  showBox(
    box,
    `<b>Tệp:</b> ${esc(res.ten_tep)} · <b>Kết luận:</b> ${res.dat_chuan ? "ĐẠT CHUẨN (0 lỗi)" : `CẦN SỬA (${res.tong_loi} lỗi)`}\n<b>SHA-256 (không sửa tệp gốc):</b> <code>${esc(res.sha256)}</code>`,
    kind
  );
  $("#tbl-docx-errors tbody").innerHTML = (res.chi_tiet_loi || []).length
    ? res.chi_tiet_loi
        .map(
          (l) =>
            `<tr><td><b>${esc(l.loai_loi)}</b></td><td>${esc(l.vi_tri)}</td><td>${esc(l.hien_tai)}</td><td>${esc(l.yeu_cau)}</td><td>${esc(l.dieu_khoan)}</td></tr>`
        )
        .join("")
    : `<tr><td colspan="5">Không phát hiện lỗi định dạng nào.</td></tr>`;
}

async function taiBaoCaoMau() {
  const data = await apiFetch("/api/bao-cao/mau");
  $("#sample-docx-list").innerHTML = (data.danh_sach || [])
    .map(
      (item) =>
        `<button type="button" class="btn btn-secondary btn-sm sample-docx-btn" data-file="${esc(item.ten_tep)}" title="${esc(item.mo_ta || "")}">${esc(item.ten_tep)}</button>`
    )
    .join("");
  $$(".sample-docx-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      const res = await apiFetch(`/api/bao-cao/kiem-tra-mau/${encodeURIComponent(b.dataset.file)}`, { method: "POST" });
      renderDocxResult(res);
    });
  });
}

$("#btn-check-docx").addEventListener("click", async () => {
  const file = $("#docx-file").files[0];
  if (!file) {
    showBox($("#docx-summary"), "Vui lòng chọn một tệp .docx trước.", "result-err");
    return;
  }
  const fd = new FormData();
  fd.append("file", file);
  try {
    const res = await apiFetch("/api/bao-cao/kiem-tra", { method: "POST", body: fd });
    renderDocxResult(res);
  } catch (e) {
    showBox($("#docx-summary"), `<b>Lỗi kiểm tra:</b> ${esc(e.message)}`, "result-err");
  }
});

// --- Tab 4: RAG (F03) ---
$$(".rag-sample").forEach((b) => {
  b.addEventListener("click", () => {
    $("#rag-input").value = b.dataset.q;
    $("#form-rag").dispatchEvent(new Event("submit"));
  });
});

$("#form-rag").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const box = $("#rag-result");
  try {
    const res = await apiFetch("/api/rag/hoi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cau_hoi: $("#rag-input").value }),
    });
    const kind = res.ngoai_pham_vi ? "result-warn" : "result-ok";
    const cites = (res.trich_dan || []).length ? `\n\n<b>Trích dẫn:</b> ${res.trich_dan.map(esc).join(" · ")}` : "";
    showBox(box, `<b>Chế độ:</b> ${esc(res.che_do)} · <b>Điểm liên quan:</b> ${res.diem_lien_quan_max}\n\n${esc(res.tra_loi)}${cites}`, kind);
  } catch (e) {
    showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "result-err");
  }
});

// --- Tab 5: Nhắc mốc & Gia hạn (F04) ---
async function taiNhacMocVaGiaHan() {
  const [ls, gh] = await Promise.all([apiFetch("/api/nhac-moc/lich-su?limit=30"), apiFetch("/api/gia-han")]);
  $("#tbl-nhac-moc tbody").innerHTML = ls.danh_sach
    .map((x) => `<tr><td>${esc(x.ma_sv)}</td><td>${esc(x.ma_moc)}</td><td>${esc(x.loai_nhac)}</td><td>${esc(x.ngay_gui)}</td><td>${esc(x.noi_dung)}</td></tr>`)
    .join("");
  $("#tbl-gia-han tbody").innerHTML = gh.danh_sach
    .map((g) => {
      const actions =
        g.trang_thai === "cho_duyet"
          ? `<div class="btn-row"><button class="btn btn-success btn-sm gh-act" data-id="${g.id}" data-ok="1">Duyệt</button><button class="btn btn-danger btn-sm gh-act" data-id="${g.id}" data-ok="0">Từ chối</button></div>`
          : esc(g.nguoi_duyet || "-");
      return `<tr><td>#${g.id}</td><td>${esc(g.ma_sv)}</td><td>${esc(g.ma_moc)}</td><td>${g.so_ngay_xin}</td><td>${esc(g.ly_do)}</td><td>${badgeTrangThai(g.trang_thai)}</td><td>${actions}</td></tr>`;
    })
    .join("");
  $$(".gh-act").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/gia-han/${b.dataset.id}/duyet`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", nguoi_duyet: "thu_ky_khoa" }),
        });
        await Promise.all([taiNhacMocVaGiaHan(), taiThongKe(), taiNhatKy()]);
      } catch (e) {
        alert(e.message);
      }
    });
  });
}

$("#form-nhac-moc").addEventListener("submit", async (ev) => {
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
      "result-ok"
    );
    await Promise.all([taiNhacMocVaGiaHan(), taiNhatKy()]);
  } catch (e) {
    showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "result-err");
  }
});

$("#form-gia-han").addEventListener("submit", async (ev) => {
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
    await Promise.all([taiNhacMocVaGiaHan(), taiThongKe(), taiNhatKy()]);
  } catch (e) {
    alert(e.message);
  }
});

// --- Tab 6: Agent M8 & Nhật ký (F06) ---
$$(".agent-sample").forEach((b) => {
  b.addEventListener("click", () => {
    $("#ag-prompt").value = b.dataset.q;
    $("#form-agent").dispatchEvent(new Event("submit"));
  });
});

async function taiAgentVaNhatKy() {
  const dx = await apiFetch("/api/agent/de-xuat");
  $("#tbl-de-xuat tbody").innerHTML = dx.danh_sach
    .map((d) => {
      const btn =
        d.trang_thai === "cho_xac_nhan"
          ? `<div class="btn-row"><button class="btn btn-success btn-sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="1">Xác nhận ghi</button><button class="btn btn-danger btn-sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="0">Hủy</button></div>`
          : esc(d.nguoi_xu_ly || "-");
      return `<tr><td><code>${esc(d.ma_xac_nhan)}</code></td><td>${esc(d.hanh_dong)}</td><td>${esc(d.mo_ta)}</td><td>${badgeTrangThai(d.trang_thai)}</td><td>${btn}</td></tr>`;
    })
    .join("");
  $$(".ag-cfm").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/agent/xac-nhan/${encodeURIComponent(b.dataset.id)}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", nguoi_xac_nhan: "thu_ky_khoa" }),
        });
        await Promise.all([taiAgentVaNhatKy(), taiNhacMocVaGiaHan(), taiThongKe(), taiNhatKy()]);
      } catch (e) {
        alert(e.message);
      }
    });
  });
}

async function taiNhatKy() {
  const log = await apiFetch("/api/nhat-ky?limit=40");
  $("#tbl-nhat-ky tbody").innerHTML = log.danh_sach
    .map((l) => `<tr><td>${esc(l.thoi_gian)}</td><td>${esc(l.nguoi_thuc_hien)}</td><td><b>${esc(l.hanh_dong)}</b></td><td>${esc(l.doi_tuong)}</td><td><code>${esc(l.chi_tiet_json)}</code></td></tr>`)
    .join("");
}

$("#form-agent").addEventListener("submit", async (ev) => {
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
    const kind = res.bi_chan ? "result-err" : res.can_xac_nhan ? "result-warn" : "result-ok";
    const chiTiet = res.ket_qua ? `\n\n${esc(JSON.stringify(res.ket_qua, null, 2))}` : "";
    showBox(box, `<b>Trạng thái:</b> ${esc(res.trang_thai)}\n${esc(res.thong_bao)}${chiTiet}`, kind);
    await Promise.all([taiAgentVaNhatKy(), taiThongKe(), taiNhatKy()]);
  } catch (e) {
    showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "result-err");
  }
});

$("#btn-reload-agent").addEventListener("click", taiAgentVaNhatKy);
$("#btn-reload-log").addEventListener("click", taiNhatKy);

// --- Khởi chạy trang ---
(async () => {
  await taiSucKhoe();
  await Promise.all([taiThongKe(), taiGiangVien(), taiDeTai(), taiBaoCaoMau(), taiNhacMocVaGiaHan(), taiAgentVaNhatKy(), taiNhatKy()]);
})();
