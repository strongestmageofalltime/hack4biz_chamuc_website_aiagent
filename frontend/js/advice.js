// Bản tư vấn: khối dùng chung, hàng chờ duyệt (RM kiêm người duyệt) và trang đọc của SME.
import { NON_CREDIT, action, api, card, day, docOf, facts, field, h, msg, page, pct, session, stateOf, table, tr, vnd, when, verdictBox } from "./ui.js";

const DECISION = { approve: "Duyệt nội dung", request_changes: "Yêu cầu soạn lại", reject: "Từ chối" };

export function debtBlock(m) {
  return [h("h3", {}, "Nghĩa vụ nợ sau khi vay"), facts([["Dư nợ hiện hữu", m.existing_debt === null ? "Chưa khai báo" : vnd(m.existing_debt)], ["Vay mới", vnd(m.new_principal)],
    ["Tổng dư nợ", m.total_debt === null ? "Chưa tính được" : vnd(m.total_debt)],
    ["Tổng dư nợ / doanh thu 12 tháng", m.debt_to_revenue === null ? "–" : pct(m.debt_to_revenue, 1)],
    ["Tổng dư nợ / EBITDA 12 tháng", m.debt_to_ebitda === null ? "Không tính được (EBITDA không dương hoặc thiếu)" : `${m.debt_to_ebitda.replace(".", ",")} lần`]]),
    h("p", { class: "muted small" }, m.note)];
}

// Kết luận vững tới đâu khi dòng thu theo tuần thấp hơn dự báo
export function sensitivityNote(r) {
  const s = r.sensitivity;
  if (!s || r.verdict.code === "insufficient_data") return null;
  const tip = "Chạy lại bộ tính với dòng thu mỗi tuần giảm đều " + s.steps.join("%, ") + "%. Với lịch thu chi nhập từ Excel, dòng thu trùng số hóa đơn phải thu giữ nguyên. Chỉ thử các mức trên nên kết luận có thể đổi ở một mức nằm giữa hai mức thử.";
  // Kết quả lưu trước khi có held_pct: mức cuối còn giữ là bước liền trước pct
  const held = s.held_pct ?? (s.pct ? s.steps[s.steps.indexOf(s.pct) - 1] ?? 0 : s.steps.at(-1));
  return h("p", { class: "small sens", title: tip }, h("b", {}, "Độ nhạy: "), s.pct
    ? (held ? `kết luận giữ nguyên khi dòng thu thấp hơn dự báo ${held}%, chuyển thành «${s.to_title}» ở mức thấp hơn ${s.pct}%.`
      : `dòng thu chỉ cần thấp hơn dự báo ${s.pct}% là kết luận chuyển thành «${s.to_title}».`)
    : `kết luận giữ nguyên khi dòng thu thấp hơn dự báo tới ${s.steps.at(-1)}%.`);
}

// Việc nên làm thay cho khoản vay (kết luận không nên vay); số liệu đã giải mã sẵn trong bản tư vấn
function alternativesList(list) {
  if (!list || list.length === 0) return null;
  const show = (v) => (v.unit === "VND" ? vnd(v.value) : v.unit === "week" ? `tuần ${v.value}` : v.unit === "date" ? day(v.value) : String(v.value));
  return h("section", { class: "alts" }, h("h2", {}, "Việc nên làm thay cho khoản vay"),
    h("ol", {}, list.map((a) => h("li", {}, a.text, a.values.length > 0 ? ": " + a.values.map((v) => `${v.label} ${show(v)}`).join("; ") : ""))));
}

