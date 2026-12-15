const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

let currentUser = null;

const ROLE_LABELS = {
  sinh_vien: "Sinh viên",
  giang_vien: "Giảng viên",
  thu_ky_khoa: "Thư ký khoa",
  chu_tich_hd: "Chủ tịch HĐ",
};

const TAB_CRUMBS = {
  "tong-quan": "Tổng quan & Biểu đồ (F05)",
  "dang-ky": "Đề tài & Chống trùng (F01)",
  "bao-cao": "Kiểm tra .docx (F02)",
  rag: "Hỏi đáp Quy định RAG (F03)",
  "nhac-moc": "Nhắc mốc & Gia hạn (F04)",
  agent: "Agent M8 & Nhật ký (F06)",
};

function chonTab(tabName) {
  $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === tabName));
  $$(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  const activeBtn = $(`.tab[data-tab="${tabName}"]`);
  const textEl = activeBtn?.querySelector(".ro-nav-link__text");
  if ($("#crumb-current")) {
    $("#crumb-current").textContent = textEl?.textContent || TAB_CRUMBS[tabName] || tabName;
  }
}

function hienThiManHinhDangNhap(thongBao = "") {
  currentUser = null;
  $("#auth-view").classList.remove("hidden");
  $("#app-shell")?.classList.add("hidden");
  $("#main-nav").classList.add("hidden");
  $("#main-app").classList.add("hidden");
  $("#user-bar").classList.add("hidden");
  $("#chart-img")?.removeAttribute("src");
  if (thongBao) {
    showBox($("#login-error"), esc(thongBao), "result-err");
  } else {
    $("#login-error").classList.add("hidden");
  }
  requestAnimationFrame(veDuongNoiBpmn);
}

const ROLE_BANNERS = {
  sinh_vien: (u) =>
    `<b>Không gian Sinh viên (${esc(u.ma_lien_ket)}):</b> Bạn có <b>5 mục</b> — Đăng ký đề tài cho chính bạn (ẩn danh SV khác), Kiểm tra .docx, Hỏi đáp RAG, Xin gia hạn và Trợ lý Agent cá nhân. Chức năng thống kê toàn khoa và phê duyệt đã được ẩn.`,
  giang_vien: (u) =>
    `<b>Không gian Giảng viên hướng dẫn (${esc(u.ma_lien_ket)}):</b> Chỉ hiển thị đề tài &amp; đơn gia hạn của sinh viên bạn hướng dẫn kèm nút <b>Duyệt / Từ chối</b> đề tài <code>cho_duyet</code>. Đã ẩn form đăng ký đề tài, chạy nhắc mốc và Nhật ký toàn khoa.`,
  thu_ky_khoa: () =>
    `<b>Không gian Thư ký khoa (Quản trị toàn khoa):</b> Mở đầy đủ cả <b>6 phân hệ</b> — Toàn quyền chạy nhắc mốc tự động, duyệt gia hạn, duyệt đề tài, xác nhận cổng Agent M8 và xem Nhật ký kiểm toán.`,
  chu_tich_hd: () =>
    `<b>Không gian Chủ tịch Hội đồng (Chỉ đọc giám sát):</b> Chỉ hiển thị <b>4 mục</b> — Tổng quan &amp; Biểu đồ, Danh sách đề tài toàn khoa, Hỏi đáp quy định và Nhật ký kiểm toán hệ thống.`,
};

const ROLE_TAB_TITLES = {
  sinh_vien: {
    "dang-ky": "2. Đăng ký đề tài (F01)",
    "nhac-moc": "5. Xin gia hạn & Lịch nhắc (F04)",
    agent: "6. Trợ lý Agent của tôi (F06)",
  },
  giang_vien: {
    "dang-ky": "2. Đề tài phụ trách & Duyệt (F01)",
    "nhac-moc": "5. Gia hạn SV phụ trách (F04)",
  },
  chu_tich_hd: {
    "dang-ky": "2. Danh sách Đề tài (Chỉ đọc)",
    agent: "6. Nhật ký kiểm toán (F06)",
  },
  thu_ky_khoa: {
    "dang-ky": "2. Quản lý Đề tài & Chống trùng (F01)",
    "nhac-moc": "5. Điều phối Nhắc mốc & Duyệt Gia hạn (F04)",
    agent: "6. Trợ lý Agent M8 & Nhật ký (F06)",
  },
};

