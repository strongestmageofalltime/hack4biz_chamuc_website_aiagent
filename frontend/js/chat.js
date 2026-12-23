// Tư vấn trực tuyến: khung chat của doanh nghiệp, hộp thư và bàn làm việc của RM, thống kê cho quản trị.
// Tin mới được hỏi định kỳ khi đang mở hội thoại (không dùng WebSocket, xem DECISION_LOG).
import { action, add, api, card, control, facts, filePick, h, invalid, kb, msg, notify, page, session, when } from "./ui.js";
import { counts } from "./shell.js";
import { avatar } from "./brand.js";

const POLL_MS = 4000;
const STATE_TONE = { AI: "", WAITING_RM: "wait", RM: "ok", RESOLVED: "ok" };
const PRIORITY = { NORMAL: "Thường", HIGH: "Cao", URGENT: "Khẩn" };
const CATEGORY = { TIN_DUNG: "Tín dụng và chính sách", KHIEU_NAI: "Khiếu nại", TU_VAN: "Tư vấn chung", DU_LIEU: "Dữ liệu và hồ sơ", KHAC: "Khác" };
const stateChip = (c) => h("span", { class: "state " + (STATE_TONE[c.state] ?? "") }, c.state_text);

// --- Một tin nhắn ---
function bubble(m, staffView, seenUntil) {
  const me = session.user.id;
  const mine = m.author_id === me;
  if (m.sender === "SYSTEM") return h("div", { class: "chat-sys", "data-id": m.id }, h("span", {}, m.body), h("time", {}, when(m.created_at)));
  const who = m.sender === "AI" ? [h("b", {}, "Trợ lý AI"), h("span", { class: "tag" }, "Tự động")]
    : m.sender === "NOTE" ? [h("b", {}, mine ? "Bạn" : m.author), h("span", { class: "tag red" }, "Ghi chú nội bộ")]
      : [h("b", {}, mine ? "Bạn" : m.author), h("span", {}, m.sender === "SME" ? "Doanh nghiệp" : m.author_title || "Chuyên viên ngân hàng")];
  const av = m.sender === "AI" ? h("span", { class: "chat-bot", "aria-hidden": "true" }, "AI") : avatar(m.author, { size: "sm" });
  const att = m.attachment && h("a", { class: "chat-file", href: `/api/v1/attachments/${m.attachment.id}`, download: m.attachment.filename },
    h("span", {}, m.attachment.filename), h("span", { class: "muted" }, kb(m.attachment.size)));
  const body = m.body === "(tệp đính kèm)" && m.attachment ? null : h("p", {}, m.body);
  const links = m.links?.length ? h("div", { class: "chat-links" }, m.links.map((l) => h("a", { class: "button", href: l.href }, l.label))) : null;
  const flag = staffView && m.sender === "AI" && m.outcome ? h("span", { class: "tag" }, m.outcome === "handoff" ? "Đã chuyển chuyên viên" : "AI đã trả lời") : null;
  const seen = mine && m.sender !== "NOTE" && seenUntil >= m.id ? h("span", { class: "chat-seen" }, "Đã xem") : null;
  return h("div", { class: "chat-row" + (mine ? " mine" : "") + (m.sender === "AI" ? " ai" : "") + (m.sender === "NOTE" ? " note" : ""), "data-id": m.id, "data-text": (m.body || "").toLowerCase() },
    mine ? null : av,
    h("div", { class: "chat-bubble" }, h("div", { class: "meta" }, who, h("time", {}, when(m.created_at)), flag), body, att, links, seen));
}

