// Website công khai và các màn hình tài khoản: đăng nhập, đăng ký doanh nghiệp, quên và đặt lại mật khẩu.
import { api, control, googleMark, h, invalid, msg, session, show } from "./ui.js";
import { HOME } from "./shell.js";

let options = null;
async function authOptions() {
  if (!options) { try { options = await api("GET", "/auth/options"); } catch { options = { google: false, legal_forms: ["TNHH", "TNHH MTV", "CP", "DNTN", "Hộ kinh doanh"] }; } }
  return options;
}

const section = (cls, ...c) => h("section", { class: "section " + cls }, h("div", { class: "wrap" }, c));
const STEPS = [
  ["Đăng ký", "Doanh nghiệp đăng ký bằng mã số thuế, đồng ý chính sách sử dụng dữ liệu."],
  ["Ngân hàng duyệt", "Quản trị viên kiểm tra, mở hồ sơ và phân công chuyên viên (RM) phụ trách."],
  ["Gửi dữ liệu", "Doanh nghiệp gửi file Excel theo mẫu. RM kiểm tra và ghi nhận văn bản đồng ý."],
  ["Phân tích và duyệt", "RM dự báo dòng tiền, so sánh phương án, soạn bản tư vấn. Một RM khác duyệt."],
  ["Nhận tư vấn", "Doanh nghiệp đọc bản tư vấn, hỏi lại chuyên viên ngay trên hệ thống."],
];

export function homePage() {
  show(
    h("section", { class: "hero" }, h("div", { class: "wrap" },
      h("div", {}, h("h1", {}, "Biết trước tuần nào thiếu tiền, và cách bù rẻ nhất"),
        h("p", { class: "lead" }, "CapitalFlow AI dự báo số dư tiền của doanh nghiệp theo từng tuần trong 26 tuần tới, tính số tiền cần bù và so sánh sản phẩm tài trợ với các cách không cần vay như lùi hạn trả nhà cung cấp hay thu tiền khách sớm."),
        h("div", { class: "row" }, session.user ? h("a", { class: "button primary", href: HOME[session.user.role] }, "Vào cổng làm việc")
          : [h("a", { class: "button primary", href: "#/dang-ky" }, "Đăng ký doanh nghiệp"), h("a", { class: "button", href: "#/dang-nhap" }, "Đăng nhập")])),
      h("div", { class: "panel-dark" }, h("h2", {}, "Bản tư vấn trả lời ba câu hỏi"),
        h("ul", { class: "rows-dark" }, [["1", "Cần bao nhiêu và vào tuần nào", "Số dư thấp nhất, tuần chạm đáy, khi nào tiền về lại mức an toàn."],
          ["2", "Vay hay không cần vay", "Đối chiếu 10 điều kiện của từng sản phẩm và chi phí của cách lùi hạn, thu sớm."],
          ["3", "Kịp giải ngân hay không", "Đếm ngày làm việc tới hạn chi, cảnh báo giấy tờ còn thiếu."]]
          .map(([n, t, d]) => h("li", {}, h("span", { class: "n" }, n), h("span", {}, h("b", {}, t), h("small", {}, d)))))))),
    section("", h("h2", { class: "big" }, "Quy trình làm việc"), h("p", { class: "lead" }, "Mỗi bước có người chịu trách nhiệm và được ghi nhật ký. Doanh nghiệp theo dõi được trạng thái ngay trong cổng."),
      h("ol", { class: "steps" }, STEPS.map(([t, d], i) => h("li", {}, h("span", { class: "k" }, `Bước ${i + 1}`), h("b", {}, t), h("p", {}, d))))),
    section("alt", h("div", { class: "split" },
      h("div", {}, h("h2", { class: "big" }, "Dữ liệu của doanh nghiệp được giữ chặt"),
        h("p", { class: "lead" }, "Chỉ chuyên viên được phân công mới mở được hồ sơ. Dữ liệu chỉ dùng cho mục đích tư vấn vốn lưu động và chỉ sau khi doanh nghiệp đồng ý."),
        h("a", { class: "button", href: "#/chinh-sach" }, "Đọc chính sách sử dụng dữ liệu")),
      h("dl", { class: "qa" }, [["Phân quyền", "Mỗi tài khoản doanh nghiệp chỉ thấy hồ sơ của mình. RM chỉ thấy hồ sơ được phân công."],
        ["Hai người kiểm soát", "Bản tư vấn phải được một RM khác duyệt trước khi công bố cho doanh nghiệp."],
        ["Trợ lý AI có kiểm soát", "Tên, mã số thuế, số tài khoản được che trước khi gửi AI. Số liệu trong câu trả lời do hệ thống điền."],
        ["Truy vết", "Đăng nhập, gửi dữ liệu, duyệt, công bố đều có nhật ký kèm mã truy vết."]].map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))))),
    h("section", { class: "band" }, h("div", { class: "wrap" }, h("h2", {}, "Doanh nghiệp của bạn cần dự báo dòng tiền?"),
      h("a", { class: "button", href: session.user ? HOME[session.user.role] : "#/dang-ky" }, session.user ? "Vào cổng làm việc" : "Đăng ký ngay"))));
}

