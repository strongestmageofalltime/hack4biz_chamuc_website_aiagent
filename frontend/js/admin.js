import { action, api, card, field, h, msg, num, page, regOf, session, table, tr, when, facts, control, invalid } from "./ui.js";
import { supportStatsPage } from "./chat.js";

// REVIEWER chỉ còn để hiển thị tài khoản cũ. Tài khoản mới: RM vừa soạn vừa duyệt.
const ROLE = { ADMIN: "Quản trị", RM: "Chuyên viên khách hàng (RM)", REVIEWER: "Người duyệt (vai trò cũ)", SME: "Doanh nghiệp (SME)" };
const NEW_ROLES = ["RM", "SME", "ADMIN"];
const reload = () => window.dispatchEvent(new HashChangeEvent("hashchange"));
const split = (v) => v.split(/[,;\s]+/).filter(Boolean).map((x) => x.toUpperCase());

export async function adminPage(section, params) {
  if (section === "tai-khoan") return accountsPage();
  if (section === "dang-ky") return registrationsPage(params);
  if (section === "phan-cong") return assignPage();
  if (section === "du-lieu") return datasetPage();
  if (section === "thu-di") return outboxPage();
  if (section === "tu-van") return supportStatsPage(params);
  const [o, regs, box, users] = await Promise.all([api("GET", "/admin/overview"), api("GET", "/admin/registrations?status=PENDING"), api("GET", "/admin/outbox"), api("GET", "/admin/users")]);
  const failed = box.items.filter((m) => m.status === "FAILED").length, waiting = box.items.filter((m) => m.status === "NOT_CONFIGURED").length;
  // Việc cần làm gom mọi thứ đang chờ quản trị viên, không chỉ đăng ký
  const locked = users.filter((u) => u.active && u.locked), idleRm = users.filter((u) => u.active && u.role === "RM" && !u.assigned);
  const todo = [
    ...regs.slice(0, 5).map((r) => ["#/quan-tri/dang-ky", r.company_name, when(r.created_at), `Đăng ký chờ duyệt · Mã số thuế ${r.tax_code} · ${r.contact_name}`]),
    failed && ["#/quan-tri/thu-di", `${failed} thư gửi lỗi`, "", "Kiểm tra địa chỉ nhận hoặc cấu hình SMTP rồi gửi lại"],
    waiting && ["#/quan-tri/thu-di", `${waiting} thư chưa gửi được`, "", box.smtp ? "Đang chờ gửi lại" : "Máy chủ chưa cấu hình SMTP nên thư đang được giữ lại"],
    ...locked.map((u) => ["#/quan-tri/tai-khoan", `${u.full_name} bị tạm khóa`, "", `Tài khoản ${u.username} nhập sai mật khẩu nhiều lần`]),
    ...idleRm.map((u) => ["#/quan-tri/phan-cong", `${u.full_name} chưa được giao hồ sơ`, "", "RM đang hoạt động nhưng chưa phụ trách hồ sơ nào"]),
  ].filter(Boolean);
  page({ title: "Bảng điều khiển", sub: "Quản trị viên quản lý tài khoản, đăng ký và phân công. Quản trị viên không xem số liệu tài chính của hồ sơ." },
    h("dl", { class: "kpis" }, [["Đăng ký chờ duyệt", regs.length, "#/quan-tri/dang-ky", regs.length > 0], ["Hồ sơ doanh nghiệp", o.smes, null], ["Tài khoản", o.users, "#/quan-tri/tai-khoan"], ["Sản phẩm trong danh mục", o.products, null]]
      .map(([k, v, href, red]) => h("div", { class: "kpi" + (red ? " red" : "") }, h("dt", {}, k), h("dd", {}, href ? h("a", { href }, v) : v)))),
    h("div", { class: "grid2" },
      card(h("h2", {}, "Việc cần làm"), todo.length ? h("ul", { class: "list" }, todo.map(([href, t, w, d]) => h("li", {}, h("a", { href }, h("span", { class: "t" }, t), w && h("span", { class: "w" }, w), h("span", { class: "d" }, d)))))
        : h("p", { class: "muted" }, "Không có việc nào đang chờ: không có đăng ký mới, thư lỗi hay tài khoản bị khóa.")),
      card(h("h2", {}, "Kết nối hệ thống"), facts([["Gửi email (SMTP)", box.smtp ? "Đã cấu hình" : "Chưa cấu hình"], ["Đăng nhập Google", box.google ? "Đã cấu hình" : "Chưa cấu hình"], ["Trợ lý AI", o.ai_connected ? "Đã kết nối" : "Chưa kết nối"],
        ["Thư lỗi hoặc chưa gửi", failed + waiting]]),
        (!box.smtp || !box.google) && msg("wait", "Điền các khóa trong file .env của máy chủ (xem .env.example: SMTP_HOST, SMTP_FROM, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, PUBLIC_BASE_URL) rồi khởi động lại. Khi chưa có SMTP, thư được giữ trong Hộp thư đi."),
        h("a", { href: "#/quan-tri/thu-di" }, "Mở hộp thư đi"))));
}

