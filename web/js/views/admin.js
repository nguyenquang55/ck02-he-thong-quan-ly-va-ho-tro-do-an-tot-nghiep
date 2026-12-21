/**
 * Admin Console View (Dedicated System Administrator Page):
 * 1) System Overview, Runtime Health, AI Thresholds, SQLite Backup & Expired Session Cleanup
 * 2) Full Accounts CRUD (Create, Edit Role/Credits/Discipline, Reset Password, Lock/Unlock)
 * 3) Lecturers & Quota Management (Add, Edit, Safe Quota Override)
 * 4) Active Login Sessions Monitor & Force Revoke (Kick)
 */
import { $, $$, apiFetch, esc, getSessionToken, store } from "../api.js";
import { ICONS } from "../icons.js";
import { ROLE_LABELS } from "../rbac.js";
import { closeAllFormDrawers, openConfirmModal, openFormDrawer, paginateRows, renderPager, showToast, withLoading } from "../ui.js";

let admAccPage = 1;
const ADM_ACC_PAGE_SIZE = 10;
let admGvPage = 1;
const ADM_GV_PAGE_SIZE = 10;
let admPhienPage = 1;
const ADM_PHIEN_PAGE_SIZE = 10;

let editingAccUser = null;
let editingGvMa = null;
let resetPwUser = null;

