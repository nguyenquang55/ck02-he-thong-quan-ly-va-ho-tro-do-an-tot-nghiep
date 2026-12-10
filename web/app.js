const $ = (id) => document.getElementById(id);

function headers(isAdmin = false) {
  const h = { "Content-Type": "application/json" };
  const maSv = $("ma-sv").value.trim();
  const adm = $("admin-key").value.trim();
  if (maSv) h["X-Ma-SV"] = maSv;
  if (isAdmin && adm) h["X-Admin-Key"] = adm;
  return h;
}

async function api(url, opts = {}) {
  const r = await fetch(url, opts);
  const text = await r.text();
  let data;
  try { data = JSON.parse(text); } catch { data = text; }
  return { ok: r.ok, status: r.status, data };
}

function show(el, obj) {
  $(el).textContent = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
}

// Chuyển tab
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $(btn.dataset.tab).classList.add("active");
  });
});

async function taiSucKhoe() {
  const r = await api("/api/suc-khoe");
  const b = $("llm-badge");
  if (r.ok) {
    const isOllama = r.data.llm === "ollama";
    b.textContent = isOllama ? "LLM: Ollama cục bộ" : "LLM: Chế độ Offline an toàn";
    b.classList.toggle("offline", !isOllama);
  }
}

async function taiGiangVien() {
  const r = await api("/api/giang-vien");
  if (!r.ok) return;
  const ds = r.data.giang_vien;
  const sel = $("dt-gv");
  sel.innerHTML = ds.map((g) => `<option value="${g.ma_gv}">${g.ma_gv} - ${g.hoc_vi} ${g.ho_ten} (${g.nganh}, còn ${g.con_cho}/${g.han_muc})</option>`).join("");
  $("ds-gv").innerHTML = `<table><thead><tr><th>Mã</th><th>Họ tên</th><th>Ngành</th><th>Còn/Hạn mức</th></tr></thead><tbody>${
    ds.map((g) => `<tr><td>${g.ma_gv}</td><td>${g.hoc_vi} ${g.ho_ten}</td><td>${g.nganh}</td><td>${g.con_cho}/${g.han_muc}</td></tr>`).join("")
  }</tbody></table>`;
}

$("btn-tai-gv").onclick = taiGiangVien;

$("btn-kiem-trung").onclick = async () => {
  const r = await api("/api/de-tai/kiem-tra-trung", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({
      ten_de_tai: $("dt-ten").value,
      tom_tat: $("dt-tom-tat").value,
      tu_khoa: $("dt-tu-khoa").value,
    }),
  });
  show("kq-dang-ky", r.data);
};

$("btn-goi-y-gv").onclick = async () => {
  const r = await api("/api/mo-rong/goi-y-gvhd", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({
      mo_ta: `${$("dt-ten").value} ${$("dt-tom-tat").value} ${$("dt-tu-khoa").value}`,
      nganh: $("dt-nganh").value,
    }),
  });
  show("kq-dang-ky", r.data);
};

$("btn-dang-ky").onclick = async () => {
  const r = await api("/api/de-tai/dang-ky", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({
      ma_gv: $("dt-gv").value,
      ten_de_tai: $("dt-ten").value,
      tom_tat: $("dt-tom-tat").value,
      tu_khoa: $("dt-tu-khoa").value,
      nganh: $("dt-nganh").value,
    }),
  });
  show("kq-dang-ky", { status: r.status, ...r.data });
  if (r.ok) taiGiangVien();
};

$("btn-kiem-docx").onclick = async () => {
  const f = $("file-docx").files[0];
  if (!f) return show("kq-docx", "Vui lòng chọn một tệp .docx.");
  const fd = new FormData();
  fd.append("tep", f);
  const h = {};
  if ($("ma-sv").value.trim()) h["X-Ma-SV"] = $("ma-sv").value.trim();
  const r = await api("/api/bao-cao/kiem-tra", { method: "POST", headers: h, body: fd });
  show("kq-docx", r.data);
};

$("btn-rag-hoi").onclick = async () => {
  const r = await api("/api/quy-dinh/hoi", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ cau_hoi: $("rag-cau-hoi").value }),
  });
  show("kq-rag", r.data);
};

