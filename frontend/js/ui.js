// Tiện ích dùng chung. Dữ liệu luôn đi qua text node, không dùng innerHTML.
import { logo as brandLogo } from "./brand.js";
export const session = { user: null };

export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value") el.value = v;
    else if (k === "checked") el.checked = Boolean(v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  add(el, children);
  return el;
}

export function add(el, children) {
  for (const c of [children].flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}

const flat = (nodes) => [nodes].flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false && x !== "").map((x) => (x instanceof Node ? x : document.createTextNode(String(x))));

// Chia nội dung thành các thẻ: mỗi tiêu đề h2 mở một thẻ mới. Khối đã là thẻ giữ nguyên.
export function cards(nodes) {
  const out = [];
  let cur = null;
  for (const n of flat(nodes)) {
    const isCard = n.classList && (n.classList.contains("card") || n.classList.contains("tabs") || n.classList.contains("kpis") || n.classList.contains("grid2") || n.classList.contains("people") || n.classList.contains("slot") || n.classList.contains("reading") || n.classList.contains("body-in"));
    if (isCard) { out.push(n); cur = null; continue; }
    if (n.nodeName === "H2" || !cur) { cur = h("section", { class: "card" }); out.push(cur); }
    cur.append(n);
  }
  return out;
}

export const card = (...children) => h("section", { class: "card" }, children);

// Trang gồm dải tiêu đề trắng (đường dẫn, H1, dòng thông tin, nút bên phải, thanh chọn phần) và phần thân.
// head: { title, sub, crumbs: [[href, chữ]], side, tabs }.
export function page(head, ...children) {
  const main = document.getElementById("main");
  const crumbs = head.crumbs?.length ? h("div", { class: "crumbs" }, head.crumbs.map(([href, t], i) => { const x = href ? h("a", { href }, t) : t; return i ? h("span", {}, x) : x; })) : null;
  const title = h("h1", { tabindex: "-1" }, head.title);
  main.replaceChildren(h("section", { class: "pagehead" }, h("div", { class: "wrap" }, h("div", {}, crumbs, title, head.sub && h("div", { class: "sub" }, head.sub)), head.side && h("div", { class: "side" }, head.side)),
      head.tabs && h("div", { class: "wrap" }, head.tabs)),
    h("div", { class: "wrap body" }, cards(children)));
  title.focus({ preventScroll: true });
  document.title = head.title + " | CapitalFlow AI";
  window.scrollTo(0, 0);
}

// Trang không có dải tiêu đề (đăng nhập).
export function show(...children) {
  const main = document.getElementById("main");
  main.replaceChildren();
  add(main, children);
  const title = main.querySelector("h1");
  if (title) { title.tabIndex = -1; title.focus({ preventScroll: true }); document.title = title.textContent + " | CapitalFlow AI"; }
  window.scrollTo(0, 0);
}

const SVG = "http://www.w3.org/2000/svg";
const svg = (tag, attrs) => { const el = document.createElementNS(SVG, tag); for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v); return el; };
// Biểu tượng riêng của sản phẩm, vẽ trong brand.js. Không dùng logo của ngân hàng nào.
export function logo() {
  return brandLogo();
}

let timer;
export function notify(text, bad = false) {
  const n = document.getElementById("notice");
  n.textContent = text;
  n.className = "notice" + (bad ? " bad" : "");
  n.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => { n.hidden = true; }, bad ? 9000 : 4500);
}

// Tên ô theo tên trường API, để lỗi 422 chỉ ra đúng ô cần sửa thay vì câu chung chung
const FIELD_LABELS = { address: "Địa chỉ", agreed: "Đồng ý chính sách", bio: "Giới thiệu", body: "Nội dung", company_name: "Tên doanh nghiệp", confirmed_days: "Số ngày xác nhận",
  contact_email: "Email liên hệ", contact_name: "Người liên hệ", contact_phone: "Số điện thoại", current: "Mật khẩu hiện tại", days: "Số ngày", defer_days: "Số ngày lùi hạn trả",
  early_discount: "Chiết khấu trả sớm", email: "Email", evidence_ref: "Số hoặc nơi lưu văn bản (từ 3 ký tự)", expires_on: "Ngày hết hạn", granted_on: "Ngày đồng ý", fee: "Phí",
  full_name: "Họ và tên", identifier: "Tên đăng nhập hoặc email", industry: "Ngành nghề", job_title: "Chức danh", legal_form: "Loại hình", message: "Nội dung", name: "Tên",
  new: "Mật khẩu mới", option_index: "Phương án", override_reason: "Lý do chọn khác khuyến nghị", password: "Mật khẩu", phone: "Số điện thoại", question: "Câu hỏi", rate: "Lãi suất",
  reason: "Lý do (từ 10 ký tự)", tax_code: "Mã số thuế", token: "Đường dẫn đặt lại mật khẩu", unit: "Đơn vị", username: "Tên đăng nhập" };
