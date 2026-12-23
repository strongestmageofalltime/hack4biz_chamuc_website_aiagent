// Cổng doanh nghiệp, trao đổi, thông báo, tài khoản cá nhân và màn hình RM kiểm dữ liệu doanh nghiệp gửi.
import { action, api, card, consentOf, control, day, facts, filePick, h, invalid, kb, msg, notify, page, reportTable, session, table, TOPIC, tr, uploadOf, when } from "./ui.js";
import { counts, ROLE_NAME } from "./shell.js";
import { policyBox } from "./public.js";
import { avatar } from "./brand.js";

const reload = () => window.dispatchEvent(new HashChangeEvent("hashchange"));

// --- Tài khoản của tôi (mọi vai trò) ---
export async function accountPage(section) {
  const u = session.user, opt = await api("GET", "/auth/options");
  const name = h("input", { maxlength: 200, autocomplete: "name", value: u.full_name }), email = h("input", { type: "email", maxlength: 254, autocomplete: "email", value: u.email || "" });
  const phone = h("input", { type: "tel", maxlength: 20, autocomplete: "tel", value: u.phone || "" });
  const staff = u.role !== "SME";
  const title = h("input", { maxlength: 120, value: u.job_title || "", placeholder: "vd: Chuyên viên khách hàng doanh nghiệp" }), unit = h("input", { maxlength: 160, value: u.unit || "", placeholder: "vd: Chi nhánh Hoàn Kiếm" });
  const bio = h("textarea", { maxlength: 600, placeholder: "Lĩnh vực phụ trách, giờ làm việc, cách liên hệ nhanh nhất" }, u.bio || "");
  const cur = h("input", { type: "password", autocomplete: "current-password", maxlength: 128 }), n1 = h("input", { type: "password", autocomplete: "new-password", maxlength: 128 }), n2 = h("input", { type: "password", autocomplete: "new-password", maxlength: 128 });
  const save = action("Lưu thông tin", async () => {
    if (name.value.trim().length < 2) { invalid(name, "Họ tên cần từ 2 ký tự"); name.focus(); throw new Error("Kiểm tra lại các ô được đánh dấu"); }
    const body = { full_name: name.value.trim(), email: email.value.trim() || null, phone: phone.value.trim() || null };
    if (staff) Object.assign(body, { job_title: title.value.trim() || null, unit: unit.value.trim() || null, bio: bio.value.trim() || null });
    try { session.user = { ...session.user, ...(await api("PATCH", "/me", body)) }; }
    catch (e) { const el = { BAD_EMAIL: email, EMAIL_TAKEN: email, BAD_PHONE: phone, BAD_USER: name }[e.code]; if (el) { invalid(el, e.message); el.focus(); } throw e; }
    reload();
  }, { primary: true, done: "Đã lưu thông tin tài khoản" });
  const change = action("Đổi mật khẩu", async () => {
    if (n1.value.length < 12) { invalid(n1, "Mật khẩu từ 12 đến 128 ký tự"); throw new Error("Mật khẩu mới chưa đạt yêu cầu"); }
    if (n1.value !== n2.value) { invalid(n2, "Hai lần nhập không giống nhau"); throw new Error("Hai lần nhập mật khẩu mới không giống nhau"); }
    try { await api("POST", "/auth/change-password", { current: cur.value, new: n1.value }); }
    catch (e) { if (e.code === "WRONG_PASSWORD") invalid(cur, e.message); if (e.code === "WEAK_PASSWORD") invalid(n1, e.message); throw e; }
    cur.value = n1.value = n2.value = "";
  }, { done: "Đã đổi mật khẩu. Các phiên đăng nhập khác đã bị đăng xuất" });
  const google = opt.google
    ? (u.google_linked ? [msg("ok", "Tài khoản đã gắn với Google. Bạn có thể bấm Đăng nhập bằng Google ở trang đăng nhập."),
      action("Bỏ gắn Google", async () => { await api("POST", "/me/google/unlink"); session.user.google_linked = false; reload(); }, { ask: "Bỏ gắn tài khoản Google? Sau đó chỉ đăng nhập được bằng mật khẩu.", danger: true, done: "Đã bỏ gắn Google" })]
      : msg("", "Đăng nhập Google tự gắn với tài khoản này khi email Google trùng email ở trên và đã được Google xác minh."))
    : msg("", "Đăng nhập Google chưa được bật trên máy chủ này.");
  const security = section === "bao-mat" || u.must_change_password;
  const nav = h("div", { class: "seg subnav", role: "navigation", "aria-label": "Phần tài khoản" },
    [["#/tai-khoan", "Thông tin cá nhân", !security], ["#/tai-khoan/bao-mat", "Mật khẩu và đăng nhập", security]].map(([href, t, on]) => h("a", { href, "aria-current": on ? "page" : null }, t)));
  if (security) return page({ title: "Tài khoản của tôi", sub: ROLE_NAME[u.role] }, nav,
    u.must_change_password && msg("wait", "Đổi mật khẩu tạm trước khi dùng hệ thống."),
    h("h2", {}, "Đổi mật khẩu"), h("div", { class: "form" }, control("Mật khẩu hiện tại", cur), control("Mật khẩu mới", n1, "từ 12 ký tự"), control("Nhập lại mật khẩu mới", n2)), change,
    h("h2", {}, "Đăng nhập bằng Google"), google);
  page({ title: "Tài khoản của tôi", sub: ROLE_NAME[u.role] }, nav,
    h("div", { class: "profile-head" }, avatar(u.full_name, { size: "xl" }), h("div", {}, h("b", {}, u.full_name), h("span", {}, [u.job_title, u.unit].filter(Boolean).join(" · ") || ROLE_NAME[u.role]),
      h("span", { class: "small muted" }, `Tên đăng nhập ${u.username}${u.email ? " · " + u.email : ""}`))),
    h("h2", {}, "Thông tin cá nhân"), h("div", { class: "form" }, control("Họ và tên", name), control("Số điện thoại", phone),
      h("div", { class: "wide" }, control("Email", email, u.role === "SME" ? "bắt buộc, dùng để nhận thông báo và đặt lại mật khẩu" : "dùng để nhận thông báo và đặt lại mật khẩu"))),
    staff && [h("h2", {}, "Thông tin hiển thị với khách hàng"), h("p", { class: "muted" }, "Doanh nghiệp được phân công thấy họ tên, chức danh, đơn vị, giới thiệu, email và số điện thoại ở trên."),
      h("div", { class: "form" }, control("Chức danh", title), control("Đơn vị công tác", unit), h("div", { class: "wide" }, control("Giới thiệu ngắn", bio, "tối đa 600 ký tự")))], save);
}