async function accountsPage() {
  const users = await api("GET", "/admin/users");
  const secret = h("div", { class: "slot", "aria-live": "polite" });
  const reveal = (u) => secret.replaceChildren(card(msg("wait", `Mật khẩu tạm của ${u.username}, chỉ hiện một lần. Người dùng phải đổi khi đăng nhập lần đầu.`, h("p", {}, h("span", { class: "secret" }, u.temporary_password)), h("button", { type: "button", onclick: reload }, "Đã ghi lại"))));
  const name = h("input", { maxlength: 64, autocomplete: "off" }), full = h("input", { maxlength: 200, autocomplete: "off" }), email = h("input", { type: "email", maxlength: 254, autocomplete: "off" });
  const role = h("select", {}, NEW_ROLES.map((r) => h("option", { value: r }, ROLE[r])));
  const editor = h("div", { class: "slot" }); // chứa thẻ riêng, không gộp vào thẻ bảng
  const openEditor = (u) => {
    const f = { full_name: h("input", { maxlength: 200, value: u.full_name }), email: h("input", { type: "email", maxlength: 254, value: u.email || "" }), phone: h("input", { type: "tel", maxlength: 20, value: u.phone || "" }),
      job_title: h("input", { maxlength: 120, value: u.job_title || "" }), unit: h("input", { maxlength: 160, value: u.unit || "" }), bio: h("textarea", { maxlength: 600 }, u.bio || "") };
    const staff = u.role !== "SME";
    editor.replaceChildren(card(h("div", { class: "row between" }, h("h2", {}, `Sửa thông tin: ${u.full_name}`), h("button", { type: "button", onclick: () => editor.replaceChildren() }, "Đóng")),
      h("p", { class: "muted small" }, `Tên đăng nhập ${u.username} · ${ROLE[u.role]}. Đổi email sẽ bỏ gắn Google của tài khoản này.`),
      h("div", { class: "form" }, control("Họ và tên", f.full_name), control("Email", f.email, u.role === "SME" ? "bắt buộc" : "không bắt buộc"), control("Số điện thoại", f.phone),
        staff && control("Chức danh", f.job_title), staff && control("Đơn vị công tác", f.unit), staff && h("div", { class: "wide" }, control("Giới thiệu ngắn", f.bio))),
      action("Lưu thay đổi", async () => {
        const profile = Object.fromEntries(Object.entries(f).map(([k, el]) => [k, el.value.trim() || null]));
        profile.full_name = profile.full_name || "";
        try { await api("PATCH", `/admin/users/${u.id}`, { profile }); }
        catch (e) { const el = { BAD_EMAIL: f.email, EMAIL_TAKEN: f.email, BAD_PHONE: f.phone, BAD_USER: f.full_name }[e.code]; if (el) { invalid(el, e.message); el.focus(); } throw e; }
        reload();
      }, { primary: true, done: "Đã lưu thông tin tài khoản" })));
    editor.scrollIntoView({ block: "start" });
    f.full_name.focus();
  };
  page({ title: "Tài khoản", sub: `${users.length} tài khoản. Doanh nghiệp tự đăng ký được duyệt ở mục Đăng ký doanh nghiệp.` },
    secret, editor, table(["Tên đăng nhập", "Họ tên", "Email", "Vai trò", ">Hồ sơ", "Tình trạng", ""], users.map((u) => tr(u.username, h("div", {}, h("b", {}, u.full_name), u.job_title && h("div", { class: "small muted" }, u.job_title)), u.email || h("span", { class: "muted" }, "–"), ROLE[u.role], num(u.assigned),
      !u.active ? h("span", { class: "state bad" }, "Đã khóa") : u.locked ? h("span", { class: "state wait" }, "Tạm khóa do nhập sai") : u.must_change_password ? h("span", { class: "state wait" }, "Chờ đổi mật khẩu") : h("span", { class: "state ok" }, "Hoạt động"),
      h("div", { class: "row" }, h("button", { type: "button", onclick: () => openEditor(u) }, "Sửa"), u.id !== session.user.id && [action(u.active ? "Khóa" : "Mở khóa", async () => { await api("PATCH", `/admin/users/${u.id}`, { active: !u.active }); reload(); }, { danger: u.active, ask: u.active ? `Khóa tài khoản ${u.username}? Người dùng bị đăng xuất ngay và không đăng nhập được.` : `Mở khóa tài khoản ${u.username}?` }), action("Đặt lại mật khẩu", async () => reveal(await api("PATCH", `/admin/users/${u.id}`, { reset_password: true })), { ask: `Đặt lại mật khẩu cho ${u.username}? Mật khẩu cũ hết hiệu lực ngay, người dùng phải đổi mật khẩu khi đăng nhập.` })])))),
    h("h2", {}, "Cấp tài khoản mới"), h("p", { class: "muted" }, "RM vừa soạn vừa duyệt bản tư vấn. Tài khoản doanh nghiệp nên để doanh nghiệp tự đăng ký."),
    h("div", { class: "form" }, field("Tên đăng nhập", name), field("Họ tên", full), field("Email", email, "không bắt buộc"), field("Vai trò", role)),
    action("Tạo tài khoản", async () => reveal(await api("POST", "/admin/users", { username: name.value, full_name: full.value, role: role.value, email: email.value.trim() || null })), { primary: true }));
}