function invalidText(body) {
  const names = [...new Set((body.fields || []).map((f) => FIELD_LABELS[String(f.field).split(".").pop()] || FIELD_LABELS[String(f.field).split(".")[0]]).filter(Boolean))];
  return names.length ? "Kiểm tra lại: " + names.join(", ") : null;
}
export class ApiError extends Error {
  constructor(status, body) { super((body.code === "INVALID_INPUT" && invalidText(body)) || body.message || "Máy chủ trả lời không đúng, hãy thử lại"); this.status = status; this.code = body.code; this.body = body; }
}

const newKey = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");

export async function api(method, path, body, { key } = {}) {
  const headers = {};
  if (session.user) headers["X-CSRF-Token"] = session.user.csrf;
  if (key) headers["Idempotency-Key"] = key;
  let payload = body;
  if (body !== undefined && !(body instanceof FormData)) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch("/api/v1" + path, { method, headers, body: payload, credentials: "same-origin" }); }
  catch { throw new ApiError(0, { message: "Mất kết nối tới hệ thống. Kiểm tra mạng rồi thử lại sau ít phút" }); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new ApiError(res.status, data.error || {});
    if (res.status === 401 && session.user) { session.user = null; location.hash = "#/dang-nhap"; }
    throw err;
  }
  return data;
}

// Nút gọi máy chủ: khóa trong lúc chờ và giữ một mã yêu cầu cho cả các lần bấm lại khi mất mạng.
// Hộp xác nhận cho thao tác không hoàn tác được. Trả về true khi người dùng bấm nút xác nhận.
export function confirmBox(text, okLabel, danger = false) {
  return new Promise((done) => {
    const ok = h("button", { type: "button", class: danger ? "danger" : "primary" }, okLabel);
    const no = h("button", { type: "button" }, "Hủy");
    const box = h("dialog", { class: "confirm", "aria-labelledby": "confirm-title" }, h("h2", { id: "confirm-title" }, "Xác nhận thao tác"), h("p", {}, text), h("div", { class: "row end" }, no, ok));
    const close = (v) => { box.close(); box.remove(); done(v); };
    ok.onclick = () => close(true); no.onclick = () => close(false);
    box.addEventListener("cancel", (e) => { e.preventDefault(); close(false); });
    document.body.append(box); box.showModal(); no.focus();
  });
}

// ask: câu hỏi xác nhận (chuỗi hoặc hàm trả về chuỗi) trước khi chạy thao tác không hoàn tác được
export function action(label, run, { primary = false, danger = false, done, ask } = {}) {
  let key = newKey();
  const b = h("button", { type: "button", class: primary ? "primary" : danger ? "danger" : null, onclick: async () => {
    const q = typeof ask === "function" ? ask() : ask;
    if (q && !(await confirmBox(q, label, danger))) return;
    b.disabled = true;
    try { const r = await run(key); key = newKey(); if (done) notify(done); return r; }
    catch (e) { if (e.status) key = newKey(); notify(e.message, true); }
    finally { b.disabled = false; }
  } }, label);
  return b;
}

// Ô ngày nhập theo kiểu Việt Nam dd/mm/yyyy. Ô ngày của trình duyệt hiện theo ngôn ngữ máy nên không dùng.
// value(): trả về yyyy-mm-dd để gửi máy chủ, hoặc báo lỗi nếu ngày không hợp lệ.
export function dateInput(iso, label) {
  const el = h("input", { inputmode: "numeric", placeholder: "dd/mm/yyyy", maxlength: 10, autocomplete: "off", value: iso ? day(iso) : "" });
  el.iso = () => {
    const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(el.value.trim());
    const d = m && new Date(Date.UTC(+m[3], +m[2] - 1, +m[1]));
    if (!d || d.getUTCDate() !== +m[1] || d.getUTCMonth() !== +m[2] - 1) { el.focus(); throw new Error(`${label}: nhập ngày theo dạng dd/mm/yyyy, ví dụ 23/12/2026`); }
    return d.toISOString().slice(0, 10);
  };
  return el;
}

