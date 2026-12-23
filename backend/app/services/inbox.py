"""Thông báo trong hệ thống và trao đổi giữa doanh nghiệp với RM phụ trách hồ sơ."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Assignment, Message, MessageRead, Notification, Sme, User, now
from . import mailer
from .core import AppError, audit, sme_for

STAFF = ("RM", "REVIEWER")
TOPICS = {"CHUNG": "Trao đổi chung", "TU_VAN": "Bản tư vấn", "DU_LIEU": "Dữ liệu"}


def link_url(cfg: Settings, link: str) -> str:
    return cfg.public_base_url.rstrip("/") + "/" + link.lstrip("/") if link else cfg.public_base_url


def notify(db: Session, cfg: Settings, users: list[User], kind: str, title: str, body: str = "", link: str = "", email: bool = True,
           email_body: str | None = None) -> list[int]:
    """Tạo thông báo cho từng người và xếp email vào hộp thư đi. Trả về mã thư để gửi sau khi lưu giao dịch.

    email_body thay cho body trong email: tin nhắn trao đổi không đưa nội dung (có thể chứa số liệu tài chính) vào email."""
    mail_ids: list[int] = []
    for u in {u.id: u for u in users if u.active}.values():
        db.add(Notification(user_id=u.id, kind=kind, title=title[:200], body=body, link=link))
        if email:
            text = f"Kính gửi {u.full_name},\n\n{title}.\n{body if email_body is None else email_body}\n\nXem chi tiết: {link_url(cfg, link)}"
            m = mailer.queue(db, u.email, f"[CapitalFlow AI] {title}", text, kind)
            if m:
                mail_ids.append(m.id)
    db.flush()
    return mail_ids


def people(db: Session, sme_id: str, roles: tuple[str, ...]) -> list[User]:
    q = select(User).join(Assignment, Assignment.user_id == User.id).where(Assignment.sme_id == sme_id, User.role.in_(roles), User.active.is_(True))
    return list(db.scalars(q))


def sme_of(db: Session, user: User) -> Sme:
    """Hồ sơ của tài khoản doanh nghiệp. Mỗi tài khoản SME gắn đúng một hồ sơ."""
    sid = db.scalar(select(Assignment.sme_id).where(Assignment.user_id == user.id))
    if sid is None:
        raise AppError(404, "NOT_FOUND", "Tài khoản chưa được gắn với hồ sơ doanh nghiệp nào")
    return db.get(Sme, sid)


# --- Trao đổi ---
def _message(m: Message, author: User) -> dict:
    return {"id": m.id, "sme_id": m.sme_id, "author": author.full_name, "author_id": author.id, "author_role": author.role,
            "body": m.body, "topic": m.topic, "created_at": m.created_at.isoformat()}


def mark(db: Session, user: User, sme_id: str, last_id: int) -> None:
    r = db.get(MessageRead, (user.id, sme_id))
    if r is None:
        db.add(MessageRead(user_id=user.id, sme_id=sme_id, last_id=last_id))
    elif last_id > r.last_id:
        r.last_id = last_id


# Đọc và gửi tin nhắn ở services/support.py (trạng thái hội thoại, trợ lý tự động, chuyển chuyên viên).


def conversations(db: Session, user: User) -> list[dict]:
    """Danh sách hồ sơ có trao đổi, kèm số tin chưa đọc. Chỉ trong các hồ sơ được phân công."""
    sme_ids = list(db.scalars(select(Assignment.sme_id).where(Assignment.user_id == user.id)))
    if not sme_ids:
        return []
    visible = [Message.sme_id.in_(sme_ids)] + ([Message.internal.is_(False)] if user.role == "SME" else [])
    last = dict(db.execute(select(Message.sme_id, func.max(Message.id)).where(*visible).group_by(Message.sme_id)).all())
    reads = dict(db.execute(select(MessageRead.sme_id, MessageRead.last_id).where(MessageRead.user_id == user.id)).all())
    out = []
    for sid, last_id in last.items():
        m = db.get(Message, last_id)
        a = db.get(User, m.author_id)
        # Doanh nghiệp không thấy ghi chú nội bộ; chuyên viên không bị báo tin mà trợ lý AI đã xử lý
        seen = Message.internal.is_(False) if user.role == "SME" else Message.needs_staff.is_(True)
        unread = db.scalar(select(func.count()).select_from(Message).where(Message.sme_id == sid, Message.id > reads.get(sid, 0),
                                                                           Message.author_id != user.id, seen)) or 0
        out.append({"sme_id": sid, "sme_name": db.get(Sme, sid).name, "unread": unread, "last": _message(m, a)})
    return sorted(out, key=lambda x: x["last"]["id"], reverse=True)


def unread_messages(db: Session, user: User) -> int:
    return sum(c["unread"] for c in conversations(db, user))


# --- Thông báo ---
def notifications(db: Session, user: User, limit: int = 50) -> list[dict]:
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(min(max(limit, 1), 200)))
    return [{"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "link": n.link, "created_at": n.created_at.isoformat(),
             "read": n.read_at is not None} for n in rows]


def unread_notifications(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))) or 0


def read_notifications(db: Session, user: User, ids: list[int] | None) -> None:
    q = select(Notification).where(Notification.user_id == user.id, Notification.read_at.is_(None))
    if ids is not None:
        q = q.where(Notification.id.in_(ids))
    for n in db.scalars(q):
        n.read_at = now()