// --- Khung chat dùng chung ---
function chatBox(smeId, t, { staffView, topic, onState }) {
  let last = t.items.length ? t.items.at(-1).id : 0, seenUntil = t.seen_until, state = JSON.stringify(t.conversation);
  const log = h("div", { class: "chat-log", role: "log", "aria-live": "polite", "aria-label": "Nội dung trò chuyện" });
  const empty = h("p", { class: "muted chat-empty" }, staffView ? "Chưa có trao đổi nào với doanh nghiệp." : "Chưa có trao đổi nào. Hãy gửi câu hỏi; trợ lý AI trả lời ngay những câu thường gặp và chuyển chuyên viên khi cần.");
  const paint = (items) => { for (const m of items) log.append(bubble(m, staffView, seenUntil)); empty.hidden = log.querySelector(".chat-row, .chat-sys") !== null; };
  log.append(empty);
  paint(t.items);
  const repaintSeen = () => {
    for (const el of log.querySelectorAll(".chat-row.mine")) {
      const id = Number(el.dataset.id), b = el.querySelector(".chat-bubble");
      if (seenUntil >= id && !b.querySelector(".chat-seen") && !el.classList.contains("note")) b.append(h("span", { class: "chat-seen" }, "Đã xem"));
    }
  };
  const toBottom = () => setTimeout(() => { log.scrollTop = log.scrollHeight; }, 0);
  toBottom();

  // Tìm trong hội thoại: ẩn tin không chứa từ khóa
  const find = h("input", { type: "search", placeholder: "Tìm trong hội thoại", "aria-label": "Tìm trong hội thoại", maxlength: 100 });
  find.addEventListener("input", () => {
    const q = find.value.trim().toLowerCase();
    for (const el of log.querySelectorAll(".chat-row")) el.hidden = Boolean(q) && !el.dataset.text.includes(q);
  });

  // Soạn tin: Enter gửi, Shift+Enter xuống dòng; đính kèm tải lên trước rồi gửi kèm tin
  const text = h("textarea", { maxlength: 4000, rows: 2, placeholder: staffView ? "Trả lời doanh nghiệp" : "Nhập câu hỏi cho ngân hàng", "aria-label": "Nội dung tin nhắn" });
  let attachment = null;
  // Chọn tệp là tải lên ngay; tin gửi kèm mã tệp. PDF, ảnh, Excel, Word tối đa 5 MB (máy chủ kiểm lại)
  const file = filePick(h("input", { type: "file", accept: ".pdf,.png,.jpg,.jpeg,.xlsx,.docx", "aria-label": "Đính kèm tệp" }));
  const fname = file.wrap.querySelector(".fname");
  const chip = h("button", { type: "button", class: "quiet", hidden: true, "aria-label": "Bỏ tệp đính kèm", onclick: () => clear() }, "Bỏ tệp");
  const clear = () => { attachment = null; file.value = ""; fname.textContent = "Chưa chọn file"; chip.hidden = true; };
  file.addEventListener("change", async () => {
    const f = file.files[0];
    if (!f) return clear();
    if (f.size > 5 * 1024 * 1024) { clear(); notify("Tệp đính kèm tối đa 5 MB", true); return; }
    const fd = new FormData(); fd.append("file", f);
    file.disabled = true;
    try {
      attachment = await api("POST", `/smes/${encodeURIComponent(smeId)}/attachments`, fd);
      fname.textContent = `${attachment.filename} · ${kb(attachment.size)}`;
      chip.hidden = false;
    } catch (e) { clear(); notify(e.message, true); } finally { file.disabled = false; }
  });
  const send = h("button", { type: "button", class: "primary" }, "Gửi");
  const submit = async () => {
    const body = text.value.trim();
    if (body.length < 2 && !attachment) { invalid(text, "Nhập nội dung trước khi gửi"); text.focus(); return; }
    send.disabled = true;
    try {
      await api("POST", `/smes/${encodeURIComponent(smeId)}/messages`, { body, topic: topic || "CHUNG", attachment_id: attachment?.id ?? null });
      text.value = ""; clear();
      await refresh();
      toBottom();
    } catch (e) { notify(e.message, true); } finally { send.disabled = false; text.focus(); }
  };
  send.onclick = submit;
  text.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); submit(); } });

  // Hỏi tin mới định kỳ; dừng khi rời trang
  const hash = location.hash;
  let hidden = 0;
  async function refresh() {
    const n = await api("GET", `/smes/${encodeURIComponent(smeId)}/messages?after=${last}`);
    const fresh = n.items.filter((m) => !log.querySelector(`[data-id="${m.id}"]`));
    const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
    if (fresh.length) { paint(fresh); last = fresh.at(-1).id; if (atBottom) toBottom(); }
    if (n.seen_until !== seenUntil) { seenUntil = n.seen_until; repaintSeen(); }
    const s = JSON.stringify(n.conversation);
    if (s !== state) { state = s; onState(n.conversation, n); }
    const others = fresh.filter((m) => m.author_id !== session.user.id && m.sender !== "SYSTEM").length;
    if (document.hidden && others) { hidden += others; document.title = `(${hidden}) Tin nhắn mới · CapitalFlow AI`; }
  }
  const timer = setInterval(async () => {
    if (location.hash !== hash || !document.body.contains(log)) { clearInterval(timer); return; }
    try { await refresh(); } catch { /* mất mạng thì thử lại ở lượt sau */ }
  }, POLL_MS);
  const onVis = () => { if (!document.hidden && hidden) { hidden = 0; document.title = document.title.replace(/^\(\d+\) Tin nhắn mới · /, ""); } };
  document.addEventListener("visibilitychange", onVis);

  const composer = h("div", { class: "chat-compose" }, text, h("div", { class: "row" }, file.wrap, chip, h("span", { class: "spacer" }),
    h("span", { class: "small muted" }, "Enter để gửi · Shift+Enter xuống dòng"), send));
  return { node: h("div", { class: "chat" }, h("div", { class: "chat-tools" }, find), log, composer), text, refresh };
}

