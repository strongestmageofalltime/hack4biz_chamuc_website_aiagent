import { action, api, field, h, msg, notify, session, show } from "./ui.js";
import { casePage, listPage } from "./case.js";
import { queuePage, reviewPage, smePage } from "./advice.js";
import { adminPage, auditPage } from "./admin.js";

const HOME = { ADMIN: "#/quan-tri", RM: "#/ho-so", REVIEWER: "#/duyet", SME: "#/tu-van-cua-toi" };
const MENU = { ADMIN: [["#/quan-tri", "Quản trị"], ["#/nhat-ky", "Nhật ký"]], RM: [["#/ho-so", "Hồ sơ"]], REVIEWER: [["#/duyet", "Chờ duyệt"], ["#/ho-so", "Hồ sơ"]], SME: [["#/tu-van-cua-toi", "Bản tư vấn"]] };

// Gán lại đúng địa chỉ đang mở không phát sinh hashchange nên phải tự vẽ lại.
function go(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

function header() {
  const u = session.user, top = document.getElementById("top"), here = location.hash;
  const ready = u && !u.must_change_password;
  top.replaceChildren(h("div", { class: "top-in" }, h("a", { class: "brand", href: ready ? HOME[u.role] : "#/dang-nhap" }, "CapitalFlow AI"),
    h("nav", { "aria-label": "Trang chính" }, ready ? MENU[u.role].map(([href, t]) => h("a", { href, "aria-current": here.startsWith(href) ? "page" : null }, t)) : null),
    u ? h("span", { class: "who" }, u.full_name) : null, ready ? h("a", { href: "#/mat-khau" }, "Đổi mật khẩu") : null, u ? h("button", { type: "button", onclick: logout }, "Đăng xuất") : null));
}

async function logout() {
  try { await api("POST", "/auth/logout"); } catch (e) { if (e.status !== 401) { notify(e.message, true); return; } }
  session.user = null;
  document.getElementById("notice").hidden = true;
  location.hash = "#/dang-nhap";
}

function loginPage() {
  const user = h("input", { autocomplete: "username", required: true, maxlength: 64 }), pass = h("input", { type: "password", autocomplete: "current-password", required: true, maxlength: 128 });
  const error = h("div", { role: "alert" }), btn = h("button", { class: "primary" }, "Đăng nhập");
  show(h("form", { class: "login", onsubmit: async (e) => {
    e.preventDefault();
    btn.disabled = true;
    try { session.user = await api("POST", "/auth/login", { username: user.value, password: pass.value }); go(session.user.must_change_password ? "#/mat-khau" : HOME[session.user.role]); }
    catch (err) { pass.value = ""; error.replaceChildren(msg("bad", err.message)); }
    finally { btn.disabled = false; }
  } }, h("h1", {}, "Đăng nhập"), error, field("Tên đăng nhập", user), field("Mật khẩu", pass), btn, h("p", { class: "muted small" }, "Tài khoản do quản trị viên cấp.")));
  user.focus();
}

function passwordPage() {
  const input = (ac) => h("input", { type: "password", autocomplete: ac, maxlength: 128 }), a = input("current-password"), b = input("new-password"), c = input("new-password");
  show(h("div", { class: "login" }, h("h1", {}, "Đổi mật khẩu"), session.user.must_change_password && msg("wait", "Đây là mật khẩu tạm. Đổi mật khẩu để tiếp tục."), field("Mật khẩu hiện tại", a), field("Mật khẩu mới", b, "từ 12 ký tự"), field("Nhập lại mật khẩu mới", c),
    action("Đổi mật khẩu", async () => {
      if (b.value !== c.value) throw new Error("Hai lần nhập mật khẩu mới không giống nhau");
      await api("POST", "/auth/change-password", { current: a.value, new: b.value });
      session.user.must_change_password = false;
      go(HOME[session.user.role]);
    }, { primary: true, done: "Đã đổi mật khẩu" })));
}

const failed = (e) => show(h("h1", {}, "Không mở được trang"), msg("bad", e.message), h("button", { type: "button", onclick: route }, "Thử lại"));

let turn = 0;
async function route() {
  const mine = ++turn;
  if (!session.user) { try { session.user = await api("GET", "/auth/me"); } catch (e) { if (e.status !== 401) { failed(e); return; } } }
  if (mine !== turn) return;
  const [page, id, tab] = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent), u = session.user;
  if (!u) { header(); loginPage(); return; }
  if (u.must_change_password || page === "mat-khau") { header(); passwordPage(); return; }
  if (!page || page === "dang-nhap") { location.hash = HOME[u.role]; return; }
  header();
  const staff = u.role === "RM" || u.role === "REVIEWER";
  try {
    if (page === "ho-so" && staff) await (id ? casePage(id, tab || "du-lieu") : listPage());
    else if (page === "duyet" && u.role === "REVIEWER") await (id ? reviewPage(id) : queuePage());
    else if (page === "tu-van-cua-toi" && u.role === "SME") await smePage();
    else if (page === "quan-tri" && u.role === "ADMIN") await adminPage();
    else if (page === "nhat-ky" && u.role === "ADMIN") await auditPage();
    else show(h("h1", {}, "Không có trang này"), h("a", { href: HOME[u.role] }, "Về trang chính"));
  } catch (e) {
    if (e.status === 401) return;
    failed(e);
  }
}

window.addEventListener("hashchange", route);
route();
