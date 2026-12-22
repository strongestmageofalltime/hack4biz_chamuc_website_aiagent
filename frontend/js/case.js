// Hồ sơ SME dành cho RM; người duyệt xem cùng trang ở chế độ chỉ đọc.
import { NON_CREDIT, RATE_BASIS, SCOPE, action, api, consentOf, day, docOf, eligOf, facts, field, h, mil, money, msg, notify, num, pct, session, show, sourceText, stateOf, table, timingOf, tr, vnd, when } from "./ui.js";
import { balanceChart } from "./chart.js";
import { adviceView } from "./advice.js";

const TABS = [["du-lieu", "Dữ liệu"], ["du-bao", "Dự báo"], ["phuong-an", "Phương án"], ["tien-ve-tre", "Tiền về trễ"], ["tro-ly", "Trợ lý AI"], ["tu-van", "Tư vấn"]];
const isRm = () => session.user.role === "RM";
const optionName = (o) => o.legs.map((l) => l.name).join(" + ");

export async function listPage() {
  const input = h("input", { type: "search", placeholder: "Mã hoặc tên doanh nghiệp" });
  const out = h("div", {});
  let offset = 0;
  const load = async () => {
    const r = await api("GET", `/smes?limit=50&offset=${offset}&q=${encodeURIComponent(input.value)}`);
    out.replaceChildren(table(["Mã", "Doanh nghiệp", "Phạm vi", "Đồng ý dữ liệu", "Kết luận gần nhất", ">Nhu cầu vốn (đồng)", "Tư vấn"], r.items.map((s) => {
      const row = tr(h("a", { href: `#/ho-so/${s.id}/du-lieu` }, s.id), [s.name, s.source === "BTC_DATASET" && h("div", { class: "muted small" }, "Giả lập")], SCOPE[s.scope],
        consentOf(s.consent), s.verdict ? s.verdict.title : h("span", { class: "muted" }, "Chưa đánh giá"), num(s.need), s.advice_state ? stateOf(s.advice_state) : "–");
      row.className = "link";
      row.addEventListener("click", (e) => { if (!e.target.closest("a")) location.hash = `#/ho-so/${s.id}/du-lieu`; });
      return row;
    }), { empty: input.value ? "Không có hồ sơ nào khớp" : "Bạn chưa được phân công hồ sơ nào. Liên hệ quản trị viên." }),
    h("div", { class: "row" }, h("span", { class: "muted" }, `${r.total ? offset + 1 : 0} đến ${Math.min(offset + 50, r.total)} trong ${r.total} hồ sơ`),
      offset > 0 && h("button", { type: "button", onclick: () => { offset -= 50; load(); } }, "Trang trước"),
      offset + 50 < r.total && h("button", { type: "button", onclick: () => { offset += 50; load(); } }, "Trang sau")));
  };
  let t;
  input.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => { offset = 0; load().catch((e) => notify(e.message, true)); }, 250); });
  const name = h("input", { maxlength: 255 });
  const form = h("select", {}, ["TNHH", "TNHH MTV", "CP", "DNTN", "Hộ kinh doanh"].map((x) => h("option", {}, x)));
  const scope = h("select", {}, h("option", { value: "chi_vpbank" }, "Chỉ sản phẩm VPBank"), h("option", { value: "thi_truong" }, "Toàn thị trường"));
  show(h("h1", {}, "Hồ sơ phụ trách"), h("div", { class: "row" }, field("Tìm hồ sơ", input)), out,
    isRm() && h("details", {}, h("summary", {}, "Thêm khách hàng mới"), h("div", { class: "form" }, field("Tên doanh nghiệp", name), field("Loại hình", form), field("Phạm vi tư vấn", scope)),
      action("Tạo hồ sơ", async (key) => { const r = await api("POST", "/smes", { name: name.value, legal_form: form.value, scope: scope.value }, { key }); location.hash = `#/ho-so/${r.id}/du-lieu`; }, { primary: true })));
  await load();
}

