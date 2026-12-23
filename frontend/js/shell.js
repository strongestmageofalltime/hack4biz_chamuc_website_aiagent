// Khung trang: website công khai (đầu trang, chân trang) và cổng làm việc (thanh bên theo quyền, thanh trên).
import { api, h, icon, logo, notify, session } from "./ui.js";
import { avatar } from "./brand.js";

export const ROLE_NAME = { ADMIN: "Quản trị viên", RM: "Chuyên viên khách hàng (RM)", REVIEWER: "Người duyệt", SME: "Doanh nghiệp" };
export const HOME = { ADMIN: "#/quan-tri", RM: "#/ho-so", REVIEWER: "#/duyet", SME: "#/sme" };

// Nhóm chức năng theo quyền. Máy chủ vẫn kiểm quyền từng API; menu chỉ để dẫn đường.
// [địa chỉ, tên, khóa số chưa đọc]
const MENU = {
  ADMIN: [["Tổng quan", [["#/quan-tri", "Bảng điều khiển"], ["#/quan-tri/tu-van", "Tư vấn trực tuyến"]]],
    ["Người dùng", [["#/quan-tri/dang-ky", "Đăng ký doanh nghiệp", "registrations"], ["#/quan-tri/tai-khoan", "Tài khoản"], ["#/quan-tri/phan-cong", "Phân công hồ sơ"]]],
    ["Hệ thống", [["#/quan-tri/du-lieu", "Dữ liệu ban tổ chức"], ["#/quan-tri/thu-di", "Hộp thư đi"], ["#/nhat-ky", "Nhật ký thao tác"]]]],
  RM: [["Công việc", [["#/ho-so", "Hồ sơ khách hàng"], ["#/duyet", "Chờ duyệt", "pending"], ["#/du-lieu-gui", "Dữ liệu doanh nghiệp gửi", "uploads"], ["#/trao-doi", "Hộp thư tư vấn", "messages"]]]],
  REVIEWER: [["Công việc", [["#/duyet", "Chờ duyệt", "pending"], ["#/ho-so", "Hồ sơ khách hàng"], ["#/trao-doi", "Trao đổi với khách hàng", "messages"]]]],
  SME: [["Doanh nghiệp", [["#/sme", "Tổng quan"], ["#/sme/ho-so", "Hồ sơ doanh nghiệp"], ["#/sme/du-lieu", "Dữ liệu và xử lý"], ["#/sme/tu-van", "Kết quả tư vấn"], ["#/sme/trao-doi", "Trao đổi với ngân hàng", "messages"], ["#/sme/chuyen-vien", "Chuyên viên phụ trách"]]]],
};
const PERSONAL = ["Cá nhân", [["#/thong-bao", "Thông báo", "notifications"], ["#/tai-khoan", "Tài khoản của tôi"]]];

export const counts = {};
export async function loadCounts(u) {
  try { Object.assign(counts, await api("GET", "/me/counts")); } catch { /* số đếm không chặn trang */ }
  if (u.can_review) {
    try { counts.pending = (await api("GET", "/advices?state=PENDING_REVIEW")).filter((a) => a.author_id !== u.id || u.allow_self_review).length; }
    catch { counts.pending = 0; }
  }
}

const pill = (n, what) => (n ? h("span", { class: "pill-count", "aria-label": `${n} ${what}` }, n > 99 ? "99+" : n) : null);

// Mục đang chọn: mục có địa chỉ dài nhất khớp với đầu địa chỉ hiện tại.
function current(items, here) {
  const path = here.split("?")[0];
  return items.map(([href]) => href).filter((href) => path === href || path.startsWith(href + "/")).sort((a, b) => b.length - a.length)[0];
}

