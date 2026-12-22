"""API /api/v1. Mọi quyền được kiểm ở đây hoặc trong services, không dựa vào giao diện."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, Depends, File, Header, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..domain import recommend
from ..models import PURPOSE, Advice, AiExchange, Assessment, Assignment, AuditLog, Consent, ImportRun, LoginSession, Product, Review, Sme, User, now
from ..services import advice as adv
from ..services import ai, cases, core, excel_import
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
Reviewer = Annotated[User, role("REVIEWER")]
Staff = Annotated[User, role("RM", "REVIEWER")]
SmeUser = Annotated[User, role("SME")]


# --- Đăng nhập ---
class LoginIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)


class PasswordIn(BaseModel):
    current: str = Field(max_length=128)
    new: str = Field(max_length=128)


def _me(u: User, csrf: str) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "must_change_password": u.must_change_password, "csrf": csrf}


@router.post("/auth/login")
def login(body: LoginIn, response: Response, db: Db) -> dict:
    user, token, csrf = core.login(db, body.username, body.password)
    cfg = get_settings()
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=cfg.cookie_secure, max_age=cfg.session_hours * 3600, path="/")
    return _me(user, csrf)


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
    role: Literal["ADMIN", "RM", "REVIEWER", "SME"]


class UserPatch(Body):
    active: bool | None = None
    reset_password: bool = False


class AssignIn(Body):
    user_id: int
    sme_ids: list[str] = Field(min_length=1, max_length=200)
    remove: bool = False


class DatasetIn(Body):
    sme_ids: list[str] | None = Field(default=None, max_length=2000)


def _user(u: User) -> dict:
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "active": u.active,
            "must_change_password": u.must_change_password, "locked": bool(u.locked_until and u.locked_until > now())}


def _temp_password() -> str:
    return secrets.token_urlsafe(12)


@router.get("/admin/users")
def list_users(_: Admin, db: Db) -> list[dict]:
    counts = dict(db.execute(select(Assignment.user_id, func.count()).group_by(Assignment.user_id)).all())
    return [_user(u) | {"assigned": counts.get(u.id, 0)} for u in db.scalars(select(User).order_by(User.id))]


@router.post("/admin/users", status_code=201)
def add_user(body: UserIn, admin: Admin, db: Db) -> dict:
    temp = _temp_password()
    u = core.create_user(db, admin.id, body.username, body.full_name, body.role, temp)
    db.commit()
    return _user(u) | {"temporary_password": temp}


@router.patch("/admin/users/{user_id}")
def patch_user(user_id: int, body: UserPatch, admin: Admin, db: Db) -> dict:
    u = db.get(User, user_id)
    if u is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy tài khoản")
    if u.id == admin.id:
        raise AppError(409, "SELF_CHANGE", "Không thể tự khóa hoặc đặt lại mật khẩu của chính mình tại đây")
    extra = {}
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
def audit_list(_: Admin, db: Db, before: int | None = None) -> list[dict]:
    q = select(AuditLog, User.username).outerjoin(User, User.id == AuditLog.user_id).order_by(AuditLog.id.desc()).limit(100)
    if before:
        q = q.where(AuditLog.id < before)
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
    rows = []
    for s in db.scalars(base.order_by(Sme.id).limit(min(max(limit, 1), 100)).offset(max(offset, 0))):
        last = db.scalar(select(Assessment).where(Assessment.sme_id == s.id).order_by(Assessment.id.desc()).limit(1))
        a = db.scalar(select(Advice).where(Advice.sme_id == s.id).order_by(Advice.id.desc()).limit(1))
        rows.append({"id": s.id, "name": s.name, "legal_form": s.legal_form, "scope": s.scope, "source": s.source,
                     "consent": core.consent_state(core.latest_consent(db, s.id)), "verdict": last.result["verdict"] if last else None,
                     "need": last.result["position"]["need"] if last and last.result["position"] else None, "advice_state": a.state if a else None})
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
    return {"id": s.id, "name": s.name, "legal_form": s.legal_form, "scope": s.scope, "source": s.source, "consent": _consent(core.latest_consent(db, sme_id)),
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


@router.get("/import-template")
def import_template(_: Rm) -> Response:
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
            "review": None if r is None else {"reviewer": r[1], "decision": r[0].decision, "reason": r[0].reason, "at": r[0].created_at.isoformat()}}


@router.post("/assessments/{assessment_id}/advice", status_code=201)
def create_advice(assessment_id: int, body: AdviceIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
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
    return idempotent(db, user, key, f"submit {advice_id}", lambda: _advice(db, adv.submit(db, user, adv.get_advice(db, user, advice_id), body.revision)))


@router.post("/advices/{advice_id}/review")
def review_advice(advice_id: int, body: ReviewIn, user: Reviewer, db: Db, key: IdemKey = None) -> dict:
    return idempotent(db, user, key, f"review {advice_id}",
                      lambda: _advice(db, adv.review(db, user, adv.get_advice(db, user, advice_id), body.revision, body.decision, body.reason)))


@router.post("/advices/{advice_id}/publish")
def publish_advice(advice_id: int, body: RevisionIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    return idempotent(db, user, key, f"publish {advice_id}", lambda: _advice(db, adv.publish(db, user, adv.get_advice(db, user, advice_id), body.revision)))


@router.post("/advices/{advice_id}/withdraw")
def withdraw_advice(advice_id: int, body: WithdrawIn, user: Rm, db: Db, key: IdemKey = None) -> dict:
    return idempotent(db, user, key, f"withdraw {advice_id}",
                      lambda: _advice(db, adv.withdraw(db, user, adv.get_advice(db, user, advice_id), body.revision, body.reason)))


@router.get("/my/advice")
def my_advice(user: SmeUser, db: Db) -> dict:
    sid = db.scalar(select(Assignment.sme_id).where(Assignment.user_id == user.id))
    if sid is None:
        raise AppError(404, "NOT_FOUND", "Tài khoản chưa được gắn với hồ sơ doanh nghiệp nào")
    return adv.published_for_sme(db, user, sid)
