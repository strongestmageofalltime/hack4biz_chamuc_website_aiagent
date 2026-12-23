"""Hộp thư đi và gửi email qua SMTP.

Mọi email được ghi vào bảng outbox_emails trong cùng giao dịch với nghiệp vụ, rồi mới gửi sau khi giao dịch đã lưu.
Không có cấu hình SMTP thì thư giữ trạng thái NOT_CONFIGURED để quản trị viên thấy và gửi lại khi đã cấu hình.
"""
from __future__ import annotations

import logging
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import OutboxEmail, now

log = logging.getLogger("capitalflow.mail")
EMAIL_RE = re.compile(r"^[^@\s<>\"']{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}$")
FOOTER = ("\n\n--\nCapitalFlow AI, công cụ tư vấn vốn lưu động cho doanh nghiệp.\n"
          "Đây là thư tự động, vui lòng không trả lời thư này. Trao đổi với chuyên viên ngân hàng ngay trên hệ thống.")


def valid_email(addr: str | None) -> bool:
    return bool(addr) and EMAIL_RE.match(addr) is not None


def queue(db: Session, to: str | None, subject: str, body: str, kind: str, sensitive: bool = False) -> OutboxEmail | None:
    """Ghi thư vào hộp thư đi. Bỏ qua khi người nhận chưa có email hợp lệ."""
    if not valid_email(to):
        return None
    mail = OutboxEmail(to_addr=to.strip().lower(), subject=subject[:200], body=body + FOOTER, kind=kind, sensitive=sensitive)
    db.add(mail)
    db.flush()
    return mail


def _send(cfg: Settings, mail: OutboxEmail) -> None:
    msg = EmailMessage()
    msg["From"] = formataddr(("CapitalFlow AI", cfg.smtp_from))
    msg["To"] = mail.to_addr
    msg["Subject"] = mail.subject
    msg["Message-ID"] = make_msgid(domain=cfg.smtp_from.rsplit("@", 1)[-1])
    msg.set_content(mail.body)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=cfg.smtp_timeout_seconds) as smtp:
        if cfg.smtp_starttls:
            smtp.starttls(context=ssl.create_default_context())
        if cfg.smtp_user:
            smtp.login(cfg.smtp_user, cfg.smtp_password.get_secret_value())
        smtp.send_message(msg)


def deliver(db: Session, cfg: Settings, ids: list[int] | None = None, limit: int = 50) -> dict:
    """Gửi các thư đang chờ. Gọi sau khi giao dịch nghiệp vụ đã lưu, không giữ khóa cơ sở dữ liệu trong lúc chờ SMTP."""
    q = select(OutboxEmail).where(OutboxEmail.status.in_(("QUEUED", "FAILED", "NOT_CONFIGURED"))).order_by(OutboxEmail.id).limit(limit)
    if ids is not None:
        if not ids:
            return {"sent": 0, "failed": 0, "not_configured": 0}
        q = q.where(OutboxEmail.id.in_(ids))
    mails = list(db.scalars(q))
    out = {"sent": 0, "failed": 0, "not_configured": 0}
    for mail in mails:
        if not cfg.smtp_enabled:
            mail.status = "NOT_CONFIGURED"
            out["not_configured"] += 1
            continue
        mail.attempts += 1
        try:
            _send(cfg, mail)
            mail.status, mail.sent_at, mail.error = "SENT", now(), ""
            if mail.sensitive:
                mail.body = "(Đã xóa nội dung sau khi gửi vì chứa đường dẫn đặt lại mật khẩu)"
            out["sent"] += 1
        except (OSError, smtplib.SMTPException) as exc:
            # Chỉ ghi loại lỗi, không ghi nội dung thư hay thông tin đăng nhập SMTP.
            mail.status, mail.error = "FAILED", type(exc).__name__[:300]
            log.warning("Gửi email %s thất bại: %s", mail.id, type(exc).__name__)
            out["failed"] += 1
    db.commit()
    return out