// --- Doanh nghiệp ---
function smeStatus(c, smeId, done) {
  const r = c.request;
  const box = h("div", { class: "chat-status" }, h("div", { class: "row" }, h("span", { class: "small muted" }, "Trạng thái"), stateChip(c)));
  if (c.state === "AI" || c.state === "RESOLVED") {
    add(box, [action("Gặp chuyên viên", async () => {
      await api("POST", `/smes/${encodeURIComponent(smeId)}/handoff`, { note: "" });
      await done();
    }, { done: "Đã chuyển yêu cầu tới chuyên viên phụ trách" })]);
  }
  if (c.state === "WAITING_RM") add(box, [h("p", { class: "small muted" }, "Yêu cầu đang chờ chuyên viên tiếp nhận. Anh/chị cứ nhắn thêm; trợ lý AI tạm dừng để không trả lời chen ngang.")]);
  if (c.state === "RM") add(box, [h("p", { class: "small muted" }, "Chuyên viên đang trực tiếp tư vấn. Trợ lý AI không gửi tin trong lúc này.")]);
  if (c.state === "RESOLVED" && r) {
    if (c.can_reopen) add(box, [action("Mở lại yêu cầu", async () => { await api("POST", `/support/${r.id}/reopen`); await done(); }, { done: "Đã mở lại yêu cầu" })]);
    if (r.can_rate) add(box, [ratingForm(r.id, done)]);
    else if (r.rating) add(box, [h("p", { class: "small muted" }, `Anh/chị đã đánh giá ${r.rating}/5 sao. Cảm ơn anh/chị.`)]);
  }
  return box;
}

function ratingForm(rid, done) {
  let value = 0;
  const stars = h("div", { class: "stars", role: "radiogroup", "aria-label": "Đánh giá cuộc tư vấn" });
  const paint = () => stars.querySelectorAll("button").forEach((b, i) => { b.classList.toggle("on", i < value); b.setAttribute("aria-checked", String(i + 1 === value)); });
  for (let i = 1; i <= 5; i++) stars.append(h("button", { type: "button", role: "radio", "aria-label": `${i} sao`, onclick: () => { value = i; paint(); } }, "★"));
  const note = h("input", { maxlength: 1000, placeholder: "Góp ý thêm (không bắt buộc)", "aria-label": "Góp ý thêm" });
  return h("div", { class: "chat-rate" }, h("b", {}, "Anh/chị hài lòng với cuộc tư vấn không?"), stars, note,
    action("Gửi đánh giá", async () => {
      if (!value) throw new Error("Chọn số sao trước khi gửi");
      await api("POST", `/support/${rid}/rate`, { rating: value, note: note.value.trim() });
      await done();
    }, { done: "Cảm ơn anh/chị đã đánh giá" }));
}

