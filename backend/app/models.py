from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, LargeBinary, String, Text, UniqueConstraint, false, text, true
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ROLES = ("ADMIN", "RM", "REVIEWER", "SME")
PURPOSE = "TU_VAN_VON_LUU_DONG"
# Phiên bản chính sách sử dụng dữ liệu đang áp dụng. Đổi nội dung chính sách thì tăng mã này.
POLICY_VERSION = "CS-DL-2026-12"


def now() -> datetime:
    """Giờ UTC không kèm múi giờ để SQLite và PostgreSQL so sánh như nhau."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(16))
    password_hash: Mapped[str] = mapped_column(String(255))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    email: Mapped[str | None] = mapped_column(String(254), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32))
    google_sub: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    # Thông tin chuyên viên hiển thị cho doanh nghiệp được phân công
    job_title: Mapped[str | None] = mapped_column(String(120))
    unit: Mapped[str | None] = mapped_column(String(160))
    bio: Mapped[str | None] = mapped_column(String(600))


class LoginSession(Base):
    __tablename__ = "login_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    csrf: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Sme(Base):
    __tablename__ = "smes"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    legal_form: Mapped[str] = mapped_column(String(64))
    scope: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(32))  # BTC_DATASET (giả lập) | RM_NHAP | SME_DANG_KY
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    tax_code: Mapped[str | None] = mapped_column(String(20), index=True)
    address: Mapped[str | None] = mapped_column(String(300))
    industry: Mapped[str | None] = mapped_column(String(120))
    contact_name: Mapped[str | None] = mapped_column(String(200))
    contact_email: Mapped[str | None] = mapped_column(String(254))
    contact_phone: Mapped[str | None] = mapped_column(String(32))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime)


class Assignment(Base):
    """Người dùng chỉ thấy SME được phân công. Tài khoản SME cũng gắn qua bảng này."""
    __tablename__ = "assignments"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Consent(Base):
    __tablename__ = "consents"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(64), default=PURPOSE)
    granted_on: Mapped[date] = mapped_column(Date)
    expires_on: Mapped[date] = mapped_column(Date)
    evidence_ref: Mapped[str] = mapped_column(String(255))
    recorded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime)
    withdrawn_reason: Mapped[str | None] = mapped_column(Text)


class ImportRun(Base):
    __tablename__ = "import_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))  # ACCEPTED | REJECTED
    report: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Snapshot(Base):
    """Gói dữ liệu bất biến. Nhập lại tạo phiên bản mới, không sửa bản cũ."""
    __tablename__ = "snapshots"
    __table_args__ = (UniqueConstraint("sme_id", "version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    source_label: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Product(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("snapshots.id"))
    params: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Advice(Base):
    __tablename__ = "advices"
    __table_args__ = (
        UniqueConstraint("sme_id", "purpose", "version"),
        Index("uq_one_published", "sme_id", "purpose", unique=True,
              sqlite_where=text("state = 'PUBLISHED'"), postgresql_where=text("state = 'PUBLISHED'")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(64), default=PURPOSE)
    version: Mapped[int] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(24), default="DRAFT", index=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"))
    content: Mapped[dict] = mapped_column(JSON)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    published_at: Mapped[datetime | None] = mapped_column(DateTime)


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    advice_id: Mapped[int] = mapped_column(ForeignKey("advices.id"), unique=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    decision: Mapped[str] = mapped_column(String(24))
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    endpoint: Mapped[str] = mapped_column(String(200))
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(64))
    object_type: Mapped[str] = mapped_column(String(32))
    object_id: Mapped[str] = mapped_column(String(64))
    trace_id: Mapped[str] = mapped_column(String(36))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)


class AiExchange(Base):
    """Câu hỏi đã che thông tin định danh và câu trả lời đã qua kiểm chứng."""
    __tablename__ = "ai_exchanges"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    question: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24))
    answer: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Registration(Base):
    """Doanh nghiệp tự đăng ký. Chỉ thành tài khoản khi quản trị viên duyệt và gắn với hồ sơ."""
    __tablename__ = "registrations"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_name: Mapped[str] = mapped_column(String(255))
    tax_code: Mapped[str] = mapped_column(String(20), index=True)
    legal_form: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(String(300))
    contact_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254), index=True)
    phone: Mapped[str] = mapped_column(String(32))
    username: Mapped[str] = mapped_column(String(64), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    policy_version: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="PENDING", index=True)  # PENDING | APPROVED | REJECTED
    reason: Mapped[str] = mapped_column(Text, default="")
    sme_id: Mapped[str | None] = mapped_column(ForeignKey("smes.id"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PasswordReset(Base):
    """Chỉ lưu mã băm của mã đặt lại. Mã dùng một lần và hết hạn sau vài chục phút."""
    __tablename__ = "password_resets"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PolicyAcceptance(Base):
    """Mỗi lần người dùng tick đồng ý chính sách sử dụng dữ liệu."""
    __tablename__ = "policy_acceptances"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    registration_id: Mapped[int | None] = mapped_column(ForeignKey("registrations.id"))
    sme_id: Mapped[str | None] = mapped_column(ForeignKey("smes.id"))
    version: Mapped[str] = mapped_column(String(32))
    context: Mapped[str] = mapped_column(String(32))  # REGISTER | UPLOAD
    accepted_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class DataUpload(Base):
    """File dữ liệu doanh nghiệp tự gửi. Chỉ thành bộ số liệu khi RM phụ trách chấp nhận."""
    __tablename__ = "data_uploads"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    filename: Mapped[str] = mapped_column(String(255))
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    content: Mapped[bytes] = mapped_column(LargeBinary)
    note: Mapped[str] = mapped_column(Text, default="")
    # INVALID: sai mẫu, doanh nghiệp sửa và gửi lại. WAITING: chờ RM. ACCEPTED: đã thành bộ số liệu. REJECTED: RM từ chối.
    status: Mapped[str] = mapped_column(String(16), index=True)
    report: Mapped[dict] = mapped_column(JSON)
    policy_version: Mapped[str] = mapped_column(String(32))
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)
    decision_reason: Mapped[str] = mapped_column(Text, default="")
    snapshot_id: Mapped[int | None] = mapped_column(ForeignKey("snapshots.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Message(Base):
    """Trao đổi giữa doanh nghiệp và RM phụ trách, theo từng hồ sơ."""
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(32), default="CHUNG")  # CHUNG | TU_VAN | DU_LIEU
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    # USER: người viết; AI: trợ lý tự động trả lời doanh nghiệp; SYSTEM: thông báo trạng thái; NOTE: ghi chú nội bộ của chuyên viên
    kind: Mapped[str] = mapped_column(String(16), default="USER", server_default="USER")
    internal: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())  # True: doanh nghiệp không bao giờ thấy
    needs_staff: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())  # False: AI đã xử lý, không tính chưa đọc cho RM
    meta: Mapped[dict | None] = mapped_column(JSON)
    attachment_id: Mapped[int | None] = mapped_column(Integer)


class Conversation(Base):
    """Trạng thái kênh tư vấn của mỗi hồ sơ: AI | WAITING_RM | RM | RESOLVED."""
    __tablename__ = "conversations"
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), primary_key=True)
    state: Mapped[str] = mapped_column(String(16), default="AI")
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    request_id: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class SupportRequest(Base):
    """Một lần chuyển chuyên viên: từ lúc AI (hoặc RM) mở tới khi giải quyết. Mở lại thì dùng tiếp yêu cầu cũ."""
    __tablename__ = "support_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    reason: Mapped[str] = mapped_column(String(16))  # REQUESTED | COMPLAINT | EXPERT | NO_BASIS | RM_STARTED
    category: Mapped[str] = mapped_column(String(16))
    priority: Mapped[str] = mapped_column(String(8))  # NORMAL | HIGH | URGENT
    status: Mapped[str] = mapped_column(String(16), index=True)  # WAITING | IN_PROGRESS | RESOLVED
    summary: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    accepted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime)
    first_reply_at: Mapped[datetime | None] = mapped_column(DateTime)
    resolved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)
    resolution: Mapped[str] = mapped_column(Text, default="", server_default="")
    reopened: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    rating: Mapped[int | None] = mapped_column(Integer)
    rating_note: Mapped[str] = mapped_column(Text, default="", server_default="")


class MessageAttachment(Base):
    __tablename__ = "message_attachments"
    id: Mapped[int] = mapped_column(primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    content: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class MessageRead(Base):
    __tablename__ = "message_reads"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    sme_id: Mapped[str] = mapped_column(ForeignKey("smes.id"), primary_key=True)
    last_id: Mapped[int] = mapped_column(Integer, default=0)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    link: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime)


class OutboxEmail(Base):
    """Mọi email đều ghi vào đây trước. Có SMTP thì gửi, không có thì giữ lại để quản trị viên xem."""
    __tablename__ = "outbox_emails"
    id: Mapped[int] = mapped_column(primary_key=True)
    to_addr: Mapped[str] = mapped_column(String(254))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(32))
    sensitive: Mapped[bool] = mapped_column(Boolean, default=False)  # Có đường dẫn đặt lại mật khẩu: ẩn nội dung với quản trị viên
    status: Mapped[str] = mapped_column(String(16), default="QUEUED", index=True)  # QUEUED | SENT | FAILED | NOT_CONFIGURED
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime)