// --- Thông báo ---
export async function notificationsPage() {
  const r = await api("GET", "/notifications?limit=100");
  const open = async (n) => { if (!n.read) { try { await api("POST", "/notifications/read", { ids: [n.id] }); } catch { /* vẫn mở */ } } location.hash = n.link || "#/thong-bao"; };
  page({ title: "Thông báo", sub: r.unread ? `${r.unread} thông báo chưa đọc` : "Đã đọc hết",
    side: r.unread ? action("Đánh dấu đã đọc hết", async () => { await api("POST", "/notifications/read", {}); reload(); }) : null },
    card(r.items.length ? h("ul", { class: "list" }, r.items.map((n) => h("li", { class: n.read ? "" : "unread" },
      h("a", { href: n.link || "#/thong-bao", onclick: (e) => { e.preventDefault(); open(n); } }, h("span", { class: "t" }, n.title), h("span", { class: "w" }, when(n.created_at)), n.body && h("span", { class: "d" }, n.body)))))
      : h("p", { class: "muted" }, "Chưa có thông báo nào. Hệ thống báo ở đây và qua email khi có phản hồi, khi dữ liệu được xử lý hoặc khi có bản tư vấn mới.")));
}

// --- Trao đổi ---
function threadView(t, compose) {
  const me = session.user.id;
  const list = h("div", { class: "thread", role: "log", "aria-label": "Nội dung trao đổi" },
    t.items.length ? t.items.map((m) => h("div", { class: "bubble" + (m.author_id === me ? " mine" : "") },
      h("div", { class: "meta" }, h("b", {}, m.author_id === me ? "Bạn" : m.author), h("span", {}, m.author_role === "SME" ? "Doanh nghiệp" : "Chuyên viên ngân hàng"), h("span", {}, when(m.created_at)), h("span", { class: "tag" }, TOPIC[m.topic])),
      h("p", {}, m.body))) : h("p", { class: "muted" }, "Chưa có trao đổi nào. Gửi câu hỏi đầu tiên ở khung bên dưới."));
  setTimeout(() => { list.scrollTop = list.scrollHeight; }, 0);
  return [list, compose];
}