export async function casePage(id, tab, arg) {
  const c = await api("GET", `/smes/${encodeURIComponent(id)}`);
  const a = c.last_assessment_id ? await api("GET", `/assessments/${c.last_assessment_id}`) : null;
  const reload = () => casePage(id, tab, arg);
  const body = h("div", {});
  show(h("div", { class: "row between" }, h("div", {}, h("h1", {}, c.name), h("div", { class: "muted" }, `${c.id}, ${c.legal_form}, ${SCOPE[c.scope]}. ${sourceText(c.source)}`)), consentOf(c.consent.state)),
    h("nav", { class: "tabs", "aria-label": "Các phần của hồ sơ" }, TABS.filter(([k]) => isRm() || k !== "tro-ly").map(([k, t]) => h("a", { href: `#/ho-so/${id}/${k}`, "aria-current": k === tab ? "page" : null }, t))), body);
  const put = (...x) => { body.replaceChildren(); body.append(...x.flat(Infinity).filter(Boolean)); };
  if (tab === "du-lieu") return put(dataTab(c, reload));
  if (tab === "tu-van") return put(await adviceTab(c, a, reload));
  if (!a) return put(noAssessment(c));
  const warn = a.stale && msg("wait", "Dữ liệu đã thay đổi sau lần đánh giá này. Hãy đánh giá lại trước khi dùng kết quả.");
  if (tab === "du-bao") return put(warn, forecastTab(a.result));
  if (tab === "phuong-an") return put(warn, optionsTab(c, a, reload));
  if (tab === "tien-ve-tre") return put(warn, delayTab(a));
  return put(warn, await aiTab(a));
}

function noAssessment(c) {
  return h("div", {}, msg("wait", c.consent.state !== "valid" ? "Cần ghi nhận văn bản đồng ý của khách hàng trước khi đánh giá." : !c.snapshot ? "Hồ sơ chưa có dữ liệu dòng tiền." : "Hồ sơ chưa được đánh giá."),
    h("a", { href: `#/ho-so/${c.id}/du-lieu` }, "Mở phần Dữ liệu"));
}

