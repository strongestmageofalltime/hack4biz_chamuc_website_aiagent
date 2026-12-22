"""Lỗi nghiệp vụ, nhật ký, đăng nhập, phân quyền theo SME và chống gửi lặp."""
from __future__ import annotations

import hashlib
import secrets
from contextvars import ContextVar
from datetime import date, timedelta
from typing import Any, Callable

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import PURPOSE, Assignment, AuditLog, Consent, IdempotencyKey, LoginSession, Sme, User, now

trace_id: ContextVar[str] = ContextVar("trace_id", default="-")
_hasher = PasswordHasher()
_DUMMY = _hasher.hash(secrets.token_hex(16))
MIN_PASSWORD = 12


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.extra = status, code, message, extra or {}


def audit(db: Session, user_id: int | None, action: str, object_type: str, object_id: Any, detail: dict | None = None) -> None:
    db.add(AuditLog(user_id=user_id, action=action, object_type=object_type, object_id=str(object_id),
                    trace_id=trace_id.get(), detail=detail or {}))


# --- Mật khẩu và phiên ---
def hash_password(raw: str) -> str:
    return _hasher.hash(raw)


def check_password_rule(raw: str, username: str) -> None:
    if len(raw) < MIN_PASSWORD or len(raw) > 128:
        raise AppError(422, "WEAK_PASSWORD", f"Mật khẩu phải dài từ {MIN_PASSWORD} đến 128 ký tự")
    if username.lower() in raw.lower() or len(set(raw)) < 5:
        raise AppError(422, "WEAK_PASSWORD", "Mật khẩu không được chứa tên đăng nhập hoặc lặp ít ký tự")


def verify_password(hashed: str, raw: str) -> bool:
    try:
        return _hasher.verify(hashed, raw)
    except (VerificationError, InvalidHashError):
        return False


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def login(db: Session, username: str, password: str) -> tuple[User, str, str]:
    cfg = get_settings()
    denied = AppError(401, "LOGIN_FAILED", "Tên đăng nhập hoặc mật khẩu không đúng, hoặc tài khoản đang tạm khóa")
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    if user is None:
        verify_password(_DUMMY, password)
        audit(db, None, "LOGIN_FAILED", "user", "-")
        db.commit()
        raise denied
    locked = user.locked_until is not None and user.locked_until > now()
    good = verify_password(user.password_hash, password)
    if locked or not user.active or not good:
        if not locked and not good:
            # Cộng ngay trong câu lệnh để các lần thử song song không ghi đè nhau.
            db.execute(update(User).where(User.id == user.id).values(failed_logins=User.failed_logins + 1))
            db.refresh(user)
            if user.failed_logins >= cfg.login_max_failures:
                user.locked_until = now() + timedelta(minutes=cfg.login_lock_minutes)
                user.failed_logins = 0
        audit(db, user.id, "LOGIN_FAILED", "user", user.id, {"locked": locked})
        db.commit()
        raise denied
    user.failed_logins, user.locked_until = 0, None
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    db.add(LoginSession(token_hash=_digest(token), user_id=user.id, csrf=csrf, expires_at=now() + timedelta(hours=cfg.session_hours)))
    audit(db, user.id, "LOGIN", "user", user.id)
    db.commit()
    return user, token, csrf


def session_user(db: Session, token: str | None) -> tuple[User, LoginSession]:
    if token:
        s = db.get(LoginSession, _digest(token))
        if s and not s.revoked and s.expires_at > now():
            user = db.get(User, s.user_id)
            if user and user.active:
                return user, s
    raise AppError(401, "NOT_LOGGED_IN", "Phiên đăng nhập không còn hiệu lực")


def revoke_sessions(db: Session, user_id: int, keep: str | None = None) -> None:
    q = update(LoginSession).where(LoginSession.user_id == user_id)
    if keep:
        q = q.where(LoginSession.token_hash != keep)
    db.execute(q.values(revoked=True))


def create_user(db: Session, actor: int | None, username: str, full_name: str, role: str, password: str) -> User:
    username, full_name = username.strip().lower(), full_name.strip()
    if len(username) < 3 or not full_name:
        raise AppError(422, "BAD_USER", "Tên đăng nhập cần từ 3 ký tự và họ tên không được để trống")
    if db.scalar(select(User.id).where(User.username == username)):
        raise AppError(409, "USERNAME_TAKEN", "Tên đăng nhập đã tồn tại")
    check_password_rule(password, username)
    user = User(username=username, full_name=full_name.strip(), role=role, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    audit(db, actor, "USER_CREATED", "user", user.id, {"role": role})
    return user


# --- Quyền theo SME ---
def sme_for(db: Session, user: User, sme_id: str) -> Sme:
    """404 cho cả hồ sơ không tồn tại và hồ sơ không được phân công, để không lộ mã hồ sơ."""
    sme = db.get(Sme, sme_id)
    if sme is None or db.get(Assignment, (user.id, sme_id)) is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy hồ sơ trong danh sách bạn phụ trách")
    return sme


# --- Đồng ý sử dụng dữ liệu ---
def latest_consent(db: Session, sme_id: str) -> Consent | None:
    return db.scalar(select(Consent).where(Consent.sme_id == sme_id, Consent.purpose == PURPOSE).order_by(Consent.id.desc()).limit(1))


def consent_state(c: Consent | None, today: date | None = None) -> str:
    today = today or date.today()
    if c is None:
        return "none"
    if c.withdrawn_at is not None:
        return "withdrawn"
    if today > c.expires_on:
        return "expired"
    return "valid" if today >= c.granted_on else "none"


def require_consent(db: Session, sme_id: str) -> None:
    state = consent_state(latest_consent(db, sme_id))
    if state != "valid":
        msg = {"none": "Khách hàng chưa có văn bản đồng ý dùng dữ liệu", "expired": "Văn bản đồng ý đã hết hạn",
               "withdrawn": "Khách hàng đã rút lại đồng ý"}[state]
        raise AppError(409, "CONSENT_REQUIRED", msg, {"consent": state})


# --- Chống gửi lặp ---
def idempotent(db: Session, user: User, key: str | None, endpoint: str, action: Callable[[], dict]) -> dict:
    """Chạy action trong một giao dịch. Cùng khóa và cùng đường dẫn trả lại đúng kết quả cũ."""
    def previous() -> dict | None:
        old = db.get(IdempotencyKey, (user.id, key)) if key else None
        if old and old.endpoint != endpoint:
            raise AppError(422, "IDEMPOTENCY_REUSED", "Mã yêu cầu đã dùng cho thao tác khác")
        return old.response if old else None

    if key and len(key) > 80:
        raise AppError(422, "IDEMPOTENCY_INVALID", "Mã yêu cầu quá dài")
    old = previous()
    if old is not None:
        return old
    try:
        response = action()
        if key:
            db.add(IdempotencyKey(user_id=user.id, key=key, endpoint=endpoint, response=response))
        db.commit()
        return response
    except IntegrityError as exc:
        db.rollback()
        old = previous()
        if old is not None:
            return old
        raise AppError(409, "CONFLICT", "Dữ liệu vừa được người khác thay đổi. Tải lại trang rồi thử lại") from exc
    except Exception:
        db.rollback()
        raise
