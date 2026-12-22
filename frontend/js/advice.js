// Bản tư vấn: khối dùng chung, hàng chờ duyệt và trang đọc của SME.
import { NON_CREDIT, action, api, day, docOf, facts, field, h, msg, session, show, stateOf, table, tr, vnd, when } from "./ui.js";

const DECISION = { approve: "Duyệt nội dung", request_changes: "Yêu cầu soạn lại", reject: "Từ chối" };

export function adviceContent(c) {
  const o = c.option, p = c.position;
  return [h("h3", {}, c.verdict.title), h("p", { class: "pre" }, c.message),
    p && facts([["Thiếu tiền thật", vnd(p.deficit)], ["Nhu cầu gồm tiền dự phòng", vnd(p.need)], ["Số liệu chốt ngày", day(c.as_of)]]),
    o && table(["Khoản", "Nội dung"], [["Phương án", o.legs.map((l) => `${l.name} (${l.provider})`).join(" + ")], ["Số tiền", vnd(o.principal)], ["Ngày nhận tiền dự kiến", day(o.legs[0].draw)], ["Lãi và phí ước tính", vnd(o.cost)], ["Tổng phải trả", vnd(o.total_due)], ["Ngày trả", day(o.receipt.on)], ["Nguồn trả nợ", `${o.receipt.label}, ${vnd(o.receipt.amount)}`], o.shortfall > 0 && ["Phần còn thiếu phải tự lo", vnd(o.shortfall)]].filter(Boolean).map(([k, v]) => h("tr", {}, h("th", { scope: "row" }, k), h("td", {}, v)))),
    c.non_credit.length > 0 && table(["Biện pháp không cần vay", "Hóa đơn", ">Số tiền (đồng)", "Dời đến"], c.non_credit.map((n) => tr(NON_CREDIT[n.kind], n.ref, h("td", { class: "num" }, vnd(n.amount)), day(n.to)))),
    c.conditions.length > 0 && [h("h3", {}, "Điều kiện"), h("ul", {}, c.conditions.map((x) => h("li", {}, x)))],
    c.risks.length > 0 && [h("h3", {}, "Rủi ro"), h("ul", {}, c.risks.map((x) => h("li", {}, x)))],
    c.documents.length > 0 && [h("h3", {}, "Giấy tờ"), table(["Giấy tờ", "Tình trạng"], c.documents.map((d) => tr(d.name, docOf(d.status))))],
    msg("", c.disclaimer)];
}

export function adviceView(a, reload) {
  const u = session.user, mine = a.author_id === u.id, post = (name, body, key) => api("POST", `/advices/${a.id}/${name}`, { revision: a.revision, ...body }, { key });
  const act = [];
  if (mine && a.state === "DRAFT") {
    const t = h("textarea", { maxlength: 5000, value: a.content.message });
    act.push(field("Sửa lời giải thích", t), h("div", { class: "row" }, action("Lưu", async () => { await api("PATCH", `/advices/${a.id}`, { revision: a.revision, message: t.value }); await reload(); }, { done: "Đã lưu" }),
      action("Trình duyệt", async (key) => {
        let rev = a.revision;
        if (t.value.trim() !== a.content.message) rev = (await api("PATCH", `/advices/${a.id}`, { revision: rev, message: t.value })).revision;
        await api("POST", `/advices/${a.id}/submit`, { revision: rev }, { key });
        await reload();
      }, { primary: true, done: "Đã trình duyệt" })));
  }
  if (mine && a.state === "APPROVED") act.push(h("div", { class: "row" }, action("Công bố cho khách hàng", async (key) => { await post("publish", {}, key); await reload(); }, { primary: true, done: "Đã công bố" })));
  if (mine && ["DRAFT", "PENDING_REVIEW", "APPROVED", "PUBLISHED"].includes(a.state)) {
    const why = h("input", { maxlength: 1000 });
    act.push(h("details", {}, h("summary", {}, "Rút bản tư vấn"), field("Lý do rút", why, "từ 10 ký tự"), h("div", { class: "row" }, action("Rút", async (key) => { await post("withdraw", { reason: why.value }, key); await reload(); }, { done: "Đã rút" }))));
  }
  if (u.role === "REVIEWER" && a.state === "PENDING_REVIEW" && !mine) {
    const why = h("textarea", { maxlength: 2000 });
    act.push(h("h3", {}, "Kết quả duyệt"), h("p", { class: "muted" }, "Duyệt nội dung tư vấn không phải là duyệt cho vay."), field("Lý do", why, "bắt buộc khi từ chối hoặc yêu cầu soạn lại"),
      h("div", { class: "row" }, Object.entries(DECISION).map(([k, t]) => action(t, async (key) => { await post("review", { decision: k, reason: why.value }, key); await reload(); }, { primary: k === "approve", done: "Đã ghi kết quả duyệt" }))));
  }
  return h("section", {}, h("h2", {}, `Bản tư vấn số ${a.version} `, stateOf(a.state)), h("p", { class: "muted" }, `Người soạn: ${a.author}. Cập nhật ${when(a.updated_at)}.`),
    a.review && msg(a.review.decision === "approve" ? "ok" : "wait", `${a.review.reviewer}: ${DECISION[a.review.decision]}, ${when(a.review.at)}`, a.review.reason),
    a.content.override_reason && msg("wait", `RM chọn khác phương án đứng đầu: ${a.content.override_reason}`), h("details", { open: ["DRAFT", "PENDING_REVIEW", "APPROVED", "PUBLISHED"].includes(a.state) }, h("summary", {}, "Nội dung"), adviceContent(a.content)), act);
}

export async function queuePage() {
  const list = await api("GET", "/advices?state=PENDING_REVIEW");
  show(h("h1", {}, "Chờ duyệt"), table(["Hồ sơ", "Kết luận", ">Số tiền (đồng)", "Người soạn", "Trình lúc"], list.map((a) => tr(h("a", { href: `#/duyet/${a.id}` }, `${a.sme_id} ${a.sme_name}`), a.content.verdict.title, h("td", { class: "num" }, a.content.option ? vnd(a.content.option.principal) : "Không vay"), a.author, when(a.updated_at))), { empty: "Không có bản tư vấn nào đang chờ duyệt." }));
}

export async function reviewPage(id) {
  const a = await api("GET", `/advices/${encodeURIComponent(id)}`);
  show(h("h1", {}, a.sme_name), h("p", {}, h("a", { href: `#/ho-so/${a.sme_id}/du-bao` }, "Xem dự báo và phương án của hồ sơ")), adviceView(a, () => reviewPage(id)));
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
  show(h("div", { class: "reading" }, h("h1", {}, r.name), body));
}