function dataTab(c, reload) {
  const out = [], today = new Date().toISOString().slice(0, 10);
  const k = c.consent, s = c.snapshot;
  out.push(h("h2", {}, "Đồng ý sử dụng dữ liệu"), k.id ? facts([["Tình trạng", consentOf(k.state)], ["Hiệu lực", `${day(k.granted_on)} đến ${day(k.expires_on)}`], ["Văn bản", k.evidence_ref], k.withdrawn_reason && ["Lý do rút", k.withdrawn_reason]]) : h("p", {}, "Chưa ghi nhận văn bản đồng ý nào. Không thể nhập dữ liệu hoặc đánh giá khi chưa có."));
  if (isRm()) {
    const from = h("input", { type: "date", value: today, max: today }), to = h("input", { type: "date" }), ref = h("input", { maxlength: 255 });
    to.value = new Date(Date.now() + 180 * 864e5).toISOString().slice(0, 10);
    out.push(h("details", { open: k.state !== "valid" }, h("summary", {}, k.id ? "Ghi nhận văn bản mới" : "Ghi nhận văn bản đồng ý"),
      h("div", { class: "form" }, field("Ngày đồng ý", from), field("Hết hạn", to), field("Số hoặc nơi lưu văn bản", ref)),
      action("Ghi nhận", async (key) => { await api("POST", `/smes/${c.id}/consents`, { granted_on: from.value, expires_on: to.value, evidence_ref: ref.value }, { key }); await reload(); }, { primary: true, done: "Đã ghi nhận đồng ý" })));
    if (k.id && k.state !== "withdrawn") {
      const why = h("input", { maxlength: 1000 });
      out.push(h("details", {}, h("summary", {}, "Khách hàng rút lại đồng ý"), h("p", {}, "Khi rút, khách hàng không còn xem được các bản tư vấn đã công bố và không thể đánh giá tiếp."), field("Lý do", why),
        h("div", { class: "row" }, action("Ghi nhận rút đồng ý", async () => { await api("POST", `/smes/${c.id}/consents/withdraw`, { reason: why.value }); await reload(); }, { done: "Đã ghi nhận" }))));
    }
  }
  out.push(h("h2", {}, "Dữ liệu dòng tiền"));
  if (s) out.push(facts([["Nguồn", s.source], ["Ngày chốt số liệu", day(s.as_of)], ["Phiên bản dữ liệu", s.version], ["Nhập lúc", when(s.created_at)]]), s.stale_days > 30 && msg("wait", `Số liệu chốt cách đây ${s.stale_days} ngày. Nên cập nhật trước khi tư vấn.`));
  else out.push(h("p", {}, "Chưa có dữ liệu. Tải file mẫu, điền lịch thu chi 26 tuần rồi nhập lại."));
  if (isRm() && c.source !== "BTC_DATASET") {
    const file = h("input", { type: "file", accept: ".xlsx" });
    out.push(h("div", { class: "row" }, h("a", { class: "button", href: "/api/v1/import-template" }, "Tải file mẫu"), field("File Excel đã điền", file),
      action("Kiểm tra và nhập", async () => {
        if (!file.files[0]) throw new Error("Chưa chọn file");
        const f = new FormData(); f.append("file", file.files[0]);
        const r = await api("POST", `/smes/${c.id}/imports`, f);
        notify(r.status === "ACCEPTED" ? "Đã nhập dữ liệu" : `File có ${r.report.error_count} lỗi, chưa nhập`, r.status !== "ACCEPTED");
        await reload();
      }, { primary: true })));
    c.imports.slice(0, 1).forEach((r) => out.push(msg(r.status === "ACCEPTED" ? "ok" : "bad", `${r.filename}: ${r.status === "ACCEPTED" ? "đã nhập" : "bị từ chối, " + r.report.error_count + " lỗi"}`),
      [...r.report.errors, ...r.report.warnings].length ? table(["Trang tính", ">Dòng", "Cột", "Vấn đề"], [...r.report.errors, ...r.report.warnings].map((e) => tr(e.sheet, h("td", { class: "num" }, e.row ?? "–"), e.column, e.message))) : ""));
  }
  if (isRm() && s) out.push(assessForm(c));
  if (c.data) {
    const p = c.data.profile, d = c.data;
    out.push(h("h2", {}, "Thông tin khách hàng"), facts([["Ngành", p.nganh || p.ma_nganh], ["Doanh thu 12 tháng", vnd(p.doanh_thu_12_thang_vnd)], ["Biên lợi nhuận gộp", pct(p.loi_nhuan_gop_pct)], ["Tiền khả dụng", vnd(p.tien_kha_dung_vnd)], ["Chi phí vận hành tháng", vnd(p.chi_phi_van_hanh_thang_vnd)], ["Nhóm nợ CIC", p.nhom_no_cic || "Cần xác minh"], ["Nợ quá hạn", p.no_qua_han === "1" ? "Có" : p.no_qua_han === "0" ? "Không" : "Cần xác minh"], ["Dư nợ hiện hữu", vnd(p.du_no_hien_huu_vnd)], ["Hạn mức chưa dùng", vnd(p.han_muc_chua_dung_vnd)], ["Ngân hàng chính", p.ngan_hang_chinh || "–"], ["Ngày chi quan trọng", day(p.ngay_chi_trong_yeu)]]));
    out.push(h("details", {}, h("summary", {}, `Phải thu còn mở (${d.receivables.length})`), table(["Hóa đơn", "Khách hàng", "Hạn", "Dự kiến thu", ">Số tiền (đồng)", "Xác nhận"], d.receivables.map((r) => tr(r.ref, r.counterparty, day(r.due), day(r.expected), num(r.amount), r.confirmed ? "Đã xác nhận" : "Chưa")))));
    out.push(h("details", {}, h("summary", {}, `Phải trả còn mở (${d.payables.length})`), table(["Hóa đơn", "Nhà cung cấp", "Hạn trả", ">Số tiền (đồng)", "Tình trạng"], d.payables.map((r) => tr(r.ref, r.counterparty, day(r.due), num(r.amount), r.status === "qua_han" ? "Quá hạn" : "Chưa đến hạn")))));
    out.push(h("details", {}, h("summary", {}, `Chi phí định kỳ (${d.recurring.length})`), table(["Khoản", ">Mỗi kỳ (đồng)", ">Ngày trong tháng"], d.recurring.map((r) => tr(r.name, num(r.amount), num(r.day)))), h("p", { class: "muted" }, "Đã nằm trong dự báo tuần, không cộng thêm. Dữ liệu ban tổ chức ghi rõ có lãi vay, chưa nói về nợ gốc: cần xác nhận với khách hàng.")));
    out.push(h("details", {}, h("summary", {}, `Kết quả kinh doanh theo tháng (${d.monthly.length})`), table(["Tháng", ">Doanh thu", ">Giá vốn", ">Chi phí vận hành", ">EBITDA"], d.monthly.map((m) => tr(m.month, num(m.revenue), num(m.cogs), num(m.opex), num(m.ebitda))))));
  }
  return out;
}

