"""Doanh nghiệp tự đăng ký, quản trị viên duyệt, quên mật khẩu, đăng nhập Google và thông tin tài khoản."""
from __future__ import annotations

import re
import secrets
import time
from datetime import timedelta
from urllib.parse import urlencode

import httpx
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import POLICY_VERSION, Assignment, PasswordReset, PolicyAcceptance, Registration, Sme, User, now
from . import cases, core, inbox, mailer
from .core import AppError, audit

TAX_RE = re.compile(r"^\d{10}(-\d{3})?$")
PHONE_RE = re.compile(r"^(\+84|0)\d{9,10}$")
USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,64}$")
LEGAL_FORMS = ("TNHH", "TNHH MTV", "CP", "DNTN", "Hộ kinh doanh")
SCOPES = ("chi_vpbank", "thi_truong")


def clean_phone(v: str) -> str:
    p = re.sub(r"[\s.\-()]", "", v or "")
    if not PHONE_RE.match(p):
        raise AppError(422, "BAD_PHONE", "Số điện thoại chưa đúng, ví dụ 0912345678")
    return p


def clean_email(v: str) -> str:
    e = (v or "").strip().lower()
    if not mailer.valid_email(e):
        raise AppError(422, "BAD_EMAIL", "Email chưa đúng định dạng")
    return e


def email_taken(db: Session, email: str, except_user: int | None = None) -> bool:
    q = select(User.id).where(User.email == email)
    if except_user:
        q = q.where(User.id != except_user)
    return bool(db.scalar(q)) or bool(db.scalar(select(Registration.id).where(Registration.email == email, Registration.status == "PENDING")))


def _registration(r: Registration) -> dict:
    return {"id": r.id, "company_name": r.company_name, "tax_code": r.tax_code, "legal_form": r.legal_form, "address": r.address,
            "contact_name": r.contact_name, "email": r.email, "phone": r.phone, "username": r.username, "status": r.status, "reason": r.reason,
            "sme_id": r.sme_id, "policy_version": r.policy_version, "created_at": r.created_at.isoformat(),
            "decided_at": r.decided_at.isoformat() if r.decided_at else None}


def register(db: Session, cfg: Settings, data: dict) -> tuple[dict, list[int]]:
    if not data.get("accept_policy"):
        raise AppError(422, "POLICY_REQUIRED", "Cần đọc và đồng ý chính sách sử dụng dữ liệu trước khi đăng ký")
    username = data["username"].strip().lower()
    if not USERNAME_RE.match(username):
        raise AppError(422, "BAD_USER", "Tên đăng nhập từ 3 đến 64 ký tự, chỉ gồm chữ thường không dấu, số, dấu chấm, gạch ngang, gạch dưới")
    email, phone, tax = clean_email(data["email"]), clean_phone(data["phone"]), data["tax_code"].strip()
    if not TAX_RE.match(tax):
        raise AppError(422, "BAD_TAX_CODE", "Mã số thuế gồm 10 chữ số, chi nhánh thêm 3 số, ví dụ 0101234567-001")
    if data["legal_form"] not in LEGAL_FORMS:
        raise AppError(422, "BAD_LEGAL_FORM", "Loại hình doanh nghiệp không hợp lệ")
    taken = db.scalar(select(User.id).where(User.username == username)) or db.scalar(
        select(Registration.id).where(Registration.username == username, Registration.status == "PENDING"))
    if taken:
        raise AppError(409, "USERNAME_TAKEN", "Tên đăng nhập đã được dùng. Chọn tên khác")
    if email_taken(db, email):
        raise AppError(409, "EMAIL_TAKEN", "Email này đã có tài khoản hoặc đang chờ duyệt. Dùng chức năng quên mật khẩu nếu đó là bạn")
    if db.scalar(select(Registration.id).where(Registration.tax_code == tax, Registration.status == "PENDING")):
        raise AppError(409, "TAX_PENDING", "Doanh nghiệp có mã số thuế này đang có một đăng ký chờ duyệt")
    core.check_password_rule(data["password"], username)
    reg = Registration(company_name=data["company_name"].strip(), tax_code=tax, legal_form=data["legal_form"], address=data["address"].strip(),
                       contact_name=data["contact_name"].strip(), email=email, phone=phone, username=username,
                       password_hash=core.hash_password(data["password"]), policy_version=POLICY_VERSION)
    db.add(reg)
    db.flush()
    db.add(PolicyAcceptance(registration_id=reg.id, version=POLICY_VERSION, context="REGISTER"))
    audit(db, None, "REGISTRATION_SUBMITTED", "registration", reg.id, {"tax_code": tax})
    admins = list(db.scalars(select(User).where(User.role == "ADMIN", User.active.is_(True))))
    mails = inbox.notify(db, cfg, admins, "REGISTRATION", f"Đăng ký mới: {reg.company_name}", f"Mã số thuế {tax}. Người liên hệ {reg.contact_name}.", "#/quan-tri/dang-ky")
    m = mailer.queue(db, email, "[CapitalFlow AI] Đã nhận đăng ký của doanh nghiệp",
                     f"Kính gửi {reg.contact_name},\n\nHệ thống đã nhận đăng ký của {reg.company_name} (mã số thuế {tax}).\n"
                     "Ngân hàng sẽ kiểm tra thông tin và gửi email cho bạn khi có kết quả. Trong lúc chờ, tài khoản chưa đăng nhập được.\n"
                     f"Tên đăng nhập đã chọn: {username}.", "REGISTRATION")
    db.commit()
    return _registration(reg), mails + ([m.id] if m else [])


