"""Vòng đời bản tư vấn. Mỗi lần đổi trạng thái dùng khóa lạc quan theo revision."""
from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..domain.recommend import CUSTOMER_TEXT, debt_ratios
from ..models import PURPOSE, Advice, Assessment, Review, User, now
from .cases import require_fresh
from .core import AppError, audit, consent_state, latest_consent, require_consent, sme_for

DISCLAIMER = "Đây là nội dung tư vấn, không phải quyết định cấp tín dụng. Ngân hàng thẩm định và quyết định riêng."
OPEN = ("DRAFT", "PENDING_REVIEW", "APPROVED")
DECISIONS = {"approve": "APPROVED", "request_changes": "REVISION_REQUIRED", "reject": "REJECTED"}


def get_advice(db: Session, user: User, advice_id: int) -> Advice:
    a = db.get(Advice, advice_id)
    if a is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy bản tư vấn")
    sme_for(db, user, a.sme_id)
    return a


def _move(db: Session, a: Advice, revision: int, source: tuple[str, ...], target: str, **values) -> None:
    """Chỉ đổi khi trạng thái và revision còn đúng như người dùng đang thấy."""
    if a.state not in source:
        raise AppError(409, "WRONG_STATE", "Bản tư vấn không còn ở trạng thái cho phép thao tác này", {"state": a.state})
    done = db.execute(update(Advice).where(Advice.id == a.id, Advice.revision == revision, Advice.state.in_(source))
                      .values(state=target, revision=revision + 1, updated_at=now(), **values))
    if done.rowcount != 1:
        raise AppError(409, "REVISION_CONFLICT", "Bản tư vấn vừa được thay đổi. Tải lại trang rồi thử lại")
    db.refresh(a)


def _content(assessment: Assessment, option_index: int | None, message: str, override_reason: str) -> dict:
    r = assessment.result
    rec, code = r["recommendation"], r["verdict"]["code"]
    default = rec["index"] if rec and rec["kind"] == "loan" else None
    chosen = None
    if option_index is not None:
        if not 0 <= option_index < len(r["options"]):
            raise AppError(422, "BAD_OPTION", "Phương án không tồn tại")
        chosen = r["options"][option_index]
        if chosen["problems"]:
            raise AppError(422, "BLOCKED_OPTION", "Phương án đang bị chặn: " + "; ".join(chosen["problems"]))
        if code in ("no_gap", "do_not_borrow", "insufficient_data"):
            raise AppError(422, "AGAINST_VERDICT", "Kết luận hiện tại không cho phép đề xuất vay")
        if option_index != default and len(override_reason.strip()) < 10:
            raise AppError(422, "REASON_REQUIRED", "Chọn khác phương án đứng đầu thì cần ghi lý do (từ 10 ký tự)")
    if code == "insufficient_data":
        raise AppError(422, "INSUFFICIENT_DATA", "Chưa đủ dữ liệu để soạn tư vấn")
    return {
        "verdict": r["verdict"], "as_of": r["as_of"], "option_index": option_index,
        "option": None if chosen is None else {k: chosen[k] for k in ("legs", "products", "principal", "cost", "total_due", "covers", "shortfall",
                                                                     "timing", "notes", "min_balance", "receipt")},
        "non_credit": [] if chosen else [{k: n[k] for k in ("kind", "ref", "amount", "from", "to", "cost", "covers", "agreed")}
                                         for n in r["non_credit"] if n["covers"]],
        "position": {k: v for k, v in r["position"].items() if k != "evidence"},
        "conditions": rec["conditions"] if rec and (chosen is None or option_index == default) else (chosen["notes"] if chosen else []),
        "risks": rec["risks"] if rec and option_index == default else (chosen.get("risks", []) if chosen else []),
        "debt_metrics": _debt_metrics(rec, chosen),
        # Độ nhạy chỉ cho người soạn và người duyệt; doanh nghiệp không thấy (xem _for_customer)
        "sensitivity": r.get("sensitivity"),
        # Việc nên làm thay cho khoản vay, kèm số liệu đã giải mã để bản tư vấn đứng một mình được
        "alternatives": [{"text": x["text"], "values": [{k: r["evidence"][e][k] for k in ("label", "value", "unit")} for e in x["evidence"]]}
                         for x in r.get("alternatives") or []] if code == "do_not_borrow" else [],
        "documents": rec["documents"] if rec else [], "message": message.strip(), "override_reason": override_reason.strip(),
        "disclaimer": DISCLAIMER,
    }