function assessForm(c, params) {
  const p = params || {};
  const defer = h("input", { type: "number", min: 1, max: 120, value: p.defer_days ?? 30 }), disc = h("input", { type: "number", min: 0, max: 50, step: "0.1", value: Number(p.early_discount ?? 0.02) * 100 });
  return h("div", { class: "row" }, field("Số ngày xin lùi hạn trả", defer), field("Chiết khấu khi khách trả sớm (%)", disc, "giả định"),
    action(c.last_assessment_id ? "Đánh giá lại" : "Đánh giá nhu cầu vốn", async (key) => {
      await runAssess(c.id, { ...p, defer_days: Number(defer.value), early_discount: String(Number(disc.value) / 100) }, key);
      location.hash = `#/ho-so/${c.id}/du-bao`;
    }, { primary: true }));
}

const runAssess = (id, params, key) => api("POST", `/smes/${id}/assessments`, params, { key });

function verdictBlock(r) {
  const p = r.position;
  return [h("div", { class: "verdict" }, h("strong", {}, r.verdict.title), r.verdict.reasons.map((x) => h("p", {}, x))),
    p && facts([["Thiếu tiền thật", vnd(p.deficit), "Phần số dư âm sâu nhất"], ["Nhu cầu gồm tiền dự phòng", vnd(p.need)], ["Mức tiền an toàn", vnd(p.buffer), "Cao hơn giữa 30 triệu và 14 ngày chi phí vận hành"], ["Tuần âm đầu tiên", p.first_negative_week ? "Tuần " + p.first_negative_week : "Không có"], ["Đáy", `${vnd(p.min_balance)}, tuần ${p.trough_week}`], ["Phục hồi", p.episodes.length ? (p.recovers ? "Tuần " + p.episodes.at(-1).recovery_week : "Ngoài kỳ quan sát") : "Không bị âm"]])];
}

function forecastTab(r) {
  if (!r.position) return verdictBlock(r);
  const rec = r.recommendation, top = rec && (rec.kind === "loan" ? r.options[rec.index] : r.non_credit[rec.index]);
  return [verdictBlock(r), h("h2", {}, "Số dư cuối tuần"), balanceChart(r.weeks, r.position.buffer, top?.balances, "Theo khuyến nghị"),
    r.position.episodes.length > 1 && table(["Đợt thiếu", "Từ tuần", "Đến tuần", ">Đáy (đồng)", "Phục hồi"], r.position.episodes.map((e, i) => tr(i + 1, e.start_week, e.end_week, num(e.trough), e.recovery_week ? "Tuần " + e.recovery_week : "Ngoài kỳ quan sát"))),
    r.intraweek.available ? r.intraweek.warnings.map((w) => msg("wait", `Tuần ${w.week} kết thúc dương nhưng ngày ${day(w.date)} số dư xuống ${vnd(w.balance)} vì khoản ${w.item_ref}.`)) : h("p", { class: "muted" }, "Dữ liệu chỉ có tổng theo tuần nên chưa kiểm được ngày nào trong tuần bị âm."),
    h("h2", {}, "Dấu hiệu gây thiếu tiền"), r.causes.length ? h("ul", {}, r.causes.map((c) => h("li", {}, c.text, ": ", c.evidence.map((k) => r.evidence[k]).map((e) => `${e.label} ${showValue(e)}`).join("; ")))) : h("p", {}, "Không có dấu hiệu bất thường trong dữ liệu."),
    h("p", { class: "muted" }, "Tính từ số liệu, RM cần xác minh nguyên nhân với khách hàng."),
    h("h2", {}, "Bảng 26 tuần"), table(["Tuần", "Thời gian", ">Thu (đồng)", ">Chi (đồng)", ">Số dư cuối (đồng)", top && ">Theo khuyến nghị (đồng)"].filter(Boolean), r.weeks.map((w, i) => tr(w.index, `${day(w.start)} đến ${day(w.end)}`, num(w.inflow), num(w.outflow), num(w.balance), ...(top ? [num(top.balances[i])] : []))))];
}

export function showValue(e) {
  if (e.unit === "VND") return vnd(e.value);
  if (e.unit === "date") return day(e.value);
  if (e.unit === "ratio") return pct(e.value, 1);
  return { week: `tuần ${e.value}`, days: `${e.value} ngày` }[e.unit] || String(e.value);
}