let hanhDongChoId = null;
$("btn-agent-gui").onclick = async () => {
  const r = await api("/api/agent/tro-chuyen", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ tin_nhan: $("agent-msg").value }),
  });
  show("kq-agent", r.data);
  const box = $("cong-xac-nhan");
  if (r.ok && r.data.hanh_dong_cho) {
    hanhDongChoId = r.data.hanh_dong_cho.id;
    $("text-xac-nhan").textContent = r.data.hanh_dong_cho.cau_xac_nhan;
    box.classList.remove("hidden");
  } else {
    hanhDongChoId = null;
    box.classList.add("hidden");
  }
};

async function xacNhanAgent(dongY) {
  if (!hanhDongChoId) return;
  const r = await api("/api/agent/xac-nhan", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ id: hanhDongChoId, dong_y: dongY }),
  });
  show("kq-agent", r.data);
  $("cong-xac-nhan").classList.add("hidden");
  hanhDongChoId = null;
  taiGiangVien();
}
$("btn-agent-dong-y").onclick = () => xacNhanAgent(true);
$("btn-agent-tu-choi").onclick = () => xacNhanAgent(false);

$("btn-nhac-moc").onclick = async () => {
  const r = await api("/api/tu-dong/nhac-moc", {
    method: "POST",
    headers: headers(true),
    body: JSON.stringify({ ngay_kiem_tra: $("ngay-nhac").value }),
  });
  show("kq-nhac-moc", r.data);
};

$("btn-gui-gia-han").onclick = async () => {
  const r = await api("/api/gia-han", {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({
      ma_moc: $("gh-moc").value,
      han_de_xuat: $("gh-han").value,
      ly_do: $("gh-ly-do").value,
    }),
  });
  show("kq-gui-gia-han", r.data);
};

async function taiGiaHan() {
  const r = await api("/api/gia-han", { headers: headers(true) });
  if (!r.ok) return show("kq-nhac-moc", r.data);
  const ds = r.data.yeu_cau;
  $("ds-gia-han").innerHTML = `<table><thead><tr><th>Mã</th><th>SV</th><th>Mốc</th><th>Trạng thái</th><th>Duyệt</th></tr></thead><tbody>${
    ds.map((d) => `<tr><td>${d.id}</td><td>${d.ma_sv}</td><td>${d.ma_moc}</td><td>${d.trang_thai}</td><td>${
      d.trang_thai === "cho_duyet"
        ? `<button class="btn small primary" onclick="duyetGH('${d.id}','da_duyet')">Duyệt</button> <button class="btn small danger" onclick="duyetGH('${d.id}','tu_choi')">Từ chối</button>`
        : (d.nguoi_duyet || "")
    }</td></tr>`).join("")
  }</tbody></table>`;
}
window.duyetGH = async (id, trangThai) => {
  await api(`/api/gia-han/${id}/duyet`, {
    method: "POST",
    headers: headers(true),
    body: JSON.stringify({ trang_thai: trangThai, ghi_chu: "Xử lý qua cổng quản trị" }),
  });
  taiGiaHan();
};
$("btn-tai-gia-han").onclick = taiGiaHan;

$("btn-tai-thong-ke").onclick = async () => {
  const [cs, hs] = await Promise.all([
    api("/api/thong-ke/chi-so", { headers: headers(true) }),
    api("/api/thong-ke/ho-so", { headers: headers(true) }),
  ]);
  show("kq-thong-ke", {
    chi_so: cs.data,
    ho_so_so_loi: hs.ok ? Object.fromEntries(Object.entries(hs.data).map(([k, v]) => [k, v.length])) : hs.data,
  });
};

$("btn-xem-bieu-do").onclick = async () => {
  const r = await fetch("/api/thong-ke/bieu-do", { headers: headers(true) });
  if (!r.ok) return show("kq-thong-ke", await r.text());
  const blob = await r.blob();
  const img = $("img-bieu-do");
  img.src = URL.createObjectURL(blob);
  img.classList.remove("hidden");
};

$("btn-xuat-bb").onclick = async () => {
  const r = await fetch("/api/mo-rong/bien-ban", {
    method: "POST",
    headers: headers(true),
    body: JSON.stringify({
      ma_dt: $("bb-ma-dt").value,
      chu_tich: $("bb-chu-tich").value,
      thu_ky: $("bb-thu-ky").value,
      uy_vien: $("bb-uy-vien").value,
      nhan_xet: $("bb-nhan-xet").value,
      ket_luan: $("bb-ket-luan").value,
    }),
  });
  if (!r.ok) return show("kq-thong-ke", await r.text());
  const blob = await r.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `bien_ban_${$("bb-ma-dt").value}.docx`;
  a.click();
};

taiSucKhoe();
taiGiangVien();