function fmtBytes(bytes) {
  const b = Number(bytes || 0);
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / (1024 * 1024)).toFixed(2)} MB`;
}

function fmtIso(iso) {
  if (!iso) return "-";
  return String(iso).replace("T", " ").replace("Z", "");
}

export function resetAdminView() {
  admAccPage = 1;
  admGvPage = 1;
  admPhienPage = 1;
  editingAccUser = null;
  editingGvMa = null;
  resetPwUser = null;
  for (const id of ["#adm-acc-q", "#adm-acc-role", "#adm-gv-q", "#adm-gv-nganh"]) {
    const el = $(id);
    if (el) el.value = "";
  }
  const chk = $("#adm-phien-active-only");
  if (chk) chk.checked = false;
  for (const sel of ["#adm-kpi-grid", "#adm-sys-info", "#adm-role-breakdown", "#tbl-adm-accounts tbody", "#tbl-adm-gv tbody", "#tbl-adm-phien tbody"]) {
    const el = $(sel);
    if (el) el.innerHTML = "";
  }
}

function renderAdminOverview(data) {
  const kpi = $("#adm-kpi-grid");
  const sys = $("#adm-sys-info");
  const br = $("#adm-role-breakdown");
  if (!data || !kpi) return;

  const tk = data.tai_khoan || {};
  const ph = data.phien || {};
  const gv = data.giang_vien || {};
  const bm = data.bao_mat || {};
  const ht = data.ha_tang || {};
  const llmInfo = data.llm || {};

  const cards = [
    {
      icon: ICONS.users(17),
      iconCls: "ck-kpi-icon--crimson",
      title: "Tổng tài khoản",
      code: "RBAC 5 VAI TRÒ",
      tier: (tk.bi_khoa ?? 0) > 0 ? `${tk.bi_khoa} đang khóa` : "Bình thường",
      tierCls: (tk.bi_khoa ?? 0) > 0 ? "ck-kpi-tier--info" : "ck-kpi-tier--ok",
      value: `${tk.tong ?? 0}`,
      unit: "tài khoản",
      foot: `Admin / TK / CT / GV / SV`,
      ref: "scrypt",
    },
    {
      icon: ICONS.shield(17),
      iconCls: "ck-kpi-icon--blue",
      title: "Phiên trực tuyến",
      code: "PHIÊN ĐĂNG NHẬP",
      tier: `TTL ${ht.session_ttl_hours ?? 12}h`,
      tierCls: "ck-kpi-tier--info",
      value: `${ph.hoat_dong ?? 0}`,
      unit: "đang mở",
      foot: `Tổng lịch sử: ${ph.tong ?? 0} phiên`,
      ref: "SHA-256",
    },
    {
      icon: ICONS.layers(17),
      iconCls: "ck-kpi-icon--green",
      title: "Hạn mức GVHD",
      code: "CHỈ TIÊU TOÀN KHOA",
      tier: `Đợt ${ht.dot_hien_tai || "-"}`,
      tierCls: "ck-kpi-tier--ok",
      value: `${gv.da_dung_slot ?? 0}/${gv.tong_slot ?? 0}`,
      unit: "suất",
      foot: `${gv.tong ?? 0} giảng viên đang quản lý`,
      ref: "[Điều 3]",
    },
    {
      icon: ICONS.alert(17),
      iconCls: "ck-kpi-icon--amber",
      title: "Bảo mật & Kiểm toán",
      code: "CHỐNG TIÊM CHỈ THỊ",
      tier: (bm.so_chan_tiem_chi_thi ?? 0) > 0 ? "Đã chặn" : "An toàn",
      tierCls: (bm.so_chan_tiem_chi_thi ?? 0) > 0 ? "ck-kpi-tier--info" : "ck-kpi-tier--ok",
      value: `${bm.so_chan_tiem_chi_thi ?? 0}`,
      unit: "lần chặn",
      foot: `Tổng nhật ký: ${bm.tong_nhat_ky ?? 0} sự kiện`,
      ref: "[Điều 10]",
    },
  ];

  kpi.innerHTML = cards
    .map(
      (c) => `
      <div class="ck-kpi-card">
        <div class="ck-kpi-head">
          <div class="ck-kpi-head__left">
            <span class="ck-kpi-icon ${c.iconCls}">${c.icon}</span>
            <div>
              <div class="ck-kpi-title">${esc(c.title)}</div>
              <div class="ck-kpi-code">${esc(c.code)}</div>
            </div>
          </div>
          <span class="ck-kpi-tier ${c.tierCls}">${esc(c.tier)}</span>
        </div>
        <div class="ck-kpi-metric">
          <span class="ck-kpi-value">${esc(c.value)}</span>
          <span class="ck-kpi-unit">${esc(c.unit)}</span>
        </div>
        <div class="ck-kpi-foot">
          <span>${esc(c.foot)}</span>
          <span class="mono">${esc(c.ref)}</span>
        </div>
      </div>`
    )
    .join("");

  if (br) {
    const theo = tk.theo_vai_tro || {};
    const order = ["admin", "thu_ky_khoa", "chu_tich_hd", "giang_vien", "sinh_vien"];
    br.innerHTML = order
      .map((r) => {
        const cnt = Number(theo[r] || 0);
        const pct = tk.tong ? Math.round((cnt / tk.tong) * 100) : 0;
        return `
          <tr>
            <td><b>${esc(ROLE_LABELS[r] || r)}</b></td>
            <td class="mono">${esc(r)}</td>
            <td class="mono"><b>${cnt}</b></td>
            <td>
              <div style="display:flex;align-items:center;gap:8px">
                <div style="flex:1;height:7px;background:#e2e8f0;border-radius:99px;overflow:hidden;min-width:80px">
                  <div style="width:${pct}%;height:100%;background:var(--ck-primary);border-radius:99px"></div>
                </div>
                <span class="mono" style="font-size:11.5px;min-width:34px;text-align:right">${pct}%</span>
              </div>
            </td>
          </tr>`;
      })
      .join("");
  }

  if (sys) {
    const isOllama = llmInfo.llm === "ollama";
    const rows = [
      ["Môi trường Runtime", `Python ${ht.python || "?"} · SQLite ${ht.sqlite || "?"} (WAL)`],
      ["Chế độ xác thực", `${ht.auth_mode || "session"} · Khóa sau ${ht.login_max_fails ?? 5} lần sai`],
      ["CSDL chính", `${ht.db_path || "app.db"} (${fmtBytes(ht.db_bytes)}) · WAL ${fmtBytes(ht.wal_bytes)}`],
      ["Kho tệp báo cáo PDF", `${ht.uploads_count ?? 0} tệp (${fmtBytes(ht.uploads_bytes)}) tại out/uploads/`],
      ["Động cơ AI (LLM)", isOllama ? `Trực tuyến Ollama · ${llmInfo.mo_hinh_sinh || "?"}` : "Cục bộ an toàn (BM25 + TF-IDF)"],
      ["Ngưỡng AI đang áp dụng", `Trùng F01: ${ht.nguong_canh_bao_trung ?? 0.55} / ${ht.nguong_chan_trung ?? 0.72} · RAG: ${ht.nguong_rag_lien_quan ?? 0.22}`],
    ];
    sys.innerHTML = rows
      .map(
        ([k, v]) =>
          `<div style="display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--ck-border-soft);font-size:13px">
            <span style="color:var(--ck-text-muted);flex-shrink:0">${esc(k)}</span>
            <span class="mono" style="font-weight:600;color:var(--ck-text-strong);text-align:right">${esc(v)}</span>
          </div>`
      )
      .join("");
  }
}

function renderAdminAccountsTable(onChanged) {
  const tbody = $("#tbl-adm-accounts tbody");
  if (!tbody) return;
  const { rows, page, maxPage, total } = paginateRows(store.adminAccounts || [], admAccPage, ADM_ACC_PAGE_SIZE);
  admAccPage = page;

  tbody.innerHTML = rows.length
    ? rows
        .map((u) => {
          const active = u.trang_thai === "hoat_dong";
          const next = active ? "khoa" : "hoat_dong";
          const isMe = u.ten_dang_nhap === store.user?.ten_dang_nhap;
          const condHtml =
            u.vai_tro === "sinh_vien"
              ? `${Number(u.ty_le_tin_chi ?? 90).toFixed(0)}%${Number(u.bi_ky_luat) === 1 ? ` <span class="ck-tag ck-tag--err">Kỷ luật</span>` : ""}`
              : "-";
          const sessCnt = Number(u.so_phien_hoat_dong || 0);
          const sessHtml = sessCnt > 0 ? `<span class="ck-tag ck-tag--info">${sessCnt} online</span>` : `<span style="color:var(--ck-text-muted)">0</span>`;
          const statusHtml = active
            ? `<span class="ck-tag ck-tag--ok">Hoạt động</span>`
            : `<span class="ck-tag ck-tag--err">Đã khóa</span>`;
          return `
            <tr>
              <td><span class="ck-mono-pill">${esc(u.ten_dang_nhap)}</span></td>
              <td><b>${esc(u.ho_ten)}</b><div class="ck-hint" style="margin:0">Mã LK: ${esc(u.ma_lien_ket || "-")}</div></td>
              <td>${esc(ROLE_LABELS[u.vai_tro] || u.vai_tro)}</td>
              <td class="mono">${condHtml}</td>
              <td>${sessHtml}</td>
              <td>${statusHtml}</td>
              <td>
                <div class="ck-btn-row--compact">
                  <button type="button" class="ck-btn ck-btn--xs adm-acc-edit" data-user="${esc(u.ten_dang_nhap)}">Sửa</button>
                  <button type="button" class="ck-btn ck-btn--xs adm-acc-pw" data-user="${esc(u.ten_dang_nhap)}">Đặt MK</button>
                  ${isMe ? "" : `<button type="button" class="ck-btn ck-btn--xs ${active ? "ck-btn--danger" : "ck-btn--success"} adm-acc-toggle" data-user="${esc(u.ten_dang_nhap)}" data-next="${next}">${active ? "Khóa" : "Mở"}</button>`}
                </div>
              </td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="7" class="ck-empty-state">Không tìm thấy tài khoản phù hợp bộ lọc.</td></tr>`;

  $$(".adm-acc-edit").forEach((btn) => {
    btn.addEventListener("click", () => {
      const u = (store.adminAccounts || []).find((x) => x.ten_dang_nhap === btn.dataset.user);
      if (!u) return;
      editingAccUser = u.ten_dang_nhap;
      $("#adm-tk-drawer-title").textContent = `Cập nhật tài khoản: ${u.ten_dang_nhap}`;
      $("#adm-tk-user").value = u.ten_dang_nhap;
      $("#adm-tk-user").readOnly = true;
      $("#adm-tk-pw-wrap").classList.add("hidden");
      $("#adm-tk-pw").required = false;
      $("#adm-tk-name").value = u.ho_ten || "";
      $("#adm-tk-role").value = u.vai_tro || "sinh_vien";
      $("#adm-tk-link").value = u.ma_lien_ket || "";
      $("#adm-tk-tc").value = String(u.ty_le_tin_chi ?? 90);
      $("#adm-tk-kl").checked = Number(u.bi_ky_luat) === 1;
      $("#btn-adm-tk-save").textContent = "Lưu thay đổi";
      openFormDrawer("drawer-admin-tk");
    });
  });

  $$(".adm-acc-pw").forEach((btn) => {
    btn.addEventListener("click", () => {
      resetPwUser = btn.dataset.user;
      $("#adm-pw-drawer-title").textContent = `Đặt lại mật khẩu: ${resetPwUser}`;
      $("#adm-pw-new").value = "";
      openFormDrawer("drawer-admin-reset-pw");
    });
  });

  $$(".adm-acc-toggle").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/admin/tai-khoan/${encodeURIComponent(btn.dataset.user)}/trang-thai`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ trang_thai: btn.dataset.next }),
        });
        showToast(`Đã ${btn.dataset.next === "khoa" ? "khóa" : "mở khóa"} tài khoản ${btn.dataset.user}.`, "ok");
        await taiAdminTaiKhoan();
        await taiAdminTongQuan();
        await taiAdminPhien();
        if (onChanged) await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  renderPager("#adm-acc-pager", {
    total,
    page,
    maxPage,
    unit: "tài khoản",
    onPageChange: (next) => {
      admAccPage = next;
      renderAdminAccountsTable(onChanged);
    },
  });
}