function optionsTab(c, a, reload) {
  const r = a.result, rec = r.recommendation, out = [verdictBlock(r)];
  if (!r.position || r.verdict.code === "no_gap") return [out, eligTable(r)];
  if (rec) {
    const o = rec.kind === "loan" ? r.options[rec.index] : null, n = o ? null : r.non_credit[rec.index];
    out.push(h("h2", {}, "Khuyến nghị"));
    if (o) out.push(facts([["Phương án", `${optionName(o)} (${o.providers.join(", ")})`], ["Số tiền", vnd(o.principal)], ["Nhận tiền", o.legs.map((l) => day(l.draw)).join(", ")], ["Trả nợ", `${day(o.receipt.on)}, từ ${o.receipt.label}`], ["Lãi và phí", vnd(o.cost)], ["Tổng phải trả", vnd(o.total_due)]]));
    if (n) out.push(facts([["Biện pháp", NON_CREDIT[n.kind]], ["Hóa đơn", n.ref], ["Số tiền", vnd(n.amount)], ["Dời từ", day(n.from)], ["Đến", day(n.to)], ["Chi phí", vnd(n.cost)]]));
    if (rec.conditions.length) out.push(h("h3", {}, "Điều kiện cần có trước"), h("ul", {}, rec.conditions.map((x) => h("li", {}, x))));
    if (rec.risks.length) out.push(h("h3", {}, "Rủi ro"), h("ul", {}, rec.risks.map((x) => h("li", {}, x))));
    if (rec.benefit) out.push(h("h3", {}, "Lợi ích ước tính"), h("p", {}, `Lợi nhuận gộp giữ được khoảng ${vnd(rec.benefit.gross_profit)}, trừ chi phí còn ${vnd(rec.benefit.net)}. `, h("span", { class: "muted" }, rec.benefit.note)));
    if (rec.documents.length) out.push(h("details", {}, h("summary", {}, `Giấy tờ (${rec.documents.filter((d) => d.status !== "co_san").length} mục cần bổ sung hoặc xác minh)`), table(["Giấy tờ", "Tình trạng", "Căn cứ"], rec.documents.map((d) => tr(d.name, docOf(d.status), d.source)))));
  }
  const alt = r.home_bank_alternative;
  if (alt) {
    const o = alt.option === null ? null : r.options[alt.option];
    out.push(h("h2", {}, `Phương án ${alt.bank} gần nhất`), o ? h("p", {}, `${optionName(o)}: ${vnd(o.principal)}, lãi và phí ${vnd(o.cost)}.`,
      alt.extra_cost !== undefined && ` Chênh lệch chi phí so với phương án đứng đầu: ${vnd(alt.extra_cost)}.`, alt.break_even_rate && ` Bằng giá nếu lãi suất còn ${pct(alt.break_even_rate)}/năm.`) : null,
      alt.blocking.length && h("ul", {}, alt.blocking.map((x) => h("li", {}, x))));
  }
  out.push(h("h2", {}, "So sánh phương án vay"), table(["", "Phương án", ">Số tiền (đồng)", ">Lãi/năm và phí", "Nhận và trả", ">Tổng chi phí (đồng)", ">Đáy sau vay (đồng)", "Kịp ngày", "Vướng mắc"], r.options.map((o, i) => {
    const l = o.legs, row = tr(h("th", { scope: "row" }, i + 1), [optionName(o), h("div", { class: "muted small" }, o.providers.join(", "))], num(o.principal), h("td", { class: "num" }, l.map((x) => h("div", {}, `${pct(x.rate)}, phí ${pct(x.fee_rate)}`)), h("div", { class: "muted small" }, RATE_BASIS[l[0].rate_basis])),
      o.receipt ? [`${day(l[0].draw)} đến ${day(o.receipt.on)}`, h("div", { class: "muted small" }, `${l[0].days} ngày. ${o.receipt.label}`)] : "Không có nguồn trả nợ", num(o.cost), num(o.min_balance), timingOf(o.timing),
      [...o.problems, !o.covers && `Còn thiếu ${money(o.shortfall)} đồng`].filter(Boolean).map((x) => h("div", {}, x)));
    if (rec?.kind === "loan" && rec.index === i) row.className = "top-row";
    return row;
  }), { empty: "Không có sản phẩm nào đủ điều kiện hồ sơ." }), h("p", { class: "muted" }, "Lãi suất trong danh mục phần lớn là minh họa. Thứ tự: đủ tiền, kịp ngày, có nguồn trả nợ, rồi chi phí thấp nhất."));
  out.push(h("h2", {}, "Biện pháp không cần vay"), table(["Biện pháp", "Hóa đơn", "Đối tác", ">Số tiền (đồng)", "Dời từ", "Đến", ">Chi phí (đồng)", ">Đáy mới (đồng)", "Kết quả", "Thỏa thuận"], r.non_credit.map((n) => tr(NON_CREDIT[n.kind], n.ref, n.counterparty, num(n.amount), day(n.from), day(n.to), num(n.cost), num(n.min_balance), n.covers ? "Đủ, không cần vay" : n.clears_deficit ? "Hết âm, dưới mức an toàn" : "Chưa đủ", n.agreed ? "Đã đồng ý" : "Chưa hỏi")), { empty: "Không có hóa đơn nào phù hợp để dời ngày." }));
  if (isRm()) out.push(updateForm(c, r, reload));
  out.push(eligTable(r));
  return out;
}