export function solutionPage() {
  const block = (title, lead, items) => h("div", { class: "card" }, h("h2", {}, title), h("p", {}, lead), h("ul", {}, items.map((t) => h("li", {}, t))));
  show(section("", h("h1", { class: "big" }, "Giải pháp"), h("p", { class: "lead" }, "Một quy trình tư vấn vốn lưu động trọn vẹn, từ số liệu thô của doanh nghiệp tới bản tư vấn đã được duyệt."),
    h("div", { class: "grid2" },
      block("Dự báo dòng tiền 26 tuần", "Ghép lịch thu chi, khoản phải thu, phải trả và chi phí định kỳ thành số dư cuối từng tuần.",
        ["Tìm tuần chạm đáy và số tiền thiếu so với mức an toàn", "Tính số tuần tới khi tiền về lại", "Xem từng khoản làm số dư thay đổi"]),
      block("So sánh sản phẩm tài trợ", "Đối chiếu từng sản phẩm trong danh mục với hồ sơ doanh nghiệp.",
        ["10 tiêu chí điều kiện cho mỗi sản phẩm", "Chi phí ước tính theo lãi suất và phí", "Đủ, không đủ, hoặc cần xác minh, có nêu lý do"]),
      block("Cách không cần vay", "Nhiều khi doanh nghiệp không cần vay nếu điều chỉnh thời điểm thu chi.",
        ["Lùi hạn trả nhà cung cấp, kiểm tra trễ bao nhiêu ngày thì vẫn an toàn", "Đề nghị khách hàng trả sớm có chiết khấu", "So chi phí với phương án vay"]),
      block("Bản tư vấn có kiểm soát", "Chuyên viên soạn, một chuyên viên khác duyệt, rồi mới công bố.",
        ["Không tự duyệt bản của chính mình", "Có lịch sử các bản cũ", "Doanh nghiệp hỏi lại ngay trên hệ thống, có email báo khi có phản hồi"]))));
}

export function processPage() {
  show(section("", h("h1", { class: "big" }, "Quy trình làm việc"), h("p", { class: "lead" }, "Năm bước từ khi đăng ký tới khi nhận bản tư vấn."),
    h("ol", { class: "steps" }, STEPS.map(([t, d], i) => h("li", {}, h("span", { class: "k" }, `Bước ${i + 1}`), h("b", {}, t), h("p", {}, d)))),
    h("div", { class: "card" }, h("h2", {}, "Trạng thái của file dữ liệu"),
      h("dl", { class: "qa" }, [["Sai mẫu, cần sửa", "Hệ thống kiểm file ngay khi gửi và chỉ rõ trang tính, dòng, cột bị lỗi. Doanh nghiệp sửa rồi gửi lại."],
        ["Chờ RM kiểm tra", "File đúng mẫu, đang chờ chuyên viên phụ trách xem."],
        ["Đã dùng để phân tích", "RM chấp nhận, file thành bộ số liệu mới của hồ sơ."],
        ["RM từ chối", "RM ghi lý do. Doanh nghiệp nhận thông báo và email."]].map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))))));
}