def _debt_metrics(rec: dict | None, chosen: dict | None) -> dict | None:
    """Nghĩa vụ nợ theo phương án được chọn, để người duyệt và doanh nghiệp cùng thấy. Không có ngưỡng."""
    m = (rec or {}).get("debt_metrics")
    if not m or chosen is None:
        return None
    total = None if m["existing_debt"] is None else m["existing_debt"] + chosen["principal"]
    ratios = (None, None) if total is None else debt_ratios(total, m.get("revenue_12m"), m.get("ebitda_12m"))
    return {"existing_debt": m["existing_debt"], "new_principal": chosen["principal"], "total_debt": total,
            "debt_to_revenue": ratios[0], "debt_to_ebitda": ratios[1], "note": m["note"]}


def create(db: Session, user: User, assessment_id: int, option_index: int | None, message: str, override_reason: str) -> Advice:
    s = db.get(Assessment, assessment_id)
    if s is None:
        raise AppError(404, "NOT_FOUND", "Không tìm thấy lần đánh giá")
    sme_for(db, user, s.sme_id)
    require_consent(db, s.sme_id)
    require_fresh(db, s)
    if db.scalar(select(Advice.id).where(Advice.sme_id == s.sme_id, Advice.purpose == PURPOSE, Advice.state.in_(OPEN)).limit(1)):
        raise AppError(409, "OPEN_ADVICE", "Hồ sơ đang có một bản tư vấn chưa xong. Hoàn tất hoặc rút bản đó trước")
    version = (db.scalar(select(func.max(Advice.version)).where(Advice.sme_id == s.sme_id, Advice.purpose == PURPOSE)) or 0) + 1
    a = Advice(sme_id=s.sme_id, version=version, assessment_id=s.id, author_id=user.id, content=_content(s, option_index, message, override_reason))
    db.add(a)
    db.flush()
    audit(db, user.id, "ADVICE_CREATED", "advice", a.id, {"version": version, "assessment": s.id})
    return a


def _author(a: Advice, user: User) -> None:
    if a.author_id != user.id:
        raise AppError(403, "NOT_AUTHOR", "Chỉ người soạn được làm thao tác này")


def edit(db: Session, user: User, a: Advice, revision: int, message: str) -> Advice:
    _author(a, user)
    _move(db, a, revision, ("DRAFT",), "DRAFT", content={**a.content, "message": message.strip()})
    audit(db, user.id, "ADVICE_EDITED", "advice", a.id, {"revision": a.revision})
    return a


def submit(db: Session, user: User, a: Advice, revision: int) -> Advice:
    _author(a, user)
    require_consent(db, a.sme_id)
    require_fresh(db, db.get(Assessment, a.assessment_id))
    if len(a.content["message"]) < 20:
        raise AppError(422, "MESSAGE_REQUIRED", "Cần viết lời giải thích cho khách hàng (từ 20 ký tự) trước khi trình duyệt")
    _move(db, a, revision, ("DRAFT",), "PENDING_REVIEW")
    audit(db, user.id, "ADVICE_SUBMITTED", "advice", a.id)
    return a