function updateForm(c, r, reload) {
  const p = r.params, prods = r.eligibility.filter((e) => e.status === "du_dieu_kien");
  const which = h("select", {}, h("option", { value: "" }, "Chọn sản phẩm"), prods.map((e) => h("option", { value: e.product_id }, `${e.name} (${e.provider})`)));
  const rate = h("input", { type: "number", step: "0.01", min: 0, max: 100 }), fee = h("input", { type: "number", step: "0.01", min: 0, max: 99, value: 0 }), src = h("input", { maxlength: 200, placeholder: "Ví dụ: báo giá ngày 22/12" });
  const up = h("input", { type: "checkbox" }), time = h("input", { type: "checkbox", checked: p.time_confirmed }), loss = h("input", { type: "checkbox", checked: p.structural_confirmed });
  const agreed = r.non_credit.map((n) => [n.ref, h("input", { type: "checkbox", checked: p.agreed.includes(n.ref) }), n]);
  const quotes = Object.entries(p.quotes);
  return h("details", {}, h("summary", {}, "Cập nhật báo giá và thỏa thuận"),
    quotes.length > 0 && h("ul", {}, quotes.map(([k, q]) => h("li", {}, `${k}: lãi ${pct(q.rate)}, phí ${pct(q.fee)}${q.fee_upfront ? " trừ trước" : ""}. ${q.source || ""}`))),
    h("div", { class: "form" }, field("Sản phẩm có báo giá", which), field("Lãi suất năm (%)", rate), field("Phí (%)", fee), field("Nguồn báo giá", src)),
    h("label", { class: "check" }, up, "Phí trừ ngay khi giải ngân"),
    agreed.map(([, box, n]) => h("label", { class: "check" }, box, `Đối tác đã đồng ý: ${NON_CREDIT[n.kind].toLowerCase()}, hóa đơn ${n.ref}`)),
    h("label", { class: "check" }, time, "Đã xác nhận giờ tiền về kịp khoản chi"), r.verdict.code === "do_not_borrow" && h("label", { class: "check" }, loss, "Đã xác nhận với khách hàng về tình trạng lỗ kéo dài"),
    h("div", { class: "row" }, action("Tính lại", async (key) => {
      const q = { ...p.quotes };
      if (which.value) {
        if (rate.value === "" || src.value.trim().length < 3) throw new Error("Báo giá cần có lãi suất và nguồn");
        q[which.value] = { rate: String(Number(rate.value) / 100), fee: String(Number(fee.value || 0) / 100), fee_upfront: up.checked, source: src.value };
      }
      const hidden = p.agreed.filter((x) => !agreed.some(([k]) => k === x));
      await runAssess(c.id, { ...p, quotes: q, agreed: [...hidden, ...agreed.filter(([, b]) => b.checked).map(([k]) => k)], time_confirmed: time.checked, structural_confirmed: loss.checked }, key);
      await reload();
    }, { primary: true, done: "Đã tính lại" })));
}

function eligTable(r) {
  return h("details", {}, h("summary", {}, `Điều kiện từng sản phẩm (${r.eligibility.filter((e) => e.status === "du_dieu_kien").length}/${r.eligibility.length} đủ điều kiện hồ sơ)`),
    table(["Sản phẩm", "Đơn vị", "Kết quả", "Lý do"], r.eligibility.map((e) => tr([e.name, h("div", { class: "muted small" }, e.product_id)], e.provider, eligOf(e.status), e.reasons.map((x) => h("div", {}, `${x.text} (điều kiện ${x.condition})`))))));
}

