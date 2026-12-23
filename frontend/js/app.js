// Bộ định tuyến. Địa chỉ dạng #/trang/mã/phần?tham-số. Quyền thật được máy chủ kiểm ở từng API.
import { action, api, card, field, h, msg, page, session } from "./ui.js";
import { casePage, listPage } from "./case.js";
import { queuePage, reviewPage, smePage } from "./advice.js";
import { adminPage, auditPage } from "./admin.js";
import { HOME, loadCounts, portalFrame, publicFrame } from "./shell.js";
import { forgotPage, homePage, loginPage, policyPage, processPage, registerPage, resetPage, solutionPage } from "./public.js";
import { accountPage, notificationsPage, smeDataPage, smeHome, smeProfilePage, uploadsPage, smeStaffPage } from "./portal.js";
import { smeChatPage, staffChatPage, staffInboxPage } from "./chat.js";

// Gán lại đúng địa chỉ đang mở không phát sinh hashchange nên phải tự vẽ lại.
function go(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

function passwordPage() {
  const input = (ac) => h("input", { type: "password", autocomplete: ac, maxlength: 128 }), a = input("current-password"), b = input("new-password"), c = input("new-password");
  page({ title: "Đổi mật khẩu", sub: "Mật khẩu từ 12 đến 128 ký tự, không chứa tên đăng nhập." },
    h("div", { class: "reading narrow" }, card(msg("wait", "Đây là mật khẩu tạm do quản trị viên cấp. Đổi mật khẩu để tiếp tục."),
      h("div", { class: "form" }, field("Mật khẩu hiện tại", a), field("Mật khẩu mới", b, "từ 12 ký tự"), field("Nhập lại mật khẩu mới", c)),
      action("Đổi mật khẩu", async () => {
        if (b.value !== c.value) throw new Error("Hai lần nhập mật khẩu mới không giống nhau");
        await api("POST", "/auth/change-password", { current: a.value, new: b.value });
        session.user.must_change_password = false;
        go(HOME[session.user.role]);
      }, { primary: true, done: "Đã đổi mật khẩu" }))));
}

// 403/404 là lỗi quyền hoặc địa chỉ: thử lại vô ích, đưa về trang chính. Lỗi mạng hay máy chủ thì cho thử lại.
const failed = (e) => page({ title: "Không mở được trang" }, msg("bad", e.message), h("div", { class: "row" },
  ![403, 404].includes(e.status) && h("button", { type: "button", onclick: route }, "Thử lại"),
  session.user && h("a", { class: "button" + ([403, 404].includes(e.status) ? " primary" : ""), href: HOME[session.user.role] }, "Về trang chính")));
const notFound = (home) => page({ title: "Không có trang này" }, card(h("p", {}, "Địa chỉ không đúng hoặc tài khoản không có quyền mở trang này."), h("a", { class: "button primary", href: home }, "Về trang chính")));

// Trang ai cũng mở được.
const PUBLIC = { "": homePage, "giai-phap": solutionPage, "quy-trinh": processPage, "chinh-sach": policyPage };
// Trang chỉ dành cho người chưa đăng nhập.
const GUEST = { "dang-nhap": 1, "dang-ky": 1, "quen-mat-khau": 1, "dat-lai-mat-khau": 1 };

let turn = 0, lastPath = null;
async function route() {
  const mine = ++turn;
  if (!session.user) { try { session.user = await api("GET", "/auth/me"); } catch (e) { if (e.status !== 401) { publicFrame(); failed(e); return; } } }
  if (mine !== turn) return;
  const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
  const params = new URLSearchParams(query || ""), [p = "", id, tab] = path.split("/").map(decodeURIComponent), u = session.user;
  document.body.classList.remove("menu-open");
  // Lỗi của trang trước không còn đúng ở trang mới; vẽ lại chính trang đó (sau khi gửi) thì giữ lỗi cho người dùng đọc
  const notice = document.getElementById("notice");
  if (notice?.classList.contains("bad") && path !== lastPath) notice.hidden = true;
  lastPath = path;
  try {
    if (p in PUBLIC && !(u && p === "")) { publicFrame(); await PUBLIC[p](); return; }
    if (p in GUEST) {
      if (u && p !== "dat-lai-mat-khau") { go(HOME[u.role]); return; }
      publicFrame();
      if (p === "dang-nhap") await loginPage(params, () => go(session.user.must_change_password ? "#/mat-khau" : HOME[session.user.role]));
      else if (p === "dang-ky") await registerPage();
      else if (p === "quen-mat-khau") forgotPage();
      else resetPage(id || "");
      return;
    }
    if (!u) { go("#/dang-nhap"); return; }
    if (u.must_change_password) { publicFrame(); passwordPage(); return; }
    if (!p) { go(HOME[u.role]); return; }
    await loadCounts(u);
    if (mine !== turn) return;
    portalFrame();
    const staff = u.role === "RM" || u.role === "REVIEWER";
    if (p === "tai-khoan" || p === "mat-khau") await accountPage(p === "mat-khau" ? "bao-mat" : id);
    else if (p === "thong-bao") await notificationsPage();
    else if (p === "ho-so" && staff) await (id ? casePage(id, tab || "du-lieu", params) : listPage());
    else if (p === "duyet" && u.can_review) await (id ? reviewPage(id) : queuePage());
    else if (p === "trao-doi" && staff) await (id ? staffChatPage(id) : staffInboxPage(params));
    else if (p === "du-lieu-gui" && u.role === "RM") await uploadsPage(id, params);
    else if (p === "sme" && u.role === "SME") {
      if (!id) await smeHome();
      else if (id === "ho-so") await smeProfilePage();
      else if (id === "du-lieu") await smeDataPage();
      else if (id === "tu-van") await smePage();
      else if (id === "trao-doi") await smeChatPage(params);
      else if (id === "chuyen-vien") await smeStaffPage();
      else notFound(HOME.SME);
    } else if (p === "tu-van-cua-toi" && u.role === "SME") go("#/sme/tu-van");
    else if (p === "quan-tri" && u.role === "ADMIN") await adminPage(id, params);
    else if (p === "nhat-ky" && u.role === "ADMIN") await auditPage();
    else notFound(HOME[u.role]);
  } catch (e) {
    if (e.status === 401) return;
    failed(e);
  }
}

window.addEventListener("hashchange", route);
// Liên kết "Đến nội dung chính" chỉ chuyển focus, không đổi địa chỉ (địa chỉ là của bộ định tuyến)
document.querySelector("a.skip")?.addEventListener("click", (e) => { e.preventDefault(); document.getElementById("main")?.focus(); });
route();