function apDungPhanQuyen(user) {
  currentUser = user;
  $("#auth-view").classList.add("hidden");
  $("#app-shell")?.classList.remove("hidden");
  $("#main-nav").classList.remove("hidden");
  $("#main-app").classList.remove("hidden");
  $("#user-bar").classList.remove("hidden");

  const label = ROLE_LABELS[user.vai_tro] || user.vai_tro;
  const lk = user.ma_lien_ket ? ` · ${user.ma_lien_ket}` : "";
  $("#user-badge").textContent = `${user.ho_ten} (${label}${lk})`;
  if ($("#user-role-sub")) {
    $("#user-role-sub").textContent = `${(user.ma_lien_ket || user.ten_dang_nhap).toUpperCase()} · ${user.vai_tro.toUpperCase()}`;
  }
  if ($("#user-avatar-initials")) {
    const src = (user.ma_lien_ket || user.ten_dang_nhap || "U").trim();
    $("#user-avatar-initials").textContent = src.slice(0, 2).toUpperCase();
  }

  const banner = $("#role-banner");
  banner.className = `role-banner role-${user.vai_tro}`;
  banner.innerHTML = (ROLE_BANNERS[user.vai_tro] || (() => esc(label)))(user);

  const tabTitles = ROLE_TAB_TITLES[user.vai_tro] || {};
  $$(".tab").forEach((t) => {
    const span = t.querySelector(".ro-nav-link__text") || t;
    if (!t.dataset.defaultLabel) t.dataset.defaultLabel = span.textContent;
    span.textContent = tabTitles[t.dataset.tab] || t.dataset.defaultLabel;
  });

  $("#title-nhac-moc").textContent =
    user.vai_tro === "sinh_vien" ? "Lịch sử nhắc mốc của bạn (F04)" : "Chạy nhắc mốc tự động — Idempotent (F04)";
  $("#title-gia-han").textContent =
    user.vai_tro === "thu_ky_khoa"
      ? "Xin gia hạn & Hàng đợi Thư ký khoa duyệt"
      : user.vai_tro === "giang_vien"
        ? "Đơn gia hạn của sinh viên phụ trách"
        : "Xin gia hạn & Theo dõi trạng thái đơn";

  $$("[data-roles]").forEach((el) => {
    const allowed = el.dataset.roles.split(",").map((s) => s.trim());
    el.classList.toggle("hidden", !allowed.includes(user.vai_tro));
  });

  const dkSv = $("#dk-ma-sv");
  const dkTen = $("#dk-ten-sv");
  const ghSv = $("#gh-sv");
  const agUser = $("#ag-user");
  if (user.vai_tro === "sinh_vien") {
    dkSv.value = user.ma_lien_ket;
    dkSv.readOnly = true;
    dkTen.value = user.ho_ten;
    ghSv.value = user.ma_lien_ket;
    ghSv.readOnly = true;
    agUser.value = user.ma_lien_ket;
    agUser.readOnly = true;
    chonTab("dang-ky");
  } else if (user.vai_tro === "giang_vien") {
    dkSv.readOnly = false;
    ghSv.readOnly = false;
    agUser.value = user.ma_lien_ket || user.ten_dang_nhap;
    agUser.readOnly = true;
    chonTab("dang-ky");
  } else {
    dkSv.readOnly = false;
    ghSv.readOnly = false;
    agUser.value = user.ma_lien_ket || user.ten_dang_nhap;
    agUser.readOnly = true;
    chonTab("tong-quan");
  }
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    ...options,
    headers: { ...(options.headers || {}) },
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    if (res.status === 401 && !url.startsWith("/api/auth/login") && !url.startsWith("/api/auth/me")) {
      hienThiManHinhDangNhap("Phiên đăng nhập đã hết hạn hoặc bị thu hồi. Vui lòng đăng nhập lại.");
    }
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
    chonTab(btn.dataset.tab);
  });
});