function delayTab(a) {
  const r = a.result, usable = r.options.map((o, i) => [o, i]).filter(([o]) => o.receipt);
  if (!usable.length) return [msg("wait", "Chưa có phương án vay nào có nguồn trả nợ để kiểm tra.")];
  const pick = h("select", {}, usable.map(([o, i]) => h("option", { value: i }, `${optionName(o)}: ${o.receipt.label}`)));
  if (r.recommendation?.kind === "loan") pick.value = r.recommendation.index;
  const days = h("input", { value: "7, 14, 30" }), out = h("div", {});
  const run = async () => {
    const list = days.value.split(/[,;\s]+/).filter(Boolean).map(Number);
    if (!list.length || list.length > 6 || list.some((d) => !Number.isInteger(d) || d < 0 || d > 365)) throw new Error("Nhập từ 1 đến 6 số ngày, mỗi số từ 0 đến 365");
    const t = await api("POST", `/assessments/${a.id}/delay-test`, { option_index: Number(pick.value), days: list });
    const z = t.first_breach.zero, b = t.first_breach.buffer, o = r.options[pick.value];
    out.replaceChildren(h("p", {}, `Khoản thu ${vnd(t.receipt.amount)} dự kiến ngày ${day(t.receipt.on)}. Khoản vay vẫn phải trả đúng ngày này.`), h("p", { class: "muted" }, "Phép thử tính theo số dư cuối tuần. Trễ vài ngày trong cùng tuần vẫn có thể thiếu tiền đúng ngày trả nợ."),
      msg(z ? "wait" : "ok", z ? `Trễ từ ${z.days} ngày: số dư âm ở tuần ${z.week}.` : "Không có mức trễ nào trong 26 tuần làm số dư âm.", b ? `Trễ từ ${b.days} ngày: xuống dưới mức an toàn ở tuần ${b.week}.` : ""),
      table([">Trễ (ngày)", "Ngày thu mới", "Chuyển tuần", ">Đáy (đồng)", "Tuần đáy", "Các tuần âm", ">Chưa thu trong kỳ (đồng)"], t.scenarios.map((s) => tr(num(s.days), day(s.new_date), s.new_week === null ? `${s.old_week} sang ngoài kỳ` : `${s.old_week} sang ${s.new_week}`, num(s.min_balance), s.trough_week, s.negative_weeks.join(", ") || "Không", num(s.uncollected)))),
      h("h2", {}, `Số dư khi trễ ${t.scenarios.at(-1).days} ngày`), balanceChart(r.weeks.map((w, i) => ({ ...w, balance: o.balances[i] })), r.position.buffer, t.scenarios.at(-1).balances, "Khi trễ", "Tiền về đúng hạn"));
  };
  const btn = action("Kiểm tra", run, { primary: true });
  setTimeout(() => btn.click());
  return [h("div", { class: "row" }, field("Phương án và nguồn trả nợ", pick), field("Số ngày trễ", days), btn), out];
}

async function aiTab(a) {
  const st = await api("GET", "/ai/status"), r = a.result;
  if (!st.connected) return [msg("wait", h("p", {}, h("strong", {}, "Trợ lý AI chưa kết nối.")), "Máy chủ chưa có khóa API nên chưa thể trả lời câu hỏi. Các số liệu đã kiểm chứng vẫn dùng được bên dưới và ở các phần khác."), evidenceTable(r)];
  const q = h("textarea", { maxlength: 1000 }), days = h("input", { placeholder: "Ví dụ: 7, 14" }), out = h("div", { "aria-live": "polite" });
  const samples = ["Vì sao khách hàng thiếu tiền và cần hỏi thêm điều gì?", "Vì sao chọn phương án này, còn cách nào không phải vay?", "Rủi ro lớn nhất của nguồn trả nợ là gì?"];
  return [h("p", { class: "muted" }, `Mô hình ${st.model}. Tên khách hàng, đối tác, mã số thuế và số tài khoản được che trước khi gửi. Mọi con số do máy chủ điền từ dẫn chứng.`),
    h("div", { class: "row" }, samples.map((t) => h("button", { type: "button", onclick: () => { q.value = t; q.focus(); } }, t))),
    field("Câu hỏi", q), h("div", { class: "row" }, field("Số ngày trễ cho phép thử", days, "nếu cần"), action("Hỏi", async () => {
      out.replaceChildren(h("p", {}, "Đang phân tích…"));
      try {
        const res = await api("POST", `/assessments/${a.id}/ask`, { question: q.value, confirmed_days: days.value.split(/[,;\s]+/).filter(Boolean).map(Number) });
        out.replaceChildren(res.status === "ok" ? h("div", { class: "answer pre" }, res.segments.map((s) => (s.ref ? h("span", { class: "ref", title: `${s.label}. Nguồn: ${s.source}` }, s.text) : s.text)))
          : msg("bad", "Câu trả lời của mô hình không qua được bước kiểm chứng nên không hiển thị.", res.problem));
      } catch (e) { out.replaceChildren(msg("bad", e.message)); }
    }, { primary: true })), out, evidenceTable(r)];
}