export function policyBox(p) {
  return h("div", { class: "policy", tabindex: "0", role: "region", "aria-label": p.title },
    p.sections.map((s) => [h("h3", {}, s.heading), h("ul", {}, s.items.map((t) => h("li", {}, t)))]),
    h("p", { class: "small muted" }, `Phiên bản ${p.version}, hiệu lực từ ${p.effective.split("-").reverse().join("/")}.`));
}

export async function policyPage() {
  const p = await api("GET", "/policy");
  show(section("", h("div", { class: "doc" }, h("h1", { class: "big" }, p.title), h("p", { class: "lead" }, `Phiên bản ${p.version}, hiệu lực từ ${p.effective.split("-").reverse().join("/")}.`),
    p.sections.map((s) => [h("h2", {}, s.heading), h("ul", {}, s.items.map((t) => h("li", {}, t)))]))));
}

// --- Khung trang tài khoản: khối tối bên trái, biểu mẫu bên phải ---
function authFrame(title, sub, body, { wide = false } = {}) {
  show(h("div", { class: "auth2" },
    h("aside", { class: "art" }, h("h2", {}, "Tư vấn vốn lưu động cho doanh nghiệp nhỏ và vừa"),
      h("p", { class: "more" }, "Dự báo dòng tiền 26 tuần, so sánh sản phẩm tài trợ với các cách không cần vay. Bản tư vấn được chuyên viên thứ hai duyệt trước khi gửi doanh nghiệp."),
      h("ul", { class: "rows-dark more" }, [["Không chia sẻ mật khẩu", "Ngân hàng không bao giờ hỏi mật khẩu của bạn, kể cả qua điện thoại."],
        ["Kiểm tra địa chỉ trang", "Chỉ đăng nhập trên địa chỉ của hệ thống. Phiên tự hết hạn sau 8 giờ."],
        ["Đây không phải quyết định tín dụng", "Kết quả là nội dung tư vấn. Ngân hàng thẩm định theo quy trình riêng."]]
        .map(([t, d]) => h("li", {}, h("span", {}, h("b", {}, t), h("small", {}, d))))),
      h("p", { class: "note more" }, "Dữ liệu trong hệ thống là dữ liệu giả lập phục vụ Hack4Biz.")),
    h("div", { class: "pane" + (wide ? " wide" : "") }, h("div", {}, h("h1", {}, title), sub && h("p", { class: "sub" }, sub), body))));
}

const GOOGLE_ERR = { "google-huy": "Đăng nhập Google chưa hoàn tất. Thử lại.", "google-chua-co-tai-khoan": "Email Google này chưa gắn với tài khoản nào. Đăng nhập bằng mật khẩu rồi cập nhật email trong mục Tài khoản của tôi, hoặc đăng ký doanh nghiệp.",
  "google-loi": "Không xác thực được với Google. Thử lại sau.", "google-tat": "Đăng nhập Google chưa được cấu hình." };