async function registrationsPage(params) {
  const status = params.get("trang-thai") || "PENDING";
  const [regs, users] = await Promise.all([api("GET", "/admin/registrations" + (status === "ALL" ? "" : `?status=${status}`)), api("GET", "/admin/users")]);
  const rms = users.filter((u) => u.role === "RM" && u.active);
  const seg = h("div", { class: "seg" }, [["PENDING", "Chờ duyệt"], ["APPROVED", "Đã duyệt"], ["REJECTED", "Đã từ chối"], ["ALL", "Tất cả"]].map(([k, t]) => h("a", { href: `#/quan-tri/dang-ky?trang-thai=${k}`, "aria-current": k === status ? "page" : null }, t)));
  const one = (r) => {
    const info = facts([["Mã số thuế", r.tax_code], ["Loại hình", r.legal_form], ["Người liên hệ", r.contact_name], ["Email", r.email], ["Điện thoại", r.phone], ["Tên đăng nhập", r.username], ["Gửi lúc", when(r.created_at)], ["Chính sách đã đồng ý", r.policy_version]]);
    if (r.status !== "PENDING") return card(h("div", { class: "row between" }, h("h2", {}, r.company_name), regOf(r.status)), info, r.address && h("p", {}, "Địa chỉ: ", r.address),
      r.sme_id && h("p", {}, "Hồ sơ: ", r.sme_id), r.reason && msg("", "Lý do: " + r.reason), r.decided_at && h("p", { class: "small muted" }, "Xử lý lúc " + when(r.decided_at)));
    const mode = h("select", {}, h("option", { value: "new" }, "Tạo hồ sơ mới cho doanh nghiệp"), h("option", { value: "link", selected: !!r.matching_sme }, "Gắn vào hồ sơ đã có"));
    const sme = h("input", { maxlength: 32, value: r.matching_sme || "", placeholder: "vd: KH00012" }), scope = h("select", {}, h("option", { value: "chi_vpbank" }, "Chỉ sản phẩm của ngân hàng"), h("option", { value: "thi_truong" }, "Toàn thị trường"));
    const picks = rms.map((u) => ({ u, box: h("input", { type: "checkbox" }) })), reason = h("textarea", { maxlength: 1000, placeholder: "vd: Mã số thuế không khớp với tên doanh nghiệp trên cổng thông tin thuế" });
    const smeRow = h("div", { hidden: mode.value !== "link" }, control("Mã hồ sơ đã có", sme));
    mode.addEventListener("change", () => { smeRow.hidden = mode.value !== "link"; });
    return card(h("div", { class: "row between" }, h("h2", {}, r.company_name), regOf(r.status)), info, h("p", {}, "Địa chỉ: ", r.address),
      r.matching_sme && msg("wait", `Đã có hồ sơ ${r.matching_sme} cùng mã số thuế. Nên gắn vào hồ sơ đó thay vì tạo mới.`),
      h("h3", {}, "Duyệt và phân công"), h("div", { class: "form" }, field("Hồ sơ", mode), smeRow, field("Phạm vi tư vấn (hồ sơ mới)", scope)),
      h("fieldset", {}, h("legend", { class: "small" }, "RM phụ trách (nên chọn hai người để duyệt chéo)"), rms.length ? picks.map(({ u, box }) => h("label", { class: "check" }, box, `${u.full_name} (${u.username})`)) : msg("wait", "Chưa có RM nào đang hoạt động.")),
      h("div", { class: "row" }, action("Duyệt đăng ký", async () => {
        if (mode.value === "link" && !sme.value.trim()) { invalid(sme, "Nhập mã hồ sơ cần gắn"); sme.focus(); throw new Error("Chưa nhập mã hồ sơ"); }
        await api("POST", `/admin/registrations/${r.id}/approve`, { sme_id: mode.value === "link" ? sme.value.trim().toUpperCase() : null, scope: scope.value, rm_ids: picks.filter((p) => p.box.checked).map((p) => p.u.id) });
        reload();
      }, { primary: true, done: "Đã duyệt. Doanh nghiệp nhận thông báo và email.", ask: () => (mode.value !== "link" || sme.value.trim()) && (picks.some((p) => p.box.checked) ? "Duyệt đăng ký, mở tài khoản cho doanh nghiệp và phân công các RM đã chọn?" : "Duyệt đăng ký khi chưa chọn RM phụ trách? Hồ sơ sẽ chưa có ai xử lý.") })),
      h("h3", {}, "Từ chối"), control("Lý do gửi doanh nghiệp", reason), h("div", { class: "row" }, action("Từ chối đăng ký", async () => {
        if (reason.value.trim().length < 10) { invalid(reason, "Ghi lý do từ 10 ký tự"); reason.focus(); throw new Error("Cần ghi lý do"); }
        await api("POST", `/admin/registrations/${r.id}/reject`, { reason: reason.value.trim() });
        reload();
      }, { danger: true, done: "Đã từ chối và gửi email cho doanh nghiệp", ask: () => reason.value.trim().length >= 10 && "Từ chối đăng ký này và gửi lý do qua email cho doanh nghiệp?" })));
  };
  page({ title: "Đăng ký doanh nghiệp", sub: "Kiểm tra thông tin, mở hoặc gắn hồ sơ, phân công RM. Trước khi duyệt, doanh nghiệp chưa đăng nhập được.", side: seg },
    regs.length ? regs.map(one) : card(h("p", { class: "muted" }, status === "PENDING" ? "Không có đăng ký nào đang chờ duyệt." : "Không có đăng ký nào.")));
}