const evidenceTable = (r) => h("details", { open: true }, h("summary", {}, "Số liệu đã kiểm chứng"), table(["Mã", "Nội dung", "Giá trị", "Nguồn", "Cách tính"], Object.entries(r.evidence).filter(([, e]) => !e.label.startsWith("Số dư cuối tuần") || e.label.endsWith(" 26")).map(([k, e]) => tr(k, e.label, h("td", { class: "num" }, showValue(e)), e.source, e.formula))));

// Bản nháp ghép từ số liệu đã tính, không phải do AI viết. RM sửa trước khi trình.
function draftText(r, idx) {
  const p = r.position, o = idx === null ? null : r.options[idx], t = [];
  if (p.deficit) t.push(`Theo số liệu chốt ngày ${day(r.as_of)}, tài khoản của doanh nghiệp dự kiến bị âm từ tuần ${p.first_negative_week}, mức thiếu lớn nhất khoảng ${mil(p.deficit)} đồng ở tuần ${p.trough_week}.`);
  else t.push(`Theo số liệu chốt ngày ${day(r.as_of)}, tài khoản của doanh nghiệp không bị âm trong 26 tuần tới.`);
  if (o) t.push(`Phương án nên xem xét là ${optionName(o)}, số tiền khoảng ${mil(o.principal)} đồng, nhận ngày ${day(o.legs[0].draw)}. Lãi và phí ước tính ${mil(o.cost)} đồng.`, `Nguồn trả nợ dự kiến là ${o.receipt.label[0].toLowerCase() + o.receipt.label.slice(1)} vào ngày ${day(o.receipt.on)}. Nếu khoản này về trễ, doanh nghiệp cần báo ngay cho ngân hàng.`);
  else t.push(...r.verdict.reasons.filter((x) => !x.startsWith("RM ")).map((x) => x + "."));
  return t.join("\n");
}

async function adviceTab(c, a, reload) {
  const list = await api("GET", `/advices?sme_id=${encodeURIComponent(c.id)}`), out = [];
  const open = list.find((x) => ["DRAFT", "PENDING_REVIEW", "APPROVED"].includes(x.state));
  if (isRm() && !open) {
    if (!a) out.push(noAssessment(c));
    else if (a.stale) out.push(msg("wait", "Dữ liệu đã đổi. Đánh giá lại trước khi soạn tư vấn."));
    else if (a.result.verdict.code === "insufficient_data") out.push(msg("wait", ...a.result.verdict.reasons));
    else out.push(composeForm(a, reload));
  }
  list.forEach((x) => out.push(adviceView(x, reload)));
  if (!list.length && !isRm()) out.push(h("p", {}, "Hồ sơ chưa có bản tư vấn nào."));
  return out;
}

function composeForm(a, reload) {
  const r = a.result, rec = r.recommendation, loanOk = !["no_gap", "do_not_borrow", "insufficient_data"].includes(r.verdict.code);
  const def = rec?.kind === "loan" ? String(rec.index) : "";
  const pick = h("select", {}, h("option", { value: "" }, "Không đề xuất vay"), loanOk && r.options.map((o, i) => !o.problems.length && h("option", { value: i }, `${optionName(o)}, ${mil(o.principal)}${String(i) === def ? " (đứng đầu)" : ""}`)));
  pick.value = def;
  const text = h("textarea", { maxlength: 5000 }), why = h("input", { maxlength: 1000 });
  const whyBox = field("Lý do chọn khác phương án đứng đầu", why);
  const idx = () => (pick.value === "" ? null : Number(pick.value));
  const sync = () => { whyBox.hidden = idx() === null || pick.value === def; text.value = draftText(r, idx()); };
  pick.addEventListener("change", sync);
  sync();
  return h("section", {}, h("h2", {}, "Soạn bản tư vấn mới"), field("Phương án đề xuất", pick), whyBox, field("Lời giải thích cho khách hàng", text, "bản nháp ghép từ số liệu, hãy sửa lại cho đúng tình huống"),
    h("div", { class: "row" }, action("Lưu bản nháp", async (key) => { await api("POST", `/assessments/${a.id}/advice`, { option_index: idx(), message: text.value, override_reason: whyBox.hidden ? "" : why.value }, { key }); await reload(); }, { primary: true, done: "Đã lưu bản nháp" })));
}