// --- Đăng nhập / Đăng xuất ---
$("#form-login").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  $("#login-error").classList.add("hidden");
  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ten_dang_nhap: $("#login-user").value.trim(),
        mat_khau: $("#login-pass").value,
      }),
    });
    apDungPhanQuyen(data.nguoi_dung);
    await taiDuLieuSauDangNhap();
  } catch (e) {
    showBox($("#login-error"), `<b>Đăng nhập thất bại:</b> ${esc(e.message)}`, "result-err");
  }
});

$$(".demo-login-btn").forEach((b) => {
  b.addEventListener("click", () => {
    $("#login-user").value = b.dataset.user;
    $("#login-pass").value = b.dataset.pass;
    $("#form-login").dispatchEvent(new Event("submit"));
  });
});

$("#btn-logout").addEventListener("click", async () => {
  try {
    await apiFetch("/api/auth/logout", { method: "POST" });
  } catch {
    // Bỏ qua lỗi mạng khi dọn phiên phía client
  }
  hienThiManHinhDangNhap();
});

// --- Trạng thái máy chủ ---
async function taiSucKhoe() {
  const pill = $("#status-llm");
  const dot = $("#health-dot");
  const authPill = $("#auth-server-pill");
  try {
    const data = await apiFetch("/api/suc-khoe");
    pill.textContent = `OK · ${data.llm}`;
    pill.className = "ro-health-pill ro-health-pill--up";
    if (dot) dot.className = "ro-live-dot ro-live-dot--up";
    if (authPill) authPill.textContent = `SESSION · LLM: ${data.llm.toUpperCase()}`;
  } catch {
    pill.textContent = "OFFLINE";
    pill.className = "ro-health-pill ro-health-pill--down";
    if (dot) dot.className = "ro-live-dot ro-live-dot--down";
    if (authPill) authPill.textContent = "API OFFLINE";
  }
}

// --- Vẽ đường nối BPMN trên màn hình Login (học từ LoginPage.tsx) ---
const LOGIN_BPMN_LINKS = [
  ["start-top", "right", "task-dup", "left", false],
  ["task-dup", "right", "task-quota", "left", false],
  ["start-mid", "right", "task-auth", "left", true],
  ["task-auth", "right", "gw-left", "left", true],
  ["start-bot", "right", "task-docx", "left", false],
  ["task-docx", "right", "task-rag", "left", false],
  ["task-quota", "bottom", "gw-left", "top", false],
  ["task-rag", "top", "gw-left", "bottom", false],
  ["gw-left", "right", "login-card", "left", true],
  ["login-card", "right", "gw-right", "left", true],
  ["pill-rbac", "right", "pill-audit", "left", false],
  ["pill-audit", "right", "pill-sla", "left", false],
  ["pill-audit", "bottom", "login-card", "top", false],
  ["pill-gate", "right", "pill-health", "left", false],
  ["pill-health", "right", "pill-kpi", "left", false],
  ["pill-health", "top", "login-card", "bottom", false],
  ["gw-right", "top", "task-gv", "bottom", false],
  ["gw-right", "right", "task-rbac", "left", true],
  ["gw-right", "bottom", "task-agent", "top", false],
  ["task-gv", "right", "task-f04", "left", false],
  ["task-f04", "right", "end-top", "left", false],
  ["task-rbac", "right", "end-mid", "left", true],
  ["task-agent", "right", "task-stat", "left", false],
  ["task-stat", "right", "end-bot", "left", false],
];

function _anchorPt(rect, box, side) {
  const x = rect.left - box.left;
  const y = rect.top - box.top;
  if (side === "top") return { x: Math.round(x + rect.width / 2), y: Math.round(y) };
  if (side === "bottom") return { x: Math.round(x + rect.width / 2), y: Math.round(y + rect.height) };
  if (side === "left") return { x: Math.round(x), y: Math.round(y + rect.height / 2) };
  return { x: Math.round(x + rect.width), y: Math.round(y + rect.height / 2) };
}