async function assignPage() {
  const users = await api("GET", "/admin/users");
  const who = h("select", {}, users.filter((u) => u.role !== "ADMIN" && u.active).map((u) => h("option", { value: u.id }, `${u.full_name} · ${u.username} (${ROLE[u.role]})`))), ids = h("input", { placeholder: "SME0009, KH00001" });
  const assign = (remove) => async () => { await api("POST", "/admin/assignments", { user_id: Number(who.value), sme_ids: split(ids.value), remove }); reload(); };
  const rms = users.filter((u) => u.role === "RM");
  page({ title: "Phân công hồ sơ", sub: "RM chỉ thấy hồ sơ được phân công. Tài khoản doanh nghiệp gắn với đúng một hồ sơ." },
    h("p", { class: "muted" }, "Muốn duyệt chéo, phân công ít nhất hai RM cho cùng một hồ sơ: RM soạn không tự duyệt bản của mình, trừ khi máy chủ bật ALLOW_SELF_REVIEW."),
    rms.length < 2 && msg("wait", "Hiện chỉ có một RM. Hãy cấp thêm một RM để có người duyệt chéo."),
    h("div", { class: "form" }, field("Tài khoản", who), field("Mã hồ sơ", ids, "nhiều mã cách nhau bằng dấu phẩy")),
    h("div", { class: "row" }, action("Phân công", assign(false), { primary: true, done: "Đã phân công" }), action("Bỏ phân công", assign(true), { done: "Đã bỏ phân công" })),
    h("h2", {}, "Số hồ sơ theo tài khoản"), table(["Tài khoản", "Vai trò", ">Hồ sơ phụ trách"], users.filter((u) => u.role !== "ADMIN").map((u) => tr(`${u.full_name} (${u.username})`, ROLE[u.role], num(u.assigned)))));
}