export async function smeChatPage(params) {
  const c = await api("GET", "/my/company");
  const t = await api("GET", `/smes/${encodeURIComponent(c.id)}/messages`);
  counts.messages = 0;
  const status = h("div", {});
  const chat = chatBox(c.id, t, { staffView: false, topic: params.get("chu-de") || "CHUNG", onState: (conv) => status.replaceChildren(smeStatus(conv, c.id, chat.refresh)) });
  status.append(smeStatus(t.conversation, c.id, chat.refresh));
  page({ title: "Trao đổi với ngân hàng", sub: t.staff.length ? "Chuyên viên phụ trách: " + t.staff.map((s) => s.full_name).join(", ") : "Hồ sơ chưa có chuyên viên phụ trách",
    side: t.staff.length ? h("a", { class: "button", href: "#/sme/chuyen-vien" }, "Thông tin chuyên viên") : null },
  !t.staff.length && msg("wait", "Hồ sơ chưa được phân công chuyên viên. Trợ lý AI vẫn trả lời câu thường gặp; câu cần chuyên viên sẽ được xử lý khi có người phụ trách."),
  h("div", { class: "chat-layout" }, card(chat.node), h("aside", { class: "chat-side" }, card(status),
    card(h("h2", {}, "Trợ lý AI trả lời được gì"), h("ul", { class: "small" },
      h("li", {}, "Nội dung bản tư vấn đã được ngân hàng công bố"), h("li", {}, "Tình trạng file dữ liệu đã gửi và văn bản đồng ý"), h("li", {}, "Cách dùng hệ thống")),
    h("p", { class: "small muted" }, "Câu hỏi về vay, lãi suất, hạn mức, chính sách hoặc khiếu nại được chuyển cho chuyên viên kèm tóm tắt, anh/chị không cần trình bày lại. Trợ lý không phê duyệt, không cam kết thay ngân hàng.")))));
}

// --- Hộp thư của RM ---
const FILTERS = [["", "Tất cả"], ["WAITING_RM", "Chờ tiếp nhận"], ["RM", "Đang tư vấn"], ["AI", "AI đang hỗ trợ"], ["RESOLVED", "Đã giải quyết"]];

export async function staffInboxPage(params) {
  if (session.user.role !== "RM") return legacyList();
  const st = params.get("trang-thai") || "", pr = params.get("uu-tien") || "", q = params.get("tim") || "";
  const qs = new URLSearchParams(Object.entries({ state: st, priority: pr, q }).filter(([, v]) => v));
  const list = await api("GET", `/support/inbox?${qs}`);
  const go = (over) => { const p = new URLSearchParams(Object.entries({ "trang-thai": st, "uu-tien": pr, tim: q, ...over }).filter(([, v]) => v)); location.hash = "#/trao-doi" + (p.size ? "?" + p : ""); };
  const search = h("input", { type: "search", value: q, maxlength: 100, placeholder: "Tên doanh nghiệp, mã hồ sơ hoặc nội dung tin", "aria-label": "Tìm hội thoại" });
  search.addEventListener("keydown", (e) => { if (e.key === "Enter") go({ tim: search.value.trim() }); });
  const prio = h("select", { "aria-label": "Lọc theo ưu tiên", onchange: () => go({ "uu-tien": prio.value }) },
    [["", "Mọi mức ưu tiên"], ...Object.entries(PRIORITY)].map(([k, v]) => h("option", { value: k, selected: k === pr }, v)));
  const tabs = h("div", { class: "seg", role: "navigation", "aria-label": "Lọc theo trạng thái" },
    FILTERS.map(([k, v]) => h("a", { href: "#/trao-doi" + (k ? "?trang-thai=" + k : ""), "aria-current": k === st ? "page" : null }, v)));
  const waiting = list.filter((c) => c.state === "WAITING_RM").length;
  page({ title: "Hộp thư tư vấn", sub: waiting ? `${waiting} yêu cầu đang chờ chuyên viên tiếp nhận` : "Hội thoại của doanh nghiệp thuộc hồ sơ bạn được phân công" },
    h("div", { class: "row" }, tabs, prio, h("div", { class: "grow" }, search)),
    card(list.length ? h("ul", { class: "list inbox" }, list.map((c) => h("li", { class: c.unread ? "unread" : "" },
      h("a", { href: `#/trao-doi/${encodeURIComponent(c.sme_id)}` },
        h("span", { class: "t" }, `${c.sme_name} (${c.sme_id})`),
        h("span", { class: "w" }, when(c.last.created_at)),
        h("span", { class: "d" }, h("span", { class: "row tight" },
          stateChip(c), c.priority && c.priority !== "NORMAL" && h("span", { class: "tag red" }, "Ưu tiên " + c.priority_text.toLowerCase()),
          c.category_text && c.state !== "AI" && h("span", { class: "tag" }, c.category_text),
          c.assignee && h("span", { class: "small muted" }, c.mine ? "Bạn phụ trách" : "Phụ trách: " + c.assignee),
          c.waiting_since && h("span", { class: "small muted" }, "Chờ từ " + when(c.waiting_since)),
          c.unread ? h("span", { class: "small" }, `${c.unread} tin mới`) : null)),
        h("span", { class: "d" }, `${c.last.sender === "AI" ? "Trợ lý AI" : c.last.author}: ${c.last.body.length > 160 ? c.last.body.slice(0, 157) + "…" : c.last.body}`)))))
      : h("p", { class: "muted" }, q || st || pr ? "Không có hội thoại khớp bộ lọc." : "Chưa có hội thoại nào. Doanh nghiệp nhắn ở mục Trao đổi với ngân hàng; bạn cũng có thể nhắn trước từ trang hồ sơ.")));
}

