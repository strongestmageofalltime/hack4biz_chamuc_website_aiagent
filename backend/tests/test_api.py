import io
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

import pytest
from app.main import app
from app.models import Advice, AuditLog, Consent, LoginSession, User
from app.services import advice as adv
from app.services import excel_import
from openpyxl import load_workbook
from sqlalchemy import func, select

from conftest import PASSWORD, Client, assess, give_consent

API = "/api/v1"
TEXT = "Doanh nghiệp nên chuẩn bị nguồn tiền trước tuần chi lớn và bổ sung giấy tờ."


def draft(rm, sme="SME1091", **body):
    a = assess(rm, sme)
    body = {"option_index": a["result"]["recommendation"]["index"], "message": TEXT} | body
    return rm.post(f"{API}/assessments/{a['id']}/advice", json=body)


def step(client, a, name, **body):
    return client.post(f"{API}/advices/{a['id']}/{name}", json={"revision": a["revision"], **body})


def ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json()


def publish_one(rm, reviewer):
    a = ok(draft(rm), 201)
    a = ok(step(rm, a, "submit"))
    a = ok(step(reviewer, a, "review", decision="approve"))
    return ok(step(rm, a, "publish"))


# --- Đăng nhập và phiên ---
def test_session_cookie_and_headers(world):
    c = Client(app)
    r = c.post(f"{API}/auth/login", json={"username": "RM1", "password": PASSWORD})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert r.headers["cache-control"] == "no-store" and "script-src 'self'" in r.headers["content-security-policy"] and r.headers["x-trace-id"]
    assert "password" not in str({k: v for k, v in r.json().items() if k != "must_change_password"}).lower()