async function datasetPage() {
  const o = await api("GET", "/admin/overview"), load = h("input", { placeholder: "Bỏ trống để nạp toàn bộ" });
  page({ title: "Dữ liệu ban tổ chức", sub: "Nạp danh mục sản phẩm và hồ sơ giả lập từ thư mục dataset. Thư mục đó chỉ được đọc." },
    facts([["Hồ sơ doanh nghiệp", o.smes], ["Sản phẩm trong danh mục", o.products]]),
    h("div", { class: "row" }, field("Mã hồ sơ cần nạp", load), action("Nạp dữ liệu", async () => { const v = split(load.value); await api("POST", "/admin/dataset-import", { sme_ids: v.length ? v : null }); reload(); }, { primary: true, done: "Đã nạp dữ liệu" })));
}

const MAIL_STATE = { SENT: ["Đã gửi", "ok"], QUEUED: ["Đang chờ gửi", "wait"], FAILED: ["Gửi lỗi", "bad"], NOT_CONFIGURED: ["Chưa cấu hình SMTP", "wait"] };
const MAIL_KIND = { REGISTRATION: "Đăng ký", PASSWORD_RESET: "Đặt lại mật khẩu", MESSAGE: "Trao đổi", UPLOAD: "Dữ liệu", ADVICE: "Bản tư vấn", ASSIGNED: "Phân công" };
async function outboxPage() {
  const box = await api("GET", "/admin/outbox");
  page({ title: "Hộp thư đi", sub: "Mọi email hệ thống gửi đi. Thư đặt lại mật khẩu được ẩn nội dung.",
    side: action("Gửi lại thư chưa gửi", async () => { const r = await api("POST", "/admin/outbox/retry", {}); reload(); return r; }, { done: "Đã thử gửi lại" }) },
    !box.smtp && msg("wait", "Máy chủ chưa cấu hình SMTP nên thư chưa được gửi ra ngoài. Điền SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM trong .env, khởi động lại, rồi bấm Gửi lại thư chưa gửi."),
    card(box.items.length ? box.items.map((m) => h("details", {}, h("summary", {}, `${when(m.created_at)} · ${m.to} · ${m.subject} `, h("span", { class: "state " + (MAIL_STATE[m.status] || ["", ""])[1] }, (MAIL_STATE[m.status] || [m.status])[0])),
      facts([["Loại", MAIL_KIND[m.kind] || m.kind], ["Số lần gửi", m.attempts], ["Gửi lúc", when(m.sent_at)], m.error && ["Lỗi", m.error]]), h("div", { class: "pre answer" }, m.body)))
      : h("p", { class: "muted" }, "Chưa có thư nào.")));
}