async function legacyList() {
  const list = await api("GET", "/conversations");
  page({ title: "Trao đổi với khách hàng", sub: "Hội thoại của các hồ sơ được phân công" },
    card(list.length ? h("ul", { class: "list" }, list.map((c) => h("li", { class: c.unread ? "unread" : "" },
      h("a", { href: `#/trao-doi/${encodeURIComponent(c.sme_id)}` }, h("span", { class: "t" }, `${c.sme_name} (${c.sme_id})`), h("span", { class: "w" }, when(c.last.created_at)),
        h("span", { class: "d" }, `${c.last.author}: ${c.last.body.slice(0, 160)}`))))) : h("p", { class: "muted" }, "Chưa có hội thoại nào.")));
}

// --- Bàn làm việc của RM trong một hội thoại ---
function requestPanel(c, t, refresh) {
  const r = c.request;
  const wrap = h("div", {}, h("div", { class: "row" }, h("h2", {}, "Yêu cầu tư vấn"), stateChip(c)));
  if (!r) { add(wrap, [h("p", { class: "small muted" }, "Chưa có yêu cầu chuyển chuyên viên. Trợ lý AI đang trả lời doanh nghiệp; bạn nhắn thì sẽ tiếp quản hội thoại.")]); return wrap; }
  const s = r.summary || {};
  const ctx = s.context || {};
  add(wrap, [
    h("p", {}, h("b", {}, r.reason_text), " · ", when(r.created_at)),
    s.headline && msg(r.reason === "COMPLAINT" ? "bad" : "", s.headline),
    s.questions?.length ? [h("h3", {}, "Khách hàng đã hỏi"), h("ol", { class: "small" }, s.questions.map((q) => h("li", {}, q)))] : null,
    facts([["Đồng ý dữ liệu", ctx.consent], ["Kết luận gần nhất", ctx.verdict || "Chưa đánh giá"], ["Bản tư vấn", ctx.advice],
      ctx.uploads_waiting ? ["File chờ kiểm tra", String(ctx.uploads_waiting)] : null, ["Người phụ trách", r.accepted_by || "Chưa có"],
      r.reopened ? ["Số lần mở lại", String(r.reopened)] : null, r.rating ? ["Khách đánh giá", `${r.rating}/5 ${r.rating_note || ""}`] : null]),
    s.next_step && h("p", { class: "small muted" }, "Gợi ý: " + s.next_step)]);
  if (r.status === "RESOLVED") {
    add(wrap, [r.resolution && h("p", { class: "small" }, "Kết quả: " + r.resolution),
      c.can_reopen && action("Mở lại yêu cầu", async () => { await api("POST", `/support/${r.id}/reopen`); await refresh(); }, { done: "Đã mở lại" })]);
    return wrap;
  }
  const prio = h("select", { "aria-label": "Mức ưu tiên" }, Object.entries(PRIORITY).map(([k, v]) => h("option", { value: k, selected: k === r.priority }, v)));
  const cat = h("select", { "aria-label": "Phân loại" }, Object.entries(CATEGORY).map(([k, v]) => h("option", { value: k, selected: k === r.category }, v)));
  const save = () => api("PATCH", `/support/${r.id}`, { priority: prio.value, category: cat.value }).then(refresh).then(() => notify("Đã cập nhật phân loại")).catch((e) => notify(e.message, true));
  prio.onchange = save; cat.onchange = save;
  add(wrap, [h("div", { class: "form" }, control("Ưu tiên", prio), control("Phân loại", cat))]);
  if (r.status === "WAITING") add(wrap, [action("Tiếp nhận yêu cầu", async () => { await api("POST", `/support/${r.id}/accept`); await refresh(); }, { primary: true, done: "Đã tiếp nhận. Trợ lý AI ngừng trả lời doanh nghiệp" })]);
  const others = t.staff.filter((x) => x.id !== session.user.id);
  if (others.length) {
    const to = h("select", { "aria-label": "Chuyên viên nhận" }, others.map((x) => h("option", { value: x.id }, x.full_name)));
    const note = h("input", { maxlength: 2000, placeholder: "Ghi chú bàn giao (chỉ nội bộ)", "aria-label": "Ghi chú bàn giao" });
    add(wrap, [h("details", {}, h("summary", {}, "Chuyển cho chuyên viên khác"), h("div", { class: "form" }, control("Chuyên viên", to), control("Ghi chú", note)),
      action("Chuyển", async () => { await api("POST", `/support/${r.id}/transfer`, { to_user_id: Number(to.value), note: note.value.trim() }); await refresh(); }, { done: "Đã chuyển yêu cầu" }))]);
  }
  const res = h("input", { maxlength: 2000, placeholder: "Kết quả xử lý (chỉ nội bộ)", "aria-label": "Kết quả xử lý" });
  add(wrap, [h("details", {}, h("summary", {}, "Đánh dấu đã giải quyết"), control("Kết quả", res),
    action("Đã giải quyết", async () => { await api("POST", `/support/${r.id}/resolve`, { note: res.value.trim() }); await refresh(); },
      { ask: "Đánh dấu yêu cầu đã giải quyết? Doanh nghiệp được mời đánh giá và có thể mở lại.", done: "Đã đánh dấu giải quyết" }))]);
  return wrap;
}

