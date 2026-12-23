"""Dữ liệu doanh nghiệp tự gửi lên.

Luồng: doanh nghiệp tick đồng ý chính sách, gửi file Excel theo mẫu. Hệ thống kiểm mẫu ngay:
sai mẫu thì INVALID kèm vị trí lỗi để doanh nghiệp sửa; đúng mẫu thì WAITING chờ RM phụ trách.
RM chấp nhận thì file thành bộ số liệu mới của hồ sơ (cần văn bản đồng ý còn hiệu lực theo UC05), hoặc từ chối kèm lý do.
"""
from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import POLICY_VERSION, Assignment, DataUpload, ImportRun, PolicyAcceptance, Sme, User, now
from . import cases, core, excel_import, inbox
from .core import AppError, audit, sme_for

STATUS = {"INVALID": "Sai mẫu, cần sửa", "WAITING": "Chờ RM kiểm tra", "ACCEPTED": "Đã dùng để phân tích", "REJECTED": "RM từ chối"}


def _json(u: DataUpload, db: Session) -> dict:
    who = db.get(User, u.uploaded_by)
    decider = db.get(User, u.decided_by) if u.decided_by else None
    return {"id": u.id, "sme_id": u.sme_id, "sme_name": db.get(Sme, u.sme_id).name, "filename": u.filename, "size": u.size, "note": u.note,
            "status": u.status, "status_text": STATUS[u.status], "report": u.report, "uploaded_by": who.full_name if who else "",
            "created_at": u.created_at.isoformat(), "decided_by": decider.full_name if decider else None,
            "decided_at": u.decided_at.isoformat() if u.decided_at else None, "decision_reason": u.decision_reason, "snapshot_id": u.snapshot_id}


def submit(db: Session, cfg: Settings, user: User, content: bytes, filename: str, note: str, accept_policy: bool) -> tuple[dict, list[int]]:
    sme = inbox.sme_of(db, user)
    if not accept_policy:
        raise AppError(422, "POLICY_REQUIRED", "Cần đồng ý chính sách sử dụng dữ liệu trước khi gửi dữ liệu")
    if sme.source == "BTC_DATASET":
        raise AppError(409, "DATASET_CASE", "Hồ sơ này dùng dữ liệu giả lập của ban tổ chức nên không nhận file từ doanh nghiệp")
    if len(content) > cfg.max_upload_bytes:
        raise AppError(413, "FILE_TOO_LARGE", f"File vượt quá {cfg.max_upload_bytes // 1024 // 1024} MB")
    if not content:
        raise AppError(422, "EMPTY_FILE", "File rỗng")
    name = (filename or "khong-ten.xlsx").replace("\\", "/").rsplit("/", 1)[-1][:255]
    if not name.lower().endswith(".xlsx"):
        raise AppError(422, "BAD_FILE", "Chỉ nhận file Excel .xlsx theo file mẫu")
    digest = hashlib.sha256(content).hexdigest()
    if db.scalar(select(DataUpload.id).where(DataUpload.sme_id == sme.id, DataUpload.sha256 == digest, DataUpload.status.in_(("WAITING", "ACCEPTED")))):
        raise AppError(409, "DUPLICATE_FILE", "File này đã được gửi trước đó")
    payload, report = excel_import.parse(content, cfg.max_rows)
    up = DataUpload(sme_id=sme.id, uploaded_by=user.id, filename=name, size=len(content), sha256=digest, content=content, note=note.strip()[:1000],
                    status="WAITING" if payload else "INVALID", report=report, policy_version=POLICY_VERSION)
    db.add(up)
    db.flush()
    db.add(PolicyAcceptance(user_id=user.id, sme_id=sme.id, version=POLICY_VERSION, context="UPLOAD"))
    audit(db, user.id, "UPLOAD_SUBMITTED", "upload", up.id, {"sme": sme.id, "status": up.status, "errors": report["error_count"]})
    mails: list[int] = []
    if up.status == "WAITING":
        mails = inbox.notify(db, cfg, inbox.people(db, sme.id, ("RM",)), "UPLOAD", f"{sme.name} gửi dữ liệu mới", f"File {name}. Cần kiểm tra trước khi dùng để phân tích.", "#/du-lieu-gui")
    db.commit()
    return _json(up, db), mails


def for_sme(db: Session, user: User) -> list[dict]:
    sme = inbox.sme_of(db, user)
    return [_json(u, db) for u in db.scalars(select(DataUpload).where(DataUpload.sme_id == sme.id).order_by(DataUpload.id.desc()).limit(100))]


def for_staff(db: Session, user: User, status: str | None, sme_id: str | None) -> list[dict]:
    q = select(DataUpload).join(Assignment, (Assignment.sme_id == DataUpload.sme_id) & (Assignment.user_id == user.id)).order_by(DataUpload.id.desc()).limit(200)
    if status:
        q = q.where(DataUpload.status == status)
    if sme_id:
        q = q.where(DataUpload.sme_id == sme_id)
    return [_json(u, db) for u in db.scalars(q)]


def get(db: Session, user: User, upload_id: int) -> DataUpload:
    up = db.get(DataUpload, upload_id)
    if up is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy file")
    sme_for(db, user, up.sme_id)  # Chỉ doanh nghiệp chủ hồ sơ và RM phụ trách
    return up


def decide(db: Session, cfg: Settings, rm: User, upload_id: int, accept: bool, reason: str) -> tuple[dict, list[int]]:
    up = get(db, rm, upload_id)
    if up.status != "WAITING":
        raise AppError(409, "WRONG_STATE", "File này đã được xử lý")
    sme = db.get(Sme, up.sme_id)
    reason = reason.strip()
    if accept:
        core.require_consent(db, sme.id)
        payload, report = excel_import.parse(up.content, cfg.max_rows)
        if payload is None:
            raise AppError(409, "BAD_FILE", "File không còn qua được bước kiểm mẫu")
        payload["profile"] |= {"loai_hinh": sme.legal_form, "pham_vi_tu_van": sme.scope}
        run = ImportRun(sme_id=sme.id, filename=up.filename, sha256=up.sha256, status="ACCEPTED", report=report, created_by=rm.id)
        db.add(run)
        snap = cases.add_snapshot(db, sme.id, payload, f"Doanh nghiệp gửi: {up.filename}")
        up.status, up.snapshot_id = "ACCEPTED", snap.id
        title, body = "Dữ liệu đã được chấp nhận", f"File {up.filename} đã thành bộ số liệu phiên bản {snap.version} để chuyên viên phân tích."
    else:
        if len(reason) < 10:
            raise AppError(422, "REASON_REQUIRED", "Cần ghi lý do từ chối (từ 10 ký tự) để doanh nghiệp sửa")
        up.status = "REJECTED"
        title, body = "Dữ liệu cần gửi lại", f"File {up.filename} chưa được dùng. Lý do: {reason}"
    up.decided_by, up.decided_at, up.decision_reason = rm.id, now(), reason
    audit(db, rm.id, "UPLOAD_ACCEPTED" if accept else "UPLOAD_REJECTED", "upload", up.id, {"sme": sme.id})
    mails = inbox.notify(db, cfg, inbox.people(db, sme.id, ("SME",)), "UPLOAD", title, body, "#/sme/du-lieu")
    db.commit()
    return _json(up, db), mails