def test_anonymous_and_missing_csrf(world):
    assert Client(app).get(f"{API}/smes").status_code == 401
    rm = world("rm1")
    rm.csrf = "sai"
    r = rm.post(f"{API}/smes", json={"name": "Công ty A", "legal_form": "TNHH"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "CSRF"


def test_lockout_after_failures(world):
    c = Client(app)
    for _ in range(5):
        assert c.post(f"{API}/auth/login", json={"username": "rm1", "password": "sai-mat-khau"}).status_code == 401
    assert c.post(f"{API}/auth/login", json={"username": "rm1", "password": PASSWORD}).status_code == 401
    with world.factory() as db:
        u = db.scalar(select(User).where(User.username == "rm1"))
        assert u.locked_until is not None
        u.locked_until = u.locked_until - timedelta(hours=1)
        db.commit()
    assert c.post(f"{API}/auth/login", json={"username": "rm1", "password": PASSWORD}).status_code == 200


def test_new_account_must_change_password(world):
    admin = world("admin")
    u = ok(admin.post(f"{API}/admin/users", json={"username": "rm9", "full_name": "RM Chín", "role": "RM"}), 201)
    c = Client(app)
    r = ok(c.post(f"{API}/auth/login", json={"username": "rm9", "password": u["temporary_password"]}))
    c.csrf = r["csrf"]
    assert c.get(f"{API}/smes").json()["error"]["code"] == "PASSWORD_CHANGE_REQUIRED"
    assert c.post(f"{API}/auth/change-password", json={"current": u["temporary_password"], "new": "ngan"}).status_code == 422
    assert c.post(f"{API}/auth/change-password", json={"current": u["temporary_password"], "new": "Mat-khau-moi-77"}).status_code == 204
    assert c.get(f"{API}/smes").status_code == 200
    with world.factory() as db:
        assert db.scalar(select(User.password_hash).where(User.username == "rm9")).startswith("$argon2id$")


def test_expired_session_logout_and_disabled_user(world):
    rm, admin = world("rm1"), world("admin")
    assert rm.post(f"{API}/auth/logout").status_code == 204
    assert rm.get(f"{API}/smes").status_code == 401
    rm = world("rm1")
    with world.factory() as db:
        for s in db.scalars(select(LoginSession).where(LoginSession.user_id == world.users["rm1"])):
            s.expires_at = datetime(2020, 1, 1)
        db.commit()
    assert rm.get(f"{API}/smes").status_code == 401
    rm = world("rm1")
    ok(admin.patch(f"{API}/admin/users/{world.users['rm1']}", json={"active": False}))
    assert rm.get(f"{API}/smes").status_code == 401


# --- Quyền ---
@pytest.mark.parametrize("who,method,path,code", [
    ("rm1", "GET", "/admin/users", 403), ("duyet1", "GET", "/admin/audit", 403), ("sme1", "GET", "/smes", 403), ("sme1", "GET", "/smes/SME1091", 403),
    ("sme1", "GET", "/advices", 403), ("admin", "GET", "/smes/SME1091", 403), ("rm2", "GET", "/smes/SME1091", 404), ("rm1", "GET", "/smes/KHONGCO", 404),
    ("rm1", "GET", "/my/advice", 403), ("duyet1", "GET", "/import-template", 403),
])
def test_role_and_assignment_matrix(world, who, method, path, code):
    assert world(who).request(method, API + path).status_code == code


def test_reviewer_cannot_write_and_outsider_cannot_read_advice(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = ok(draft(rm), 201)
    assert world("rm2").get(f"{API}/advices/{a['id']}").status_code == 404
    assert world("rm2").get(f"{API}/assessments/{a['assessment_id']}").status_code == 404
    assert world("duyet1").post(f"{API}/smes/SME1091/assessments", json={}).status_code == 403
    assert step(rm, a, "review", decision="approve").status_code == 403


def test_sme_account_holds_one_case(world):
    r = world("admin").post(f"{API}/admin/assignments", json={"user_id": world.users["sme1"], "sme_ids": ["SME0009"]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "ONE_SME"


# --- Đồng ý ---
def test_assessment_needs_valid_consent(world):
    rm = world("rm1")
    assert rm.post(f"{API}/smes/SME1091/assessments", json={}).json()["error"]["code"] == "CONSENT_REQUIRED"
    give_consent(rm, "SME1091", days=10, start=date.today() - timedelta(days=30))
    r = rm.post(f"{API}/smes/SME1091/assessments", json={}).json()["error"]
    assert (r["code"], r["consent"]) == ("CONSENT_REQUIRED", "expired")
    give_consent(rm, "SME1091")
    assess(rm, "SME1091")
    ok(rm.post(f"{API}/smes/SME1091/consents/withdraw", json={"reason": "Khách hàng yêu cầu rút"}))
    assert rm.post(f"{API}/smes/SME1091/assessments", json={}).status_code == 409


def test_expired_consent_keeps_old_advice_but_withdrawn_hides_it(world):
    rm, sme = world("rm1"), world("sme1")
    give_consent(rm, "SME1091")
    a = publish_one(rm, world("duyet1"))
    assert ok(sme.get(f"{API}/my/advice"))["advice"]["id"] == a["id"]
    with world.factory() as db:
        c = db.scalar(select(Consent))
        c.granted_on, c.expires_on = date.today() - timedelta(days=9), date.today() - timedelta(days=1)
        db.commit()
    seen = ok(sme.get(f"{API}/my/advice"))
    assert seen["consent"] == "expired" and seen["advice"]["id"] == a["id"]
    ok(rm.post(f"{API}/smes/SME1091/consents/withdraw", json={"reason": "Khách hàng yêu cầu rút"}))
    seen = ok(sme.get(f"{API}/my/advice"))
    assert seen["consent"] == "withdrawn" and seen["advice"] is None and seen["history"] == []


# --- Vòng đời tư vấn ---
def test_advice_carries_debt_and_risks_of_chosen_option(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = assess(rm, "SME1091")
    r = a["result"]
    top = r["recommendation"]["index"]
    first = ok(rm.post(f"{API}/assessments/{a['id']}/advice", json={"option_index": top, "message": TEXT}), 201)
    c = first["content"]
    assert c["debt_metrics"]["total_debt"] == c["debt_metrics"]["existing_debt"] + r["options"][top]["principal"]
    assert c["risks"] == r["recommendation"]["risks"]
    # Độ nhạy của kết luận đi theo bản tư vấn để người duyệt thấy
    assert c["sensitivity"] == r["sensitivity"] and r["sensitivity"]["steps"][0] == 1
    other = next((i for i, o in enumerate(r["options"]) if i != top and not o["problems"]), None)
    if other is not None:  # người duyệt thấy rủi ro của đúng phương án RM chọn, không phải danh sách rỗng
        ok(step(rm, first, "withdraw", reason="Soạn lại theo phương án khác"))
        c = ok(rm.post(f"{API}/assessments/{a['id']}/advice", json={"option_index": other, "message": TEXT,
                                                                   "override_reason": "Khách hàng muốn dùng hạn mức sẵn có"}), 201)["content"]
        assert c["risks"] == r["options"][other]["risks"] and c["risks"]
        assert c["debt_metrics"]["new_principal"] == r["options"][other]["principal"]


def test_full_flow_and_supersede(world):
    rm, rv, sme = world("rm1"), world("duyet1"), world("sme1")
    give_consent(rm, "SME1091")
    assert ok(sme.get(f"{API}/my/advice"))["advice"] is None
    first = publish_one(rm, rv)
    second = publish_one(rm, rv)
    seen = ok(sme.get(f"{API}/my/advice"))
    assert seen["advice"]["id"] == second["id"] and [h["id"] for h in seen["history"]] == [first["id"]]
    assert "sensitivity" not in seen["advice"]["content"]
    assert "override_reason" not in seen["advice"]["content"] and "không phải quyết định cấp tín dụng" in seen["advice"]["content"]["disclaimer"]
    # Doanh nghiệp không đọc ghi chú công việc nội bộ của RM
    assert not any("minh họa" in x or x.startswith("Xin báo giá") for x in seen["advice"]["content"]["conditions"])
    assert any("báo giá chính thức" in x for x in seen["advice"]["content"]["conditions"])
    with world.factory() as db:
        assert db.scalar(select(func.count()).select_from(Advice).where(Advice.state == "PUBLISHED")) == 1
        logs = db.scalars(select(AuditLog)).all()
        assert {"ASSESSED", "ADVICE_CREATED", "ADVICE_SUBMITTED", "ADVICE_REVIEWED", "ADVICE_PUBLISHED"} <= {x.action for x in logs}
        assert all(len(x.trace_id) == 36 for x in logs if x.action.startswith("ADVICE"))


def test_draft_cannot_be_published_and_wrong_states_blocked(world):
    rm, rv = world("rm1"), world("duyet1")
    give_consent(rm, "SME1091")
    a = ok(draft(rm), 201)
    assert step(rm, a, "publish").json()["error"]["code"] == "WRONG_STATE"
    assert step(rv, a, "review", decision="approve").status_code == 409
    assert draft(rm).json()["error"]["code"] == "OPEN_ADVICE"


def test_reject_and_changes_need_reason_and_one_review_only(world):
    rm, rv = world("rm1"), world("duyet1")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    assert step(rv, a, "review", decision="reject").json()["error"]["code"] == "REASON_REQUIRED"
    b = ok(step(rv, a, "review", decision="request_changes", reason="Bổ sung xác nhận công nợ"))
    assert b["state"] == "REVISION_REQUIRED" and b["review"]["reason"] == "Bổ sung xác nhận công nợ"
    assert step(world("duyet2"), b, "review", decision="approve").status_code == 409
    assert ok(draft(rm), 201)["version"] == 2


def test_author_cannot_review_even_with_reviewer_role(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    with world.factory() as db:
        db.get(User, world.users["rm1"]).role = "REVIEWER"
        db.commit()
    r = step(rm, a, "review", decision="approve")
    assert r.status_code == 403 and r.json()["error"]["code"] == "SELF_REVIEW"


def _assign(world, user, sme="SME1091", remove=False):
    ok(world("admin").post(f"{API}/admin/assignments", json={"user_id": world.users[user], "sme_ids": [sme], "remove": remove}))


def test_another_rm_reviews_and_author_publishes(world):
    _assign(world, "rm2")
    rm, other = world("rm1"), world("rm2")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    assert ok(other.get(f"{API}/advices?state=PENDING_REVIEW"))[0]["id"] == a["id"]
    a = ok(step(other, a, "review", decision="approve"))
    assert a["state"] == "APPROVED" and a["review"]["self_review"] is False
    assert step(other, a, "publish").json()["error"]["code"] == "NOT_AUTHOR"
    assert ok(step(rm, a, "publish"))["state"] == "PUBLISHED"


def test_rm_outside_case_cannot_review(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    assert step(world("rm2"), a, "review", decision="approve").status_code == 404


def test_self_review_only_when_configured(world, monkeypatch):
    from app.config import Settings
    monkeypatch.setattr("app.api.routes.get_settings", lambda: Settings(_env_file=None, ai_api_key="", allow_self_review=True))
    rm = world("rm1")
    assert ok(rm.get(f"{API}/auth/me"))["allow_self_review"] is True
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    a = ok(step(rm, a, "review", decision="approve"))
    assert a["review"]["self_review"] is True
    assert ok(step(rm, a, "publish"))["state"] == "PUBLISHED"
    with world.factory() as db:
        log = db.scalar(select(AuditLog).where(AuditLog.action == "ADVICE_REVIEWED"))
        assert log.detail["self_review"] is True and log.user_id == world.users["rm1"]


def test_admin_no_longer_creates_reviewer_accounts(world):
    r = world("admin").post(f"{API}/admin/users", json={"username": "duyet9", "full_name": "Người duyệt", "role": "REVIEWER"})
    assert r.status_code == 422


def test_replayed_key_rechecks_assignment(world):
    _assign(world, "rm2")
    rm, other = world("rm1"), world("rm2")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    body, key = {"revision": a["revision"], "decision": "approve"}, {"Idempotency-Key": "lap-lai-01"}
    ok(other.post(f"{API}/advices/{a['id']}/review", json=body, headers=key))
    _assign(world, "rm2", remove=True)
    assert other.post(f"{API}/advices/{a['id']}/review", json=body, headers=key).status_code == 404


def test_stale_revision_conflict(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = ok(draft(rm), 201)
    ok(rm.patch(f"{API}/advices/{a['id']}", json={"revision": a["revision"], "message": TEXT + " Bản sửa."}))
    r = rm.patch(f"{API}/advices/{a['id']}", json={"revision": a["revision"], "message": TEXT})
    assert r.status_code == 409 and r.json()["error"]["code"] == "REVISION_CONFLICT"


def test_concurrent_reviews_only_one_wins(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    clients = [world("duyet1"), world("duyet2")]
    with ThreadPoolExecutor(2) as ex:
        codes = sorted(f.result().status_code for f in [ex.submit(step, c, a, "review", decision="approve") for c in clients])
    assert codes == [200, 409]


def test_duplicate_submit_with_same_key(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    s = assess(rm, "SME1091")
    body, h = {"option_index": 0, "message": TEXT}, {"Idempotency-Key": "k-1"}
    one = rm.post(f"{API}/assessments/{s['id']}/advice", json=body, headers=h)
    two = rm.post(f"{API}/assessments/{s['id']}/advice", json=body, headers=h)
    assert one.json()["id"] == two.json()["id"]
    assert rm.post(f"{API}/smes", json={"name": "Công ty B", "legal_form": "TNHH"}, headers=h).status_code == 422


def test_failed_publish_rolls_back_everything(world, monkeypatch):
    rm, rv = world("rm1"), world("duyet1")
    give_consent(rm, "SME1091")
    first = publish_one(rm, rv)
    a = ok(step(rv, ok(step(rm, ok(draft(rm), 201), "submit")), "review", decision="approve"))
    real = adv.audit

    def boom(db, uid, action, *rest, **kw):
        if action == "ADVICE_PUBLISHED":
            raise RuntimeError("lỗi giả lập khi ghi nhật ký")
        real(db, uid, action, *rest, **kw)
    monkeypatch.setattr(adv, "audit", boom)
    r = step(rm, a, "publish")
    assert r.status_code == 500 and "giả lập" not in r.text and r.json()["error"]["trace_id"]
    with world.factory() as db:
        assert db.get(Advice, first["id"]).state == "PUBLISHED" and db.get(Advice, a["id"]).state == "APPROVED"
    monkeypatch.setattr(adv, "audit", real)
    ok(step(rm, a, "publish"))


def test_new_data_blocks_approval(world):
    rm, rv = world("rm1"), world("duyet1")
    give_consent(rm, "SME1091")
    a = ok(step(rm, ok(draft(rm), 201), "submit"))
    from app.services.cases import add_snapshot, latest_snapshot
    with world.factory() as db:
        p = latest_snapshot(db, "SME1091").payload
        add_snapshot(db, "SME1091", {**p, "items": [{"ref": "x"}]}, "kiểm thử")
        db.commit()
    assert step(rv, a, "review", decision="approve").json()["error"]["code"] == "STALE_DATA"


def test_client_cannot_push_numbers_or_blocked_options(world):
    rm = world("rm1")
    for s in ("SME1091", "SME0007"):
        give_consent(rm, s)
    a = assess(rm, "SME0007")
    assert rm.post(f"{API}/assessments/{a['id']}/advice", json={"option_index": 0, "message": TEXT}).json()["error"]["code"] == "BLOCKED_OPTION"
    assert ok(rm.post(f"{API}/assessments/{a['id']}/advice", json={"message": TEXT}), 201)["content"]["verdict"]["code"] == "do_not_borrow"
    b = assess(rm, "SME1091")
    assert rm.post(f"{API}/assessments/{b['id']}/advice", json={"option_index": 0, "cost": 1}).status_code == 422
    assert rm.post(f"{API}/assessments/{b['id']}/advice", json={"option_index": 1, "message": TEXT}).json()["error"]["code"] == "REASON_REQUIRED"
    assert rm.post(f"{API}/smes/SME1091/assessments", json={"quotes": {"P-LA": {"rate": 0.1, "source": "abc"}}}).json()["error"]["code"] == "UNKNOWN_PRODUCT"


def test_quote_and_delay_endpoint(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = assess(rm, "SME1091", quotes={"P-VPB-FACT": {"rate": "0.137", "fee": "0.004", "source": "Báo giá ngày 03/12"}})
    assert a["result"]["options"][0]["total_due"] == 4_135_952_384
    d = ok(rm.post(f"{API}/assessments/{a['id']}/delay-test", json={"option_index": 0, "days": [30]}))
    assert d["scenarios"][0]["min_balance"] == -2_232_245_384
    assert rm.post(f"{API}/assessments/{a['id']}/delay-test", json={"option_index": 0, "days": [-1]}).status_code == 422


# --- Excel ---
def workbook(change=None):
    wb = load_workbook(io.BytesIO(excel_import.template()))
    values = {"ngay_danh_gia": date(2026, 12, 3), "tien_kha_dung_vnd": 500_000_000, "chi_phi_van_hanh_thang_vnd": 100_000_000,
              "doanh_thu_12_thang_vnd": 25_000_000_000, "nhom_no_cic": 1, "no_qua_han": 0, "ma_nganh": "co_khi", "so_nam_hoat_dong": 5,
              "so_thang_hoat_dong": 60, "ngan_hang_chinh": "VPBank", "co_hoa_don_dien_tu": 1, "loai_tsbd": "khong", "loi_nhuan_gop_pct": 0.2,
              "doanh_thu_san_cho_ve_vnd": 0, "cong_no_xac_nhan_vnd": 0}
    for row in wb["HoSo"].iter_rows(min_row=2):
        row[2].value = values.get(row[0].value)
    s = wb["LichThuChi"]
    s.append(["C1", date(2026, 12, 20), "Chi", 900_000_000, "nguyên liệu", "NCC A", None, None])
    s.append(["T1", date(2027, 1, 20), "Thu", 1_500_000_000, "bán hàng", "Khách B", None, None])
    s.append(["L1", date(2026, 12, 31), "Chi", 10_000_000, "lương", "", "thang", None])
    wb["PhaiThu"].append(["HD-1", "Khách B", date(2027, 1, 15), date(2027, 1, 20), 1_500_000_000, 1])
    if change:
        change(wb)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_excel_happy_path_with_monthly_repeat():
    payload, report = excel_import.parse(workbook(), 5000)
    assert report["errors"] == [] and payload["weeks"] == []
    assert [i["on"] for i in payload["items"] if i["ref"].startswith("L1")] == ["2026-12-31", "2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30", "2027-05-31"]


@pytest.mark.parametrize("change,sheet,row,column", [
    (lambda wb: wb["LichThuChi"].__setitem__("D2", -5), "LichThuChi", 2, "D"), (lambda wb: wb["LichThuChi"].__setitem__("B2", "32/13/2026"), "LichThuChi", 2, "B"),
    (lambda wb: wb["LichThuChi"].__setitem__("D2", "=1+1"), "LichThuChi", 2, "D"), (lambda wb: wb["LichThuChi"].__setitem__("A3", "C1"), "LichThuChi", 3, "A"),
    (lambda wb: wb["LichThuChi"].__setitem__("C2", "Vay"), "LichThuChi", 2, "C"), (lambda wb: wb["LichThuChi"].__setitem__("D2", 1.5), "LichThuChi", 2, "D"),
    (lambda wb: wb["LichThuChi"].__setitem__("B2", date(2026, 11, 1)), "LichThuChi", 2, "B"), (lambda wb: wb["HoSo"].__setitem__("C3", None), "HoSo", 3, "C"),
    (lambda wb: wb.remove(wb["PhaiTra"]), "PhaiTra", None, "-"), (lambda wb: wb["HoSo"].__setitem__("C6", 20), "HoSo", 6, "C"),
])
def test_excel_errors_have_position(change, sheet, row, column):
    payload, report = excel_import.parse(workbook(change), 5000)
    assert payload is None
    assert [(e["sheet"], e["row"], e["column"]) for e in report["errors"]] == [(sheet, row, column)]


def test_excel_warns_on_past_dated_receivables_and_payables():
    def stale(wb):
        wb["PhaiThu"].append(["HD-QH", "Khách D", date(2026, 10, 1), date(2026, 11, 1), 100_000_000, 1])
        wb["PhaiThu"].append(["HD-TR", "Khách E", date(2026, 11, 1), date(2027, 1, 10), 100_000_000, 1])
        wb["PhaiTra"].append(["P-QH", "NCC", date(2026, 11, 1), 200_000_000])
    payload, report = excel_import.parse(workbook(stale), 5000)
    assert payload is not None and report["errors"] == []
    got = {(w["sheet"], w["column"], w["message"].split(":")[0]) for w in report["warnings"]}
    assert ("PhaiThu", "D", "Ngày dự kiến thu đã qua so với ngày chốt số liệu") in got
    assert ("PhaiThu", "C", "Khoản phải thu đã quá hạn thanh toán") in got
    assert ("PhaiTra", "C", "Khoản phải trả đã quá hạn") in got


def test_blank_existing_debt_is_undeclared_not_zero():
    from app.domain.recommend import assess as run
    payload, _ = excel_import.parse(workbook(), 5000)
    payload["profile"] |= {"loai_hinh": "TNHH", "pham_vi_tu_van": "thi_truong"}
    from app.services.dataset_reader import DatasetReader, find_dataset
    from pathlib import Path
    r = run(payload, DatasetReader(find_dataset(Path(__file__).resolve().parents[2])).products())
    m = r["recommendation"]["debt_metrics"]
    assert m["existing_debt"] is None and m["total_debt"] is None and m["debt_to_revenue"] is None and "tra cứu CIC" in m["note"]
    assert any(x.startswith("Chưa khai báo dư nợ hiện hữu") for x in r["recommendation"]["risks"])
    assert not any("chưa gồm trả gốc" in x for x in r["recommendation"]["risks"])


def test_excel_row_limit_and_broken_file():
    def many(wb):
        for i in range(30):
            wb["PhaiTra"].append([f"P{i}", "NCC", date(2027, 1, 1), 1000 + i])
    assert "Vượt quá 10 dòng" in excel_import.parse(workbook(many), 10)[1]["errors"][0]["message"]
    assert excel_import.parse(b"khong phai excel", 10)[0] is None


def test_excel_upload_to_assessment(world):
    rm = world("rm1")
    sid = ok(rm.post(f"{API}/smes", json={"name": "Công ty thử nghiệm", "legal_form": "TNHH"}), 201)["id"]

    def send(data, name="a.xlsx"):
        return rm.post(f"{API}/smes/{sid}/imports", files={"file": (name, data)})
    good = workbook()
    assert send(good).json()["error"]["code"] == "CONSENT_REQUIRED"
    give_consent(rm, sid)
    bad = ok(send(workbook(lambda wb: wb["LichThuChi"].__setitem__("D2", -5))))
    assert bad["status"] == "REJECTED" and ok(rm.get(f"{API}/smes/{sid}"))["snapshot"] is None
    assert ok(send(good))["status"] == "ACCEPTED"
    assert send(good).json()["error"]["code"] == "DUPLICATE_FILE"
    assert send(b"x" * (5 * 1024 * 1024 + 1)).status_code == 413
    r = assess(rm, sid)["result"]
    # 500tr - 900tr = -400tr ở tuần 3, lương 10tr ngày 31/12 (tuần 5) kéo đáy xuống -410tr, khách trả ngày 20/01.
    assert (r["position"]["min_balance"], r["position"]["trough_week"], r["position"]["episodes"][0]["recovery_week"]) == (-410_000_000, 5, 7)
    assert r["options"][r["recommendation"]["index"]]["receipt"]["ref"] == "HD-1"
    assert world("rm2").get(f"{API}/smes/{sid}").status_code == 404


@pytest.mark.parametrize("username,full_name", [("  ", "Quản trị"), ("ab", "Quản trị"), ("quantri", " ")])
def test_blank_account_is_refused(factory, username, full_name):
    from app.services import core
    with factory() as db, pytest.raises(core.AppError) as e:
        core.create_user(db, None, username, full_name, "ADMIN", "Kiem-thu-8d2f!x")
    assert e.value.code == "BAD_USER"


def test_audit_log_empty_and_paged(world):
    from sqlalchemy import delete
    admin = world("admin")
    with world.factory() as db:
        db.execute(delete(AuditLog))
        db.commit()
    assert admin.get("/api/v1/admin/audit").json() == []
    with world.factory() as db:
        db.add_all([AuditLog(user_id=None, action="THU", object_type="x", object_id=str(i), detail={"n": i}, trace_id="t") for i in range(5000)])
        db.commit()
    seen, before = [], None
    while part := admin.get("/api/v1/admin/audit", params={"before": before} if before else {}).json():
        assert len(part) <= 100
        seen += [r["id"] for r in part]
        before = seen[-1]
    assert len(seen) == len(set(seen)) == 5000 and seen == sorted(seen, reverse=True)



def test_audit_log_filters(world):
    admin = world("admin")
    world("rm1").get("/api/v1/auth/me")
    with world.factory() as db:
        db.add_all([AuditLog(user_id=world.users["rm1"], action="LOC_THU", object_type="sme", object_id="SME1091", detail={}, trace_id="t"),
                    AuditLog(user_id=world.users["rm2"], action="LOC_THU", object_type="user", object_id="1", detail={}, trace_id="t")])
        db.commit()
    rows = admin.get("/api/v1/admin/audit", params={"action": "LOC_THU"}).json()
    assert len(rows) == 2
    assert [r["object"] for r in admin.get("/api/v1/admin/audit", params={"action": "LOC_THU", "object_type": "sme"}).json()] == ["sme:SME1091"]
    assert {r["user"] for r in admin.get("/api/v1/admin/audit", params={"action": "LOC_THU", "user": "RM2"}).json()} == {"rm2"}
    assert admin.get("/api/v1/admin/audit", params={"user": "%"}).json() == []  # ký tự đại diện không lọt vào câu truy vấn
    assert len(admin.get("/api/v1/admin/audit", params={"limit": 1}).json()) == 1
    assert world("rm1").get("/api/v1/admin/audit").status_code == 403


def test_https_deployment_forces_secure_cookie_and_hsts(factory, template_db, monkeypatch):
    """Rà soát bảo mật 23/12/2026: chạy sau HTTPS mà quên COOKIE_SECURE thì cookie phiên vẫn phải có cờ Secure, kèm HSTS."""
    from conftest import PASSWORD, Client
    from app.config import Settings
    from app.main import app
    assert Settings(_env_file=None, public_base_url="https://capitalflow.example.vn").secure_cookies is True
    assert Settings(_env_file=None, public_base_url="http://127.0.0.1:8000").secure_cookies is False
    cfg = Settings(_env_file=None, ai_api_key="", public_base_url="https://capitalflow.example.vn")
    monkeypatch.setattr("app.api.routes.get_settings", lambda: cfg)
    monkeypatch.setattr("app.main.get_settings", lambda: cfg)
    c = Client(app, base_url="https://testserver")
    r = c.post(f"{API}/auth/login", json={"username": "rm1", "password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "secure" in cookie and "httponly" in cookie and "samesite=strict" in cookie
    assert r.headers["strict-transport-security"] == "max-age=31536000"  # Mặc định không áp cho tên miền con
    sub = Settings(_env_file=None, public_base_url="https://capitalflow.example.vn", hsts_subdomains=True)
    monkeypatch.setattr("app.main.get_settings", lambda: sub)
    assert c.get("/").headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(_env_file=None))
    assert "strict-transport-security" not in Client(app).get("/").headers


def test_case_list_query_count_does_not_grow_with_page(world, factory):
    """Đo 23/12/2026: danh sách hồ sơ chạy 3 truy vấn cho mỗi hồ sơ. Nay số truy vấn cố định, không phụ thuộc số dòng."""
    from sqlalchemy import event
    rm = world("rm1")
    give_consent(rm, "SME1091")
    assess(rm, "SME1091")
    engine = factory.kw["bind"]
    seen = []
    listen = lambda *a: seen.append(1)  # noqa: E731
    event.listen(engine, "before_cursor_execute", listen)
    try:
        body = ok(rm.get(f"{API}/smes?limit=50"))
    finally:
        event.remove(engine, "before_cursor_execute", listen)
    assert len(body["items"]) >= 3
    assert len(seen) <= 10, len(seen)
    row = next(i for i in body["items"] if i["id"] == "SME1091")
    assert row["verdict"]["code"] and row["consent"] == "valid"