function copilotPanel(smeId, chat) {
  const out = h("div", {});
  const run = action("Tóm tắt và gợi ý trả lời", async () => {
    const r = await api("POST", `/smes/${encodeURIComponent(smeId)}/copilot`);
    const draft = h("textarea", { rows: 6, "aria-label": "Bản nháp gợi ý" }, r.draft);
    out.replaceChildren();
    add(out, [
      h("p", { class: "small" }, r.summary.headline),
      r.notes.length ? [h("h3", {}, "Cần lưu ý"), h("ul", { class: "small" }, r.notes.map((n) => h("li", {}, n)))] : null,
      h("h3", {}, "Bản nháp trả lời"), draft,
      h("p", { class: "small muted" }, r.draft_source === "model" ? "Mô hình AI soạn; đã kiểm không có số tự viết và không ngụ ý đã duyệt." : "Soạn theo mẫu từ dữ liệu hồ sơ. Điền chỗ […] trước khi gửi.",
        r.draft_problem ? " " + r.draft_problem + "." : ""),
      h("button", { type: "button", onclick: () => { chat.text.value = draft.value; chat.text.focus(); notify("Đã đưa bản nháp vào khung trả lời. Kiểm tra và sửa trước khi gửi"); } }, "Đưa vào khung trả lời")]);
  });
  return h("div", {}, h("h2", {}, "Trợ lý cho chuyên viên"), h("p", { class: "small muted" }, "Chỉ bạn thấy. Không có gì được gửi cho doanh nghiệp cho tới khi bạn bấm Gửi."), run, out);
}

function notePanel(smeId, chat) {
  const text = h("textarea", { rows: 3, maxlength: 4000, placeholder: "Ghi chú chỉ chuyên viên ngân hàng thấy", "aria-label": "Ghi chú nội bộ" });
  return h("div", {}, h("h2", {}, "Ghi chú nội bộ"), text,
    action("Lưu ghi chú", async () => {
      if (text.value.trim().length < 2) { invalid(text, "Nhập ghi chú"); throw new Error("Ghi chú không được để trống"); }
      await api("POST", `/smes/${encodeURIComponent(smeId)}/notes`, { body: text.value.trim() });
      text.value = "";
      await chat.refresh();
    }, { done: "Đã lưu ghi chú nội bộ" }));
}

