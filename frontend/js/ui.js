// Tiện ích dùng chung. Dữ liệu luôn đi qua text node, không dùng innerHTML.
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

export function show(...children) {
  const main = document.getElementById("main");
  main.replaceChildren();
  add(main, children);
  const title = main.querySelector("h1");
  if (title) { title.tabIndex = -1; title.focus({ preventScroll: true }); document.title = title.textContent + " | CapitalFlow AI"; }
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

export class ApiError extends Error {
  constructor(status, body) { super(body.message || "Máy chủ trả lời không đúng, hãy thử lại"); this.status = status; this.code = body.code; this.body = body; }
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
  catch { throw new ApiError(0, { message: "Web đang tắt. Bấm đúp file MO_WEB.bat trong thư mục AI_AGENT_WEB, chờ vài giây rồi bấm Thử lại" }); }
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
export function action(label, run, { primary = false, done } = {}) {
  let key = newKey();
  const b = h("button", { type: "button", class: primary ? "primary" : null, onclick: async () => {
    b.disabled = true;
    try { const r = await run(key); key = newKey(); if (done) notify(done); return r; }
    catch (e) { if (e.status) key = newKey(); notify(e.message, true); }
    finally { b.disabled = false; }
  } }, label);
  return b;
}

export const field = (label, input, hint) => h("label", {}, label, hint && h("span", { class: "hint" }, " " + hint), input);

const nf = new Intl.NumberFormat("vi-VN");
export const money = (v) => (v === null || v === undefined || v === "" ? "–" : nf.format(Number(v)));
export const vnd = (v) => (v === null || v === undefined || v === "" ? "–" : money(v) + " đồng");
export const mil = (v) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(v / 1e6) + " triệu";
export const pct = (v, d = 2) => (v === null || v === undefined || v === "" ? "–" : new Intl.NumberFormat("vi-VN", { maximumFractionDigits: d }).format(Number(v) * 100) + "%");
export const day = (v) => (v ? v.slice(0, 10).split("-").reverse().join("/") : "–");
export const when = (v) => (v ? new Date(v + "Z").toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" }) : "–");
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
export const sourceText = (s) => (s === "BTC_DATASET" ? "Dữ liệu giả lập của ban tổ chức" : "RM nhập");