// Tên việc và nhãn chi tiết hiển thị trong nhật ký. Mã gốc vẫn được giữ trong cơ sở dữ liệu.
const AUDIT_ACTION = {
  LOGIN: "Đăng nhập", LOGIN_FAILED: "Đăng nhập không thành công", LOGOUT: "Đăng xuất", PASSWORD_CHANGED: "Đổi mật khẩu", PASSWORD_RESET: "Đặt lại mật khẩu",
  USER_CREATED: "Cấp tài khoản", USER_ENABLED: "Mở khóa tài khoản", USER_DISABLED: "Khóa tài khoản", ASSIGNED: "Phân công hồ sơ", UNASSIGNED: "Bỏ phân công hồ sơ",
  SME_CREATED: "Tạo hồ sơ", DATASET_IMPORTED: "Nạp dữ liệu ban tổ chức", IMPORT_ACCEPTED: "Nhập Excel thành công", IMPORT_REJECTED: "Nhập Excel bị từ chối",
  CONSENT_RECORDED: "Ghi nhận đồng ý dữ liệu", CONSENT_WITHDRAWN: "Ghi nhận rút đồng ý", ASSESSED: "Đánh giá nhu cầu vốn", AI_ASKED: "Hỏi trợ lý AI",
  REGISTRATION_SUBMITTED: "Doanh nghiệp đăng ký", REGISTRATION_APPROVED: "Duyệt đăng ký", REGISTRATION_REJECTED: "Từ chối đăng ký", PASSWORD_RESET_REQUESTED: "Yêu cầu đặt lại mật khẩu",
  PASSWORD_RESET_DONE: "Đặt lại mật khẩu qua email", GOOGLE_LINKED: "Gắn Google", GOOGLE_UNLINKED: "Bỏ gắn Google", PROFILE_UPDATED: "Cập nhật thông tin cá nhân", USER_PROFILE_EDITED: "Quản trị viên sửa thông tin tài khoản", COMPANY_UPDATED: "Cập nhật hồ sơ doanh nghiệp",
  UPLOAD_SUBMITTED: "Doanh nghiệp gửi dữ liệu", UPLOAD_ACCEPTED: "Chấp nhận dữ liệu doanh nghiệp gửi", UPLOAD_REJECTED: "Từ chối dữ liệu doanh nghiệp gửi", MESSAGE_SENT: "Gửi trao đổi", OUTBOX_RETRY: "Gửi lại email",
  ADVICE_CREATED: "Soạn bản tư vấn", ADVICE_EDITED: "Sửa bản tư vấn", ADVICE_SUBMITTED: "Gửi duyệt", ADVICE_REVIEWED: "Ghi quyết định duyệt", ADVICE_PUBLISHED: "Công bố cho khách hàng", ADVICE_WITHDRAWN: "Rút bản tư vấn",
};
const AUDIT_OBJECT = { registration: "Đăng ký", upload: "File gửi", outbox: "Hộp thư", user: "Tài khoản", sme: "Hồ sơ", consent: "Đồng ý", import: "Lần nhập", assessment: "Lần đánh giá", advice: "Bản tư vấn", dataset: "Dữ liệu" };
const AUDIT_KEY = { fields: "Trường đã đổi", sme: "Hồ sơ", smes: "Hồ sơ", snapshot: "Bộ số liệu", verdict: "Kết luận", version: "Bản số", assessment: "Lần đánh giá", revision: "Lần sửa", decision: "Quyết định", self_review: "Tự duyệt",
  reason: "Lý do", role: "Vai trò", locked: "Đã khóa tạm", errors: "Số lỗi", status: "Kết quả", tools: "Công cụ đã gọi", products: "Sản phẩm", missing: "Không tìm thấy", tax_code: "Mã số thuế", rms: "RM", found: "Có tài khoản", google: "Google", topic: "Chủ đề", sent: "Đã gửi", failed: "Lỗi", not_configured: "Chưa cấu hình" };