function composer(smeId, topic0) {
  const topic = h("select", {}, Object.entries(TOPIC).map(([k, v]) => h("option", { value: k, selected: k === topic0 }, v)));
  const text = h("textarea", { maxlength: 4000, placeholder: "Nhập câu hỏi hoặc phản hồi" });
  return h("div", { class: "composer" }, h("div", { class: "form" }, control("Chủ đề", topic), h("div", { class: "wide" }, control("Nội dung", text))),
    h("div", { class: "row" }, action("Gửi", async () => {
      if (text.value.trim().length < 2) { invalid(text, "Nhập nội dung trước khi gửi"); text.focus(); throw new Error("Nội dung trao đổi không được để trống"); }
      await api("POST", `/smes/${encodeURIComponent(smeId)}/messages`, { body: text.value.trim(), topic: topic.value });
      reload();
    }, { primary: true, done: "Đã gửi. Bên kia sẽ nhận thông báo và email." })));
}

export async function smeMessagesPage(params) {
  const c = await api("GET", "/my/company"), t = await api("GET", `/smes/${encodeURIComponent(c.id)}/messages`);
  counts.messages = 0;
  page({ title: "Trao đổi với ngân hàng", sub: t.staff.length ? "Chuyên viên phụ trách: " + t.staff.map((s) => s.full_name).join(", ") : "Hồ sơ chưa có chuyên viên phụ trách",
    side: t.staff.length ? h("a", { class: "button", href: "#/sme/chuyen-vien" }, "Thông tin chuyên viên") : null },
    card(!t.staff.length && msg("wait", "Hồ sơ chưa được phân công chuyên viên. Tin nhắn vẫn được lưu và chuyên viên sẽ thấy khi được phân công."),
      threadView(t, composer(c.id, params.get("chu-de") || "CHUNG"))));
}

export async function conversationsPage(smeId) {
  if (smeId) {
    const t = await api("GET", `/smes/${encodeURIComponent(smeId)}/messages`);
    page({ title: t.sme_name, sub: `${t.sme_id} · Trao đổi với doanh nghiệp`, crumbs: [["#/trao-doi", "Trao đổi"], [null, t.sme_id]],
      side: h("a", { class: "button", href: `#/ho-so/${encodeURIComponent(t.sme_id)}/du-lieu` }, "Mở hồ sơ") }, card(threadView(t, composer(t.sme_id, "CHUNG"))));
    return;
  }
  const list = await api("GET", "/conversations");
  page({ title: "Trao đổi với khách hàng", sub: "Câu hỏi và phản hồi của doanh nghiệp thuộc hồ sơ bạn được phân công." },
    card(list.length ? h("ul", { class: "list" }, list.map((c) => h("li", { class: c.unread ? "unread" : "" },
      h("a", { href: `#/trao-doi/${encodeURIComponent(c.sme_id)}` }, h("span", { class: "t" }, `${c.sme_name} (${c.sme_id})`, c.unread ? ` · ${c.unread} tin mới` : ""), h("span", { class: "w" }, when(c.last.created_at)),
        h("span", { class: "d" }, `${c.last.author}: ${c.last.body.length > 160 ? c.last.body.slice(0, 157) + "…" : c.last.body}`)))))
      : h("p", { class: "muted" }, "Chưa có trao đổi nào. Bạn có thể nhắn cho doanh nghiệp từ trang này khi mở một hồ sơ: vào Hồ sơ khách hàng, chọn hồ sơ, bấm Nhắn doanh nghiệp.")));
}