def list_registrations(db: Session, status: str | None) -> list[dict]:
    q = select(Registration).order_by(Registration.id.desc()).limit(200)
    if status:
        q = q.where(Registration.status == status)
    out = []
    for r in db.scalars(q):
        match = db.scalar(select(Sme.id).where(Sme.tax_code == r.tax_code).limit(1)) if r.status == "PENDING" else None
        out.append(_registration(r) | {"matching_sme": match})
    return out


def _pending(db: Session, reg_id: int) -> Registration:
    r = db.get(Registration, reg_id)
    if r is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy đăng ký")
    if r.status != "PENDING":
        raise AppError(409, "WRONG_STATE", "Đăng ký này đã được xử lý")
    return r


def approve(db: Session, cfg: Settings, admin: User, reg_id: int, sme_id: str | None, scope: str, rm_ids: list[int]) -> tuple[dict, list[int]]:
    r = _pending(db, reg_id)
    if scope not in SCOPES:
        raise AppError(422, "BAD_SCOPE", "Phạm vi tư vấn không hợp lệ")
    rms = list(db.scalars(select(User).where(User.id.in_(rm_ids), User.role == "RM", User.active.is_(True)))) if rm_ids else []
    if len(rms) != len(set(rm_ids)):
        raise AppError(422, "BAD_USER", "Chỉ phân công được cho RM đang hoạt động")
    if db.scalar(select(User.id).where(or_(User.username == r.username, User.email == r.email))):
        raise AppError(409, "USERNAME_TAKEN", "Tên đăng nhập hoặc email đã có tài khoản. Từ chối đăng ký này và báo doanh nghiệp")
    if sme_id:
        sme = db.get(Sme, sme_id)
        if sme is None:
            raise AppError(422, "UNKNOWN_SME", "Mã hồ sơ không tồn tại")
        if sme.tax_code and sme.tax_code != r.tax_code:
            raise AppError(422, "TAX_MISMATCH", "Mã số thuế của hồ sơ khác với mã số thuế doanh nghiệp đăng ký")
        sme.tax_code = sme.tax_code or r.tax_code
    else:
        sme = Sme(id=cases.next_sme_id(db), name=r.company_name, legal_form=r.legal_form, scope=scope, source="SME_DANG_KY", tax_code=r.tax_code)
        db.add(sme)
    sme.address = sme.address or r.address
    sme.contact_name, sme.contact_email, sme.contact_phone, sme.updated_at = sme.contact_name or r.contact_name, sme.contact_email or r.email, sme.contact_phone or r.phone, now()
    db.flush()
    user = User(username=r.username, full_name=r.contact_name, role="SME", password_hash=r.password_hash, must_change_password=False, email=r.email, phone=r.phone)
    db.add(user)
    db.flush()
    db.add(Assignment(user_id=user.id, sme_id=sme.id))
    for rm in rms:
        if db.get(Assignment, (rm.id, sme.id)) is None:
            db.add(Assignment(user_id=rm.id, sme_id=sme.id))
    db.execute(PolicyAcceptance.__table__.update().where(PolicyAcceptance.registration_id == r.id).values(user_id=user.id, sme_id=sme.id))
    r.status, r.sme_id, r.user_id, r.decided_by, r.decided_at = "APPROVED", sme.id, user.id, admin.id, now()
    audit(db, admin.id, "REGISTRATION_APPROVED", "registration", r.id, {"sme": sme.id, "rms": [x.username for x in rms]})
    mails = inbox.notify(db, cfg, [user], "REGISTRATION", "Đăng ký của doanh nghiệp đã được duyệt",
                         f"Bạn có thể đăng nhập bằng tên {user.username} hoặc email {user.email} với mật khẩu đã đặt khi đăng ký.\n"
                         "Bước tiếp theo: gửi dữ liệu dòng tiền theo file mẫu để chuyên viên ngân hàng phân tích.", "#/sme")
    mails += inbox.notify(db, cfg, rms, "ASSIGNED", f"Bạn được phân công hồ sơ {sme.id} {sme.name}", "Doanh nghiệp vừa được duyệt đăng ký trên hệ thống.", f"#/ho-so/{sme.id}/du-lieu")
    db.commit()
    return _registration(r), mails