export function adviceContent(c) {
  const o = c.option, p = c.position;
  // Bản tư vấn là ảnh chụp tại ngày chốt số liệu: báo khi ngày nhận tiền đã qua hoặc số liệu đã cũ, không tự đổi nội dung
  const today = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  const age = c.as_of ? Math.floor((Date.parse(today) - Date.parse(c.as_of)) / 864e5) : 0, drawn = o && o.legs[0]?.draw && o.legs[0].draw < today;
  const stale = (drawn || age > 30) && msg("wait", drawn ? `Ngày nhận tiền dự kiến ${day(o.legs[0].draw)} đã qua. ` : "", `Số liệu chốt ngày ${day(c.as_of)}, cách đây ${age} ngày. Cần cập nhật số liệu và đánh giá lại trước khi dùng bản tư vấn này để quyết định.`);
  return [verdictBox(c.verdict, h("p", { class: "pre" }, c.message), sensitivityNote(c)), stale, alternativesList(c.alternatives),
    p && facts([["Thiếu tiền thật", vnd(p.deficit)], ["Nhu cầu gồm tiền dự phòng", vnd(p.need)], ["Số liệu chốt ngày", day(c.as_of)]]),
    o && table(["Khoản", "Nội dung"], [["Phương án", o.legs.map((l) => `${l.name} (${l.provider})`).join(" + ")], ["Số tiền", vnd(o.principal)], ["Ngày nhận tiền dự kiến", day(o.legs[0].draw)], ["Lãi và phí ước tính", vnd(o.cost)], ["Tổng phải trả", vnd(o.total_due)], ["Ngày trả", day(o.receipt.on)], ["Nguồn trả nợ", `${o.receipt.label}, ${vnd(o.receipt.amount)}`], o.shortfall > 0 && ["Phần còn thiếu phải tự lo", vnd(o.shortfall)]].filter(Boolean).map(([k, v]) => h("tr", {}, h("th", { scope: "row" }, k), h("td", {}, v)))),
    c.non_credit.length > 0 && table(["Biện pháp không cần vay", "Hóa đơn", ">Số tiền (đồng)", "Dời đến"], c.non_credit.map((n) => tr(NON_CREDIT[n.kind], n.ref, h("td", { class: "num" }, vnd(n.amount)), day(n.to)))),
    c.conditions.length > 0 && [h("h3", {}, "Điều kiện"), h("ul", {}, c.conditions.map((x) => h("li", {}, x)))],
    c.risks.length > 0 && [h("h3", {}, "Rủi ro"), h("ul", {}, c.risks.map((x) => h("li", {}, x)))],
    c.debt_metrics && debtBlock(c.debt_metrics),
    c.documents.length > 0 && [h("h3", {}, "Giấy tờ"), table(["Giấy tờ", "Tình trạng"], c.documents.map((d) => tr(d.name, docOf(d.status))))],
    msg("", c.disclaimer)];
}

// RM duyệt được bản của RM khác cùng phụ trách hồ sơ; tự duyệt chỉ khi máy chủ cho phép.
const canReview = (u, a) => u.can_review && a.state === "PENDING_REVIEW" && (a.author_id !== u.id || u.allow_self_review);

export function adviceView(a, reload) {
  const u = session.user, mine = a.author_id === u.id, post = (name, body, key) => api("POST", `/advices/${a.id}/${name}`, { revision: a.revision, ...body }, { key });
  const act = [];
  if (mine && a.state === "DRAFT") {
    const t = h("textarea", { maxlength: 5000, value: a.content.message });
    act.push(field("Sửa lời giải thích", t), h("div", { class: "row" }, action("Lưu", async () => { await api("PATCH", `/advices/${a.id}`, { revision: a.revision, message: t.value }); await reload(); }, { done: "Đã lưu" }),
      action("Gửi duyệt", async (key) => {
        let rev = a.revision;
        if (t.value.trim() !== a.content.message) rev = (await api("PATCH", `/advices/${a.id}`, { revision: rev, message: t.value })).revision;
        await api("POST", `/advices/${a.id}/submit`, { revision: rev }, { key });
        await reload();
      }, { primary: true, done: "Đã gửi duyệt" })));
  }
  if (mine && a.state === "PENDING_REVIEW" && !u.allow_self_review) act.push(msg("wait", "Đang chờ một RM khác cùng phụ trách hồ sơ duyệt. Người soạn không tự duyệt bản của mình."));
  if (mine && a.state === "APPROVED") act.push(h("div", { class: "row" }, action("Công bố cho khách hàng", async (key) => { await post("publish", {}, key); await reload(); }, { ask: "Công bố bản tư vấn cho doanh nghiệp? Doanh nghiệp sẽ nhận thông báo và email ngay.", primary: true, done: "Đã công bố" })));
  if (canReview(u, a)) {
    const why = h("textarea", { maxlength: 2000 });
    act.push(h("h3", {}, "Ghi quyết định duyệt"), mine && msg("wait", "Bạn đang tự duyệt bản do chính mình soạn. Hệ thống sẽ ghi nhận là tự duyệt."),
      h("p", { class: "muted" }, "Duyệt nội dung tư vấn không phải là duyệt cho vay."), field("Lý do", why, "bắt buộc khi từ chối hoặc yêu cầu soạn lại"),
      h("div", { class: "row" }, Object.entries(DECISION).map(([k, t]) => action(t, async (key) => { await post("review", { decision: k, reason: why.value }, key); await reload(); }, { primary: k === "approve", danger: k === "reject", done: "Đã ghi kết quả duyệt",
        ask: () => (k !== "approve" && why.value.trim().length < 10) ? null : { approve: "Ghi quyết định duyệt nội dung bản tư vấn này? Sau khi duyệt, người soạn có thể công bố cho khách hàng.", request_changes: "Trả bản tư vấn về cho người soạn để soạn lại?", reject: "Từ chối bản tư vấn này? Bản bị từ chối không công bố được nữa." }[k] }))));
  }
  if (mine && ["DRAFT", "PENDING_REVIEW", "APPROVED", "PUBLISHED"].includes(a.state)) {
    const why = h("input", { maxlength: 1000 });
    act.push(h("details", {}, h("summary", {}, "Rút bản tư vấn"), field("Lý do rút", why, "từ 10 ký tự"), h("div", { class: "row" }, action("Rút", async (key) => { await post("withdraw", { reason: why.value }, key); await reload(); }, { ask: () => why.value.trim().length >= 10 && "Rút bản tư vấn đã công bố? Doanh nghiệp sẽ không xem được bản này nữa.", danger: true, done: "Đã rút" }))));
  }
  const r = a.review;
  return h("section", { class: "card" }, h("div", { class: "row between" }, h("h2", {}, `Bản tư vấn số ${a.version}`), stateOf(a.state)),
    h("p", { class: "muted" }, `Người soạn: ${a.author}. Cập nhật ${when(a.updated_at)}.`),
    r && msg(r.decision === "approve" ? "ok" : "wait", h("p", {}, `${r.reviewer}: ${DECISION[r.decision]}, ${when(r.at)} `, r.self_review && h("span", { class: "tag red" }, "Tự duyệt")), r.reason),
    a.content.override_reason && msg("wait", `RM chọn khác phương án đứng đầu: ${a.content.override_reason}`),
    h("details", { open: ["DRAFT", "PENDING_REVIEW", "APPROVED", "PUBLISHED"].includes(a.state) }, h("summary", {}, "Nội dung"), adviceContent(a.content)), act);
}