export async function loginPage(params, done) {
  const opt = await authOptions();
  const user = h("input", { autocomplete: "username", required: true, maxlength: 254 }), pass = h("input", { type: "password", autocomplete: "current-password", required: true, maxlength: 128 });
  const error = h("div", { role: "alert" }, GOOGLE_ERR[params.get("loi")] && msg("bad", GOOGLE_ERR[params.get("loi")]));
  const btn = h("button", { class: "primary" }, "Đăng nhập");
  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    invalid(user, user.value.trim() ? "" : "Nhập tên đăng nhập hoặc email");
    invalid(pass, pass.value ? "" : "Nhập mật khẩu");
    if (!user.value.trim()) return user.focus();
    if (!pass.value) return pass.focus();
    btn.disabled = true;
    btn.textContent = "Đang đăng nhập…";
    try { session.user = await api("POST", "/auth/login", { username: user.value, password: pass.value }); done(); }
    catch (err) { pass.value = ""; error.replaceChildren(msg(err.code === "REGISTRATION_PENDING" ? "wait" : "bad", err.message)); pass.focus(); }
    finally { btn.disabled = false; btn.textContent = "Đăng nhập"; }
  } }, error, control("Tên đăng nhập hoặc email", user), control("Mật khẩu", pass),
    h("div", { class: "row between" }, h("span", {}), h("a", { href: "#/quen-mat-khau" }, "Quên mật khẩu?")), btn,
    opt.google && [h("div", { class: "or" }, "hoặc"), h("a", { class: "button google", href: "/api/v1/auth/google/start" }, googleMark(), "Đăng nhập bằng Google")],
    h("p", { class: "muted" }, "Doanh nghiệp chưa có tài khoản? ", h("a", { href: "#/dang-ky" }, "Đăng ký doanh nghiệp")));
  authFrame("Đăng nhập", "Dành cho doanh nghiệp, chuyên viên ngân hàng và quản trị viên.", form);
  user.focus();
}

// Mã lỗi máy chủ ứng với ô nhập nào trên biểu mẫu đăng ký.
const REG_FIELD = { BAD_TAX_CODE: "tax_code", TAX_PENDING: "tax_code", BAD_EMAIL: "email", EMAIL_TAKEN: "email", BAD_PHONE: "phone", USERNAME_TAKEN: "username",
  BAD_USER: "username", WEAK_PASSWORD: "password", BAD_LEGAL_FORM: "legal_form", POLICY_REQUIRED: "accept_policy" };

