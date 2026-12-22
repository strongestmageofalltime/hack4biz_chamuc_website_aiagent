import { action, api, facts, field, h, msg, num, session, show, table, tr, when } from "./ui.js";

const ROLE = { ADMIN: "Quản trị", RM: "Chuyên viên khách hàng (RM)", REVIEWER: "Người duyệt", SME: "Doanh nghiệp (SME)" };

export async function adminPage() {
  const [o, users] = await Promise.all([api("GET", "/admin/overview"), api("GET", "/admin/users")]);
  const secret = h("div", { "aria-live": "polite" });
  const reveal = (u) => secret.replaceChildren(msg("wait", `Mật khẩu tạm của ${u.username}, chỉ hiện một lần. Người dùng phải đổi khi đăng nhập lần đầu.`, h("p", {}, h("span", { class: "secret" }, u.temporary_password)), h("button", { type: "button", onclick: () => adminPage() }, "Đã ghi lại")));
  const name = h("input", { maxlength: 64, autocomplete: "off" }), full = h("input", { maxlength: 200, autocomplete: "off" }), role = h("select", {}, ["RM", "REVIEWER", "SME", "ADMIN"].map((r) => h("option", { value: r }, ROLE[r])));
  const who = h("select", {}, users.filter((u) => u.role !== "ADMIN").map((u) => h("option", { value: u.id }, `${u.username} (${ROLE[u.role]})`))), ids = h("input", { placeholder: "SME0009, SME1091" });
  const load = h("input", { placeholder: "Bỏ trống để nạp toàn bộ" });
  const split = (v) => v.split(/[,;\s]+/).filter(Boolean).map((x) => x.toUpperCase());
  const assign = (remove) => async () => { await api("POST", "/admin/assignments", { user_id: Number(who.value), sme_ids: split(ids.value), remove }); await adminPage(); };
  show(h("h1", {}, "Quản trị"), facts([["Hồ sơ SME", o.smes], ["Sản phẩm", o.products], ["Tài khoản", o.users], ["Trợ lý AI", o.ai_connected ? "Đã có khóa API" : "Chưa kết nối"]]), secret,
    h("h2", {}, "Tài khoản"), table(["Tên đăng nhập", "Họ tên", "Vai trò", ">Hồ sơ phụ trách", "Tình trạng", ""], users.map((u) => tr(u.username, u.full_name, ROLE[u.role], num(u.assigned), !u.active ? "Đã khóa" : u.locked ? "Tạm khóa do nhập sai" : u.must_change_password ? "Chờ đổi mật khẩu" : "Hoạt động",
      u.id !== session.user.id && h("div", { class: "row" }, action(u.active ? "Khóa" : "Mở khóa", async () => { await api("PATCH", `/admin/users/${u.id}`, { active: !u.active }); await adminPage(); }), action("Đặt lại mật khẩu", async () => reveal(await api("PATCH", `/admin/users/${u.id}`, { reset_password: true }))))))),
    h("h3", {}, "Cấp tài khoản"), h("div", { class: "form" }, field("Tên đăng nhập", name), field("Họ tên", full), field("Vai trò", role)), action("Tạo tài khoản", async () => reveal(await api("POST", "/admin/users", { username: name.value, full_name: full.value, role: role.value })), { primary: true }),
    h("h2", {}, "Phân công hồ sơ"), h("p", { class: "muted" }, "RM và người duyệt chỉ thấy hồ sơ được phân công. Tài khoản SME gắn với đúng một hồ sơ."), h("div", { class: "form" }, field("Tài khoản", who), field("Mã hồ sơ", ids)), h("div", { class: "row" }, action("Phân công", assign(false), { primary: true, done: "Đã phân công" }), action("Bỏ phân công", assign(true), { done: "Đã bỏ phân công" })),
    h("h2", {}, "Dữ liệu giả lập của ban tổ chức"), h("p", { class: "muted" }, "Nạp danh mục sản phẩm và hồ sơ SME từ thư mục dataset. Thư mục đó chỉ được đọc."), h("div", { class: "row" }, field("Mã hồ sơ cần nạp", load), action("Nạp dữ liệu", async () => { const v = split(load.value); await api("POST", "/admin/dataset-import", { sme_ids: v.length ? v : null }); await adminPage(); }, { done: "Đã nạp dữ liệu" })));
}

export async function auditPage() {
  const rows = [], box = h("div", {});
  const more = async () => {
    const part = await api("GET", "/admin/audit" + (rows.length ? `?before=${rows.at(-1).id}` : ""));
    rows.push(...part);
    box.replaceChildren(table(["Lúc", "Người dùng", "Việc", "Đối tượng", "Chi tiết", "Mã truy vết"], rows.map((r) => tr(when(r.at), r.user || "–", r.action, r.object, h("span", { class: "small" }, Object.entries(r.detail).map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join(", ")), h("span", { class: "small muted" }, r.trace_id.slice(0, 8))))), part.length === 100 ? h("button", { type: "button", onclick: more }, "Xem thêm") : "");
  };
  show(h("h1", {}, "Nhật ký"), box);
  await more();
}