def reject(db: Session, cfg: Settings, admin: User, reg_id: int, reason: str) -> tuple[dict, list[int]]:
    r = _pending(db, reg_id)
    if len(reason.strip()) < 10:
        raise AppError(422, "REASON_REQUIRED", "Cần ghi lý do từ chối (từ 10 ký tự) để gửi doanh nghiệp")
    r.status, r.reason, r.decided_by, r.decided_at = "REJECTED", reason.strip(), admin.id, now()
    audit(db, admin.id, "REGISTRATION_REJECTED", "registration", r.id)
    m = mailer.queue(db, r.email, "[CapitalFlow AI] Kết quả đăng ký của doanh nghiệp",
                     f"Kính gửi {r.contact_name},\n\nĐăng ký của {r.company_name} chưa được duyệt.\nLý do: {r.reason}\n\n"
                     "Bạn có thể đăng ký lại sau khi bổ sung thông tin.", "REGISTRATION")
    db.commit()
    return _registration(r), [m.id] if m else []


# --- Quên và đặt lại mật khẩu ---
def request_reset(db: Session, cfg: Settings, identifier: str) -> list[int]:
    """Luôn trả lời giống nhau để không lộ tài khoản nào tồn tại."""
    name = identifier.strip().lower()
    user = db.scalar(select(User).where(or_(User.username == name, User.email == name)))
    if user is None or not user.active or not mailer.valid_email(user.email):
        audit(db, None, "PASSWORD_RESET_REQUESTED", "user", "-", {"found": False})
        db.commit()
        return []
    for old in db.scalars(select(PasswordReset).where(PasswordReset.user_id == user.id, PasswordReset.used_at.is_(None))):
        old.used_at = now()
    token = secrets.token_urlsafe(32)
    db.add(PasswordReset(token_hash=core.digest(token), user_id=user.id, expires_at=now() + timedelta(minutes=cfg.reset_token_minutes)))
    link = inbox.link_url(cfg, f"#/dat-lai-mat-khau/{token}")
    m = mailer.queue(db, user.email, "[CapitalFlow AI] Đặt lại mật khẩu",
                     f"Kính gửi {user.full_name},\n\nCó yêu cầu đặt lại mật khẩu cho tài khoản {user.username}.\n"
                     f"Mở đường dẫn sau trong {cfg.reset_token_minutes} phút để đặt mật khẩu mới (chỉ dùng được một lần):\n{link}\n\n"
                     "Nếu bạn không yêu cầu, hãy bỏ qua thư này. Mật khẩu hiện tại vẫn giữ nguyên.", "PASSWORD_RESET", sensitive=True)
    audit(db, user.id, "PASSWORD_RESET_REQUESTED", "user", user.id, {"found": True})
    db.commit()
    return [m.id] if m else []