function veDuongNoiBpmn() {
  const canvas = $("#auth-view");
  const svg = $("#login-bpmn-svg");
  const g = $("#login-bpmn-paths");
  if (!canvas || !svg || !g || canvas.classList.contains("hidden") || window.innerWidth <= 1320) {
    if (g) g.innerHTML = "";
    return;
  }
  const box = canvas.getBoundingClientRect();
  svg.setAttribute("viewBox", `0 0 ${Math.round(box.width)} ${Math.round(box.height)}`);
  const out = [];
  for (const [fromId, fs, toId, ts, emph] of LOGIN_BPMN_LINKS) {
    const a = canvas.querySelector(`[data-node="${fromId}"]`);
    const b = canvas.querySelector(`[data-node="${toId}"]`);
    if (!a || !b) continue;
    const p1 = _anchorPt(a.getBoundingClientRect(), box, fs);
    const p2 = _anchorPt(b.getBoundingClientRect(), box, ts);
    let d;
    if (Math.abs(p1.y - p2.y) <= 2 && (fs === "left" || fs === "right")) {
      d = `M ${p1.x} ${p1.y} L ${p2.x} ${p1.y}`;
    } else if (Math.abs(p1.x - p2.x) <= 2 && (fs === "top" || fs === "bottom")) {
      d = `M ${p1.x} ${p1.y} L ${p1.x} ${p2.y}`;
    } else if ((fs === "top" || fs === "bottom") && (ts === "left" || ts === "right")) {
      d = `M ${p1.x} ${p1.y} L ${p1.x} ${p2.y} L ${p2.x} ${p2.y}`;
    } else if ((fs === "left" || fs === "right") && (ts === "top" || ts === "bottom")) {
      d = `M ${p1.x} ${p1.y} L ${p2.x} ${p1.y} L ${p2.x} ${p2.y}`;
    } else {
      const mx = Math.round((p1.x + p2.x) / 2);
      d = `M ${p1.x} ${p1.y} L ${mx} ${p1.y} L ${mx} ${p2.y} L ${p2.x} ${p2.y}`;
    }
    const stroke = emph ? "#82141a" : "#cbd5e1";
    const cls = emph ? ' class="bpmn-connector--emphasis"' : "";
    const marker = emph ? "url(#arrow-crimson)" : "url(#arrow-muted)";
    out.push(`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${emph ? 1.8 : 1.3}" marker-end="${marker}"${cls}/>`);
  }
  g.innerHTML = out.join("");
}

