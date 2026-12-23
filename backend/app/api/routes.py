"""API /api/v1. Mọi quyền được kiểm ở đây hoặc trong services, không dựa vào giao diện."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, File, Form, Header, Query, Request, Response, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..domain import recommend
from ..models import (POLICY_VERSION, PURPOSE, Advice, AiExchange, Assessment, Assignment, AuditLog, Consent, ImportRun, LoginSession, OutboxEmail, Product,
                      Review, Sme, User, now)
from ..services import advice as adv
from ..services import accounts, ai, cases, core, excel_import, inbox, mailer, policy, support, uploads
from ..services.core import AppError, audit, idempotent, sme_for

router = APIRouter(prefix="/api/v1")
COOKIE = "cf_session"
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str | None, Header(alias="Idempotency-Key")]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Ctx:
    def __init__(self, user: User, session: LoginSession):
        self.user, self.session = user, session


def _ctx(request: Request, db: Db, cf_session: Annotated[str | None, Cookie()] = None,
         x_csrf_token: Annotated[str | None, Header()] = None) -> Ctx:
    user, session = core.session_user(db, cf_session)
    if request.method not in ("GET", "HEAD") and not hmac.compare_digest((x_csrf_token or "").encode(), session.csrf.encode()):
        raise AppError(403, "CSRF", "Yêu cầu không hợp lệ. Tải lại trang rồi thử lại")
    return Ctx(user, session)


AnyCtx = Annotated[Ctx, Depends(_ctx)]


def role(*allowed: str):
    def dep(ctx: AnyCtx) -> User:
        if ctx.user.must_change_password:
            raise AppError(403, "PASSWORD_CHANGE_REQUIRED", "Cần đổi mật khẩu trước khi tiếp tục")
        if ctx.user.role not in allowed:
            raise AppError(403, "FORBIDDEN", "Tài khoản không có quyền làm thao tác này")
        return ctx.user
    return Depends(dep)


Admin = Annotated[User, role("ADMIN")]
Rm = Annotated[User, role("RM")]
# RM kiêm quyền duyệt (thiết kế mục 1.4). Vai trò REVIEWER cũ vẫn được giữ cho tài khoản đã có.
Reviewer = Annotated[User, role("RM", "REVIEWER")]
Staff = Annotated[User, role("RM", "REVIEWER")]
SmeUser = Annotated[User, role("SME")]


# --- Đăng nhập ---
class LoginIn(BaseModel):
    username: str = Field(max_length=254)
    password: str = Field(max_length=128)


class PasswordIn(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(max_length=128)


def _me(u: User, csrf: str) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "must_change_password": u.must_change_password, "csrf": csrf,
            "email": u.email, "phone": u.phone, "google_linked": bool(u.google_sub), "job_title": u.job_title, "unit": u.unit, "bio": u.bio,
            "can_review": u.role in ("RM", "REVIEWER"), "allow_self_review": get_settings().allow_self_review}


def send_mail(ids: list[int]) -> None:
    """Chạy sau khi đã trả lời người dùng: gửi các thư vừa xếp vào hộp thư đi bằng phiên làm việc riêng."""
    if not ids:
        return
    from ..db import session_factory
    with session_factory()() as db:
        mailer.deliver(db, get_settings(), ids)


def _set_session(response: Response, token: str) -> None:
    cfg = get_settings()
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=cfg.secure_cookies, max_age=cfg.session_hours * 3600, path="/")


@router.post("/auth/login")
def login(body: LoginIn, response: Response, db: Db) -> dict:
    user, token, csrf = core.login(db, body.username, body.password)
    _set_session(response, token)
    return _me(user, csrf)


@router.get("/auth/options")
def auth_options() -> dict:
    """Trang đăng nhập hỏi để biết có hiện nút Google hay không. Không trả bí mật nào."""
    return {"google": get_settings().google_enabled, "policy_version": POLICY_VERSION, "legal_forms": list(accounts.LEGAL_FORMS)}


@router.get("/policy")
def data_policy() -> dict:
    return policy.document()


class RegisterIn(Body):
    company_name: str = Field(min_length=2, max_length=255)
    tax_code: str = Field(min_length=10, max_length=14)
    legal_form: str = Field(max_length=64)
    address: str = Field(min_length=5, max_length=300)
    contact_name: str = Field(min_length=2, max_length=200)
    email: str = Field(max_length=254)
    phone: str = Field(max_length=20)
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(max_length=128)
    accept_policy: bool


@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = accounts.register(db, get_settings(), body.model_dump())
    tasks.add_task(send_mail, mails)
    return {"id": out["id"], "status": out["status"], "email": out["email"]}


class ForgotIn(Body):
    identifier: str = Field(min_length=3, max_length=254)


@router.post("/auth/forgot-password", status_code=202)
def forgot_password(body: ForgotIn, db: Db, tasks: BackgroundTasks) -> dict:
    tasks.add_task(send_mail, accounts.request_reset(db, get_settings(), body.identifier))
    return {"message": "Nếu thông tin khớp với một tài khoản có email, hệ thống đã gửi đường dẫn đặt lại mật khẩu tới email đó"}


class ResetIn(Body):
    token: str = Field(min_length=20, max_length=100)
    new: str = Field(max_length=128)


@router.post("/auth/reset-password", status_code=204)
def reset_password(body: ResetIn, db: Db, tasks: BackgroundTasks) -> None:
    tasks.add_task(send_mail, accounts.reset_password(db, get_settings(), body.token, body.new))


OAUTH_COOKIE = "cf_oauth"


@router.get("/auth/google/start")
def google_start() -> RedirectResponse:
    cfg = get_settings()
    url, state, nonce = accounts.google_start(cfg)
    r = RedirectResponse(url, status_code=302)
    # Lax để trình duyệt gửi lại cookie khi Google chuyển về. Chỉ chứa state và nonce, sống 10 phút.
    r.set_cookie(OAUTH_COOKIE, f"{state}.{nonce}", httponly=True, samesite="lax", secure=cfg.secure_cookies, max_age=600, path="/api/v1/auth/google")
    return r


@router.get("/auth/google/callback")
def google_callback(db: Db, code: str = "", state: str = "", error: str = "", cf_oauth: Annotated[str | None, Cookie()] = None) -> RedirectResponse:
    cfg = get_settings()

    def back(reason: str) -> RedirectResponse:
        r = RedirectResponse(f"/#/dang-nhap?loi={reason}", status_code=302)
        r.delete_cookie(OAUTH_COOKIE, path="/api/v1/auth/google")
        return r
    if not cfg.google_enabled:
        return back("google-tat")
    saved_state, _, nonce = (cf_oauth or "").partition(".")
    if error or not code or not saved_state or not hmac.compare_digest(saved_state.encode(), state.encode()):
        return back("google-huy")
    try:
        user = accounts.google_user(db, accounts.google_identity(cfg, code, nonce))
    except AppError as exc:
        return back("google-chua-co-tai-khoan" if exc.code == "GOOGLE_NO_ACCOUNT" else "google-loi")
    _, token, _ = core.start_session(db, user, "LOGIN", {"google": True})
    r = back("")
    r.headers["location"] = "/#/"
    _set_session(r, token)
    return r


# --- Thông tin tài khoản (mọi vai trò) ---
class MeIn(Body):
    full_name: str = Field(min_length=2, max_length=200)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=20)
    job_title: str | None = Field(default=None, max_length=120)
    unit: str | None = Field(default=None, max_length=160)
    bio: str | None = Field(default=None, max_length=600)


@router.patch("/me")
def update_me(body: MeIn, ctx: AnyCtx, db: Db) -> dict:
    u = accounts.update_me(db, ctx.user, body.model_dump())
    return _me(u, ctx.session.csrf)


@router.post("/me/google/unlink", status_code=204)
def google_unlink(ctx: AnyCtx, db: Db) -> None:
    ctx.user.google_sub = None
    audit(db, ctx.user.id, "GOOGLE_UNLINKED", "user", ctx.user.id)
    db.commit()


@router.get("/me/counts")
def my_counts(ctx: AnyCtx, db: Db) -> dict:
    """Số chưa đọc cho thanh điều hướng."""
    u = ctx.user
    out = {"notifications": inbox.unread_notifications(db, u)}
    if u.role in ("RM", "REVIEWER", "SME"):
        out["messages"] = inbox.unread_messages(db, u)
    if u.role == "RM":
        out["uploads"] = len(uploads.for_staff(db, u, "WAITING", None))
    if u.role == "ADMIN":
        out["registrations"] = accounts.counts(db)["pending"]
    return out


@router.get("/notifications")
def list_notifications(ctx: AnyCtx, db: Db, limit: int = 50) -> dict:
    return {"items": inbox.notifications(db, ctx.user, limit), "unread": inbox.unread_notifications(db, ctx.user)}


class ReadIn(Body):
    ids: list[int] | None = Field(default=None, max_length=200)


@router.post("/notifications/read", status_code=204)
def read_notifications(body: ReadIn, ctx: AnyCtx, db: Db) -> None:
    inbox.read_notifications(db, ctx.user, body.ids)
    db.commit()


@router.get("/auth/me")
def me(ctx: AnyCtx) -> dict:
    return _me(ctx.user, ctx.session.csrf)


@router.post("/auth/logout", status_code=204)
def logout(ctx: AnyCtx, response: Response, db: Db) -> None:
    ctx.session.revoked = True
    audit(db, ctx.user.id, "LOGOUT", "user", ctx.user.id)
    db.commit()
    response.delete_cookie(COOKIE, path="/")


@router.post("/auth/change-password", status_code=204)
def change_password(body: PasswordIn, ctx: AnyCtx, db: Db) -> None:
    if not core.verify_password(ctx.user.password_hash, body.current):
        raise AppError(422, "WRONG_PASSWORD", "Mật khẩu hiện tại không đúng")
    if body.current == body.new:
        raise AppError(422, "WEAK_PASSWORD", "Mật khẩu mới phải khác mật khẩu cũ")
    core.check_password_rule(body.new, ctx.user.username)
    ctx.user.password_hash, ctx.user.must_change_password = core.hash_password(body.new), False
    core.revoke_sessions(db, ctx.user.id, keep=ctx.session.token_hash)
    audit(db, ctx.user.id, "PASSWORD_CHANGED", "user", ctx.user.id)
    db.commit()


# --- Quản trị ---
class UserIn(Body):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    full_name: str = Field(min_length=2, max_length=200)
    role: Literal["ADMIN", "RM", "SME"]
    email: str | None = Field(default=None, max_length=254)


class UserPatch(Body):
    active: bool | None = None
    reset_password: bool = False
    profile: MeIn | None = None


class AssignIn(Body):
    user_id: int
    sme_ids: list[str] = Field(min_length=1, max_length=200)
    remove: bool = False


class DatasetIn(Body):
    sme_ids: list[str] | None = Field(default=None, max_length=2000)


def _user(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "active": u.active, "email": u.email, "phone": u.phone,
            "job_title": u.job_title, "unit": u.unit, "bio": u.bio,
            "must_change_password": u.must_change_password, "locked": bool(u.locked_until and u.locked_until > now()), "created_at": u.created_at.isoformat()}


def _temp_password() -> str:
    return secrets.token_urlsafe(12)


@router.get("/admin/users")
def list_users(_: Admin, db: Db) -> list[dict]:
    counts = dict(db.execute(select(Assignment.user_id, func.count()).group_by(Assignment.user_id)).all())
    return [_user(u) | {"assigned": counts.get(u.id, 0)} for u in db.scalars(select(User).order_by(User.id))]


@router.post("/admin/users", status_code=201)
def add_user(body: UserIn, admin: Admin, db: Db) -> dict:
    temp = _temp_password()
    if body.email and not mailer.valid_email(body.email):
        raise AppError(422, "BAD_EMAIL", "Email chưa đúng định dạng")
    u = core.create_user(db, admin.id, body.username, body.full_name, body.role, temp, body.email or None)
    db.commit()
    return _user(u) | {"temporary_password": temp}


@router.patch("/admin/users/{user_id}")
def patch_user(user_id: int, body: UserPatch, admin: Admin, db: Db) -> dict:
    u = db.get(User, user_id)
    if u is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy tài khoản")
    if u.id == admin.id and (body.active is not None or body.reset_password):
        raise AppError(409, "SELF_CHANGE", "Không thể tự khóa hoặc đặt lại mật khẩu của chính mình tại đây")
    extra = {}
    if body.profile is not None:
        changed = accounts.apply_profile(db, u, body.profile.model_dump())
        if changed:
            audit(db, admin.id, "USER_PROFILE_EDITED", "user", u.id, {"fields": changed})
    if body.active is not None and body.active != u.active:
        u.active = body.active
        core.revoke_sessions(db, u.id)
        audit(db, admin.id, "USER_ENABLED" if u.active else "USER_DISABLED", "user", u.id)
    if body.reset_password:
        temp = _temp_password()
        u.password_hash, u.must_change_password, u.failed_logins, u.locked_until = core.hash_password(temp), True, 0, None
        core.revoke_sessions(db, u.id)
        audit(db, admin.id, "PASSWORD_RESET", "user", u.id)
        extra = {"temporary_password": temp}
    db.commit()
    return _user(u) | extra


@router.post("/admin/assignments")
def assign(body: AssignIn, admin: Admin, db: Db) -> dict:
    u = db.get(User, body.user_id)
    if u is None or u.role == "ADMIN":
        raise AppError(422, "BAD_USER", "Chỉ phân công cho RM, người duyệt hoặc tài khoản SME")
    known = set(db.scalars(select(Sme.id).where(Sme.id.in_(body.sme_ids))))
    missing = sorted(set(body.sme_ids) - known)
    if missing:
        raise AppError(422, "UNKNOWN_SME", "Mã hồ sơ không tồn tại: " + ", ".join(missing[:10]))
    held = set(db.scalars(select(Assignment.sme_id).where(Assignment.user_id == u.id)))
    if u.role == "SME" and not body.remove and len(held | known) > 1:
        raise AppError(422, "ONE_SME", "Tài khoản SME chỉ gắn với một hồ sơ")
    for sid in sorted(known):
        row = db.get(Assignment, (u.id, sid))
        if body.remove and row:
            db.delete(row)
        elif not body.remove and row is None:
            db.add(Assignment(user_id=u.id, sme_id=sid))
    audit(db, admin.id, "UNASSIGNED" if body.remove else "ASSIGNED", "user", u.id, {"smes": sorted(known)})
    db.commit()
    return {"user_id": u.id, "sme_ids": sorted(db.scalars(select(Assignment.sme_id).where(Assignment.user_id == u.id)))}


@router.get("/admin/overview")
def overview(_: Admin, db: Db) -> dict:
    return {"smes": db.scalar(select(func.count()).select_from(Sme)), "products": db.scalar(select(func.count()).select_from(Product)),
            "users": db.scalar(select(func.count()).select_from(User)), "ai_connected": ai.connected(get_settings())}


@router.post("/admin/dataset-import")
def dataset_import(body: DatasetIn, admin: Admin, db: Db) -> dict:
    out = cases.import_dataset(db, admin.id, body.sme_ids)
    db.commit()
    return out


@router.get("/admin/audit")
def audit_list(_: Admin, db: Db, before: int | None = None, action: str | None = None, user: str | None = None,
               object_type: str | None = None, limit: int = 50) -> list[dict]:
    """Lọc theo việc, người dùng (tên đăng nhập chứa chuỗi), loại đối tượng; trả từng trang."""
    q = select(AuditLog, User.username).outerjoin(User, User.id == AuditLog.user_id).order_by(AuditLog.id.desc()).limit(max(1, min(limit, 200)))
    if before:
        q = q.where(AuditLog.id < before)
    if action:
        q = q.where(AuditLog.action == action[:64])
    if object_type:
        q = q.where(AuditLog.object_type == object_type[:32])
    if user:
        q = q.where(User.username.contains(user.strip().lower()[:64], autoescape=True))
    return [{"id": a.id, "at": a.at.isoformat(), "user": name, "action": a.action, "object": f"{a.object_type}:{a.object_id}", "trace_id": a.trace_id,
             "detail": a.detail} for a, name in db.execute(q)]


# --- Hồ sơ SME ---
class SmeIn(Body):
    name: str = Field(min_length=2, max_length=255)
    legal_form: Literal["TNHH", "TNHH MTV", "CP", "DNTN", "Hộ kinh doanh"]
    scope: Literal["thi_truong", "chi_vpbank"] = "chi_vpbank"


class ConsentIn(Body):
    granted_on: date
    expires_on: date
    evidence_ref: str = Field(min_length=3, max_length=255)


class ReasonIn(Body):
    reason: str = Field(min_length=10, max_length=1000)


def _consent(c: Consent | None) -> dict:
    out: dict = {"state": core.consent_state(c), "purpose": PURPOSE}
    if c:
        out |= {"id": c.id, "granted_on": c.granted_on.isoformat(), "expires_on": c.expires_on.isoformat(), "evidence_ref": c.evidence_ref,
                "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None, "withdrawn_reason": c.withdrawn_reason}
    return out


@router.get("/smes")
def list_smes(user: Staff, db: Db, q: str = "", limit: int = 50, offset: int = 0) -> dict:
    base = select(Sme).join(Assignment, (Assignment.sme_id == Sme.id) & (Assignment.user_id == user.id))
    if q.strip():
        like = "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        base = base.where(or_(Sme.id.ilike(like, escape="\\"), Sme.name.ilike(like, escape="\\")))
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    page = list(db.scalars(base.order_by(Sme.id).limit(min(max(limit, 1), 100)).offset(max(offset, 0))))
    ids = [s.id for s in page]
    # Bốn truy vấn cho cả trang thay vì ba truy vấn mỗi hồ sơ; chỉ lấy hai trường của kết quả đánh giá, không nạp cả JSON
    latest = lambda model, *where: select(func.max(model.id)).where(model.sme_id.in_(ids), *where).group_by(model.sme_id)  # noqa: E731
    assessed = {sid: (verdict, need) for sid, verdict, need in db.execute(
        select(Assessment.sme_id, Assessment.result["verdict"], Assessment.result["position"]["need"]).where(Assessment.id.in_(latest(Assessment))))}
    advice = dict(db.execute(select(Advice.sme_id, Advice.state).where(Advice.id.in_(latest(Advice)))).all())
    consent = {c.sme_id: c for c in db.scalars(select(Consent).where(Consent.id.in_(latest(Consent, Consent.purpose == PURPOSE))))}
    rows = []
    for s in page:
        verdict, need = assessed.get(s.id, (None, None))
        rows.append({"id": s.id, "name": s.name, "legal_form": s.legal_form, "scope": s.scope, "source": s.source,
                     "consent": core.consent_state(consent.get(s.id)), "verdict": verdict,
                     "need": need, "advice_state": advice.get(s.id)})
    return {"total": total, "items": rows}


@router.post("/smes", status_code=201)
def create_sme(body: SmeIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    def act() -> dict:
        s = Sme(id=cases.next_sme_id(db), name=body.name, legal_form=body.legal_form, scope=body.scope, source="RM_NHAP")
        db.add(s)
        db.flush()
        db.add(Assignment(user_id=user.id, sme_id=s.id))
        audit(db, user.id, "SME_CREATED", "sme", s.id)
        return {"id": s.id, "name": s.name}
    return idempotent(db, user, key, "POST /smes", act)


@router.get("/smes/{sme_id}")
def get_sme(sme_id: str, user: Staff, db: Db) -> dict:
    s = sme_for(db, user, sme_id)
    snap = cases.latest_snapshot(db, sme_id)
    last = db.scalar(select(Assessment.id).where(Assessment.sme_id == sme_id).order_by(Assessment.id.desc()).limit(1))
    runs = db.scalars(select(ImportRun).where(ImportRun.sme_id == sme_id).order_by(ImportRun.id.desc()).limit(10))
    data = None
    if snap:
        p = snap.payload
        data = {"profile": p["profile"], "receivables": p["receivables"], "payables": p["payables"], "orders": p["orders"], "recurring": p["recurring"],
                "monthly": p["monthly"], "documents": p["documents"]}
    return _company(s) | {"consent": _consent(core.latest_consent(db, sme_id)),
            "snapshot": cases.snapshot_summary(snap), "data": data, "last_assessment_id": last,
            "imports": [{"id": r.id, "filename": r.filename, "status": r.status, "created_at": r.created_at.isoformat(), "report": r.report} for r in runs]}


@router.post("/smes/{sme_id}/consents", status_code=201)
def add_consent(sme_id: str, body: ConsentIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    sme_for(db, user, sme_id)
    if body.expires_on <= body.granted_on or body.granted_on > date.today():
        raise AppError(422, "BAD_DATES", "Ngày đồng ý không được ở tương lai và phải trước ngày hết hạn")

    def act() -> dict:
        c = Consent(sme_id=sme_id, granted_on=body.granted_on, expires_on=body.expires_on, evidence_ref=body.evidence_ref, recorded_by=user.id)
        db.add(c)
        db.flush()
        audit(db, user.id, "CONSENT_RECORDED", "consent", c.id, {"sme": sme_id})
        return _consent(c)
    return idempotent(db, user, key, f"POST /smes/{sme_id}/consents", act)


@router.post("/smes/{sme_id}/consents/withdraw")
def withdraw_consent(sme_id: str, body: ReasonIn, user: Rm, db: Db) -> dict:
    sme_for(db, user, sme_id)
    c = core.latest_consent(db, sme_id)
    if c is None or c.withdrawn_at:
        raise AppError(409, "NO_CONSENT", "Không có văn bản đồng ý nào đang ghi nhận")
    c.withdrawn_at, c.withdrawn_reason = now(), body.reason
    audit(db, user.id, "CONSENT_WITHDRAWN", "consent", c.id, {"sme": sme_id})
    db.commit()
    return _consent(c)


RmOrSme = Annotated[User, role("RM", "SME")]


@router.get("/import-template")
def import_template(_: RmOrSme) -> Response:
    return Response(excel_import.template(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="mau-nhap-dong-tien.xlsx"'})


@router.post("/smes/{sme_id}/imports")
def upload(sme_id: str, user: Rm, db: Db, file: Annotated[UploadFile, File()]) -> dict:
    s = sme_for(db, user, sme_id)
    core.require_consent(db, sme_id)
    if s.source == "BTC_DATASET":
        raise AppError(409, "DATASET_CASE", "Hồ sơ giả lập của ban tổ chức không nhận file Excel. Tạo khách hàng mới để nhập")
    cfg = get_settings()
    content = file.file.read(cfg.max_upload_bytes + 1)
    if len(content) > cfg.max_upload_bytes:
        raise AppError(413, "FILE_TOO_LARGE", f"File vượt quá {cfg.max_upload_bytes // 1024 // 1024} MB")
    digest = hashlib.sha256(content).hexdigest()
    if db.scalar(select(ImportRun.id).where(ImportRun.sme_id == sme_id, ImportRun.sha256 == digest, ImportRun.status == "ACCEPTED")):
        raise AppError(409, "DUPLICATE_FILE", "File này đã được nhập trước đó")
    payload, report = excel_import.parse(content, cfg.max_rows)
    name = (file.filename or "khong-ten.xlsx").replace("\\", "/").rsplit("/", 1)[-1][:255]
    run = ImportRun(sme_id=sme_id, filename=name, sha256=digest, status="ACCEPTED" if payload else "REJECTED", report=report, created_by=user.id)
    db.add(run)
    db.flush()
    if payload:
        payload["profile"] |= {"loai_hinh": s.legal_form, "pham_vi_tu_van": s.scope}
        cases.add_snapshot(db, sme_id, payload, f"File Excel: {name}")
    audit(db, user.id, "IMPORT_" + run.status, "import", run.id, {"sme": sme_id, "errors": report["error_count"]})
    db.commit()
    return {"id": run.id, "status": run.status, "report": report}


# --- Đánh giá ---
class Quote(Body):
    rate: Decimal = Field(ge=0, le=1)
    fee: Decimal = Field(default=Decimal(0), ge=0, lt=1)
    fee_upfront: bool = False
    source: str = Field(min_length=3, max_length=200)


class AssessIn(Body):
    quotes: dict[str, Quote] = Field(default_factory=dict, max_length=30)
    defer_days: int = Field(default=30, ge=1, le=120)
    early_discount: Decimal = Field(default=Decimal("0.02"), ge=0, le=Decimal("0.5"))
    agreed: list[str] = Field(default_factory=list, max_length=50)
    time_confirmed: bool = False
    structural_confirmed: bool = False


class DelayIn(Body):
    option_index: int = Field(ge=0)
    days: list[Annotated[int, Field(ge=0, le=365)]] = Field(min_length=1, max_length=6)


class AskIn(Body):
    question: str = Field(min_length=3, max_length=1000)
    confirmed_days: list[Annotated[int, Field(ge=0, le=365)]] = Field(default_factory=list, max_length=6)


def _assessment(db: Session, user: User, assessment_id: int) -> Assessment:
    a = db.get(Assessment, assessment_id)
    if a is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy lần đánh giá")
    sme_for(db, user, a.sme_id)
    return a


def _assessment_json(db: Session, a: Assessment) -> dict:
    snap = cases.latest_snapshot(db, a.sme_id)
    return {"id": a.id, "sme_id": a.sme_id, "snapshot_id": a.snapshot_id, "stale": snap is None or snap.id != a.snapshot_id,
            "created_at": a.created_at.isoformat(), "result": a.result}


@router.post("/smes/{sme_id}/assessments", status_code=201)
def assess(sme_id: str, body: AssessIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    sme_for(db, user, sme_id)
    return idempotent(db, user, key, f"POST /smes/{sme_id}/assessments",
                      lambda: {"id": cases.run_assessment(db, user, sme_id, body.model_dump(mode="json")).id})


@router.get("/assessments/{assessment_id}")
def get_assessment(assessment_id: int, user: Staff, db: Db) -> dict:
    return _assessment_json(db, _assessment(db, user, assessment_id))


@router.post("/assessments/{assessment_id}/delay-test")
def delay_test(assessment_id: int, body: DelayIn, user: Staff, db: Db) -> dict:
    a = _assessment(db, user, assessment_id)
    core.require_consent(db, a.sme_id)
    try:
        return recommend.simulate_delay(a.result, body.option_index, body.days)
    except ValueError as exc:
        raise AppError(422, "DELAY_NOT_POSSIBLE", str(exc)) from exc


@router.get("/ai/status")
def ai_status(_: Staff) -> dict:
    cfg = get_settings()
    ok = ai.connected(cfg)
    return {"connected": ok, "model": cfg.ai_model if ok else None}


@router.post("/assessments/{assessment_id}/ask")
def ask(assessment_id: int, body: AskIn, user: Rm, db: Db) -> dict:
    a = _assessment(db, user, assessment_id)
    core.require_consent(db, a.sme_id)
    cfg = get_settings()
    if not ai.connected(cfg):
        raise AppError(503, "AI_NOT_CONNECTED", "Trợ lý AI chưa kết nối: chưa có khóa API trên máy chủ")
    snap = cases.latest_snapshot(db, a.sme_id)
    sme = db.get(Sme, a.sme_id)
    names = [sme.name, snap.payload["profile"].get("ma_so_thue_gia_lap", "")] + [r["counterparty"] for k in ("receivables", "payables", "orders") for r in snap.payload[k]]
    question = ai.mask(body.question, names)
    db.commit()  # Không giữ giao dịch trong lúc chờ dịch vụ ngoài
    out = ai.ask(cfg, a.result, question, body.confirmed_days)
    db.add(AiExchange(assessment_id=a.id, user_id=user.id, question=question, status=out["status"], answer=out))
    audit(db, user.id, "AI_ASKED", "assessment", a.id, {"status": out["status"], "tools": [t["tool"] for t in out["tools"]]})
    db.commit()
    return out


# --- Tư vấn ---
class AdviceIn(Body):
    option_index: int | None = Field(default=None, ge=0)
    message: str = Field(default="", max_length=5000)
    override_reason: str = Field(default="", max_length=1000)


class EditIn(Body):
    revision: int
    message: str = Field(max_length=5000)


class RevisionIn(Body):
    revision: int


class WithdrawIn(RevisionIn):
    reason: str = Field(max_length=1000)


class ReviewIn(RevisionIn):
    decision: Literal["approve", "request_changes", "reject"]
    reason: str = Field(default="", max_length=2000)


def _advice(db: Session, a: Advice) -> dict:
    r = db.execute(select(Review, User.full_name).join(User, User.id == Review.reviewer_id).where(Review.advice_id == a.id)).first()
    return {"id": a.id, "sme_id": a.sme_id, "sme_name": db.get(Sme, a.sme_id).name, "version": a.version, "state": a.state, "revision": a.revision,
            "assessment_id": a.assessment_id, "author_id": a.author_id, "author": db.get(User, a.author_id).full_name, "content": a.content,
            "updated_at": a.updated_at.isoformat(), "published_at": a.published_at.isoformat() if a.published_at else None,
            "review": None if r is None else {"reviewer": r[1], "decision": r[0].decision, "reason": r[0].reason, "at": r[0].created_at.isoformat(),
                                               "self_review": r[0].reviewer_id == a.author_id}}


@router.post("/assessments/{assessment_id}/advice", status_code=201)
def create_advice(assessment_id: int, body: AdviceIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    _assessment(db, user, assessment_id)  # Kiểm quyền trước, kể cả khi gửi lại cùng mã yêu cầu
    return idempotent(db, user, key, f"POST /assessments/{assessment_id}/advice",
                      lambda: _advice(db, adv.create(db, user, assessment_id, body.option_index, body.message, body.override_reason)))


@router.get("/advices")
def list_advices(user: Staff, db: Db, state: str | None = None, sme_id: str | None = None) -> list[dict]:
    q = select(Advice).join(Assignment, (Assignment.sme_id == Advice.sme_id) & (Assignment.user_id == user.id)).order_by(Advice.updated_at.desc()).limit(100)
    if state:
        q = q.where(Advice.state == state)
    if sme_id:
        q = q.where(Advice.sme_id == sme_id)
    return [_advice(db, a) for a in db.scalars(q)]


@router.get("/advices/{advice_id}")
def get_advice(advice_id: int, user: Staff, db: Db) -> dict:
    return _advice(db, adv.get_advice(db, user, advice_id))


@router.patch("/advices/{advice_id}")
def edit_advice(advice_id: int, body: EditIn, user: Rm, db: Db) -> dict:
    return idempotent(db, user, None, "", lambda: _advice(db, adv.edit(db, user, adv.get_advice(db, user, advice_id), body.revision, body.message)))


@router.post("/advices/{advice_id}/submit")
def submit_advice(advice_id: int, body: RevisionIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    a = adv.get_advice(db, user, advice_id)
    return idempotent(db, user, key, f"submit {advice_id}", lambda: _advice(db, adv.submit(db, user, a, body.revision)))


@router.post("/advices/{advice_id}/review")
def review_advice(advice_id: int, body: ReviewIn, user: Reviewer, db: Db, key: IdemKey = None) -> dict:
    a = adv.get_advice(db, user, advice_id)
    allow_self = get_settings().allow_self_review
    return idempotent(db, user, key, f"review {advice_id}",
                      lambda: _advice(db, adv.review(db, user, a, body.revision, body.decision, body.reason, allow_self)))


@router.post("/advices/{advice_id}/publish")
def publish_advice(advice_id: int, body: RevisionIn, user: Rm, db: Db, tasks: BackgroundTasks, key: IdemKey = None) -> dict:
    a = adv.get_advice(db, user, advice_id)
    cfg = get_settings()
    mails: list[int] = []

    def act() -> dict:
        done = adv.publish(db, user, a, body.revision, cfg.allow_self_review)
        # Báo doanh nghiệp ngay trong hệ thống và qua email. Nằm trong cùng giao dịch nên gửi lại cùng mã yêu cầu không báo hai lần.
        mails.extend(inbox.notify(db, cfg, inbox.people(db, a.sme_id, ("SME",)), "ADVICE", f"Có bản tư vấn mới số {done.version}",
                                  "Chuyên viên ngân hàng vừa công bố bản tư vấn vốn lưu động cho doanh nghiệp.", "#/sme/tu-van"))
        return _advice(db, done)
    out = idempotent(db, user, key, f"publish {advice_id}", act)
    tasks.add_task(send_mail, mails)
    return out


@router.post("/advices/{advice_id}/withdraw")
def withdraw_advice(advice_id: int, body: WithdrawIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    a = adv.get_advice(db, user, advice_id)
    return idempotent(db, user, key, f"withdraw {advice_id}", lambda: _advice(db, adv.withdraw(db, user, a, body.revision, body.reason)))


@router.get("/my/advice")
def my_advice(user: SmeUser, db: Db) -> dict:
    sid = db.scalar(select(Assignment.sme_id).where(Assignment.user_id == user.id))
    if sid is None:
        raise AppError(404, "NOT_FOUND", "Tài khoản chưa được gắn với hồ sơ doanh nghiệp nào")
    return adv.published_for_sme(db, user, sid)


# --- Cổng doanh nghiệp ---
def _company(s: Sme) -> dict:
    return {"id": s.id, "name": s.name, "legal_form": s.legal_form, "scope": s.scope, "source": s.source, "tax_code": s.tax_code, "address": s.address,
            "industry": s.industry, "contact_name": s.contact_name, "contact_email": s.contact_email, "contact_phone": s.contact_phone,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None}


@router.get("/my/company")
def my_company(user: SmeUser, db: Db) -> dict:
    s = inbox.sme_of(db, user)
    staff = [accounts.staff_card(u) for u in inbox.people(db, s.id, ("RM",))]
    return _company(s) | {"consent": _consent(core.latest_consent(db, s.id)), "staff": staff,
                          "snapshot": cases.snapshot_summary(cases.latest_snapshot(db, s.id)), "accepts_uploads": s.source != "BTC_DATASET"}


class CompanyIn(Body):
    address: str = Field(default="", max_length=300)
    industry: str = Field(default="", max_length=120)
    contact_name: str = Field(min_length=2, max_length=200)
    contact_email: str = Field(max_length=254)
    contact_phone: str = Field(max_length=20)


@router.patch("/my/company")
def update_company(body: CompanyIn, user: SmeUser, db: Db) -> dict:
    return _company(accounts.update_company(db, user, inbox.sme_of(db, user), body.model_dump()))


@router.patch("/smes/{sme_id}/company")
def staff_update_company(sme_id: str, body: CompanyIn, user: Rm, db: Db) -> dict:
    """RM phụ trách cập nhật địa chỉ, ngành, người liên hệ khi doanh nghiệp báo qua kênh khác."""
    return _company(accounts.update_company(db, user, core.sme_for(db, user, sme_id), body.model_dump()))


@router.get("/my/uploads")
def my_uploads(user: SmeUser, db: Db) -> list[dict]:
    return uploads.for_sme(db, user)


@router.post("/my/uploads", status_code=201)
def my_upload(user: SmeUser, db: Db, tasks: BackgroundTasks, file: Annotated[UploadFile, File()],
              accept_policy: Annotated[bool, Form()] = False, note: Annotated[str, Form(max_length=1000)] = "") -> dict:
    cfg = get_settings()
    content = file.file.read(cfg.max_upload_bytes + 1)
    out, mails = uploads.submit(db, cfg, user, content, file.filename or "", note, accept_policy)
    tasks.add_task(send_mail, mails)
    return out


# --- Dữ liệu doanh nghiệp gửi, phía RM ---
@router.get("/uploads")
def staff_uploads(user: Rm, db: Db, status: str | None = None, sme_id: str | None = None) -> list[dict]:
    return uploads.for_staff(db, user, status, sme_id)


@router.get("/uploads/{upload_id}/file")
def upload_file(upload_id: int, user: RmOrSme, db: Db) -> Response:
    up = uploads.get(db, user, upload_id)
    safe = "".join(c for c in up.filename if c.isalnum() or c in "._-") or "du-lieu.xlsx"
    return Response(up.content, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{safe}"'})


class DecideIn(Body):
    accept: bool
    reason: str = Field(default="", max_length=1000)


@router.post("/uploads/{upload_id}/decision")
def decide_upload(upload_id: int, body: DecideIn, user: Rm, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = uploads.decide(db, get_settings(), user, upload_id, body.accept, body.reason)
    tasks.add_task(send_mail, mails)
    return out


# --- Trao đổi ---
MsgUser = Annotated[User, role("RM", "REVIEWER", "SME")]


class MessageIn(Body):
    body: str = Field(default="", max_length=4000)
    topic: Literal["CHUNG", "TU_VAN", "DU_LIEU"] = "CHUNG"
    attachment_id: int | None = None


@router.get("/conversations")
def list_conversations(user: MsgUser, db: Db) -> list[dict]:
    return inbox.conversations(db, user)


@router.get("/smes/{sme_id}/messages")
def get_messages(sme_id: str, user: MsgUser, db: Db, after: int = 0) -> dict:
    """after: chỉ lấy tin có mã lớn hơn, dùng cho trình duyệt hỏi tin mới định kỳ."""
    out = support.thread(db, user, sme_id, after)
    db.commit()
    return out


@router.post("/smes/{sme_id}/messages", status_code=201)
def post_message(sme_id: str, body: MessageIn, user: MsgUser, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = support.post(db, get_settings(), user, sme_id, body.body, body.topic, body.attachment_id)
    db.commit()
    tasks.add_task(send_mail, mails)
    return out


@router.post("/smes/{sme_id}/attachments", status_code=201)
def post_attachment(sme_id: str, user: MsgUser, db: Db, file: Annotated[UploadFile, File()]) -> dict:
    out = support.attach(db, user, sme_id, file.file.read(support.ATTACH_MAX + 1), file.filename or "")
    db.commit()
    return out


@router.get("/attachments/{attachment_id}")
def get_attachment(attachment_id: int, user: MsgUser, db: Db) -> Response:
    a = support.attachment(db, user, attachment_id)
    audit(db, user.id, "ATTACHMENT_DOWNLOADED", "sme", a.sme_id, {"attachment": a.id})
    db.commit()
    return Response(a.content, media_type=a.content_type, headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(a.filename)}", "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


class HandoffIn(Body):
    note: str = Field(default="", max_length=4000)


@router.post("/smes/{sme_id}/handoff")
def post_handoff(sme_id: str, body: HandoffIn, user: SmeUser, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = support.request_handoff(db, get_settings(), user, sme_id, body.note)
    db.commit()
    tasks.add_task(send_mail, mails)
    return out


class NoteIn(Body):
    body: str = Field(min_length=1, max_length=4000)


@router.post("/smes/{sme_id}/notes", status_code=201)
def post_note(sme_id: str, body: NoteIn, user: Rm, db: Db) -> dict:
    out = support.add_note(db, user, sme_id, body.body)
    db.commit()
    return out


@router.post("/smes/{sme_id}/copilot")
def post_copilot(sme_id: str, user: Rm, db: Db) -> dict:
    """Tóm tắt và gợi ý trả lời cho chuyên viên. Không gửi gì cho doanh nghiệp."""
    out = support.copilot(db, get_settings(), user, sme_id)
    db.commit()
    return out


@router.get("/support/inbox")
def support_inbox(user: Rm, db: Db, state: Literal["AI", "WAITING_RM", "RM", "RESOLVED"] | None = None,
                  priority: Literal["NORMAL", "HIGH", "URGENT"] | None = None, q: str | None = Query(default=None, max_length=100)) -> list[dict]:
    out = support.staff_inbox(db, user, state, priority, q)
    db.commit()
    return out


@router.post("/support/{request_id}/accept")
def support_accept(request_id: int, user: Rm, db: Db) -> dict:
    out = support.accept(db, user, request_id)
    db.commit()
    return out


class TransferIn(Body):
    to_user_id: int
    note: str = Field(default="", max_length=2000)


@router.post("/support/{request_id}/transfer")
def support_transfer(request_id: int, body: TransferIn, user: Rm, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = support.transfer(db, get_settings(), user, request_id, body.to_user_id, body.note)
    db.commit()
    tasks.add_task(send_mail, mails)
    return out


class RequestPatch(Body):
    priority: Literal["NORMAL", "HIGH", "URGENT"] | None = None
    category: Literal["TIN_DUNG", "KHIEU_NAI", "TU_VAN", "DU_LIEU", "KHAC"] | None = None


@router.patch("/support/{request_id}")
def support_update(request_id: int, body: RequestPatch, user: Rm, db: Db) -> dict:
    out = support.update_request(db, user, request_id, body.priority, body.category)
    db.commit()
    return out


class ResolveIn(Body):
    note: str = Field(default="", max_length=2000)


@router.post("/support/{request_id}/resolve")
def support_resolve(request_id: int, body: ResolveIn, user: Rm, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = support.resolve(db, get_settings(), user, request_id, body.note)
    db.commit()
    tasks.add_task(send_mail, mails)
    return out


@router.post("/support/{request_id}/reopen")
def support_reopen(request_id: int, user: RmOrSme, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = support.reopen(db, get_settings(), user, request_id)
    db.commit()
    tasks.add_task(send_mail, mails)
    return out


class RateIn(Body):
    rating: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=1000)


@router.post("/support/{request_id}/rate")
def support_rate(request_id: int, body: RateIn, user: SmeUser, db: Db) -> dict:
    out = support.rate(db, user, request_id, body.rating, body.note)
    db.commit()
    return out


@router.get("/admin/support/stats")
def support_stats(_: Admin, db: Db, days: int = Query(default=30, ge=1, le=365)) -> dict:
    out = support.stats(db, days)
    db.commit()
    return out


# --- Quản trị: đăng ký và hộp thư đi ---
@router.get("/admin/registrations")
def list_registrations(_: Admin, db: Db, status: Literal["PENDING", "APPROVED", "REJECTED"] | None = None) -> list[dict]:
    return accounts.list_registrations(db, status)


class ApproveIn(Body):
    sme_id: str | None = Field(default=None, max_length=32)
    scope: Literal["chi_vpbank", "thi_truong"] = "chi_vpbank"
    rm_ids: list[int] = Field(default_factory=list, max_length=10)


@router.post("/admin/registrations/{reg_id}/approve")
def approve_registration(reg_id: int, body: ApproveIn, admin: Admin, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = accounts.approve(db, get_settings(), admin, reg_id, body.sme_id or None, body.scope, body.rm_ids)
    tasks.add_task(send_mail, mails)
    return out


@router.post("/admin/registrations/{reg_id}/reject")
def reject_registration(reg_id: int, body: ReasonIn, admin: Admin, db: Db, tasks: BackgroundTasks) -> dict:
    out, mails = accounts.reject(db, get_settings(), admin, reg_id, body.reason)
    tasks.add_task(send_mail, mails)
    return out


@router.get("/admin/outbox")
def outbox(_: Admin, db: Db, status: str | None = None) -> dict:
    q = select(OutboxEmail).order_by(OutboxEmail.id.desc()).limit(200)
    if status:
        q = q.where(OutboxEmail.status == status)
    cfg = get_settings()
    # Thư đặt lại mật khẩu chứa đường dẫn dùng được: không cho quản trị viên đọc nội dung.
    items = [{"id": m.id, "to": m.to_addr, "subject": m.subject, "kind": m.kind, "status": m.status, "attempts": m.attempts, "error": m.error,
              "created_at": m.created_at.isoformat(), "sent_at": m.sent_at.isoformat() if m.sent_at else None,
              "body": "(Nội dung ẩn vì chứa đường dẫn đặt lại mật khẩu)" if m.sensitive else m.body} for m in db.scalars(q)]
    return {"smtp": cfg.smtp_enabled, "google": cfg.google_enabled, "items": items}


@router.post("/admin/outbox/retry")
def outbox_retry(admin: Admin, db: Db) -> dict:
    out = mailer.deliver(db, get_settings())
    audit(db, admin.id, "OUTBOX_RETRY", "outbox", "-", out)
    db.commit()
    return out