export function portalFrame(where) {
  const u = session.user, side = document.getElementById("side"), groups = [...MENU[u.role], PERSONAL];
  const active = current(groups.flatMap(([, items]) => items), location.hash);
  document.body.classList.add("portal");
  document.body.classList.remove("menu-open");
  side.hidden = false;
  side.replaceChildren(
    h("a", { class: "brand", href: HOME[u.role] }, logo(), h("span", {}, h("b", {}, "CapitalFlow AI"), h("small", {}, u.role === "SME" ? "Cổng doanh nghiệp" : u.role === "ADMIN" ? "Quản trị hệ thống" : "Không gian làm việc RM"))),
    h("nav", { "aria-label": "Chức năng" }, groups.map(([title, items]) => [h("div", { class: "group" }, title),
      items.map(([href, text, key]) => h("a", { href, "aria-current": href === active ? "page" : null }, h("span", {}, text), key && pill(counts[key], "mục mới")))])),
    h("a", { class: "who", href: "#/tai-khoan" }, avatar(u.full_name, { size: "md" }), h("span", {}, h("strong", {}, u.full_name), u.job_title || ROLE_NAME[u.role])));
  const menuBtn = h("button", { type: "button", class: "menu-btn", "aria-label": "Mở menu", onclick: () => document.body.classList.toggle("menu-open") }, icon("menu"), "Menu");
  document.getElementById("scrim").onclick = () => document.body.classList.remove("menu-open");
  document.getElementById("top").replaceChildren(h("div", { class: "topbar" }, h("div", { class: "wrap" }, menuBtn, h("span", { class: "place" }, where || ""),
    h("a", { class: "bell", href: "#/thong-bao", "aria-label": counts.notifications ? `Thông báo, ${counts.notifications} chưa đọc` : "Thông báo" }, icon("bell"), pill(counts.notifications, "chưa đọc")),
    h("a", { class: "me", href: "#/tai-khoan", "aria-label": "Tài khoản của tôi" }, avatar(u.full_name, { size: "md" }), h("span", {}, h("strong", {}, u.full_name), ROLE_NAME[u.role])), h("button", { type: "button", class: "link", onclick: logout }, "Đăng xuất"))));
  document.getElementById("foot").replaceChildren(h("div", { class: "wrap portal-foot" }, "CapitalFlow AI · Nội dung tư vấn không phải quyết định cấp tín dụng. ", h("a", { href: "#/chinh-sach" }, "Chính sách sử dụng dữ liệu")));
}

const PUBLIC_NAV = [["#/", "Trang chủ"], ["#/giai-phap", "Giải pháp"], ["#/quy-trinh", "Quy trình"], ["#/chinh-sach", "Bảo mật dữ liệu"]];

export function publicFrame() {
  const u = session.user, path = location.hash.split("?")[0] || "#/";
  document.body.classList.remove("portal", "menu-open");
  document.getElementById("side").hidden = true;
  const cta = u ? [h("a", { class: "button primary", href: HOME[u.role] }, "Vào cổng làm việc")]
    : [h("a", { class: "button", href: "#/dang-ky" }, "Đăng ký doanh nghiệp"), h("a", { class: "button primary", href: "#/dang-nhap" }, "Đăng nhập")];
  document.getElementById("top").replaceChildren(h("div", { class: "pub-head" }, h("div", { class: "wrap" },
    h("a", { class: "brand", href: "#/" }, logo(), h("span", {}, h("b", {}, "CapitalFlow AI"), h("small", {}, "Vốn lưu động cho doanh nghiệp"))),
    h("nav", { "aria-label": "Trang chính" }, PUBLIC_NAV.map(([href, t]) => h("a", { href, "aria-current": (path === href || (href === "#/" && path === "#")) ? "page" : null }, t))),
    h("div", { class: "cta" }, cta))));
  const col = (title, links) => h("div", {}, h("h3", {}, title), links.map(([href, t]) => h("a", { href }, t)));
  document.getElementById("foot").replaceChildren(h("div", { class: "pub-foot" }, h("div", { class: "wrap" },
    h("div", { class: "cols" },
      h("div", {}, h("a", { class: "brand", href: "#/" }, logo(), h("span", {}, h("b", {}, "CapitalFlow AI"), h("small", {}, "Vốn lưu động cho doanh nghiệp"))),
        h("p", {}, "Dự báo dòng tiền 26 tuần, tìm tuần thiếu tiền và so sánh cách bù đắp rẻ nhất. Bản tư vấn do chuyên viên ngân hàng soạn và một chuyên viên khác duyệt.")),
      col("Giải pháp", [["#/giai-phap", "Dự báo dòng tiền"], ["#/giai-phap", "So sánh sản phẩm tài trợ"], ["#/giai-phap", "Cách không cần vay"]]),
      col("Doanh nghiệp", [["#/dang-ky", "Đăng ký tài khoản"], ["#/dang-nhap", "Đăng nhập"], ["#/quen-mat-khau", "Quên mật khẩu"]]),
      col("Thông tin", [["#/quy-trinh", "Quy trình làm việc"], ["#/chinh-sach", "Chính sách sử dụng dữ liệu"]])),
    h("div", { class: "legal" }, h("span", {}, "Hack4Biz Vòng 2, Chủ đề 1. Dữ liệu trong hệ thống là dữ liệu giả lập."), h("span", {}, "Nội dung tư vấn không phải quyết định cấp tín dụng.")))));
}

export async function logout() {
  try { await api("POST", "/auth/logout"); } catch (e) { if (e.status !== 401) { notify(e.message, true); return; } }
  session.user = null;
  for (const k of Object.keys(counts)) delete counts[k];
  document.getElementById("notice").hidden = true;
  location.hash = "#/dang-nhap";
}