export async function registerPage() {
  const [opt, pol] = await Promise.all([authOptions(), api("GET", "/policy")]);
  const inp = (attrs) => h("input", { maxlength: 255, ...attrs });
  const f = {
    company_name: inp({ autocomplete: "organization" }), tax_code: inp({ inputmode: "numeric", maxlength: 14, placeholder: "0101234567" }),
    legal_form: h("select", {}, h("option", { value: "" }, "Chọn loại hình"), opt.legal_forms.map((x) => h("option", { value: x }, x))),
    address: inp({ autocomplete: "street-address", maxlength: 300 }), contact_name: inp({ autocomplete: "name", maxlength: 200 }),
    email: inp({ type: "email", autocomplete: "email", maxlength: 254 }), phone: inp({ type: "tel", autocomplete: "tel", maxlength: 20, placeholder: "0912345678" }),
    username: inp({ autocomplete: "username", maxlength: 64, placeholder: "vd: congty.abc" }), password: inp({ type: "password", autocomplete: "new-password", maxlength: 128 }),
    confirm: inp({ type: "password", autocomplete: "new-password", maxlength: 128 }), accept_policy: h("input", { type: "checkbox" }),
  };
  const btn = h("button", { class: "primary", disabled: true }, "Gửi đăng ký");
  f.accept_policy.addEventListener("change", () => { btn.disabled = !f.accept_policy.checked; invalid(f.accept_policy); });
  const policyErr = h("span", { class: "err" });
  f.accept_policy.errBox = policyErr;
  const error = h("div", { role: "alert" });
  const rules = [["company_name", (v) => v.length >= 2 || "Nhập tên doanh nghiệp"], ["tax_code", (v) => /^\d{10}(-\d{3})?$/.test(v) || "Mã số thuế gồm 10 chữ số, chi nhánh thêm 3 số, ví dụ 0101234567-001"],
    ["legal_form", (v) => !!v || "Chọn loại hình doanh nghiệp"], ["address", (v) => v.length >= 5 || "Nhập địa chỉ trụ sở"], ["contact_name", (v) => v.length >= 2 || "Nhập họ tên người liên hệ"],
    ["email", (v) => /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(v) || "Email chưa đúng định dạng"], ["phone", (v) => /^(\+84|0)\d{9,10}$/.test(v.replace(/[\s.\-()]/g, "")) || "Số điện thoại chưa đúng, ví dụ 0912345678"],
    ["username", (v) => /^[a-z0-9._-]{3,64}$/.test(v) || "Từ 3 ký tự, chữ thường không dấu, số, dấu chấm, gạch ngang hoặc gạch dưới"],
    ["password", (v) => (v.length >= 12 && v.length <= 128) || "Mật khẩu từ 12 đến 128 ký tự"], ["confirm", (v) => v === f.password.value || "Hai lần nhập mật khẩu không giống nhau"]];
  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    error.replaceChildren();
    let first = null;
    for (const [k, rule] of rules) {
      const r = rule(f[k].value.trim());
      invalid(f[k], r === true ? "" : r);
      if (r !== true && !first) first = f[k];
    }
    if (first) { first.focus(); return; }
    btn.disabled = true;
    btn.textContent = "Đang gửi…";
    try {
      const body = Object.fromEntries(Object.entries(f).filter(([k]) => k !== "confirm" && k !== "accept_policy").map(([k, el]) => [k, el.value.trim()]));
      body.username = body.username.toLowerCase();
      body.password = f.password.value;
      body.accept_policy = f.accept_policy.checked;
      const r = await api("POST", "/auth/register", body);
      authFrame("Đã gửi đăng ký", null, h("div", { class: "stack" }, msg("ok", "Ngân hàng đã nhận đăng ký của doanh nghiệp. Quản trị viên sẽ kiểm tra thông tin, mở hồ sơ và phân công chuyên viên phụ trách."),
        h("p", {}, "Kết quả được gửi tới email ", h("b", {}, r.email), ". Trước khi được duyệt, tài khoản chưa đăng nhập được."),
        h("a", { class: "button primary", href: "#/dang-nhap" }, "Về trang đăng nhập")));
    } catch (err) {
      const key = REG_FIELD[err.code] || err.body?.fields?.[0]?.field;
      if (key && f[key]) { invalid(f[key], err.message); f[key].focus(); } else error.replaceChildren(msg("bad", err.message));
      btn.disabled = !f.accept_policy.checked;
    } finally { btn.textContent = "Gửi đăng ký"; }
  } }, error,
    h("fieldset", {}, h("legend", {}, "Thông tin doanh nghiệp"), h("div", { class: "form" }, h("div", { class: "wide" }, control("Tên doanh nghiệp", f.company_name, "đúng như trên giấy đăng ký kinh doanh")),
      control("Mã số thuế", f.tax_code), control("Loại hình", f.legal_form), h("div", { class: "wide" }, control("Địa chỉ trụ sở", f.address)))),
    h("fieldset", {}, h("legend", {}, "Người liên hệ"), h("div", { class: "form" }, control("Họ và tên", f.contact_name), control("Số điện thoại", f.phone),
      h("div", { class: "wide" }, control("Email", f.email, "nhận kết quả duyệt và thông báo")))),
    h("fieldset", {}, h("legend", {}, "Tài khoản đăng nhập"), h("div", { class: "form" }, h("div", { class: "wide" }, control("Tên đăng nhập", f.username)),
      control("Mật khẩu", f.password, "từ 12 ký tự"), control("Nhập lại mật khẩu", f.confirm)),
      h("ul", { class: "pw-rules" }, h("li", {}, "Không chứa tên đăng nhập, có ít nhất 5 ký tự khác nhau."), h("li", {}, "Nên dùng một cụm từ dài dễ nhớ."))),
    h("fieldset", {}, h("legend", {}, "Chính sách sử dụng dữ liệu"), policyBox(pol),
      h("label", { class: "check" }, f.accept_policy, "Tôi đã đọc và đồng ý với chính sách sử dụng dữ liệu, phiên bản " + pol.version), policyErr),
    btn, h("p", { class: "muted" }, "Đã có tài khoản? ", h("a", { href: "#/dang-nhap" }, "Đăng nhập")));
  authFrame("Đăng ký doanh nghiệp", "Đăng ký miễn phí. Tài khoản được kích hoạt sau khi ngân hàng kiểm tra thông tin.", form, { wide: true });
  f.company_name.focus();
}