window.addEventListener("resize", () => requestAnimationFrame(veDuongNoiBpmn));
$("#btn-toggle-sider")?.addEventListener("click", () => {
  $("#app-shell")?.classList.toggle("is-collapsed");
});
$("#brand-home-link")?.addEventListener("click", (ev) => {
  ev.preventDefault();
  if (!currentUser) return;
  chonTab(currentUser.vai_tro === "sinh_vien" || currentUser.vai_tro === "giang_vien" ? "dang-ky" : "tong-quan");
});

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
  const role = currentUser?.vai_tro;
  const maLk = currentUser?.ma_lien_ket;
  $("#tbl-de-tai tbody").innerHTML = data.danh_sach
    .map((d) => {
      const canApprove =
        d.trang_thai === "cho_duyet" &&
        (role === "thu_ky_khoa" || (role === "giang_vien" && d.ma_gv === maLk));
      const actions = canApprove
        ? `<div class="btn-row"><button class="btn btn-success btn-sm dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="1">Duyệt</button><button class="btn btn-danger btn-sm dt-act" data-ma="${esc(d.ma_de_tai)}" data-ok="0">Từ chối</button></div>`
        : "-";
      return `<tr><td><b>${esc(d.ma_de_tai)}</b></td><td>${esc(d.ten_de_tai)}</td><td>${esc(d.nganh)}</td><td>${esc(d.ma_sv)}</td><td>${esc(d.ma_gv)}</td><td>${badgeTrangThai(d.trang_thai)}</td><td>${Number(d.diem_trung_max || 0).toFixed(2)}</td><td>${actions}</td></tr>`;
    })
    .join("");
  $$(".dt-act").forEach((b) => {
    b.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/de-tai/${encodeURIComponent(b.dataset.ma)}/duyet`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chap_nhan: b.dataset.ok === "1", ghi_chu: "Duyệt từ giao diện" }),
        });
        await Promise.all([taiGiangVien(), taiDeTai(), taiThongKe(), ...(role === "thu_ky_khoa" ? [taiNhatKy()] : [])]);
      } catch (e) {
        alert(e.message);
      }
    });
  });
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
    await Promise.all([taiGiangVien(), taiDeTai(), taiThongKe(), ...(["thu_ky_khoa", "chu_tich_hd"].includes(currentUser?.vai_tro) ? [taiNhatKy()] : [])]);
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
      const canReview = g.trang_thai === "cho_duyet" && currentUser?.vai_tro === "thu_ky_khoa";
      const actions = canReview
        ? `<div class="btn-row"><button class="btn btn-success btn-sm gh-act" data-id="${g.id}" data-ok="1">Duyệt</button><button class="btn btn-danger btn-sm gh-act" data-id="${g.id}" data-ok="0">Từ chối</button></div>`
        : esc(g.nguoi_duyet || (g.trang_thai === "cho_duyet" ? "Chờ Thư ký" : "-"));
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
        await Promise.all([taiNhacMocVaGiaHan(), taiThongKe(), ...(["thu_ky_khoa", "chu_tich_hd"].includes(currentUser?.vai_tro) ? [taiNhatKy()] : [])]);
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
    await Promise.all([taiNhacMocVaGiaHan(), taiThongKe(), ...(["thu_ky_khoa", "chu_tich_hd"].includes(currentUser?.vai_tro) ? [taiNhatKy()] : [])]);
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
      const canConfirm = d.trang_thai === "cho_xac_nhan" && currentUser?.vai_tro === "thu_ky_khoa";
      const btn = canConfirm
        ? `<div class="btn-row"><button class="btn btn-success btn-sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="1">Xác nhận ghi</button><button class="btn btn-danger btn-sm ag-cfm" data-id="${esc(d.ma_xac_nhan)}" data-ok="0">Hủy</button></div>`
        : esc(d.nguoi_xu_ly || (d.trang_thai === "cho_xac_nhan" ? "Chờ Thư ký" : "-"));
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
    await Promise.all([taiAgentVaNhatKy(), taiThongKe(), ...(["thu_ky_khoa", "chu_tich_hd"].includes(currentUser?.vai_tro) ? [taiNhatKy()] : [])]);
  } catch (e) {
    showBox(box, `<b>Lỗi:</b> ${esc(e.message)}`, "result-err");
  }
});

$("#btn-reload-agent").addEventListener("click", taiAgentVaNhatKy);
$("#btn-reload-log").addEventListener("click", taiNhatKy);

// --- Khởi chạy trang ---
async function taiDuLieuSauDangNhap() {
  if (!currentUser) return;
  const r = currentUser.vai_tro;
  const jobs = [taiGiangVien(), taiDeTai()];
  if (r !== "sinh_vien") jobs.push(taiThongKe());
  if (r !== "chu_tich_hd") jobs.push(taiBaoCaoMau(), taiNhacMocVaGiaHan());
  if (r === "sinh_vien" || r === "thu_ky_khoa") jobs.push(taiAgentVaNhatKy());
  if (r === "thu_ky_khoa" || r === "chu_tich_hd") jobs.push(taiNhatKy());
  await Promise.all(jobs);
}

(async () => {
  requestAnimationFrame(veDuongNoiBpmn);
  await taiSucKhoe();
  try {
    const me = await apiFetch("/api/auth/me");
    apDungPhanQuyen(me);
    await taiDuLieuSauDangNhap();
  } catch {
    hienThiManHinhDangNhap();
  }
})();