function renderAdminGvTable() {
  const tbody = $("#tbl-adm-gv tbody");
  if (!tbody) return;
  const q = ($("#adm-gv-q")?.value || "").trim().toLowerCase();
  const nganh = $("#adm-gv-nganh")?.value || "";
  const filtered = (store.giangVien || []).filter((g) => {
    if (nganh && g.nganh !== nganh) return false;
    if (!q) return true;
    return (
      g.ma_gv.toLowerCase().includes(q) ||
      g.ho_ten.toLowerCase().includes(q) ||
      (g.email || "").toLowerCase().includes(q)
    );
  });

  const { rows, page, maxPage, total } = paginateRows(filtered, admGvPage, ADM_GV_PAGE_SIZE);
  admGvPage = page;

  tbody.innerHTML = rows.length
    ? rows
        .map((g) => {
          const pct = g.han_muc ? Math.min(100, Math.round((g.so_sv_hien_tai / g.han_muc) * 100)) : 0;
          const barColor = pct >= 100 ? "var(--ck-status-err)" : pct >= 75 ? "#d97706" : "var(--ck-primary)";
          return `
            <tr>
              <td><span class="ck-mono-pill">${esc(g.ma_gv)}</span></td>
              <td><b>${esc(g.ho_ten)}</b><div class="ck-hint" style="margin:0">${esc(g.email || "-")}</div></td>
              <td>${esc(g.hoc_vi)}</td>
              <td>${esc(g.nganh)}</td>
              <td>
                <div style="display:flex;align-items:center;gap:8px">
                  <span class="mono" style="min-width:38px"><b>${g.so_sv_hien_tai}/${g.han_muc}</b></span>
                  <div style="flex:1;height:7px;background:#e2e8f0;border-radius:99px;overflow:hidden;min-width:70px">
                    <div style="width:${pct}%;height:100%;background:${barColor};border-radius:99px"></div>
                  </div>
                </div>
              </td>
              <td><button type="button" class="ck-btn ck-btn--xs adm-gv-edit" data-ma="${esc(g.ma_gv)}">Sửa / Hạn mức</button></td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="6" class="ck-empty-state">Không tìm thấy giảng viên phù hợp bộ lọc.</td></tr>`;

  $$(".adm-gv-edit").forEach((btn) => {
    btn.addEventListener("click", () => {
      const g = (store.giangVien || []).find((x) => x.ma_gv === btn.dataset.ma);
      if (!g) return;
      editingGvMa = g.ma_gv;
      $("#adm-gv-drawer-title").textContent = `Cập nhật GVHD: ${g.ma_gv}`;
      $("#adm-gv-ma").value = g.ma_gv;
      $("#adm-gv-ma").readOnly = true;
      $("#adm-gv-name").value = g.ho_ten || "";
      $("#adm-gv-hocvi").value = g.hoc_vi || "ThS";
      $("#adm-gv-nganh-inp").value = g.nganh || "CNTT";
      $("#adm-gv-cm").value = g.chuyen_mon || "";
      $("#adm-gv-hanmuc").value = String(g.han_muc ?? 6);
      $("#adm-gv-email").value = g.email || "";
      $("#btn-adm-gv-save").textContent = "Lưu thay đổi";
      openFormDrawer("drawer-admin-gv");
    });
  });

  renderPager("#adm-gv-pager", {
    total,
    page,
    maxPage,
    unit: "giảng viên",
    onPageChange: (next) => {
      admGvPage = next;
      renderAdminGvTable();
    },
  });
}

function renderAdminPhienTable() {
  const tbody = $("#tbl-adm-phien tbody");
  if (!tbody) return;
  const { rows, page, maxPage, total } = paginateRows(store.adminSessions || [], admPhienPage, ADM_PHIEN_PAGE_SIZE);
  admPhienPage = page;

  tbody.innerHTML = rows.length
    ? rows
        .map((p) => {
          const badge = p.con_hieu_luc
            ? `<span class="ck-tag ck-tag--ok">Còn hiệu lực</span>`
            : p.da_thu_hoi
              ? `<span class="ck-tag ck-tag--err">Đã thu hồi</span>`
              : `<span class="ck-tag ck-tag--warn">Hết hạn</span>`;
          return `
            <tr>
              <td class="mono">${esc(p.token_rut_gon)}</td>
              <td><b>${esc(p.ten_dang_nhap)}</b><div class="ck-hint" style="margin:0">${esc(p.ho_ten)}</div></td>
              <td>${esc(ROLE_LABELS[p.vai_tro] || p.vai_tro)}</td>
              <td class="mono">${esc(fmtIso(p.tao_luc))}</td>
              <td class="mono">${esc(fmtIso(p.het_han_luc))}</td>
              <td>${badge}</td>
              <td>${p.la_phien_hien_tai ? `<span class="ck-tag ck-tag--info">Phiên này</span>` : p.con_hieu_luc ? `<button type="button" class="ck-btn ck-btn--danger ck-btn--xs adm-phien-kick" data-hash="${esc(p.token_hash)}" data-user="${esc(p.ten_dang_nhap)}">Thu hồi</button>` : "-"}</td>
            </tr>`;
        })
        .join("")
    : `<tr><td colspan="7" class="ck-empty-state">Chưa có bản ghi phiên đăng nhập phù hợp.</td></tr>`;

  $$(".adm-phien-kick").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const okRes = await openConfirmModal({
        title: `Thu hồi phiên của ${btn.dataset.user}`,
        message: "Người dùng sẽ bị đăng xuất ngay lập tức trên thiết bị/tab sử dụng phiên này. Tiếp tục?",
        requireReason: false,
        confirmText: "Thu hồi ngay",
      });
      if (!okRes.ok) return;
      try {
        await apiFetch(`/api/admin/phien/${encodeURIComponent(btn.dataset.hash)}/thu-hoi`, { method: "POST" });
        showToast(`Đã thu hồi phiên của ${btn.dataset.user}.`, "ok");
        await taiAdminPhien();
        await taiAdminTongQuan();
        await taiAdminTaiKhoan();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  renderPager("#adm-phien-pager", {
    total,
    page,
    maxPage,
    unit: "phiên",
    onPageChange: (next) => {
      admPhienPage = next;
      renderAdminPhienTable();
    },
  });
}

export async function taiAdminTongQuan() {
  if (store.user?.vai_tro !== "admin") return;
  const data = await apiFetch("/api/admin/tong-quan");
  store.adminStats = data;
  renderAdminOverview(data);
}

export async function taiAdminTaiKhoan(onChanged) {
  if (store.user?.vai_tro !== "admin") return;
  const q = ($("#adm-acc-q")?.value || "").trim();
  const vaiTro = $("#adm-acc-role")?.value || "";
  const qs = new URLSearchParams({ limit: "400" });
  if (q) qs.set("q", q);
  if (vaiTro) qs.set("vai_tro", vaiTro);
  const data = await apiFetch(`/api/admin/tai-khoan?${qs.toString()}`);
  store.adminAccounts = data.danh_sach || [];
  renderAdminAccountsTable(onChanged);
}

export async function taiAdminPhien() {
  if (store.user?.vai_tro !== "admin") return;
  const onlyActive = Boolean($("#adm-phien-active-only")?.checked);
  const data = await apiFetch(`/api/admin/phien?chi_hoat_dong=${onlyActive ? "true" : "false"}&limit=300`);
  store.adminSessions = data.danh_sach || [];
  renderAdminPhienTable();
}

export async function taiTrangAdmin(onChanged) {
  if (store.user?.vai_tro !== "admin") return;
  await Promise.all([taiAdminTongQuan(), taiAdminTaiKhoan(onChanged), taiAdminPhien()]);
  renderAdminGvTable();
}

async function taiBanSaoLuuDb() {
  try {
    const token = getSessionToken();
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const resp = await fetch("/api/admin/sao-luu-db", { headers, credentials: "include" });
    if (!resp.ok) {
      throw new Error(`Không thể sao lưu CSDL (${resp.status}).`);
    }
    const blob = await resp.blob();
    const cd = resp.headers.get("content-disposition") || "";
    const match = cd.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : "ck02_backup.db";
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`Đã tải xuống bản sao lưu ${filename}.`, "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
}

export function bindAdminEvents(onChanged) {
  $("#btn-adm-refresh")?.addEventListener("click", () => taiTrangAdmin(onChanged));
  $("#btn-adm-backup-db")?.addEventListener("click", () => taiBanSaoLuuDb());

  const handleCleanup = async () => {
    try {
      const res = await apiFetch("/api/admin/phien/don-dep", { method: "POST" });
      showToast(`Đã dọn dẹp ${res.so_phien_da_xoa} phiên hết hạn quá 7 ngày.`, "ok");
      await taiAdminPhien();
      await taiAdminTongQuan();
    } catch (e) {
      showToast(e.message, "err");
    }
  };
  $("#btn-adm-clean-sessions")?.addEventListener("click", handleCleanup);
  $("#btn-adm-phien-clean")?.addEventListener("click", handleCleanup);
  $("#btn-adm-phien-refresh")?.addEventListener("click", () => { admPhienPage = 1; taiAdminPhien(); });
  $("#adm-phien-active-only")?.addEventListener("change", () => { admPhienPage = 1; taiAdminPhien(); });

  // Accounts CRUD
  $("#btn-adm-open-create-tk")?.addEventListener("click", () => {
    editingAccUser = null;
    $("#adm-tk-drawer-title").textContent = "Tạo tài khoản mới";
    $("#adm-tk-user").value = "";
    $("#adm-tk-user").readOnly = false;
    $("#adm-tk-pw-wrap").classList.remove("hidden");
    $("#adm-tk-pw").required = true;
    $("#adm-tk-pw").value = "";
    $("#adm-tk-name").value = "";
    $("#adm-tk-role").value = "sinh_vien";
    $("#adm-tk-link").value = "";
    $("#adm-tk-tc").value = "90";
    $("#adm-tk-kl").checked = false;
    $("#btn-adm-tk-save").textContent = "Tạo tài khoản";
    openFormDrawer("drawer-admin-tk");
  });

  $("#btn-adm-acc-search")?.addEventListener("click", () => { admAccPage = 1; taiAdminTaiKhoan(onChanged); });
  $("#adm-acc-role")?.addEventListener("change", () => { admAccPage = 1; taiAdminTaiKhoan(onChanged); });
  let tAdmAcc = null;
  $("#adm-acc-q")?.addEventListener("input", () => {
    clearTimeout(tAdmAcc);
    tAdmAcc = setTimeout(() => { admAccPage = 1; taiAdminTaiKhoan(onChanged); }, 250);
  });

  $("#form-admin-tk")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-adm-tk-save"), "Đang lưu...", async () => {
      try {
        if (!editingAccUser) {
          await apiFetch("/api/admin/tai-khoan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              ten_dang_nhap: $("#adm-tk-user").value.trim(),
              mat_khau: $("#adm-tk-pw").value,
              ho_ten: $("#adm-tk-name").value.trim(),
              vai_tro: $("#adm-tk-role").value,
              ma_lien_ket: $("#adm-tk-link").value.trim(),
              ty_le_tin_chi: Number($("#adm-tk-tc").value || 90),
              bi_ky_luat: Boolean($("#adm-tk-kl").checked),
            }),
          });
          showToast(`Đã tạo tài khoản ${$("#adm-tk-user").value.trim()}.`, "ok");
        } else {
          await apiFetch(`/api/admin/tai-khoan/${encodeURIComponent(editingAccUser)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              ho_ten: $("#adm-tk-name").value.trim(),
              vai_tro: $("#adm-tk-role").value,
              ma_lien_ket: $("#adm-tk-link").value.trim(),
              ty_le_tin_chi: Number($("#adm-tk-tc").value || 90),
              bi_ky_luat: Boolean($("#adm-tk-kl").checked),
            }),
          });
          showToast(`Đã cập nhật tài khoản ${editingAccUser}.`, "ok");
        }
        closeAllFormDrawers();
        await taiAdminTaiKhoan(onChanged);
        await taiAdminTongQuan();
        if (onChanged) await onChanged();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  $("#form-admin-reset-pw")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (!resetPwUser) return;
    await withLoading($("#btn-adm-pw-save"), "Đang đặt lại...", async () => {
      try {
        const res = await apiFetch(`/api/admin/tai-khoan/${encodeURIComponent(resetPwUser)}/dat-lai-mat-khau`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mat_khau_moi: $("#adm-pw-new").value }),
        });
        closeAllFormDrawers();
        showToast(res.thong_bao || "Đã đặt lại mật khẩu.", "ok");
        await taiAdminPhien();
        await taiAdminTongQuan();
        await taiAdminTaiKhoan(onChanged);
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });

  // Lecturers CRUD
  $("#btn-adm-open-create-gv")?.addEventListener("click", () => {
    editingGvMa = null;
    $("#adm-gv-drawer-title").textContent = "Thêm giảng viên hướng dẫn";
    $("#adm-gv-ma").value = "";
    $("#adm-gv-ma").readOnly = false;
    $("#adm-gv-name").value = "";
    $("#adm-gv-hocvi").value = "ThS";
    $("#adm-gv-nganh-inp").value = "CNTT";
    $("#adm-gv-cm").value = "";
    $("#adm-gv-hanmuc").value = "6";
    $("#adm-gv-email").value = "";
    $("#btn-adm-gv-save").textContent = "Thêm giảng viên";
    openFormDrawer("drawer-admin-gv");
  });

  $("#adm-gv-q")?.addEventListener("input", () => { admGvPage = 1; renderAdminGvTable(); });
  $("#adm-gv-nganh")?.addEventListener("change", () => { admGvPage = 1; renderAdminGvTable(); });

  $("#form-admin-gv")?.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await withLoading($("#btn-adm-gv-save"), "Đang lưu...", async () => {
      try {
        if (!editingGvMa) {
          await apiFetch("/api/admin/giang-vien", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              ma_gv: $("#adm-gv-ma").value.trim().toUpperCase(),
              ho_ten: $("#adm-gv-name").value.trim(),
              hoc_vi: $("#adm-gv-hocvi").value,
              nganh: $("#adm-gv-nganh-inp").value,
              chuyen_mon: $("#adm-gv-cm").value.trim(),
              han_muc: Number($("#adm-gv-hanmuc").value || 6),
              email: $("#adm-gv-email").value.trim(),
            }),
          });
          showToast(`Đã thêm giảng viên ${$("#adm-gv-ma").value.trim().toUpperCase()}.`, "ok");
        } else {
          await apiFetch(`/api/admin/giang-vien/${encodeURIComponent(editingGvMa)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              ho_ten: $("#adm-gv-name").value.trim(),
              hoc_vi: $("#adm-gv-hocvi").value,
              nganh: $("#adm-gv-nganh-inp").value,
              chuyen_mon: $("#adm-gv-cm").value.trim(),
              han_muc: Number($("#adm-gv-hanmuc").value || 6),
              email: $("#adm-gv-email").value.trim(),
            }),
          });
          showToast(`Đã cập nhật giảng viên ${editingGvMa}.`, "ok");
        }
        closeAllFormDrawers();
        if (onChanged) await onChanged();
        renderAdminGvTable();
      } catch (e) {
        showToast(e.message, "err");
      }
    });
  });
}