// Màu khung kết luận: xanh khi ổn, vàng khi cần thêm điều kiện hoặc dữ liệu, đỏ khi không nên vay.
const VERDICT_TONE = { borrow_with_conditions: "wait", buffer_only: "wait", insufficient_data: "wait", do_not_borrow: "bad" };
export const verdictBox = (v, ...body) => h("div", { class: "verdict " + (VERDICT_TONE[v.code] || "ok") }, h("strong", {}, v.title), body);

export const field = (label, input, hint) => h("label", {}, label, hint && h("span", { class: "hint" }, " " + hint), input.wrap || input);

// Ô chọn file có chữ tiếng Việt thay cho chữ mặc định của trình duyệt ("Choose File"). Ô gốc vẫn nhận phím và đọc màn hình.
export function filePick(input) {
  const name = h("span", { class: "fname" }, "Chưa chọn file");
  input.classList.add("vh");
  input.addEventListener("change", () => { const f = input.files[0]; name.textContent = f ? `${f.name} · ${Math.max(1, Math.round(f.size / 1024))} KB` : "Chưa chọn file"; });
  input.wrap = h("span", { class: "filepick" }, input, h("span", { class: "button", "aria-hidden": "true" }, "Chọn file"), name);
  return input;
}

const nf = new Intl.NumberFormat("vi-VN");
export const money = (v) => (v === null || v === undefined || v === "" ? "–" : nf.format(Number(v)));
export const vnd = (v) => (v === null || v === undefined || v === "" ? "–" : money(v) + " đồng");
export const mil = (v) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(v / 1e6) + " triệu";
export const pct = (v, d = 2) => (v === null || v === undefined || v === "" ? "–" : new Intl.NumberFormat("vi-VN", { maximumFractionDigits: d }).format(Number(v) * 100) + "%");
export const day = (v) => (v ? v.slice(0, 10).split("-").reverse().join("/") : "–");
export const when = (v) => (v ? new Date(v + "Z").toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric" }) : "–");
export const num = (v, cls = "") => h("td", { class: `num ${cls} ${Number(v) < 0 ? "neg" : ""}` }, money(v));

export function table(heads, rows, { caption, empty = "Chưa có dữ liệu" } = {}) {
  if (!rows.length) return h("p", { class: "muted" }, empty);
  return h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": caption || "Bảng dữ liệu" }, h("table", {}, caption && h("caption", {}, caption),
    h("thead", {}, h("tr", {}, heads.map((t) => (t.startsWith(">") ? h("th", { class: "num", scope: "col" }, t.slice(1)) : h("th", { scope: "col" }, t))))), h("tbody", {}, rows)));
}
export const tr = (...cells) => h("tr", {}, cells.map((c) => (c instanceof HTMLTableCellElement ? c : h("td", {}, c))));
export const facts = (pairs) => h("dl", { class: "facts" }, pairs.filter(Boolean).map(([k, v, title]) => h("div", { title }, h("dt", {}, k), h("dd", {}, v))));
export const msg = (kind, ...c) => h("div", { class: "msg " + kind }, c.map((x) => (x instanceof Node ? x : h("p", {}, x))));

const STATES = {
  DRAFT: ["Bản nháp", ""], PENDING_REVIEW: ["Chờ duyệt", "wait"], APPROVED: ["Đã duyệt nội dung", "ok"], PUBLISHED: ["Đã công bố", "ok"],
  SUPERSEDED: ["Đã có bản mới hơn", ""], WITHDRAWN: ["Đã rút", "bad"], REVISION_REQUIRED: ["Cần soạn lại", "wait"], REJECTED: ["Bị từ chối", "bad"],
};
const CONSENT = { none: ["Chưa có đồng ý", "bad"], valid: ["Đồng ý còn hiệu lực", "ok"], expired: ["Đồng ý đã hết hạn", "wait"], withdrawn: ["Đã rút đồng ý", "bad"] };
const ELIG = { du_dieu_kien: ["Đủ điều kiện", "ok"], khong_du: ["Không đủ", "bad"], can_xac_minh: ["Cần xác minh", "wait"] };
const TIMING = { kip: ["Kịp", "ok"], can_xac_nhan_gio: ["Cần xác nhận giờ", "wait"], tre: ["Trễ", "bad"] };
const DOCS = { co_san: ["Đã có", "ok"], thieu: ["Còn thiếu", "bad"], can_xac_minh: ["Cần xác minh", "wait"] };
const badge = (map) => (k) => { const [t, c] = map[k] || [k || "–", ""]; return h("span", { class: "state " + c }, t); };
export const stateOf = badge(STATES), consentOf = badge(CONSENT), eligOf = badge(ELIG), timingOf = badge(TIMING), docOf = badge(DOCS);
export const SCOPE = { thi_truong: "Toàn thị trường", chi_vpbank: "Chỉ VPBank" };
export const NON_CREDIT = { defer_payable: "Lùi hạn trả nhà cung cấp", early_collection: "Khách hàng trả sớm" };
export const RATE_BASIS = { tran_danh_muc: "mức trần danh mục", bao_gia_rm: "báo giá RM nhập", han_muc_da_cap: "hạn mức đã cấp" };
export const sourceText = (s) => (s === "BTC_DATASET" ? "Dữ liệu giả lập của ban tổ chức" : s === "SME_DANG_KY" ? "Doanh nghiệp tự đăng ký" : "RM nhập");