// --- Cổng doanh nghiệp ---
const CONSENT_TEXT = { none: "Ngân hàng chưa ghi nhận văn bản đồng ý dùng dữ liệu của doanh nghiệp.", valid: "Văn bản đồng ý còn hiệu lực.", expired: "Văn bản đồng ý đã hết hạn. Liên hệ chuyên viên để gia hạn.", withdrawn: "Doanh nghiệp đã rút đồng ý." };

export async function smeHome() {
  const [c, adv, ups, notes] = await Promise.all([api("GET", "/my/company"), api("GET", "/my/advice"), api("GET", "/my/uploads"), api("GET", "/notifications?limit=5")]);
  const last = ups[0], profileDone = !!(c.contact_email && c.contact_phone && c.address);
  const consentOk = c.consent.state === "valid", hasData = !!c.snapshot, hasAdvice = !!adv.advice;
  const stepState = (done, now) => (done ? ["ok", "Xong"] : now ? ["wait", "Cần làm"] : ["", "Chưa tới"]);
  const flow = [
    ["Hồ sơ doanh nghiệp", "Bổ sung địa chỉ và thông tin người liên hệ để chuyên viên liên lạc.", profileDone, !profileDone, "#/sme/ho-so", "Cập nhật hồ sơ"],
    ["Văn bản đồng ý dùng dữ liệu", "Chuyên viên ngân hàng ghi nhận văn bản đồng ý có chữ ký của doanh nghiệp.", consentOk, !consentOk, "#/sme/trao-doi?chu-de=DU_LIEU", "Nhắn chuyên viên"],
    ["Gửi dữ liệu dòng tiền", c.accepts_uploads ? "Gửi file Excel theo mẫu. Hệ thống kiểm mẫu ngay khi nhận." : "Hồ sơ dùng dữ liệu giả lập của ban tổ chức, không cần gửi file.", hasData || !c.accepts_uploads, c.accepts_uploads && !hasData, "#/sme/du-lieu", "Gửi dữ liệu"],
    ["Chuyên viên phân tích và duyệt", "RM dự báo dòng tiền, soạn bản tư vấn, một RM khác duyệt.", hasAdvice, hasData && !hasAdvice, null, null],
    ["Nhận bản tư vấn", "Đọc kết quả và hỏi lại chuyên viên nếu cần.", hasAdvice, false, "#/sme/tu-van", "Xem kết quả"],
  ];
  page({ title: c.name, sub: `Mã hồ sơ ${c.id}${c.tax_code ? " · Mã số thuế " + c.tax_code : ""}` },
    h("dl", { class: "kpis" },
      h("div", { class: "kpi" }, h("dt", {}, "Đồng ý dùng dữ liệu"), h("dd", {}, consentOf(c.consent.state)), h("small", {}, c.consent.expires_on ? "Hết hạn " + day(c.consent.expires_on) : "")),
      h("div", { class: "kpi" }, h("dt", {}, "Bộ số liệu đang dùng"), h("dd", {}, c.snapshot ? `Phiên bản ${c.snapshot.version}` : "Chưa có"), h("small", {}, c.snapshot ? when(c.snapshot.created_at) : "")),
      h("div", { class: "kpi" }, h("dt", {}, "File gửi gần nhất"), h("dd", {}, last ? uploadOf(last.status) : "Chưa gửi"), h("small", {}, last ? when(last.created_at) : "")),
      h("div", { class: "kpi" }, h("dt", {}, "Bản tư vấn"), h("dd", {}, hasAdvice ? h("a", { href: "#/sme/tu-van" }, `Bản số ${adv.advice.version}`) : "Chưa có"), h("small", {}, hasAdvice ? "Công bố " + when(adv.advice.published_at) : ""))),
    h("div", { class: "grid2" },
      card(h("h2", {}, "Tiến trình"), h("ol", { class: "flow" }, flow.map(([t, d, done, now, href, label], i) => {
        const [tone, text] = stepState(done, now);
        return h("li", { class: now ? "now" : "" }, h("span", { class: "k" }, i + 1), h("div", {}, h("b", {}, t), h("p", {}, d), now && href && h("a", { href }, label)), h("span", { class: "state " + tone }, text));
      }))),
      card(h("h2", {}, "Thông báo mới"), notes.items.length ? h("ul", { class: "list" }, notes.items.map((n) => h("li", { class: n.read ? "" : "unread" }, h("a", { href: n.link || "#/thong-bao" }, h("span", { class: "t" }, n.title), h("span", { class: "w" }, when(n.created_at))))))
        : h("p", { class: "muted" }, "Chưa có thông báo."), h("p", {}, h("a", { href: "#/thong-bao" }, "Xem tất cả thông báo")),
        h("h3", {}, "Chuyên viên phụ trách"), c.staff.length ? h("ul", { class: "mini-people" }, c.staff.map((s) => h("li", {}, avatar(s.full_name, { size: "md" }), h("span", {}, h("b", {}, s.full_name), s.job_title || "Chuyên viên khách hàng"))))
          : h("p", { class: "muted" }, "Chưa phân công."), c.staff.length ? h("p", {}, h("a", { href: "#/sme/chuyen-vien" }, "Xem thông tin liên hệ")) : null)));
}