export async function staffChatPage(smeId) {
  const t = await api("GET", `/smes/${encodeURIComponent(smeId)}/messages`);
  const rm = session.user.role === "RM";
  const side = h("aside", { class: "chat-side" });
  const head = h("span", {});
  const req = card();
  let chat;
  // Đổi trạng thái chỉ vẽ lại thẻ yêu cầu; bản nháp của trợ lý và ghi chú đang soạn được giữ nguyên
  const paint = (c, th) => {
    head.replaceChildren(stateChip(c));
    if (rm) req.replaceChildren(requestPanel(c, th, chat.refresh));
  };
  chat = chatBox(smeId, t, { staffView: true, onState: (c, n) => paint(c, { ...t, ...n }) });
  paint(t.conversation, t);
  if (rm) side.append(req, card(copilotPanel(smeId, chat)), card(notePanel(smeId, chat)));
  page({ title: t.sme_name, sub: [`${t.sme_id} · `, head], crumbs: [["#/trao-doi", "Hộp thư tư vấn"], [null, t.sme_id]],
    side: h("a", { class: "button", href: `#/ho-so/${encodeURIComponent(t.sme_id)}/du-lieu` }, "Mở hồ sơ") },
  h("div", { class: "chat-layout" }, card(chat.node), side));
}

// --- Thống kê cho quản trị ---
const minutes = (v) => (v === null || v === undefined ? "–" : v < 60 ? `${String(v).replace(".", ",")} phút` : `${(v / 60).toFixed(1).replace(".", ",")} giờ`);
const rate = (v) => (v === null || v === undefined ? "–" : (v * 100).toFixed(1).replace(".", ",") + "%");

export async function supportStatsPage(params) {
  const days = Number(params.get("ngay")) || 30;
  const s = await api("GET", `/admin/support/stats?days=${days}`);
  const nav = h("div", { class: "seg", role: "navigation", "aria-label": "Khoảng thời gian" },
    [7, 30, 90].map((d) => h("a", { href: `#/quan-tri/tu-van?ngay=${d}`, "aria-current": d === days ? "page" : null }, `${d} ngày`)));
  page({ title: "Tư vấn trực tuyến", sub: "Số liệu vận hành kênh trò chuyện AI–chuyên viên. Không gồm nội dung tin nhắn." }, nav,
    h("dl", { class: "kpis" }, [["Câu hỏi trợ lý AI tiếp nhận", s.ai_questions], ["AI tự trả lời", rate(s.ai_resolve_rate)], ["Chuyển chuyên viên", rate(s.handoff_rate)],
      ["Đang chờ tiếp nhận", s.waiting_now, s.waiting_now > 0], ["Hài lòng trung bình", s.rating_avg ? `${String(s.rating_avg).replace(".", ",")}/5 (${s.rating_count})` : "–"]]
      .map(([k, v, red]) => h("div", { class: "kpi" + (red ? " red" : "") }, h("dt", {}, k), h("dd", {}, v)))),
    h("div", { class: "grid2" },
      card(h("h2", {}, "Thời gian phản hồi"), facts([["Từ lúc chuyển tới lúc tiếp nhận", minutes(s.avg_accept_minutes)], ["Tới phản hồi đầu tiên của chuyên viên", minutes(s.avg_first_reply_minutes)],
        ["Tới khi giải quyết", minutes(s.avg_resolve_minutes)], ["Yêu cầu đang tư vấn", String(s.in_progress_now)], ["Đã giải quyết", String(s.resolved)], ["Số lần mở lại", String(s.reopened)]]),
      h("p", { class: "small muted" }, "Thời gian tính trên yêu cầu do khách hàng hoặc trợ lý AI mở; không tính hội thoại chuyên viên chủ động nhắn trước.")),
      card(h("h2", {}, "Lý do chuyển chuyên viên"), facts(s.by_reason.map((r) => [r.text, String(r.count)])),
        h("h3", {}, "Phân bố đánh giá"), facts(s.rating_dist.slice().reverse().map((r) => [`${r.stars} sao`, String(r.count)])))),
    h("p", { class: "small muted" }, "Cách tính: AI tự trả lời = số câu trợ lý trả lời ÷ số câu trợ lý tiếp nhận (trả lời hoặc chuyển). Câu doanh nghiệp gửi khi chuyên viên đang tư vấn không tính cho trợ lý."));
}