def review(db: Session, user: User, a: Advice, revision: int, decision: str, reason: str, allow_self: bool = False) -> Advice:
    """RM kiêm người duyệt. Tự duyệt bản của chính mình chỉ khi cấu hình cho phép, và vẫn ghi đúng danh tính."""
    own = a.author_id == user.id
    if own and not allow_self:
        raise AppError(403, "SELF_REVIEW", "Người soạn không được tự duyệt. Nhờ một RM khác cùng phụ trách hồ sơ duyệt")
    if decision != "approve" and len(reason.strip()) < 10:
        raise AppError(422, "REASON_REQUIRED", "Cần ghi lý do (từ 10 ký tự) khi từ chối hoặc yêu cầu sửa")
    if decision == "approve":
        require_consent(db, a.sme_id)
        require_fresh(db, db.get(Assessment, a.assessment_id))
    _move(db, a, revision, ("PENDING_REVIEW",), DECISIONS[decision])
    db.add(Review(advice_id=a.id, reviewer_id=user.id, decision=decision, reason=reason.strip()))
    db.flush()
    audit(db, user.id, "ADVICE_REVIEWED", "advice", a.id, {"decision": decision, "self_review": own})
    return a


def publish(db: Session, user: User, a: Advice, revision: int, allow_self: bool = False) -> Advice:
    _author(a, user)
    require_consent(db, a.sme_id)
    require_fresh(db, db.get(Assessment, a.assessment_id))
    r = db.scalar(select(Review).where(Review.advice_id == a.id))
    if a.state == "APPROVED" and (r is None or r.decision != "approve" or (r.reviewer_id == a.author_id and not allow_self)):
        raise AppError(409, "NOT_APPROVED", "Bản tư vấn chưa được người khác duyệt")
    if a.state == "APPROVED":
        db.execute(update(Advice).where(Advice.sme_id == a.sme_id, Advice.purpose == a.purpose, Advice.state == "PUBLISHED")
                   .values(state="SUPERSEDED", revision=Advice.revision + 1, updated_at=now()))
    _move(db, a, revision, ("APPROVED",), "PUBLISHED", published_at=now())
    audit(db, user.id, "ADVICE_PUBLISHED", "advice", a.id, {"version": a.version})
    return a


def withdraw(db: Session, user: User, a: Advice, revision: int, reason: str) -> Advice:
    _author(a, user)
    if len(reason.strip()) < 10:
        raise AppError(422, "REASON_REQUIRED", "Cần ghi lý do rút (từ 10 ký tự)")
    _move(db, a, revision, (*OPEN, "PUBLISHED"), "WITHDRAWN")
    audit(db, user.id, "ADVICE_WITHDRAWN", "advice", a.id, {"reason": reason.strip()[:300]})
    return a


def _for_customer(content: dict) -> dict:
    """Bản doanh nghiệp đọc: bỏ lý do nội bộ, đổi ghi chú công việc của RM thành lời giải thích cho khách."""
    out = {k: v for k, v in content.items() if k not in ("override_reason", "sensitivity")}
    out["conditions"] = [CUSTOMER_TEXT.get(x, x) for x in content.get("conditions", [])]
    return out


def published_for_sme(db: Session, user: User, sme_id: str) -> dict:
    sme = sme_for(db, user, sme_id)
    state = consent_state(latest_consent(db, sme_id))
    if state in ("withdrawn", "none"):
        return {"sme_id": sme.id, "name": sme.name, "consent": state, "advice": None, "history": []}
    rows = db.scalars(select(Advice).where(Advice.sme_id == sme_id, Advice.state.in_(("PUBLISHED", "SUPERSEDED")), Advice.published_at.is_not(None))
                      .order_by(Advice.version.desc())).all()
    pack = [{"id": a.id, "version": a.version, "state": a.state, "published_at": a.published_at.isoformat(),
             "content": _for_customer(a.content)} for a in rows]
    current = next((x for x in pack if x["state"] == "PUBLISHED"), None)
    return {"sme_id": sme.id, "name": sme.name, "consent": state, "advice": current, "history": [x for x in pack if x is not current]}


def published_for_sme_staff(db: Session, sme_id: str) -> Advice | None:
    """Bản tư vấn đang công bố, cho tóm tắt nội bộ. Người gọi đã kiểm quyền trên hồ sơ."""
    return db.scalar(select(Advice).where(Advice.sme_id == sme_id, Advice.state == "PUBLISHED").limit(1))