def reset_password(db: Session, cfg: Settings, token: str, new: str) -> list[int]:
    row = db.get(PasswordReset, core.digest(token or ""))
    if row is None or row.used_at is not None or row.expires_at < now():
        raise AppError(410, "RESET_EXPIRED", "Đường dẫn đặt lại mật khẩu đã hết hạn hoặc đã được dùng. Gửi yêu cầu mới")
    user = db.get(User, row.user_id)
    if user is None or not user.active:
        raise AppError(410, "RESET_EXPIRED", "Tài khoản không còn hoạt động")
    if core.verify_password(user.password_hash, new):
        raise AppError(422, "WEAK_PASSWORD", "Mật khẩu mới phải khác mật khẩu cũ")
    core.check_password_rule(new, user.username)
    user.password_hash, user.must_change_password, user.failed_logins, user.locked_until = core.hash_password(new), False, 0, None
    row.used_at = now()
    core.revoke_sessions(db, user.id)
    audit(db, user.id, "PASSWORD_RESET_DONE", "user", user.id)
    m = mailer.queue(db, user.email, "[CapitalFlow AI] Mật khẩu đã được thay đổi",
                     f"Kính gửi {user.full_name},\n\nMật khẩu tài khoản {user.username} vừa được đặt lại. Mọi phiên đăng nhập cũ đã bị đăng xuất.\n"
                     "Nếu không phải bạn thực hiện, hãy liên hệ ngân hàng ngay.", "PASSWORD_RESET")
    db.commit()
    return [m.id] if m else []


# --- Đăng nhập Google ---
GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_INFO = "https://oauth2.googleapis.com/tokeninfo"


def google_redirect_uri(cfg: Settings) -> str:
    return cfg.public_base_url.rstrip("/") + "/api/v1/auth/google/callback"


def google_start(cfg: Settings) -> tuple[str, str, str]:
    if not cfg.google_enabled:
        raise AppError(404, "GOOGLE_DISABLED", "Đăng nhập Google chưa được cấu hình")
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    q = {"client_id": cfg.google_client_id, "redirect_uri": google_redirect_uri(cfg), "response_type": "code", "scope": "openid email profile",
         "state": state, "nonce": nonce, "prompt": "select_account"}
    return f"{GOOGLE_AUTH}?{urlencode(q)}", state, nonce


def google_identity(cfg: Settings, code: str, nonce: str) -> dict:
    """Đổi mã lấy id_token rồi để Google kiểm chữ ký. Trả về sub và email đã xác minh."""
    try:
        with httpx.Client(timeout=10) as http:
            t = http.post(GOOGLE_TOKEN, data={"code": code, "client_id": cfg.google_client_id, "client_secret": cfg.google_client_secret.get_secret_value(),
                                              "redirect_uri": google_redirect_uri(cfg), "grant_type": "authorization_code"})
            t.raise_for_status()
            info = http.get(GOOGLE_INFO, params={"id_token": t.json()["id_token"]})
            info.raise_for_status()
            claims = info.json()
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise AppError(502, "GOOGLE_FAILED", "Không xác thực được với Google. Thử lại sau") from exc
    if (claims.get("aud") != cfg.google_client_id or claims.get("iss") not in ("accounts.google.com", "https://accounts.google.com")
            or str(claims.get("email_verified")).lower() != "true" or claims.get("nonce") != nonce or int(claims.get("exp", 0)) < time.time()):
        raise AppError(401, "GOOGLE_FAILED", "Thông tin Google không hợp lệ")
    return {"sub": claims["sub"], "email": claims["email"].lower()}


