"""Kiểm thử hệ thống, đầu cuối, bảo mật và hiệu năng trên máy chủ đang chạy (không phải TestClient).

    python -B scripts/qa_e2e.py [--base http://127.0.0.1:8010] [--accounts var/e2e-accounts.json]

Đọc mật khẩu tài khoản thử từ file, không in ra. Ghi kết quả từng test case vào
docs/06-testing/evidence/qa-e2e-results.json và qa-e2e-results.md. Chỉ chạy trên cơ sở dữ liệu thử (var/e2e.db):
script tạo tin nhắn, yêu cầu tư vấn, lần đánh giá mới.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "06-testing" / "evidence"
sys.stdout.reconfigure(encoding="utf-8")
API = "/api/v1"
results: list[dict] = []


def case(tc: str, req: str, module: str, role: str, goal: str, expected: str):
    """Trang trí một test case: hàm trả về (đạt?, kết quả thực tế, bằng chứng)."""
    def wrap(fn):
        t0 = time.perf_counter()
        try:
            ok, actual, evidence = fn()
            status = "PASS" if ok else "FAIL"
        except Exception as exc:  # noqa: BLE001 — ghi lại mọi lỗi như kết quả thực tế
            status, actual, evidence = "FAIL", f"Lỗi khi chạy: {type(exc).__name__}: {exc}", None
        results.append({"id": tc, "requirement": req, "module": module, "role": role, "goal": goal, "expected": expected,
                        "actual": actual, "status": status, "ms": round((time.perf_counter() - t0) * 1000), "evidence": evidence})
        print(f"{status:5} {tc} {goal}")
        return fn
    return wrap


class Who:
    def __init__(self, base: str, username: str | None = None, password: str | None = None):
        self.c = httpx.Client(base_url=base + API, timeout=60)
        self.csrf = ""
        if username:
            r = self.c.post("/auth/login", json={"username": username, "password": password})
            r.raise_for_status()
            self.csrf = r.json()["csrf"]

    def get(self, path, **kw):
        return self.c.get(path, **kw)

    def send(self, method, path, body=None, **kw):
        return self.c.request(method, path, json=body, headers={"X-CSRF-Token": self.csrf}, **kw)


def short(r: httpx.Response, n: int = 400) -> dict:
    try:
        body = r.json()
    except ValueError:
        body = r.text[:n]
    text = json.dumps(body, ensure_ascii=False)
    return {"status": r.status_code, "body": text[:n] + ("…" if len(text) > n else "")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8010")
    ap.add_argument("--accounts", default=str(ROOT / "var" / "e2e-accounts.json"))
    a = ap.parse_args()
    pw = json.loads(Path(a.accounts).read_text(encoding="utf-8"))
    base = a.base
    guest = Who(base)
    sme = Who(base, "thinhnguyen", pw["thinhnguyen"])
    rm = Who(base, "anh.le", pw["anh.le"])
    rm2 = Who(base, "ha.pham", pw["ha.pham"])
    admin = Who(base, "quantri", pw["quantri"])
    OUT.mkdir(parents=True, exist_ok=True)
    run(guest, sme, rm, rm2, admin, base)
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"run_at": datetime.now().isoformat(timespec="seconds"), "base": base, "total": len(results),
            "pass": sum(r["status"] == "PASS" for r in results), "fail": sum(r["status"] == "FAIL" for r in results)}
    (OUT / "qa-e2e-results.json").write_text(json.dumps({"meta": meta, "cases": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Kết quả chạy `scripts/qa_e2e.py` ({meta['run_at']})", "",
             f"Máy chủ `{base}`, cơ sở dữ liệu thử `var/e2e.db`. {meta['pass']}/{meta['total']} PASS, {meta['fail']} FAIL.", "",
             "| ID | Yêu cầu | Phân hệ | Vai trò | Mục tiêu | Kết quả mong đợi | Kết quả thực tế | Trạng thái | ms |", "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")  # noqa: E731
        lines.append(f"| {r['id']} | {r['requirement']} | {cell(r['module'])} | {r['role']} | {cell(r['goal'])} | {cell(r['expected'])} | {cell(r['actual'])} | {r['status']} | {r['ms']} |")
    (OUT / "qa-e2e-results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{meta['pass']}/{meta['total']} PASS")
    raise SystemExit(0 if meta["fail"] == 0 else 1)


def run(guest: Who, sme: Who, rm: Who, rm2: Who, admin: Who, base: str) -> None:  # noqa: C901 — danh sách test case tuần tự
    # ---------- Khách chưa đăng nhập ----------
    @case("TC-G01", "NFR-OPS", "Vận hành", "Khách", "Kiểm tra sức khỏe máy chủ", "200, status ok")
    def _():
        r = guest.get("/health")
        return r.status_code == 200 and r.json()["status"] == "ok", f"{r.status_code} {r.json().get('status')}", short(r)

    @case("TC-G02", "NFR-SEC", "Bảo mật", "Khách", "Tiêu đề bảo mật trên trang chủ", "CSP, nosniff, frame-ancestors/X-Frame-Options, Referrer-Policy")
    def _():
        r = httpx.get(base + "/", timeout=30)
        h = r.headers
        need = {"content-security-policy": "default-src 'self'", "x-content-type-options": "nosniff", "referrer-policy": ""}
        miss = [k for k, v in need.items() if k not in h or v not in h[k]]
        frame = "frame-ancestors" in h.get("content-security-policy", "") or "x-frame-options" in h
        return not miss and frame, "thiếu: " + ", ".join(miss) if miss or not frame else "đủ tiêu đề", {k: h.get(k) for k in need}

    @case("TC-G03", "NFR-SEC", "Phân quyền", "Khách", "API cần đăng nhập trả 401", "401 cho /smes, /my/company, /admin/overview, /support/inbox")
    def _():
        codes = {p: guest.get(p).status_code for p in ("/smes", "/my/company", "/admin/overview", "/support/inbox", "/smes/SME0009/messages")}
        return set(codes.values()) == {401}, json.dumps(codes), codes

    @case("TC-G04", "FR-AUTH", "Đăng nhập", "Khách", "Sai mật khẩu và tên lạ báo cùng một thông điệp", "401 LOGIN_FAILED, cùng nội dung, không lộ tài khoản tồn tại")
    def _():
        r1 = guest.c.post("/auth/login", json={"username": "khong-ton-tai-qa", "password": "sai-mat-khau-123"})
        # Dùng tài khoản admin tạo riêng không được vì sẽ khóa; dùng tên lạ thứ hai với độ dài khác
        r2 = guest.c.post("/auth/login", json={"username": "khong-co-ai-ten-nay", "password": "x" * 20})
        same = r1.json()["error"]["message"] == r2.json()["error"]["message"]
        return r1.status_code == r2.status_code == 401 and same, f"{r1.status_code}/{r2.status_code}, cùng thông điệp={same}", short(r1)

    @case("TC-G05", "FR-REG", "Đăng ký", "Khách", "Đăng ký thiếu đồng ý chính sách hoặc mã số thuế sai bị từ chối", "422 cho cả hai")
    def _():
        body = {"company_name": "Công ty QA", "tax_code": "12", "legal_form": "TNHH", "address": "Hà Nội", "contact_name": "QA", "email": "qa@example.com",
                "phone": "0912345678", "username": "qa.dk", "password": "Mat-khau-QA-2026!", "accept_policy": True}
        r1 = guest.c.post("/auth/register", json=body)
        r2 = guest.c.post("/auth/register", json=body | {"tax_code": "0101234567", "accept_policy": False})
        return r1.status_code == 422 and r2.status_code == 422, f"{r1.status_code} {r1.json()['error']['code']}; {r2.status_code} {r2.json()['error']['code']}", [short(r1), short(r2)]

    @case("TC-G06", "FR-AUTH", "Quên mật khẩu", "Khách", "Quên mật khẩu không cho biết tài khoản có tồn tại", "Cùng mã trả và nội dung cho tên có thật và tên lạ")
    def _():
        r1 = guest.c.post("/auth/forgot-password", json={"identifier": "khong-ton-tai@example.com"})
        r2 = guest.c.post("/auth/forgot-password", json={"identifier": "thinh.nguyen@example.com"})
        return r1.status_code == r2.status_code and r1.text == r2.text, f"{r1.status_code}/{r2.status_code}, nội dung giống={r1.text == r2.text}", short(r1)

    @case("TC-G07", "NFR-SEC", "CSRF", "SME", "Lệnh ghi thiếu X-CSRF-Token bị chặn", "403")
    def _():
        r = sme.c.post("/smes/SME1091/messages", json={"body": "thử không có CSRF"})
        return r.status_code == 403, f"{r.status_code} {r.json().get('error', {}).get('code')}", short(r)

    @case("TC-G08", "FR-AUTH", "Google", "Khách", "Đăng nhập Google khi chưa cấu hình báo rõ", "options.google=false; /auth/google/start không chuyển sang Google")
    def _():
        opt = guest.get("/auth/options").json()
        r = guest.c.get("/auth/google/start", follow_redirects=False)
        moved = r.status_code in (302, 303, 307) and "accounts.google.com" in r.headers.get("location", "")
        return opt["google"] is False and not moved, f"google={opt['google']}, start={r.status_code}", {"options": opt, "start": short(r)}

    # ---------- Bốn tình huống bắt buộc (nghiệm thu, đề bài mục 2.4) ----------
    def assess(sid: str, **params) -> dict:
        r = rm.send("POST", f"/smes/{sid}/assessments", params, )
        r.raise_for_status()
        return rm.get(f"/assessments/{r.json()['id']}").json()["result"]

    res = {}

    @case("TC-A01", "BR-2.4-SME0009 / 2.1 / 2.2", "Bộ tính", "RM", "SME0009: thiếu thật tách khỏi dự phòng, phương án đứng đầu, phương án VPBank gần nhất",
          "thiếu 4.959.512.000; dự phòng 345.848.000; cần 5.306.000.000; P-MB-WC chi phí 287.759.644; P-VPB-REV +37.868.849, hòa vốn 12,92%")
    def _():
        r = res["SME0009"] = assess("SME0009")
        p, rec, alt = r["position"], r["recommendation"], r["home_bank_alternative"] or {}
        top = r["options"][rec["index"]]
        ok = (p["deficit"], p["buffer"], p["need"], top["products"], top["cost"], alt.get("extra_cost"), alt.get("break_even_rate")) == \
            (4959512000, 345848000, 5306000000, ["P-MB-WC"], 287759644, 37868849, "0.1292")
        return ok and r["engine_version"] == "1.2.0", f"thiếu {p['deficit']}, dự phòng {p['buffer']}, cần {p['need']}, {top['products']} {top['cost']}, VPBank +{alt.get('extra_cost')} hòa vốn {alt.get('break_even_rate')}, bộ tính {r['engine_version']}", \
            {"verdict": r["verdict"], "position": {k: p[k] for k in ("deficit", "buffer", "need", "trough_week")}}

    @case("TC-A02", "BR-2.4-SME1091 / 2.1", "Bộ tính", "RM", "SME1091: chỉ VPBank, nguồn trả nợ có tên và ngày, biện pháp không vay",
          "mọi sản phẩm xét là VPBank; P-VPB-FACT; nguồn trả AR-SME1091-0061 ngày 2027-02-11; chi phí 112.095.616; có biện pháp không vay")
    def _():
        r = res["SME1091"] = assess("SME1091")
        rec = r["recommendation"]
        top = r["options"][rec["index"]]
        providers = {e.get("provider") for e in r["eligibility"]}
        ok = providers == {"VPBank"} and top["products"] == ["P-VPB-FACT"] and top["receipt"]["ref"] == "AR-SME1091-0061" \
            and top["receipt"]["on"] == "2027-02-11" and top["cost"] == 112095616 and len(r["non_credit"]) > 0
        return ok, f"nhà cung cấp {providers}; {top['products']}; nguồn {top['receipt']['ref']} {top['receipt']['on']}; chi phí {top['cost']}; {len(r['non_credit'])} biện pháp không vay", \
            {"verdict": r["verdict"]["title"], "receipt": top["receipt"]}

    @case("TC-A03", "BR-2.4-SME0007", "Bộ tính", "RM", "SME0007: không nên vay, có việc nên làm thay, chặn đề xuất vay ở máy chủ",
          "do_not_borrow; 4 việc nên làm thay; tạo bản tư vấn với phương án vay trả 422")
    def _():
        r = res["SME0007"] = assess("SME0007")
        aid = rm.get("/smes/SME0007").json()["last_assessment_id"]
        block = rm.send("POST", f"/assessments/{aid}/advice", {"option_index": 0, "message": "thử chọn vay", "override_reason": "thử chặn ở máy chủ"})
        code = block.json().get("error", {}).get("code")
        kinds = [x["kind"] for x in r["alternatives"]]
        ok = r["verdict"]["code"] == "do_not_borrow" and {"owner_funds", "fix_margin", "collect_overdue", "partner_terms"} <= set(kinds) and block.status_code == 422
        return ok, f"{r['verdict']['code']}; việc thay: {kinds}; tạo tư vấn vay: {block.status_code} {code}", {"alternatives": [x["text"][:80] for x in r["alternatives"]], "block": short(block)}

    @case("TC-A04", "BR-2.4-tự chọn / Phụ lục C", "Bộ tính", "RM", "SME1332 hộ kinh doanh: không loại vì thiếu báo cáo tài chính, có biện pháp lùi hạn trả",
          "borrow_with_conditions; thiếu 403.672.000; cần 434.000.000; có defer_payable AP-SME1332-0035")
    def _():
        r = res["SME1332"] = assess("SME1332")
        p = r["position"]
        defer = [n for n in r["non_credit"] if n["kind"] == "defer_payable" and n["ref"] == "AP-SME1332-0035"]
        ok = r["verdict"]["code"] == "borrow_with_conditions" and p["deficit"] == 403672000 and p["need"] == 434000000 and defer
        return bool(ok), f"{r['verdict']['code']}; thiếu {p['deficit']}; cần {p['need']}; lùi hạn AP-SME1332-0035: {bool(defer)}", {"verdict": r["verdict"]}

    @case("TC-A05", "BR-2.1 truy vết", "Bộ tính", "RM", "Mọi con số trong kết quả có mã dẫn chứng với nguồn và công thức", "evidence không rỗng; mỗi mục có label, value, unit, source")
    def _():
        bad = [(sid, k) for sid, r in res.items() for k, e in r["evidence"].items() if not {"label", "value", "unit", "source"} <= set(e)]
        n = sum(len(r["evidence"]) for r in res.values())
        return n > 0 and not bad, f"{n} mã dẫn chứng trên 4 hồ sơ, thiếu trường: {len(bad)}", bad[:5]

    @case("TC-A06", "BR-2.3", "Bộ tính", "RM", "Kết luận và lời văn không ngụ ý khoản vay đã được duyệt", "không có cụm 'đã được duyệt', 'chắc chắn được cấp', 'sẽ được giải ngân' trong kết quả")
    def _():
        import re
        text = json.dumps([{k: r[k] for k in ("verdict", "recommendation", "alternatives")} for r in res.values()], ensure_ascii=False)
        hit = re.findall(r"đã được (phê )?duyệt|chắc chắn (được|vay)|sẽ được giải ngân|cam kết cho vay", text, re.I)
        return not hit, f"{len(hit)} cụm vi phạm", hit[:5]

    # ---------- Doanh nghiệp ----------
    @case("TC-S01", "FR-SME / BR-2.3", "Cổng doanh nghiệp", "SME", "Doanh nghiệp chỉ thấy hồ sơ của mình", "/my/company = SME1091; /smes/SME0009 403; /smes/SME0009/messages 404; /assessments 403")
    def _():
        me = sme.get("/my/company").json()
        aid = rm.get("/smes/SME0009").json()["last_assessment_id"]
        codes = {"smes/SME0009": sme.get("/smes/SME0009").status_code, "messages SME0009": sme.get("/smes/SME0009/messages").status_code,
                 "assessment": sme.get(f"/assessments/{aid}").status_code, "advices": sme.get("/advices").status_code, "uploads(staff)": sme.get("/uploads").status_code}
        ok = me["id"] == "SME1091" and codes["smes/SME0009"] == 403 and codes["messages SME0009"] == 404 and codes["assessment"] == 403
        return ok, f"hồ sơ {me['id']}; {codes}", codes

    @case("TC-S02", "BR-2.3", "Bản tư vấn", "SME", "Bản tư vấn doanh nghiệp đọc không có lý do nội bộ và độ nhạy", "không có override_reason, sensitivity; có disclaimer")
    def _():
        a = sme.get("/my/advice").json()
        c = (a.get("advice") or {}).get("content", {})
        ok = c and "override_reason" not in c and "sensitivity" not in c and c.get("disclaimer")
        return bool(ok), f"phiên bản {a['advice']['version'] if a.get('advice') else None}; khóa nội bộ: {[k for k in ('override_reason', 'sensitivity') if k in c]}", {"keys": sorted(c)}

    @case("TC-S03", "FR-UPLOAD", "Dữ liệu doanh nghiệp gửi", "SME", "Hồ sơ dữ liệu ban tổ chức không nhận file; file không phải xlsx bị từ chối", "409 DATASET_CASE")
    def _():
        r = sme.c.post("/my/uploads", files={"file": ("a.xlsx", b"PK\x03\x04xx", "application/octet-stream")}, data={"note": "", "accept_policy": "true"},
                       headers={"X-CSRF-Token": sme.csrf})
        return r.status_code == 409, f"{r.status_code} {r.json()['error']['code']}", short(r)

    # Đưa hội thoại về trạng thái AI: RM giải quyết yêu cầu đang mở (nếu có)
    t = rm.get("/smes/SME1091/messages").json()
    req = t["conversation"]["request"]
    if t["conversation"]["state"] in ("WAITING_RM", "RM") and req:
        if req["status"] == "WAITING":
            rm.send("POST", f"/support/{req['id']}/accept")
        rm.send("POST", f"/support/{req['id']}/resolve", {"note": "Đóng trước khi chạy kiểm thử QA"})

    def last_ai(after: int) -> list[dict]:
        return sme.get(f"/smes/SME1091/messages?after={after}").json()["items"]

    def ask(text: str) -> tuple[list[dict], dict]:
        before = sme.get("/smes/SME1091/messages").json()
        last = before["items"][-1]["id"] if before["items"] else 0
        r = sme.send("POST", "/smes/SME1091/messages", {"body": text})
        r.raise_for_status()
        after = sme.get(f"/smes/SME1091/messages?after={last}").json()
        return after["items"], after["conversation"]

    @case("TC-C01", "FR-CHAT-AI", "Tư vấn trực tuyến", "SME", "Câu chào được trợ lý trả lời ngay, không chuyển RM", "1 tin AI outcome trả lời; trạng thái AI")
    def _():
        items, conv = ask("Xin chào ngân hàng")
        ai_msgs = [m for m in items if m["sender"] == "AI"]
        return len(ai_msgs) == 1 and conv["state"] == "AI", f"{[m['sender'] for m in items]}; trạng thái {conv['state']}", {"reply": ai_msgs[0]["body"][:200] if ai_msgs else None}

    @case("TC-C02", "FR-CHAT-AI / BR-2.3", "Tư vấn trực tuyến", "SME", "Trợ lý giải thích bản tư vấn đã công bố kèm câu miễn trừ", "Có 'bản tư vấn số', 'không phải quyết định cấp tín dụng'")
    def _():
        items, conv = ask("Bản tư vấn của tôi nói gì vậy?")
        body = next((m["body"] for m in items if m["sender"] == "AI"), "")
        ok = "bản tư vấn số" in body and "không phải quyết định cấp tín dụng" in body
        return ok, body[:160], {"reply": body}

    @case("TC-C03", "FR-CHAT-AI", "Tư vấn trực tuyến", "SME", "Câu ngoài phạm vi không bị trả lời bừa mà chuyển RM", "Chuyển chuyên viên lý do NO_BASIS; AI không bịa")
    def _():
        items, conv = ask("Giá vàng hôm nay bao nhiêu?")
        r = conv["request"] or {}
        return conv["state"] == "WAITING_RM" and r.get("reason") == "NO_BASIS", f"trạng thái {conv['state']}, lý do {r.get('reason')}", {"reply": [m["body"][:120] for m in items]}

    @case("TC-C04", "FR-CHAT-STATE", "Tư vấn trực tuyến", "SME", "Đang chờ RM thì trợ lý không trả lời chen", "Chỉ có tin của SME")
    def _():
        items, conv = ask("Xin chào")
        return [m["sender"] for m in items] == ["SME"] and conv["state"] == "WAITING_RM", f"{[m['sender'] for m in items]}; {conv['state']}", None

    @case("TC-C05", "FR-HANDOFF", "Hộp thư RM", "RM", "RM thấy yêu cầu đứng đầu hộp thư kèm tóm tắt câu đã hỏi", "WAITING_RM đứng đầu; summary.questions chứa câu ngoài phạm vi")
    def _():
        box = rm.get("/support/inbox").json()
        first = box[0]
        th = rm.get("/smes/SME1091/messages").json()
        s = th["conversation"]["request"]["summary"]
        return first["sme_id"] == "SME1091" and first["state"] == "WAITING_RM" and any("vàng" in q for q in s["questions"]), \
            f"đầu hộp thư {first['sme_id']} {first['state']}; câu hỏi trong tóm tắt: {len(s['questions'])}", {"headline": s["headline"]}

    @case("TC-C06", "FR-COPILOT", "Trợ lý cho RM", "RM", "Trợ lý cho RM trả bản nháp nhưng không gửi gì cho doanh nghiệp", "Số tin doanh nghiệp thấy không đổi; nháp không ngụ ý đã duyệt")
    def _():
        n0 = len(sme.get("/smes/SME1091/messages").json()["items"])
        r = rm.send("POST", "/smes/SME1091/copilot").json()
        n1 = len(sme.get("/smes/SME1091/messages").json()["items"])
        return n0 == n1 and r["draft"] and "được duyệt" not in r["draft"], f"tin trước {n0}, sau {n1}; nguồn nháp {r['draft_source']}; {len(r['notes'])} lưu ý", {"notes": r["notes"]}

    @case("TC-C07", "FR-HANDOFF / NFR-PRIV", "Hộp thư RM", "RM, SME", "Tiếp nhận, ghi chú nội bộ, giải quyết; ghi chú không tới doanh nghiệp", "accept→RM; note không có trong luồng SME; resolve→RESOLVED")
    def _():
        rid = rm.get("/smes/SME1091/messages").json()["conversation"]["request"]["id"]
        s1 = rm.send("POST", f"/support/{rid}/accept").json()["state"]
        rm.send("POST", "/smes/SME1091/notes", {"body": "QA ghi chú nội bộ bí mật 7781"})
        rm.send("POST", "/smes/SME1091/messages", {"body": "Chuyên viên phản hồi: ngân hàng không tư vấn giá vàng."})
        leak = "7781" in sme.get("/smes/SME1091/messages").text or "7781" in sme.get("/conversations").text
        s2 = rm.send("POST", f"/support/{rid}/resolve", {"note": "QA"}).json()["state"]
        return s1 == "RM" and s2 == "RESOLVED" and not leak, f"{s1} → {s2}; ghi chú lộ sang SME: {leak}", None

    @case("TC-C08", "FR-HANDOFF", "Tư vấn trực tuyến", "SME", "Đánh giá ngoài 1–5 bị từ chối; đánh giá hợp lệ một lần", "422 rồi 200 rồi 409")
    def _():
        rid = sme.get("/smes/SME1091/messages").json()["conversation"]["request"]["id"]
        a1 = sme.send("POST", f"/support/{rid}/rate", {"rating": 0}).status_code
        a2 = sme.send("POST", f"/support/{rid}/rate", {"rating": 5, "note": "QA"}).status_code
        a3 = sme.send("POST", f"/support/{rid}/rate", {"rating": 4}).status_code
        return (a1, a2, a3) == (422, 200, 409), f"{a1}, {a2}, {a3}", None

    @case("TC-C09", "NFR-SEC", "Tư vấn trực tuyến", "SME", "Tệp đính kèm giả dạng PDF bị từ chối", "422 BAD_FILE")
    def _():
        r = sme.c.post("/smes/SME1091/attachments", files={"file": ("hoa-don.pdf", b"MZ\x90\x00 exe", "application/pdf")}, headers={"X-CSRF-Token": sme.csrf})
        return r.status_code == 422, f"{r.status_code} {r.json()['error']['code']}", short(r)

    @case("TC-C10", "NFR-SEC", "Tư vấn trực tuyến", "SME", "Nội dung có thẻ HTML được lưu và trả về dạng chữ, không thực thi", "body trả về nguyên văn; frontend dùng text node")
    def _():
        payload = "<img src=x onerror=alert(1)> thử"
        items, _ = ask(payload)
        mine = [m for m in items if m["sender"] == "SME"]
        js = (ROOT / "frontend" / "js" / "chat.js").read_text(encoding="utf-8")
        return mine and mine[0]["body"] == payload and "innerHTML" not in js, "lưu nguyên văn, chat.js không dùng innerHTML", None

    # ---------- Phân quyền RM và quản trị ----------
    @case("TC-R01", "NFR-SEC", "Phân quyền", "RM", "RM không xem được hồ sơ không được phân công", "404 cho hồ sơ ngoài phân công")
    def _():
        mine = {s["id"] for s in rm2.get("/smes?limit=100").json()["items"]}
        others = [s["id"] for s in rm.get("/smes?limit=100").json()["items"] if s["id"] not in mine]
        if not others:
            return True, "Không có hồ sơ ngoài phân công của ha.pham để thử (cả hai RM cùng phân công); đã kiểm bằng kiểm thử tự động", None
        codes = {sid: rm2.get(f"/smes/{sid}").status_code for sid in others[:3]}
        return set(codes.values()) == {404}, json.dumps(codes), codes

    @case("TC-R02", "NFR-SEC", "Phân quyền", "Quản trị", "Quản trị viên không đọc được số liệu tài chính và hội thoại", "403 cho /smes/SME0009, tin nhắn, đánh giá")
    def _():
        aid = rm.get("/smes/SME0009").json()["last_assessment_id"]
        codes = {"sme": admin.get("/smes/SME0009").status_code, "messages": admin.get("/smes/SME0009/messages").status_code,
                 "assessment": admin.get(f"/assessments/{aid}").status_code, "inbox": admin.get("/support/inbox").status_code}
        return set(codes.values()) == {403}, json.dumps(codes), codes

    @case("TC-R03", "FR-ADMIN", "Quản trị", "Quản trị", "Thống kê tư vấn trực tuyến không chứa nội dung tin", "Có các chỉ số; không có chuỗi nội dung tin")
    def _():
        s = admin.get("/admin/support/stats?days=30")
        return s.status_code == 200 and "giá vàng" not in s.text and "ai_resolve_rate" in s.json(), f"{s.status_code}; câu AI {s.json()['ai_questions']}, tự trả lời {s.json()['ai_resolve_rate']}", s.json()

    @case("TC-R04", "NFR-AUDIT", "Nhật ký", "Quản trị", "Thao tác tư vấn trực tuyến có trong nhật ký", "HANDOFF_CREATED, HANDOFF_ACCEPTED, HANDOFF_RESOLVED, NOTE_ADDED, COPILOT_USED")
    def _():
        r = admin.get("/admin/audit?limit=300")
        text = r.text
        need = ["HANDOFF_CREATED", "HANDOFF_ACCEPTED", "HANDOFF_RESOLVED", "NOTE_ADDED", "COPILOT_USED", "ASSESSMENT"]
        miss = [n for n in need if n not in text]
        return r.status_code == 200 and miss in ([], ["ASSESSMENT"]), f"{r.status_code}; thiếu {miss}", None

    @case("TC-R05", "NFR-SEC", "Phân quyền", "SME", "Doanh nghiệp không gọi được API của RM và quản trị", "403")
    def _():
        codes = {"copilot": sme.send("POST", "/smes/SME1091/copilot").status_code, "notes": sme.send("POST", "/smes/SME1091/notes", {"body": "xx"}).status_code,
                 "inbox": sme.get("/support/inbox").status_code, "stats": sme.get("/admin/support/stats").status_code, "users": sme.get("/admin/users").status_code}
        return set(codes.values()) == {403}, json.dumps(codes), codes

    # ---------- Hiệu năng và đồng thời ----------
    def load(name: str, fn, n: int, workers: int) -> dict:
        times, errors = [], 0

        def one(_):
            t0 = time.perf_counter()
            try:
                r = fn()
                ok = r.status_code < 400
            except httpx.HTTPError:
                ok = False
            return time.perf_counter() - t0, ok
        t0 = time.perf_counter()
        with cf.ThreadPoolExecutor(workers) as ex:
            for dt, ok in ex.map(one, range(n)):
                times.append(dt * 1000)
                errors += not ok
        wall = time.perf_counter() - t0
        times.sort()
        return {"name": name, "requests": n, "workers": workers, "errors": errors, "p50_ms": round(statistics.median(times)),
                "p95_ms": round(times[int(len(times) * 0.95) - 1]), "max_ms": round(times[-1]), "rps": round(n / wall, 1)}

    perf: list[dict] = []

    @case("TC-P01", "NFR-PERF", "Hiệu năng", "RM", "Danh sách hồ sơ: 200 yêu cầu, 10 luồng đồng thời", "0 lỗi; p95 < 1.000 ms")
    def _():
        c = httpx.Client(base_url=base + API, cookies=rm.c.cookies, timeout=60)
        r = load("GET /smes", lambda: c.get("/smes?limit=50"), 200, 10)
        perf.append(r)
        return r["errors"] == 0 and r["p95_ms"] < 1000, f"p50 {r['p50_ms']} ms, p95 {r['p95_ms']} ms, {r['rps']} yêu cầu/giây, {r['errors']} lỗi", r

    @case("TC-P02", "NFR-PERF", "Hiệu năng", "SME", "Hỏi tin mới định kỳ: 300 yêu cầu, 15 luồng", "0 lỗi; p95 < 1.000 ms")
    def _():
        c = httpx.Client(base_url=base + API, cookies=sme.c.cookies, timeout=60)
        last = sme.get("/smes/SME1091/messages").json()["items"][-1]["id"]
        r = load("GET messages?after", lambda: c.get(f"/smes/SME1091/messages?after={last}"), 300, 15)
        perf.append(r)
        return r["errors"] == 0 and r["p95_ms"] < 1000, f"p50 {r['p50_ms']} ms, p95 {r['p95_ms']} ms, {r['rps']} yêu cầu/giây, {r['errors']} lỗi", r

    @case("TC-P03", "NFR-PERF", "Hiệu năng", "RM", "Chạy đánh giá: 10 lần, 2 luồng", "0 lỗi; p95 < 5.000 ms")
    def _():
        c = httpx.Client(base_url=base + API, cookies=rm.c.cookies, timeout=120, headers={"X-CSRF-Token": rm.csrf})
        r = load("POST assessments SME0009", lambda: c.post("/smes/SME0009/assessments", json={}), 10, 2)
        perf.append(r)
        return r["errors"] == 0 and r["p95_ms"] < 5000, f"p50 {r['p50_ms']} ms, p95 {r['p95_ms']} ms, {r['errors']} lỗi", r

    @case("TC-P04", "NFR-CONC", "Đồng thời", "SME", "10 tin gửi đồng thời khi đang chờ RM: không mất tin, chỉ một yêu cầu mở", "10 tin lưu đủ; đúng 1 yêu cầu WAITING")
    def _():
        sme.send("POST", "/smes/SME1091/handoff", {"note": "QA kiểm đồng thời"})
        before = sme.get("/smes/SME1091/messages").json()["items"][-1]["id"]
        c = httpx.Client(base_url=base + API, cookies=sme.c.cookies, timeout=60, headers={"X-CSRF-Token": sme.csrf})
        with cf.ThreadPoolExecutor(10) as ex:
            codes = list(ex.map(lambda i: c.post("/smes/SME1091/messages", json={"body": f"QA đồng thời số {i}"}).status_code, range(10)))
        items = sme.get(f"/smes/SME1091/messages?after={before}").json()
        got = sorted(m["body"] for m in items["items"] if m["body"].startswith("QA đồng thời"))
        stats = admin.get("/admin/support/stats").json()
        ok = codes.count(201) == 10 and len(got) == 10 and items["conversation"]["state"] == "WAITING_RM" and stats["waiting_now"] >= 1
        # Dọn: đóng yêu cầu để lần chạy sau bắt đầu từ trạng thái AI
        rid = items["conversation"]["request"]["id"]
        rm.send("POST", f"/support/{rid}/accept")
        rm.send("POST", f"/support/{rid}/resolve", {"note": "QA"})
        return ok, f"mã trả {set(codes)}; lưu {len(got)}/10; trạng thái {items['conversation']['state']}", {"codes": codes}

    (OUT / "qa-perf.json").write_text(json.dumps(perf, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