const AUDIT_VALUE = { fields: { full_name: "họ tên", email: "email", phone: "điện thoại", job_title: "chức danh", unit: "đơn vị", bio: "giới thiệu" }, decision: { approve: "Duyệt nội dung", request_changes: "Yêu cầu soạn lại", reject: "Từ chối" }, role: { ADMIN: "Quản trị viên", RM: "RM", REVIEWER: "Người duyệt", SME: "Doanh nghiệp" },
  verdict: { no_gap: "Không cần vốn", buffer_only: "Chỉ thiếu tiền dự phòng", non_credit: "Xử lý không cần vay", borrow: "Nên vay", borrow_with_conditions: "Nên vay, kèm điều kiện", do_not_borrow: "Không nên vay", insufficient_data: "Chưa đủ dữ liệu" },
  status: { ok: "Đã trả lời", rejected: "Câu trả lời bị chặn vì sai số liệu", WAITING: "Chờ RM", INVALID: "Sai mẫu" }, topic: { CHUNG: "Chung", TU_VAN: "Bản tư vấn", DU_LIEU: "Dữ liệu" } };
const auditValue = (k, v) => (typeof v === "boolean" ? (v ? "có" : "không") : Array.isArray(v) ? (v.length ? v.map((x) => auditValue(k, x)).join(", ") : "không có") : AUDIT_VALUE[k]?.[v] ?? String(v));
const auditDetail = (d) => Object.entries(d || {}).map(([k, v]) => `${AUDIT_KEY[k] || k}: ${auditValue(k, v)}`).join(" · ");
const auditObject = (o) => { const [kind, id] = String(o).split(":"); return AUDIT_OBJECT[kind] ? `${AUDIT_OBJECT[kind]} ${id ?? ""}`.trim() : o; };

export async function auditPage() {
  // Lọc phía máy chủ và tải từng trang 50 dòng để bảng không dài hàng nghìn dòng
  const rows = [], box = h("div", {}), PAGE = 50;
  const who = h("input", { maxlength: 64, placeholder: "vd: anh.le" });
  const what = h("select", {}, h("option", { value: "" }, "Tất cả"), Object.entries(AUDIT_ACTION).sort((a, b) => a[1].localeCompare(b[1], "vi")).map(([k, t]) => h("option", { value: k }, t)));
  const kind = h("select", {}, h("option", { value: "" }, "Tất cả"), Object.entries(AUDIT_OBJECT).map(([k, t]) => h("option", { value: k }, t)));
  const query = () => { const q = new URLSearchParams({ limit: PAGE }); if (who.value.trim()) q.set("user", who.value.trim()); if (what.value) q.set("action", what.value); if (kind.value) q.set("object_type", kind.value); if (rows.length) q.set("before", rows.at(-1).id); return q; };
  const more = async () => {
    const part = await api("GET", "/admin/audit?" + query());
    rows.push(...part);
    box.replaceChildren(table(["Lúc", "Người dùng", "Việc", "Đối tượng", "Chi tiết", "Mã truy vết"], rows.map((r) => tr(when(r.at), r.user || "–", h("span", { title: r.action }, AUDIT_ACTION[r.action] || r.action), auditObject(r.object), h("span", { class: "small" }, auditDetail(r.detail)), h("span", { class: "small muted" }, r.trace_id.slice(0, 8)))), { empty: "Không có thao tác nào khớp bộ lọc." }),
      h("p", { class: "small muted" }, `Đang hiện ${rows.length} dòng`), part.length === PAGE ? action("Xem thêm", more) : null);
  };
  const apply = async () => { rows.length = 0; await more(); };
  page({ title: "Nhật ký thao tác", sub: "Mọi đăng nhập, phân công, đánh giá, duyệt và công bố đều được ghi lại kèm mã truy vết.", crumbs: [["#/quan-tri", "Quản trị"], [null, "Nhật ký"]] },
    card(h("div", { class: "form" }, field("Người dùng", who), field("Việc", what), field("Đối tượng", kind)), h("div", { class: "row" }, action("Lọc", apply, { primary: true }), h("button", { type: "button", onclick: () => { who.value = what.value = kind.value = ""; apply(); } }, "Bỏ lọc"))),
    card(box));
  await more();
}