export async function queuePage() {
  const u = session.user, list = await api("GET", "/advices?state=PENDING_REVIEW");
  const mineFirst = (a) => (a.author_id === u.id ? 1 : 0);
  const rows = [...list].sort((a, b) => mineFirst(a) - mineFirst(b)).map((a) => {
    const mine = a.author_id === u.id;
    return tr(h("a", { href: `#/duyet/${a.id}` }, `${a.sme_id} ${a.sme_name}`), a.content.verdict.title, h("td", { class: "num" }, a.content.option ? vnd(a.content.option.principal) : "Không vay"),
      [a.author, mine && h("div", {}, h("span", { class: "tag" }, "Bản của bạn"))], when(a.updated_at),
      canReview(u, a) ? h("a", { class: "button", href: `#/duyet/${a.id}` }, "Duyệt") : h("span", { class: "muted small" }, "Chờ RM khác duyệt"));
  });
  page({ title: "Chờ duyệt", sub: "Các bản tư vấn RM đã gửi, thuộc hồ sơ bạn được phân công. RM duyệt chéo bản của nhau trước khi công bố." },
    card(table(["Hồ sơ", "Kết luận", ">Số tiền (đồng)", "Người soạn", "Gửi lúc", ""], rows, { empty: "Không có bản tư vấn nào đang chờ duyệt." })));
}

export async function reviewPage(id) {
  const a = await api("GET", `/advices/${encodeURIComponent(id)}`);
  page({ title: a.sme_name, sub: `${a.sme_id} · Bản tư vấn số ${a.version}`, crumbs: [["#/duyet", "Chờ duyệt"], [null, a.sme_id]], side: stateOf(a.state) },
    card(h("p", {}, "Đối chiếu nội dung với dự báo và phương án trước khi ghi quyết định. "), h("a", { href: `#/ho-so/${a.sme_id}/du-bao` }, "Mở dự báo và phương án của hồ sơ")),
    adviceView(a, async () => window.dispatchEvent(new HashChangeEvent("hashchange"))));  // Vẽ lại cả đầu trang để số bản chờ duyệt đúng
}

export async function smePage() {
  const r = await api("GET", "/my/advice"), body = [];
  if (r.consent === "withdrawn") body.push(msg("wait", "Doanh nghiệp đã rút lại đồng ý dùng dữ liệu nên các bản tư vấn không còn hiển thị. Liên hệ chuyên viên ngân hàng nếu muốn tiếp tục."));
  else if (!r.advice) body.push(msg("", "Chưa có bản tư vấn nào được công bố cho doanh nghiệp."));
  else {
    if (r.consent === "expired") body.push(msg("wait", "Văn bản đồng ý dùng dữ liệu đã hết hạn. Bản tư vấn cũ vẫn xem được nhưng số liệu sẽ không được cập nhật."));
    body.push(h("p", { class: "muted" }, `Bản số ${r.advice.version}, công bố ${when(r.advice.published_at)}`), adviceContent(r.advice.content));
  }
  r.history.forEach((x) => body.push(h("details", {}, h("summary", {}, `Bản cũ số ${x.version}, công bố ${when(x.published_at)}`), adviceContent(x.content))));
  page({ title: "Kết quả tư vấn", sub: `${r.name} · Bản tư vấn vốn lưu động do chuyên viên ngân hàng công bố`,
    side: h("a", { class: "button", href: "#/sme/trao-doi?chu-de=TU_VAN" }, "Hỏi chuyên viên về bản tư vấn") }, h("div", { class: "reading" }, card(body)));
}