// Ô nhập có chỗ báo lỗi ngay bên dưới. invalid(input, "…") hiện lỗi, invalid(input) xóa lỗi.
let errSeq = 0;
export function control(label, input, hint) {
  const id = "err-" + ++errSeq, err = h("span", { class: "err", id });
  input.setAttribute("aria-describedby", id);
  input.errBox = err;
  input.addEventListener("input", () => invalid(input));
  return h("label", {}, label, hint && h("span", { class: "hint" }, " " + hint), input.wrap || input, err);
}
export function invalid(input, text) {
  if (!input.errBox) return;
  input.errBox.textContent = text || "";
  if (text) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
}

// Biểu tượng nét mảnh vẽ bằng SVG, không dùng emoji.
const ICONS = {
  bell: "M6 9a6 6 0 1 1 12 0c0 5 2 7 2 7H4s2-2 2-7M10 20a2 2 0 0 0 4 0",
  menu: "M4 7h16M4 12h16M4 17h16",
};
export function icon(name) {
  const s = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
  s.append(svg("path", { d: ICONS[name], fill: "none", stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round" }));
  return s;
}
// Chữ G nhiều màu của Google, theo hướng dẫn nhận diện nút đăng nhập Google.
export function googleMark() {
  const s = svg("svg", { viewBox: "0 0 48 48", "aria-hidden": "true" });
  [["#EA4335", "M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.6 13.3l7.9 6.1C12.4 13.6 17.7 9.5 24 9.5z"],
    ["#4285F4", "M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 2.9-2.2 5.4-4.7 7.1l7.6 5.9c4.4-4.1 6.9-10.1 6.9-17.5z"],
    ["#FBBC05", "M10.5 28.6c-.5-1.4-.8-3-.8-4.6s.3-3.2.8-4.6l-7.9-6.1C.9 16.6 0 20.2 0 24s.9 7.4 2.6 10.7l7.9-6.1z"],
    ["#34A853", "M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.6-5.9c-2.1 1.4-4.9 2.3-8.3 2.3-6.3 0-11.6-4.2-13.5-9.9l-7.9 6.1C6.6 42.6 14.6 48 24 48z"]]
    .forEach(([fill, d]) => s.append(svg("path", { fill, d })));
  return s;
}

export const loading = (text = "Đang tải…") => h("p", { class: "loading", role: "status" }, text);
export const UPLOAD_STATE = { INVALID: ["Sai mẫu, cần sửa", "bad"], WAITING: ["Chờ RM kiểm tra", "wait"], ACCEPTED: ["Đã dùng để phân tích", "ok"], REJECTED: ["RM từ chối", "bad"] };
export const uploadOf = badge(UPLOAD_STATE);
export const REG_STATE = { PENDING: ["Chờ duyệt", "wait"], APPROVED: ["Đã duyệt", "ok"], REJECTED: ["Đã từ chối", "bad"] };
export const regOf = badge(REG_STATE);
export const TOPIC = { CHUNG: "Trao đổi chung", TU_VAN: "Bản tư vấn", DU_LIEU: "Dữ liệu" };
export const kb = (n) => (n < 1024 * 1024 ? Math.max(1, Math.round(n / 1024)) + " KB" : (n / 1024 / 1024).toFixed(1).replace(".", ",") + " MB");

// Bảng lỗi kiểm mẫu Excel, dùng chung cho RM và doanh nghiệp.
export function reportTable(report) {
  const items = [...(report.errors || []), ...(report.warnings || [])];
  if (!items.length) return null;
  return table(["Trang tính", ">Dòng", "Cột", "Vấn đề"], items.map((e) => tr(e.sheet, h("td", { class: "num" }, e.row ?? "–"), e.column, e.message)));
}
