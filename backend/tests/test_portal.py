"""Đăng ký doanh nghiệp, quên mật khẩu, Google, dữ liệu doanh nghiệp gửi, trao đổi, thông báo, hộp thư đi."""
import re

import pytest
from app.config import Settings
from app.main import app
from app.models import Notification, OutboxEmail, PasswordReset, PolicyAcceptance, User
from app.services import accounts, core
from sqlalchemy import select

from conftest import PASSWORD, Client, give_consent
from test_api import API, ok, publish_one, workbook

NEW_PASS = "Doanh-nghiep-7Qz!m"


def reg_body(**over):
    return {"company_name": "Công ty TNHH Thử Nghiệm Mới", "tax_code": "0109998887", "legal_form": "TNHH", "address": "12 Đường Thử, Hà Nội",
            "contact_name": "Nguyễn Văn Thử", "email": "lienhe@example.com", "phone": "0912 345 678", "username": "dn.thu",
            "password": NEW_PASS, "accept_policy": True} | over


def anon():
    return Client(app)


def login_as(username, password):
    c = anon()
    r = c.post(f"{API}/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    c.csrf = r.json()["csrf"]
    return c


def register_and_approve(world, **over):
    reg = ok(anon().post(f"{API}/auth/register", json=reg_body(**over)), 201)
    rm1 = world.users["rm1"]
    out = ok(world("admin").post(f"{API}/admin/registrations/{reg['id']}/approve", json={"rm_ids": [rm1]}))
    return out, login_as(reg_body(**over)["username"], NEW_PASS)


def rows(factory, model, *where):
    with factory() as db:
        return list(db.scalars(select(model).where(*where)))


# --- Đăng ký ---
def test_register_waits_for_admin_then_creates_case(world):
    f = world.factory
    reg = ok(anon().post(f"{API}/auth/register", json=reg_body()), 201)
    assert reg["status"] == "PENDING"
    r = anon().post(f"{API}/auth/login", json={"username": "dn.thu", "password": NEW_PASS})
    assert r.status_code == 403 and r.json()["error"]["code"] == "REGISTRATION_PENDING"
    r = anon().post(f"{API}/auth/login", json={"username": "LienHe@example.com", "password": NEW_PASS})
    assert r.json()["error"]["code"] == "REGISTRATION_PENDING"  # đăng nhập bằng email cũng được báo đúng
    # Sai mật khẩu thì không lộ là có đăng ký
    assert anon().post(f"{API}/auth/login", json={"username": "dn.thu", "password": "sai-mat-khau-123"}).json()["error"]["code"] == "LOGIN_FAILED"
    admin = world("admin")
    pending = ok(admin.get(f"{API}/admin/registrations?status=PENDING"))
    assert [p["tax_code"] for p in pending] == ["0109998887"] and pending[0]["phone"] == "0912345678"
    assert ok(admin.get(f"{API}/me/counts"))["registrations"] == 1
    out = ok(admin.post(f"{API}/admin/registrations/{reg['id']}/approve", json={"rm_ids": [world.users["rm1"]]}))
    assert out["status"] == "APPROVED" and out["sme_id"].startswith("KH")
    assert admin.post(f"{API}/admin/registrations/{reg['id']}/approve", json={}).json()["error"]["code"] == "WRONG_STATE"
    # Đăng nhập bằng email cũng được
    sme = login_as("lienhe@example.com", NEW_PASS)
    company = ok(sme.get(f"{API}/my/company"))
    assert (company["id"], company["tax_code"], company["source"], company["accepts_uploads"]) == (out["sme_id"], "0109998887", "SME_DANG_KY", True)
    assert [s["full_name"] for s in company["staff"]] == ["RM1"]
    assert ok(world("rm1").get(f"{API}/smes/{out['sme_id']}"))["name"] == "Công ty TNHH Thử Nghiệm Mới"
    assert world("rm2").get(f"{API}/smes/{out['sme_id']}").status_code == 404
    assert any(n.kind == "ASSIGNED" for n in rows(f, Notification, Notification.user_id == world.users["rm1"]))
    acc = rows(f, PolicyAcceptance)
    assert len(acc) == 1 and acc[0].context == "REGISTER" and acc[0].sme_id == out["sme_id"] and acc[0].user_id is not None
    # Không có SMTP: thư nằm trong hộp thư đi ở trạng thái chưa cấu hình
    mails = rows(f, OutboxEmail, OutboxEmail.to_addr == "lienhe@example.com")
    assert len(mails) == 2 and {m.status for m in mails} == {"NOT_CONFIGURED"}


def test_approve_links_existing_case_and_checks_tax_code(world):
    reg = ok(anon().post(f"{API}/auth/register", json=reg_body()), 201)
    admin = world("admin")
    rm = world("rm1")
    sid = ok(rm.post(f"{API}/smes", json={"name": "Công ty có sẵn", "legal_form": "TNHH"}), 201)["id"]
    out = ok(admin.post(f"{API}/admin/registrations/{reg['id']}/approve", json={"sme_id": sid}))
    assert out["sme_id"] == sid
    reg2 = ok(anon().post(f"{API}/auth/register", json=reg_body(username="dn.hai", email="hai@example.com", tax_code="0101111111")), 201)
    r = admin.post(f"{API}/admin/registrations/{reg2['id']}/approve", json={"sme_id": sid})
    assert r.json()["error"]["code"] == "TAX_MISMATCH"
    r = admin.post(f"{API}/admin/registrations/{reg2['id']}/approve", json={"rm_ids": [world.users["duyet1"]]})
    assert r.json()["error"]["code"] == "BAD_USER"


@pytest.mark.parametrize("over,code", [
    ({"accept_policy": False}, "POLICY_REQUIRED"), ({"tax_code": "01099988AB"}, "BAD_TAX_CODE"), ({"email": "khong-phai-email"}, "BAD_EMAIL"),
    ({"phone": "12345"}, "BAD_PHONE"), ({"username": "admin"}, "USERNAME_TAKEN"), ({"username": "Có Dấu"}, "BAD_USER"),
    ({"legal_form": "Tập đoàn"}, "BAD_LEGAL_FORM"), ({"password": "ngan"}, "WEAK_PASSWORD"),
])
def test_register_validation(world, over, code):
    r = anon().post(f"{API}/auth/register", json=reg_body(**over))
    assert r.status_code in (409, 422) and r.json()["error"]["code"] == code, r.text


def test_register_duplicates_and_reject(world):
    reg = ok(anon().post(f"{API}/auth/register", json=reg_body()), 201)
    assert anon().post(f"{API}/auth/register", json=reg_body(username="khac")).json()["error"]["code"] == "EMAIL_TAKEN"
    assert anon().post(f"{API}/auth/register", json=reg_body(username="khac", email="b@example.com")).json()["error"]["code"] == "TAX_PENDING"
    admin = world("admin")
    assert admin.post(f"{API}/admin/registrations/{reg['id']}/reject", json={"reason": "ngắn"}).status_code == 422
    ok(admin.post(f"{API}/admin/registrations/{reg['id']}/reject", json={"reason": "Mã số thuế không khớp với tên doanh nghiệp"}))
    r = anon().post(f"{API}/auth/login", json={"username": "dn.thu", "password": NEW_PASS})
    assert r.json()["error"]["code"] == "REGISTRATION_REJECTED" and "không khớp" in r.json()["error"]["message"]


@pytest.mark.parametrize("who", ["rm1", "sme1", "duyet1"])
def test_only_admin_handles_registrations_and_outbox(world, who):
    c = world(who)
    for path in ("/admin/registrations", "/admin/outbox"):
        assert c.get(f"{API}{path}").status_code == 403
    assert c.post(f"{API}/admin/registrations/1/approve", json={}).status_code == 403
    assert anon().get(f"{API}/admin/registrations").status_code == 401


# --- Quên mật khẩu ---
def reset_token(factory, outbox_id):
    with factory() as db:
        return re.search(r"dat-lai-mat-khau/([A-Za-z0-9_-]+)", db.get(OutboxEmail, outbox_id).body).group(1)


def test_forgot_and_reset_password(world):
    f = world.factory
    sme = world("sme1")
    ok(sme.patch(f"{API}/me", json={"full_name": "Chủ doanh nghiệp", "email": "Chu.DN@example.com", "phone": "0987654321"}))
    same = "Nếu thông tin khớp"
    assert same in ok(anon().post(f"{API}/auth/forgot-password", json={"identifier": "khong-ton-tai"}), 202)["message"]
    assert same in ok(anon().post(f"{API}/auth/forgot-password", json={"identifier": "chu.dn@example.com"}), 202)["message"]
    mail = rows(f, OutboxEmail, OutboxEmail.kind == "PASSWORD_RESET")
    assert len(mail) == 1 and mail[0].sensitive
    # Quản trị viên không đọc được đường dẫn đặt lại
    item = [m for m in ok(world("admin").get(f"{API}/admin/outbox"))["items"] if m["id"] == mail[0].id][0]
    assert "dat-lai-mat-khau" not in item["body"]
    token = reset_token(f, mail[0].id)
    with f() as db:  # Chỉ lưu mã băm
        assert db.get(PasswordReset, token) is None and db.get(PasswordReset, core.digest(token)) is not None
    assert anon().post(f"{API}/auth/reset-password", json={"token": token, "new": "ngan"}).json()["error"]["code"] == "WEAK_PASSWORD"
    assert anon().post(f"{API}/auth/reset-password", json={"token": token, "new": NEW_PASS}).status_code == 204
    assert sme.get(f"{API}/auth/me").status_code == 401  # phiên cũ bị thu hồi
    assert anon().post(f"{API}/auth/reset-password", json={"token": token, "new": NEW_PASS + "x"}).json()["error"]["code"] == "RESET_EXPIRED"
    assert anon().post(f"{API}/auth/login", json={"username": "sme1", "password": PASSWORD}).status_code == 401
    login_as("sme1", NEW_PASS)


def test_new_reset_request_cancels_old_link(world):
    f = world.factory
    ok(world("rm1").patch(f"{API}/me", json={"full_name": "RM1", "email": "rm1@example.com"}))
    for _ in range(2):
        anon().post(f"{API}/auth/forgot-password", json={"identifier": "rm1"})
    first, second = sorted(m.id for m in rows(f, OutboxEmail, OutboxEmail.kind == "PASSWORD_RESET"))
    assert anon().post(f"{API}/auth/reset-password", json={"token": reset_token(f, first), "new": NEW_PASS}).status_code == 410
    assert anon().post(f"{API}/auth/reset-password", json={"token": reset_token(f, second), "new": NEW_PASS}).status_code == 204


def test_profile_rules(world):
    sme = world("sme1")
    assert sme.patch(f"{API}/me", json={"full_name": "Chủ DN", "email": ""}).json()["error"]["code"] == "BAD_EMAIL"
    ok(world("rm1").patch(f"{API}/me", json={"full_name": "RM Một", "email": "trung@example.com"}))
    assert sme.patch(f"{API}/me", json={"full_name": "Chủ DN", "email": "trung@example.com"}).json()["error"]["code"] == "EMAIL_TAKEN"
    assert sme.patch(f"{API}/me", json={"full_name": "Chủ DN", "email": "a@example.com", "role": "ADMIN"}).status_code == 422


def test_staff_profile_shown_to_assigned_sme(world):
    rm = world("rm1")
    me = ok(rm.patch(f"{API}/me", json={"full_name": "Lê Minh Anh", "email": "anh.le@example.com", "phone": "0901 234 567",
                                         "job_title": "Chuyên viên khách hàng doanh nghiệp", "unit": "Chi nhánh Hà Nội", "bio": "Phụ trách vốn lưu động."}))
    assert me["job_title"] == "Chuyên viên khách hàng doanh nghiệp" and me["phone"] == "0901234567"
    staff = ok(world("sme1").get(f"{API}/my/company"))["staff"]
    card = next(s for s in staff if s["id"] == world.users["rm1"])
    assert card["unit"] == "Chi nhánh Hà Nội" and card["bio"] == "Phụ trách vốn lưu động." and "username" not in card
    # Doanh nghiệp không tự đặt chức danh ngân hàng
    ok(world("sme1").patch(f"{API}/me", json={"full_name": "Chủ DN", "email": "chu@example.com", "job_title": "Giám đốc chi nhánh"}))
    with world.factory() as db:
        assert db.get(User, world.users["sme1"]).job_title is None


def test_admin_edits_user_profile(world):
    admin = world("admin")
    u = ok(admin.patch(f"{API}/admin/users/{world.users['rm2']}", json={"profile": {"full_name": "Phạm Thu Hà", "email": "ha.pham@example.com", "unit": "Hội sở"}}))
    assert u["full_name"] == "Phạm Thu Hà" and u["unit"] == "Hội sở"
    assert admin.patch(f"{API}/admin/users/{world.users['rm1']}", json={"profile": {"full_name": "X", "email": "ha.pham@example.com"}}).json()["error"]["code"] in ("BAD_USER", "INVALID_INPUT")
    assert admin.patch(f"{API}/admin/users/{world.users['rm1']}", json={"profile": {"full_name": "Người Khác", "email": "ha.pham@example.com"}}).json()["error"]["code"] == "EMAIL_TAKEN"
    assert world("rm1").patch(f"{API}/admin/users/{world.users['rm2']}", json={"profile": {"full_name": "Tự Sửa"}}).status_code == 403
    # Quản trị viên sửa được thông tin của chính mình nhưng vẫn không tự khóa được
    ok(admin.patch(f"{API}/admin/users/{world.users['admin']}", json={"profile": {"full_name": "Quản Trị Hệ Thống"}}))
    assert admin.patch(f"{API}/admin/users/{world.users['admin']}", json={"active": False}).json()["error"]["code"] == "SELF_CHANGE"
    with world.factory() as db:
        assert any(a.action == "USER_PROFILE_EDITED" for a in db.scalars(select(core.AuditLog)))


def test_rm_updates_company_contact_only_when_assigned(world):
    body = {"address": "5 Lý Thường Kiệt, Hà Nội", "industry": "Thương mại", "contact_name": "Đỗ Văn Nam", "contact_email": "nam@example.com", "contact_phone": "0987654321"}
    out = ok(world("rm1").patch(f"{API}/smes/SME1091/company", json=body))
    assert out["contact_name"] == "Đỗ Văn Nam"
    assert world("rm1").patch(f"{API}/smes/KHONGCO/company", json=body).status_code == 404
    assert world("sme1").patch(f"{API}/smes/SME1091/company", json=body).status_code == 403


# --- Google ---
def test_google_hidden_without_config(world):
    assert ok(anon().get(f"{API}/auth/options"))["google"] is False
    assert anon().get(f"{API}/auth/google/start", follow_redirects=False).status_code == 404


def test_google_state_and_account_matching(world, monkeypatch):
    cfg = Settings(_env_file=None, ai_api_key="", google_client_id="id-thu.apps.googleusercontent.com", google_client_secret="bi-mat-thu")
    monkeypatch.setattr("app.api.routes.get_settings", lambda: cfg)
    c = anon()
    r = c.get(f"{API}/auth/google/start", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].startswith(accounts.GOOGLE_AUTH) and "state=" in r.headers["location"]
    # Không có cookie state hoặc state sai: không gọi Google, quay về trang đăng nhập
    r = anon().get(f"{API}/auth/google/callback?code=abc&state=gia-mao", follow_redirects=False)
    assert r.status_code == 302 and "google-huy" in r.headers["location"] and "cf_session" not in r.headers.get("set-cookie", "")
    f = world.factory
    with f() as db:
        u = db.get(User, world.users["rm1"])
        u.email = "rm1@example.com"
        db.commit()
        assert accounts.google_user(db, {"sub": "g-1", "email": "rm1@example.com"}).id == u.id
        db.commit()
        assert accounts.google_user(db, {"sub": "g-1", "email": "doi@example.com"}).id == u.id
        with pytest.raises(core.AppError) as e:
            accounts.google_user(db, {"sub": "g-2", "email": "la@example.com"})
        assert e.value.code == "GOOGLE_NO_ACCOUNT"


# --- Dữ liệu doanh nghiệp gửi ---
def send(client, data, accept=True, name="dong-tien.xlsx"):
    return client.post(f"{API}/my/uploads", files={"file": (name, data)}, data={"accept_policy": "true" if accept else "false", "note": "Số liệu quý 4"})


def test_sme_upload_reviewed_by_rm(world):
    out, sme = register_and_approve(world)
    sid = out["sme_id"]
    assert send(sme, workbook(), accept=False).json()["error"]["code"] == "POLICY_REQUIRED"
    assert send(sme, workbook(), name="a.csv").json()["error"]["code"] == "BAD_FILE"
    bad = ok(send(sme, workbook(lambda wb: wb["LichThuChi"].__setitem__("D2", -5))), 201)
    assert bad["status"] == "INVALID" and bad["report"]["errors"][0]["sheet"] == "LichThuChi"
    content = workbook()  # dùng lại đúng các byte này: xlsx ghi giờ tạo nên hai lần tạo khác giây sẽ khác mã băm
    good = ok(send(sme, content), 201)
    assert good["status"] == "WAITING"
    assert send(sme, content).json()["error"]["code"] == "DUPLICATE_FILE"
    rm = world("rm1")
    assert [u["id"] for u in ok(rm.get(f"{API}/uploads?status=WAITING"))] == [good["id"]]
    assert ok(rm.get(f"{API}/me/counts"))["uploads"] == 1
    rm2 = world("rm2")
    assert ok(rm2.get(f"{API}/uploads")) == []
    assert rm2.post(f"{API}/uploads/{good['id']}/decision", json={"accept": True}).status_code == 404
    assert world("sme1").get(f"{API}/uploads/{good['id']}/file").status_code == 404
    assert sme.post(f"{API}/uploads/{good['id']}/decision", json={"accept": True}).status_code == 403
    # Có file đúng mẫu nhưng chưa có văn bản đồng ý thì chưa dùng được
    assert rm.post(f"{API}/uploads/{good['id']}/decision", json={"accept": True}).json()["error"]["code"] == "CONSENT_REQUIRED"
    give_consent(rm, sid)
    done = ok(rm.post(f"{API}/uploads/{good['id']}/decision", json={"accept": True}))
    assert done["status"] == "ACCEPTED" and done["snapshot_id"]
    assert ok(rm.get(f"{API}/smes/{sid}"))["snapshot"]["id"] == done["snapshot_id"]
    assert rm.post(f"{API}/uploads/{good['id']}/decision", json={"accept": False, "reason": "Đổi ý sau khi đã nhận"}).json()["error"]["code"] == "WRONG_STATE"
    mine = ok(sme.get(f"{API}/my/uploads"))
    assert [u["status"] for u in mine] == ["ACCEPTED", "INVALID"]
    assert ok(sme.get(f"{API}/notifications"))["items"][0]["title"] == "Dữ liệu đã được chấp nhận"
    assert sme.get(f"{API}/uploads/{good['id']}/file").content[:2] == b"PK"
    assert len(rows(world.factory, PolicyAcceptance, PolicyAcceptance.context == "UPLOAD")) == 2


def test_rm_rejects_upload_with_reason(world):
    _, sme = register_and_approve(world)
    up = ok(send(sme, workbook()), 201)
    rm = world("rm1")
    assert rm.post(f"{API}/uploads/{up['id']}/decision", json={"accept": False, "reason": "ít"}).json()["error"]["code"] == "REASON_REQUIRED"
    out = ok(rm.post(f"{API}/uploads/{up['id']}/decision", json={"accept": False, "reason": "Thiếu lịch trả nợ vay tháng 1"}))
    assert out["status"] == "REJECTED" and ok(sme.get(f"{API}/my/uploads"))[0]["decision_reason"] == "Thiếu lịch trả nợ vay tháng 1"


def test_dataset_case_does_not_accept_sme_upload(world):
    assert send(world("sme1"), workbook()).json()["error"]["code"] == "DATASET_CASE"
    assert ok(world("sme1").get(f"{API}/my/company"))["accepts_uploads"] is False
    assert world("rm1").post(f"{API}/my/uploads", files={"file": ("a.xlsx", b"x")}).status_code == 403
    assert world("sme1").get(f"{API}/import-template").status_code == 200


# --- Trao đổi ---
def test_two_way_messages_and_notifications(world):
    f = world.factory
    sme, rm = world("sme1"), world("rm1")
    ok(sme.patch(f"{API}/me", json={"full_name": "Chủ DN", "email": "chu@example.com"}))
    assert sme.post(f"{API}/smes/SME1091/messages", json={"body": " "}).status_code == 422
    first = ok(sme.post(f"{API}/smes/SME1091/messages", json={"body": "Vì sao tuần 5 thiếu tiền?", "topic": "TU_VAN"}), 201)
    assert first["author_role"] == "SME"
    conv = ok(rm.get(f"{API}/conversations"))
    assert [(c["sme_id"], c["unread"]) for c in conv] == [("SME1091", 1)]
    for who in ("duyet1", "duyet2"):  # Người duyệt cũ được phân công cũng được báo
        assert ok(world(who).get(f"{API}/me/counts"))["messages"] == 1
    thread = ok(rm.get(f"{API}/smes/SME1091/messages"))
    # Trợ lý tự động không có căn cứ trả lời câu này nên chuyển chuyên viên, kèm tóm tắt
    assert [m["sender"] for m in thread["items"]] == ["SME", "AI"] and thread["items"][0]["body"] == "Vì sao tuần 5 thiếu tiền?"
    assert thread["conversation"]["state"] == "WAITING_RM" and thread["conversation"]["request"]["reason"] == "NO_BASIS"
    assert thread["conversation"]["request"]["summary"]["questions"] == ["Vì sao tuần 5 thiếu tiền?"]
    assert ok(rm.get(f"{API}/conversations"))[0]["unread"] == 0
    ok(rm.post(f"{API}/smes/SME1091/messages", json={"body": "Do khoản chi nguyên liệu 900 triệu đến trước khoản thu."}), 201)
    assert ok(sme.get(f"{API}/me/counts")) == {"notifications": 1, "messages": 1}
    n = ok(sme.get(f"{API}/notifications"))
    assert n["unread"] == 1 and n["items"][0]["kind"] == "MESSAGE"
    assert sme.post(f"{API}/notifications/read", json={}).status_code == 204
    assert ok(sme.get(f"{API}/notifications"))["unread"] == 0
    mails = rows(f, OutboxEmail, OutboxEmail.to_addr == "chu@example.com", OutboxEmail.kind == "MESSAGE")
    assert len(mails) == 1 and "900 triệu" not in mails[0].body  # email không chứa nội dung trao đổi
    # Ngoài phạm vi phân công
    assert world("rm2").get(f"{API}/smes/SME1091/messages").status_code == 404
    assert world("rm2").post(f"{API}/smes/SME1091/messages", json={"body": "chen ngang"}).status_code == 404
    assert sme.get(f"{API}/smes/SME0007/messages").status_code == 404
    assert world("admin").get(f"{API}/smes/SME1091/messages").status_code == 403


def test_notifications_are_private(world):
    sme = world("sme1")
    world("sme1").post(f"{API}/smes/SME1091/messages", json={"body": "Tôi muốn gặp chuyên viên"})
    rm = world("rm1")
    ids = [n["id"] for n in ok(rm.get(f"{API}/notifications"))["items"]]
    assert ids
    sme.post(f"{API}/notifications/read", json={"ids": ids})
    assert ok(rm.get(f"{API}/notifications"))["unread"] == len(ids)


def test_publish_notifies_sme(world):
    give_consent(world("rm1"), "SME1091")
    publish_one(world("rm1"), world("duyet1"))
    items = ok(world("sme1").get(f"{API}/notifications"))["items"]
    assert [i["kind"] for i in items] == ["ADVICE"] and items[0]["link"] == "#/sme/tu-van"


def test_outbox_retry_without_smtp(world):
    world("sme1").patch(f"{API}/me", json={"full_name": "Chủ DN", "email": "chu@example.com"})
    world("rm1").post(f"{API}/smes/SME1091/messages", json={"body": "Chào anh chị"})
    admin = world("admin")
    box = ok(admin.get(f"{API}/admin/outbox"))
    assert box["smtp"] is False and box["items"] and box["items"][0]["status"] == "NOT_CONFIGURED"
    assert ok(admin.post(f"{API}/admin/outbox/retry", json={}))["sent"] == 0


def test_css_grids_shrink_on_narrow_screens():
    """Lưới có bề rộng tối thiểu cố định làm trang tràn ngang trên điện thoại 320–375 px (nghiệm thu 23/12/2026)."""
    from pathlib import Path
    css = (Path(__file__).resolve().parents[2] / "frontend" / "styles.css").read_text(encoding="utf-8")
    fixed = re.findall(r"repeat\(auto-(?:fit|fill),\s*minmax\(\d+px", css)
    assert fixed == [], f"Dùng minmax(min(Npx, 100%), 1fr) thay cho: {fixed}"
    for name in ("composer", "stack", "thread", "body-in"):
        rule = re.search(r"\." + name + r" \{([^}]*)\}", css).group(1)
        assert "display: grid" not in rule or "grid-template-columns: minmax(0, 1fr)" in rule, name


def _front(name):
    from pathlib import Path
    return (Path(__file__).resolve().parents[2] / "frontend" / name).read_text(encoding="utf-8")


def test_css_uses_design_tokens_only():
    """Màu và cỡ chữ chỉ khai báo một lần trong :root; quy tắc bên dưới dùng tên token (rà soát giao diện 23/12/2026)."""
    css = _front("styles.css")
    root_end = css.index("}", css.index(":root")) + 1
    rules = css[root_end:]
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", rules) == []
    assert re.findall(r"rgba?\(", rules) == []
    assert re.findall(r"font-size:\s*\d+px", rules) == []
    assert re.findall(r"font:\s*(?:\d{3}\s+)?\d+px/", rules) == []
    defined = set(re.findall(r"(--[\w-]+):", css + _front("brand.css")))
    used = set(re.findall(r"var\((--[\w-]+)", css + _front("brand.css")))
    assert used <= defined, used - defined


def test_text_tokens_meet_wcag_aa_on_every_surface():
    """Chữ phụ và chữ thương hiệu trên các nền tô màu đạt 4,5:1 (nhãn tab đang chọn từng chỉ đạt 4,33:1)."""
    css = _front("styles.css")
    tok = dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6})", css))

    def lum(hx):
        c = [int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def ratio(a, b):
        la, lb = sorted((lum(tok[a]), lum(tok[b])), reverse=True)
        return (la + 0.05) / (lb + 0.05)

    for fg in ("--c-text", "--c-text-2", "--c-text-3", "--c-brand-hover", "--c-ok", "--c-warn", "--c-bad"):
        for bg in ("--c-surface", "--c-surface-2", "--c-page", "--c-brand-tint", "--c-warn-bg", "--c-bad-bg", "--c-info-bg", "--c-ok-bg"):
            assert ratio(fg, bg) >= 4.5, (fg, bg, round(ratio(fg, bg), 2))
    assert "var(--c-brand-hover)" in re.search(r"\.seg a\[aria-current\] \{([^}]*)\}", css).group(1)


def test_file_inputs_use_vietnamese_picker():
    """Ô chọn file mặc định hiện chữ tiếng Anh của trình duyệt ("Choose File"); mọi ô file phải qua filePick."""
    from pathlib import Path
    for js in (Path(__file__).resolve().parents[2] / "frontend" / "js").glob("*.js"):
        src = js.read_text(encoding="utf-8")
        for m in re.finditer(r'h\("input", \{ type: "file"', src):
            assert src[max(0, m.start() - 9):m.start()] == "filePick(", f"{js.name}: ô file chưa dùng filePick"


def test_error_notice_survives_same_page_redraw():
    """Lỗi gửi file bị ẩn ngay vì trang tự vẽ lại; chỉ ẩn lỗi khi chuyển sang trang khác."""
    app_js = _front("js/app.js")
    assert 'notice?.classList.contains("bad") && path !== lastPath' in app_js


def test_skip_link_moves_focus_without_routing():
    """Kiểm định độc lập: "#main" từng bị bộ định tuyến coi là trang, khách bị đẩy về đăng nhập, người đã đăng nhập thấy "Không có trang này"."""
    app = _front("js/app.js")
    assert 'href="#main"' in _front("index.html") and 'id="main" tabindex="-1"' in _front("index.html")
    assert re.search(r'querySelector\("a\.skip"\)\?\.addEventListener\("click", \(e\) => \{ e\.preventDefault\(\); document\.getElementById\("main"\)\?\.focus\(\)', app)


def test_no_bare_length_guard_renders_zero():
    """Hội đồng giám khảo 23/12/2026: thẻ "Phương án VPBank gần nhất" của SME0009 in ra chữ "0" vì `x.length && h(...)` trả 0 khi mảng rỗng."""
    for name in ("app", "case", "portal", "admin", "advice", "public", "ui"):
        js = _front(f"js/{name}.js")
        bare = [m for m in re.findall(r"([^\s(]+)\.length && ", js) if not m.startswith("!")]
        assert bare == [], (name, bare)