export function staffCard(s) {
  return h("article", { class: "person" }, avatar(s.full_name, { size: "xl" }),
    h("div", { class: "body" }, h("h3", {}, s.full_name), h("p", { class: "role" }, [s.job_title || "Chuyên viên khách hàng", s.unit].filter(Boolean).join(" · ")),
      s.bio && h("p", {}, s.bio),
      h("dl", { class: "contact" }, s.email && [h("dt", {}, "Email"), h("dd", {}, h("a", { href: "mailto:" + s.email }, s.email))], s.phone && [h("dt", {}, "Điện thoại"), h("dd", {}, h("a", { href: "tel:" + s.phone }, s.phone))]),
      h("a", { class: "button", href: "#/sme/trao-doi" }, "Nhắn tin")));
}

export async function smeStaffPage() {
  const c = await api("GET", "/my/company");
  page({ title: "Chuyên viên phụ trách", sub: c.staff.length ? `${c.staff.length} chuyên viên phụ trách hồ sơ ${c.id}` : `Hồ sơ ${c.id}` },
    c.staff.length ? h("div", { class: "people" }, c.staff.map(staffCard))
      : card(msg("wait", "Hồ sơ chưa được phân công chuyên viên. Ngân hàng sẽ phân công sau khi duyệt hồ sơ; bạn vẫn có thể gửi câu hỏi ở mục Trao đổi.")),
    h("p", { class: "muted small" }, "Hai chuyên viên cùng phụ trách để một người soạn, một người duyệt bản tư vấn. Câu hỏi gửi ở mục Trao đổi đến được cả hai."));
}