export function forgotPage() {
  const id = h("input", { autocomplete: "username", maxlength: 254 }), btn = h("button", { class: "primary" }, "Gửi đường dẫn đặt lại"), out = h("div", { role: "status" });
  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    if (id.value.trim().length < 3) { invalid(id, "Nhập tên đăng nhập hoặc email của tài khoản"); id.focus(); return; }
    btn.disabled = true;
    try { const r = await api("POST", "/auth/forgot-password", { identifier: id.value.trim() }); out.replaceChildren(msg("ok", r.message + ". Đường dẫn dùng được trong 30 phút.")); }
    catch (err) { out.replaceChildren(msg("bad", err.message)); }
    finally { btn.disabled = false; }
  } }, out, control("Tên đăng nhập hoặc email", id), btn,
    h("p", { class: "muted small" }, "Tài khoản chưa có email: liên hệ quản trị viên để được đặt lại mật khẩu tạm."), h("a", { href: "#/dang-nhap" }, "Quay lại đăng nhập"));
  authFrame("Quên mật khẩu", "Nhập tên đăng nhập hoặc email. Hệ thống gửi đường dẫn đặt lại mật khẩu tới email của tài khoản.", form);
  id.focus();
}

export function resetPage(token) {
  // Đường dẫn thiếu mã hoặc bị cắt: báo ngay, không để người dùng nhập mật khẩu rồi mới biết
  if (!token || token.length < 20) {
    authFrame("Đường dẫn không hợp lệ", null, h("div", { class: "stack" }, msg("bad", "Đường dẫn đặt lại mật khẩu không đầy đủ hoặc đã hết hạn. Hãy mở lại đúng đường dẫn trong email, hoặc gửi yêu cầu mới."), h("a", { class: "button primary", href: "#/quen-mat-khau" }, "Gửi yêu cầu mới")));
    return;
  }
  const a = h("input", { type: "password", autocomplete: "new-password", maxlength: 128 }), b = h("input", { type: "password", autocomplete: "new-password", maxlength: 128 });
  const btn = h("button", { class: "primary" }, "Đặt mật khẩu mới"), out = h("div", { role: "alert" });
  const form = h("form", { class: "stack", novalidate: true, onsubmit: async (e) => {
    e.preventDefault();
    if (a.value.length < 12) { invalid(a, "Mật khẩu từ 12 đến 128 ký tự"); a.focus(); return; }
    if (a.value !== b.value) { invalid(b, "Hai lần nhập mật khẩu không giống nhau"); b.focus(); return; }
    btn.disabled = true;
    try {
      await api("POST", "/auth/reset-password", { token, new: a.value });
      authFrame("Đã đặt mật khẩu mới", null, h("div", { class: "stack" }, msg("ok", "Mật khẩu đã được thay đổi. Mọi phiên đăng nhập cũ đã bị đăng xuất."), h("a", { class: "button primary", href: "#/dang-nhap" }, "Đăng nhập")));
    } catch (err) { out.replaceChildren(msg("bad", err.message, err.code === "RESET_EXPIRED" ? h("a", { href: "#/quen-mat-khau" }, "Gửi yêu cầu mới") : "")); btn.disabled = false; }
  } }, out, control("Mật khẩu mới", a, "từ 12 ký tự"), control("Nhập lại mật khẩu mới", b), btn);
  authFrame("Đặt lại mật khẩu", "Đường dẫn chỉ dùng được một lần.", form);
  a.focus();
}