def google_user(db: Session, identity: dict) -> User:
    """Chỉ đăng nhập vào tài khoản đã có: theo mã Google đã gắn, hoặc email trùng với email đã xác minh của Google."""
    user = db.scalar(select(User).where(User.google_sub == identity["sub"]))
    if user is None:
        user = db.scalar(select(User).where(User.email == identity["email"], User.google_sub.is_(None)))
        if user is not None:
            user.google_sub = identity["sub"]
            audit(db, user.id, "GOOGLE_LINKED", "user", user.id)
    if user is None or not user.active:
        audit(db, None, "LOGIN_FAILED", "user", "-", {"google": True})
        db.commit()
        raise AppError(401, "GOOGLE_NO_ACCOUNT", "Email Google này chưa gắn với tài khoản nào đang hoạt động")
    if user.locked_until and user.locked_until > now():
        raise AppError(401, "LOGIN_FAILED", "Tài khoản đang tạm khóa")
    return user


# --- Thông tin tài khoản ---
def _text(v: str | None, limit: int) -> str | None:
    v = " ".join((v or "").split()) if limit <= 160 else (v or "").strip()
    return v[:limit] or None


def apply_profile(db: Session, user: User, data: dict) -> list[str]:
    """Ghi thông tin cá nhân, trả về danh sách trường đã đổi. Dùng chung cho người dùng tự sửa và quản trị viên sửa."""
    full_name = " ".join(data["full_name"].split())
    if len(full_name) < 2:
        raise AppError(422, "BAD_USER", "Họ tên cần từ 2 ký tự")
    new_email = clean_email(data["email"]) if data.get("email") else None
    if user.role == "SME" and not new_email:
        raise AppError(422, "BAD_EMAIL", "Tài khoản doanh nghiệp cần email để nhận thông báo")
    if new_email and email_taken(db, new_email, user.id):
        raise AppError(409, "EMAIL_TAKEN", "Email đã dùng cho một tài khoản khác")
    new = {"full_name": full_name, "email": new_email, "phone": clean_phone(data["phone"]) if data.get("phone") else None}
    if user.role != "SME":  # Doanh nghiệp không có chức danh ngân hàng
        new |= {"job_title": _text(data.get("job_title"), 120), "unit": _text(data.get("unit"), 160), "bio": _text(data.get("bio"), 600)}
    changed = [k for k, v in new.items() if getattr(user, k) != v]
    if "email" in changed:
        user.google_sub = None  # Đổi email thì phải gắn lại Google
    for k in changed:
        setattr(user, k, new[k])
    return changed


def update_me(db: Session, user: User, data: dict) -> User:
    changed = apply_profile(db, user, data)
    if changed:
        audit(db, user.id, "PROFILE_UPDATED", "user", user.id, {"fields": changed})
    db.commit()
    return user


def staff_card(u: User) -> dict:
    """Những gì doanh nghiệp được thấy về chuyên viên phụ trách."""
    return {"id": u.id, "full_name": u.full_name, "role": u.role, "job_title": u.job_title, "unit": u.unit, "bio": u.bio, "email": u.email, "phone": u.phone}


def update_company(db: Session, user: User, sme: Sme, data: dict) -> Sme:
    sme.address = data["address"].strip() or None
    sme.industry = data["industry"].strip() or None
    sme.contact_name = data["contact_name"].strip()
    sme.contact_email = clean_email(data["contact_email"])
    sme.contact_phone = clean_phone(data["contact_phone"])
    sme.updated_at = now()
    audit(db, user.id, "COMPANY_UPDATED", "sme", sme.id)
    db.commit()
    return sme


def counts(db: Session) -> dict:
    return {"pending": db.scalar(select(func.count()).select_from(Registration).where(Registration.status == "PENDING")) or 0}