export async function smeProfilePage() {
  const c = await api("GET", "/my/company");
  const f = { address: h("input", { maxlength: 300, value: c.address || "" }), industry: h("input", { maxlength: 120, value: c.industry || "", placeholder: "vd: Cơ khí chế tạo" }),
    contact_name: h("input", { maxlength: 200, value: c.contact_name || session.user.full_name }), contact_email: h("input", { type: "email", maxlength: 254, value: c.contact_email || session.user.email || "" }),
    contact_phone: h("input", { type: "tel", maxlength: 20, value: c.contact_phone || session.user.phone || "" }) };
  page({ title: "Hồ sơ doanh nghiệp", sub: `${c.name} · ${c.id}` },
    h("h2", {}, "Thông tin pháp lý"), facts([["Tên doanh nghiệp", c.name], ["Mã số thuế", c.tax_code || "–"], ["Loại hình", c.legal_form], ["Mã hồ sơ tại ngân hàng", c.id]]),
    h("p", { class: "muted small" }, "Tên, mã số thuế và loại hình chỉ đổi được qua chuyên viên ngân hàng. Gửi yêu cầu ở mục Trao đổi."),
    h("h2", {}, "Liên hệ và hoạt động"), h("div", { class: "form" }, h("div", { class: "wide" }, control("Địa chỉ trụ sở", f.address)), control("Ngành nghề chính", f.industry),
      control("Người liên hệ", f.contact_name), control("Email liên hệ", f.contact_email), control("Số điện thoại liên hệ", f.contact_phone)),
    action("Lưu hồ sơ", async () => {
      try { await api("PATCH", "/my/company", Object.fromEntries(Object.entries(f).map(([k, el]) => [k, el.value.trim()]))); }
      catch (e) { const el = { BAD_EMAIL: f.contact_email, BAD_PHONE: f.contact_phone }[e.code] || f[e.body?.fields?.[0]?.field]; if (el) { invalid(el, e.message); el.focus(); } throw e; }
    }, { primary: true, done: "Đã lưu hồ sơ doanh nghiệp" }),
    h("h2", {}, "Đồng ý dùng dữ liệu"), facts([["Trạng thái", consentOf(c.consent.state)], c.consent.granted_on && ["Ngày ký", day(c.consent.granted_on)], c.consent.expires_on && ["Hết hạn", day(c.consent.expires_on)]]),
    h("p", { class: "muted" }, CONSENT_TEXT[c.consent.state], " Muốn rút lại đồng ý, gửi yêu cầu cho chuyên viên ở mục ", h("a", { href: "#/sme/trao-doi?chu-de=DU_LIEU" }, "Trao đổi"), "."),
    h("p", { class: "muted" }, c.staff.length ? `Chuyên viên phụ trách: ${c.staff.map((s) => s.full_name).join(", ")}. ` : "Hồ sơ chưa được phân công chuyên viên. ", c.staff.length ? h("a", { href: "#/sme/chuyen-vien" }, "Xem thông tin liên hệ") : null));
}

