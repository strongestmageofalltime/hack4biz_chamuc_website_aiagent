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


def notify(db: Session, cfg: Settings, users: list[User], kind: str, title: str, body: str = "", link: str = "", email: bool = True) -> list[int]:
    """Tạo thông báo cho từng người và xếp email vào hộp thư đi. Trả về mã thư để gửi sau khi lưu giao dịch."""
    mail_ids: list[int] = []
    for u in {u.id: u for u in users if u.active}.values():
        db.add(Notification(user_id=u.id, kind=kind, title=title[:200], body=body, link=link))
        if email:
            text = f"Kính gửi {u.full_name},\n\n{title}.\n{body}\n\nXem chi tiết: {link_url(cfg, link)}"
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


def thread(db: Session, user: User, sme_id: str, mark_read: bool = True) -> dict:
    sme = sme_for(db, user, sme_id)
    rows = db.execute(select(Message, User).join(User, User.id == Message.author_id).where(Message.sme_id == sme_id).order_by(Message.id).limit(500)).all()
    if mark_read and rows:
        mark(db, user, sme_id, rows[-1][0].id)
    staff = [{"id": u.id, "full_name": u.full_name, "job_title": u.job_title} for u in people(db, sme_id, STAFF)]
    return {"sme_id": sme.id, "sme_name": sme.name, "staff": staff, "items": [_message(m, a) for m, a in rows]}


def mark(db: Session, user: User, sme_id: str, last_id: int) -> None:
    r = db.get(MessageRead, (user.id, sme_id))
    if r is None:
        db.add(MessageRead(user_id=user.id, sme_id=sme_id, last_id=last_id))
    elif last_id > r.last_id:
        r.last_id = last_id


def post(db: Session, cfg: Settings, user: User, sme_id: str, body: str, topic: str) -> tuple[dict, list[int]]:
    sme = sme_for(db, user, sme_id)
    body = body.strip()
    if len(body) < 2:
        raise AppError(422, "MESSAGE_REQUIRED", "Nội dung trao đổi không được để trống")
    if topic not in TOPICS:
        raise AppError(422, "BAD_TOPIC", "Chủ đề không hợp lệ")
    m = Message(sme_id=sme_id, author_id=user.id, body=body, topic=topic)
    db.add(m)
    db.flush()
    mark(db, user, sme_id, m.id)
    audit(db, user.id, "MESSAGE_SENT", "sme", sme_id, {"topic": topic})
    preview = body if len(body) <= 300 else body[:297] + "..."
    if user.role == "SME":
        targets, title, link = people(db, sme_id, STAFF), f"{sme.name} gửi trao đổi mới", f"#/trao-doi/{sme_id}"
    else:
        targets, title, link = people(db, sme_id, ("SME",)), f"Chuyên viên {user.full_name} đã phản hồi", "#/sme/trao-doi"
    mails = notify(db, cfg, [u for u in targets if u.id != user.id], "MESSAGE", title, f"Chủ đề: {TOPICS[topic]}.\n\n{preview}", link)
    return _message(m, user), mails


def conversations(db: Session, user: User) -> list[dict]:
    """Danh sách hồ sơ có trao đổi, kèm số tin chưa đọc. Chỉ trong các hồ sơ được phân công."""
    sme_ids = list(db.scalars(select(Assignment.sme_id).where(Assignment.user_id == user.id)))
    if not sme_ids:
        return []
    last = dict(db.execute(select(Message.sme_id, func.max(Message.id)).where(Message.sme_id.in_(sme_ids)).group_by(Message.sme_id)).all())
    reads = dict(db.execute(select(MessageRead.sme_id, MessageRead.last_id).where(MessageRead.user_id == user.id)).all())
    out = []
    for sid, last_id in last.items():
        m = db.get(Message, last_id)
        a = db.get(User, m.author_id)
        unread = db.scalar(select(func.count()).select_from(Message).where(Message.sme_id == sid, Message.id > reads.get(sid, 0), Message.author_id != user.id)) or 0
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