export async function smeDataPage() {
  const [c, ups, pol] = await Promise.all([api("GET", "/my/company"), api("GET", "/my/uploads"), api("GET", "/policy")]);
  const history = table(["File", "Gửi lúc", "Trạng thái", "Kết quả", ""], ups.map((u) => tr(h("div", {}, h("b", {}, u.filename), h("div", { class: "small muted" }, kb(u.size), u.note ? " · " + u.note : "")), when(u.created_at), uploadOf(u.status),
    h("div", { class: "small" }, u.status === "INVALID" ? `${u.report.error_count} lỗi theo mẫu` : u.status === "WAITING" ? `${u.report.rows} dòng hợp lệ, chờ chuyên viên` : u.status === "ACCEPTED" ? `Đã dùng, ${u.decided_by} chấp nhận ${when(u.decided_at)}` : `${u.decided_by}: ${u.decision_reason}`),
    h("a", { href: `/api/v1/uploads/${u.id}/file` }, "Tải lại file"))), { empty: "Chưa gửi file nào." });
  const errors = ups.slice(0, 1).filter((u) => u.status === "INVALID").map((u) => h("details", { open: true }, h("summary", {}, `Lỗi trong file ${u.filename}`), reportTable(u.report)));
  if (!c.accepts_uploads) {
    page({ title: "Dữ liệu và xử lý", sub: c.name }, card(msg("", "Hồ sơ này dùng dữ liệu giả lập của ban tổ chức Hack4Biz nên không nhận file từ doanh nghiệp."), c.snapshot && facts([["Bộ số liệu", `Phiên bản ${c.snapshot.version}`], ["Cập nhật", when(c.snapshot.created_at)]])));
    return;
  }
  const file = filePick(h("input", { type: "file", accept: ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" })), note = h("input", { maxlength: 1000, placeholder: "vd: số liệu tới hết tháng 12" });
  const agree = h("input", { type: "checkbox" });
  const send = action("Gửi dữ liệu", async () => {
    if (!file.files[0]) { invalid(file, "Chọn file Excel đã điền theo mẫu"); throw new Error("Chưa chọn file"); }
    if (!file.files[0].name.toLowerCase().endsWith(".xlsx")) { invalid(file, "Chỉ nhận file .xlsx"); throw new Error("Chỉ nhận file .xlsx"); }
    const fd = new FormData();
    fd.append("file", file.files[0]);
    fd.append("accept_policy", agree.checked ? "true" : "false");
    fd.append("note", note.value.trim());
    const r = await api("POST", "/my/uploads", fd);
    // Trang vẽ lại trước rồi mới báo, vì mỗi lần vẽ lại trang sẽ ẩn thông báo lỗi cũ
    reload();
    notify(r.status === "WAITING" ? "Đã nhận file. Chuyên viên phụ trách sẽ kiểm tra." : `File có ${r.report.error_count} lỗi theo mẫu. Xem chi tiết rồi gửi lại.`, r.status !== "WAITING");
  }, { primary: true });
  send.disabled = true;
  agree.addEventListener("change", () => { send.disabled = !agree.checked; });
  page({ title: "Dữ liệu và xử lý", sub: "Gửi số liệu dòng tiền theo file mẫu và theo dõi tình trạng xử lý." },
    h("div", { class: "grid2" },
      card(h("h2", {}, "Gửi dữ liệu mới"),
        h("ol", {}, h("li", {}, "Tải file mẫu, điền theo hướng dẫn trong trang tính đầu tiên."), h("li", {}, "Đọc và đồng ý chính sách sử dụng dữ liệu."), h("li", {}, "Gửi file. Hệ thống kiểm mẫu ngay, chuyên viên kiểm tra nội dung.")),
        h("p", {}, h("a", { class: "button", href: "/api/v1/import-template" }, "Tải file mẫu")),
        h("div", { class: "form" }, h("div", { class: "wide" }, control("File Excel đã điền (.xlsx, tối đa 5 MB)", file)), h("div", { class: "wide" }, control("Ghi chú cho chuyên viên", note, "không bắt buộc"))),
        policyBox(pol), h("label", { class: "check" }, agree, `Tôi đồng ý cho ngân hàng dùng dữ liệu trong file theo chính sách phiên bản ${pol.version}`), h("div", { class: "row" }, send), errors),
      card(h("h2", {}, "Tình trạng hiện tại"), facts([["Đồng ý dùng dữ liệu", consentOf(c.consent.state)], ["Bộ số liệu đang dùng", c.snapshot ? `Phiên bản ${c.snapshot.version}, ${when(c.snapshot.created_at)}` : "Chưa có"]]),
        c.consent.state !== "valid" && msg("wait", "File đúng mẫu chỉ được dùng sau khi chuyên viên ghi nhận văn bản đồng ý có chữ ký của doanh nghiệp. Tick đồng ý ở đây không thay cho văn bản đó."),
        h("h3", {}, "Ý nghĩa trạng thái"), h("dl", { class: "qa" }, [["INVALID", "Xem lỗi theo từng ô, sửa rồi gửi lại."], ["WAITING", "File đúng mẫu, chuyên viên đang xem."], ["ACCEPTED", "File đã thành bộ số liệu mới."], ["REJECTED", "Đọc lý do, sửa rồi gửi lại."]].map(([k, v]) => h("div", {}, h("dt", {}, uploadOf(k)), h("dd", {}, v)))))),
    h("h2", {}, "Các file đã gửi"), history);
}

// --- RM: dữ liệu doanh nghiệp gửi ---
export async function uploadsPage(id, params) {
  if (id) return uploadDetail(Number(id));
  const all = params.get("tat-ca") === "1", list = await api("GET", "/uploads" + (all ? "" : "?status=WAITING"));
  page({ title: "Dữ liệu doanh nghiệp gửi", sub: "File Excel do doanh nghiệp tự gửi. Chỉ thành bộ số liệu khi bạn chấp nhận.",
    side: h("div", { class: "seg" }, h("a", { href: "#/du-lieu-gui", "aria-current": all ? null : "page" }, "Chờ kiểm tra"), h("a", { href: "#/du-lieu-gui?tat-ca=1", "aria-current": all ? "page" : null }, "Tất cả")) },
    card(table(["Hồ sơ", "File", "Gửi lúc", "Trạng thái", ""], list.map((u) => tr(h("div", {}, h("b", {}, u.sme_name), h("div", { class: "small muted" }, u.sme_id)), h("div", {}, u.filename, h("div", { class: "small muted" }, `${kb(u.size)} · ${u.uploaded_by}`)),
      when(u.created_at), uploadOf(u.status), h("a", { class: "button", href: `#/du-lieu-gui/${u.id}` }, u.status === "WAITING" ? "Kiểm tra" : "Xem"))),
    { empty: all ? "Chưa có doanh nghiệp nào gửi dữ liệu." : "Không có file nào đang chờ kiểm tra." })));
}

async function uploadDetail(id) {
  const list = await api("GET", "/uploads"), u = list.find((x) => x.id === id);
  if (!u) { page({ title: "Không tìm thấy file" }, card(msg("bad", "File không tồn tại hoặc không thuộc hồ sơ bạn phụ trách."), h("a", { href: "#/du-lieu-gui" }, "Về danh sách"))); return; }
  const c = await api("GET", `/smes/${encodeURIComponent(u.sme_id)}`), reason = h("textarea", { maxlength: 1000, placeholder: "vd: Thiếu lịch trả nợ vay tháng 1. Bổ sung rồi gửi lại." });
  const decide = (accept) => async () => {
    if (!accept && reason.value.trim().length < 10) { invalid(reason, "Ghi lý do từ 10 ký tự để doanh nghiệp biết cần sửa gì"); reason.focus(); throw new Error("Cần ghi lý do từ chối"); }
    await api("POST", `/uploads/${id}/decision`, { accept, reason: reason.value.trim() });
    location.hash = accept ? `#/ho-so/${encodeURIComponent(u.sme_id)}/so-lieu` : "#/du-lieu-gui";
  };
  page({ title: u.filename, sub: `${u.sme_name} · ${u.sme_id} · gửi ${when(u.created_at)} bởi ${u.uploaded_by}`, crumbs: [["#/du-lieu-gui", "Dữ liệu doanh nghiệp gửi"], [null, `File ${u.id}`]], side: uploadOf(u.status) },
    card(h("h2", {}, "Kết quả kiểm mẫu"), facts([["Số dòng hợp lệ", u.report.rows], ["Lỗi", u.report.error_count], ["Cảnh báo", (u.report.warnings || []).length], ["Dung lượng", kb(u.size)]]),
      u.note && h("p", {}, h("b", {}, "Ghi chú của doanh nghiệp: "), u.note), reportTable(u.report), h("p", {}, h("a", { class: "button", href: `/api/v1/uploads/${u.id}/file` }, "Tải file gốc để xem"))),
    card(h("h2", {}, "Quyết định"), facts([["Đồng ý dùng dữ liệu", consentOf(c.consent.state)], ["Bộ số liệu hiện tại", c.snapshot ? `Phiên bản ${c.snapshot.version}` : "Chưa có"]]),
      u.status !== "WAITING" ? msg(u.status === "ACCEPTED" ? "ok" : "", u.status === "ACCEPTED" ? `Đã chấp nhận ${when(u.decided_at)} bởi ${u.decided_by}. Bộ số liệu mới đã được tạo.` : u.status === "REJECTED" ? `Đã từ chối ${when(u.decided_at)}: ${u.decision_reason}` : "File sai mẫu, doanh nghiệp đã được báo lỗi.")
        : [c.consent.state !== "valid" && msg("wait", "Hồ sơ chưa có văn bản đồng ý còn hiệu lực. Ghi nhận văn bản đồng ý ở tab Dữ liệu của hồ sơ trước khi chấp nhận file.", h("a", { href: `#/ho-so/${encodeURIComponent(u.sme_id)}/du-lieu` }, "Mở hồ sơ")),
          h("p", { class: "muted" }, "Chấp nhận: file thành bộ số liệu mới, đánh giá cũ cần chạy lại. Từ chối: doanh nghiệp nhận lý do qua thông báo và email."),
          h("div", { class: "row" }, action("Chấp nhận và dùng để phân tích", decide(true), { primary: true, done: "Đã chấp nhận file", ask: "Chấp nhận file? Số liệu trong file sẽ thành bộ số liệu mới của hồ sơ." })),
          control("Lý do từ chối", reason), h("div", { class: "row" }, action("Từ chối file", decide(false), { danger: true, done: "Đã từ chối và báo doanh nghiệp", ask: () => reason.value.trim() && "Từ chối file này và gửi lý do cho doanh nghiệp?" }))]));
}
