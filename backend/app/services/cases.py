"""Hồ sơ SME, gói dữ liệu, đánh giá và nhập dataset ban tổ chức."""
from __future__ import annotations

import hashlib
import json
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import ROOT, get_settings
from ..domain import recommend
from ..models import Assessment, Product, Sme, Snapshot, User, now
from .core import AppError, audit, require_consent
from .dataset_reader import DatasetReader, find_dataset

DATASET_LABEL = "Dữ liệu giả lập của ban tổ chức Hack4Biz"


def payload_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def latest_snapshot(db: Session, sme_id: str) -> Snapshot | None:
    return db.scalar(select(Snapshot).where(Snapshot.sme_id == sme_id).order_by(Snapshot.version.desc()).limit(1))


def add_snapshot(db: Session, sme_id: str, payload: dict, label: str) -> Snapshot:
    last = latest_snapshot(db, sme_id)
    digest = payload_hash(payload)
    if last and last.sha256 == digest:
        return last
    snap = Snapshot(sme_id=sme_id, version=(last.version if last else 0) + 1, source_label=label, sha256=digest, payload=payload)
    db.add(snap)
    db.flush()
    return snap


def import_dataset(db: Session, actor: int | None, sme_ids: list[str] | None) -> dict:
    """Nạp sản phẩm và hồ sơ giả lập. Dataset chỉ được đọc. sme_ids=None nạp toàn bộ."""
    base = find_dataset(ROOT)
    if base is None:
        raise AppError(404, "DATASET_MISSING", "Không tìm thấy dataset của ban tổ chức trong thư mục dự án")
    reader = DatasetReader(base)
    products = reader.products()
    for p in products:
        row = db.get(Product, p["ma_san_pham"])
        if row is None:
            db.add(Product(id=p["ma_san_pham"], payload=p))
        elif row.payload != p:
            row.payload, row.updated_at = p, now()
    wanted = set(sme_ids) if sme_ids is not None else None
    found: list[str] = []
    for sid, payload in reader.snapshots(wanted):
        prof = payload["profile"]
        sme = db.get(Sme, sid)
        if sme is None:
            db.add(Sme(id=sid, name=prof["ten_doanh_nghiep"], legal_form=prof["loai_hinh"], scope=prof["pham_vi_tu_van"], source="BTC_DATASET"))
            db.flush()
        elif sme.source != "BTC_DATASET":
            raise AppError(409, "SME_EXISTS", f"Mã {sid} đã dùng cho khách hàng do RM tạo")
        add_snapshot(db, sid, payload, DATASET_LABEL)
        found.append(sid)
    missing = sorted((wanted or set()) - set(found))
    audit(db, actor, "DATASET_IMPORTED", "dataset", "hack4biz", {"smes": len(found), "products": len(products), "missing": missing})
    return {"smes": len(found), "products": len(products), "missing": missing}


def run_assessment(db: Session, user: User, sme_id: str, params: dict) -> Assessment:
    require_consent(db, sme_id)
    snap = latest_snapshot(db, sme_id)
    if snap is None:
        raise AppError(409, "NO_DATA", "Hồ sơ chưa có dữ liệu dòng tiền. Nhập file Excel trước")
    products = [p.payload for p in db.scalars(select(Product).order_by(Product.id))]
    if not products:
        raise AppError(409, "NO_PRODUCTS", "Chưa có danh mục sản phẩm. Quản trị viên cần nạp danh mục")
    unknown = set(params.get("quotes", {})) - {p["ma_san_pham"] for p in products}
    if unknown:
        raise AppError(422, "UNKNOWN_PRODUCT", "Báo giá cho sản phẩm không có trong danh mục: " + ", ".join(sorted(unknown)))
    refs = {r["ref"] for k in ("receivables", "payables") for r in snap.payload[k]}
    if set(params.get("agreed", [])) - refs:
        raise AppError(422, "UNKNOWN_REF", "Thỏa thuận nhắc tới hóa đơn không có trong hồ sơ")
    result = recommend.assess(snap.payload, products, params, get_settings().home_bank)
    result["sensitivity"] = recommend.inflow_sensitivity(snap.payload, products, params, get_settings().home_bank, result["verdict"]["code"])
    row = Assessment(sme_id=sme_id, snapshot_id=snap.id, params=params, result=result, created_by=user.id)
    db.add(row)
    db.flush()
    audit(db, user.id, "ASSESSED", "assessment", row.id, {"sme": sme_id, "snapshot": snap.id, "verdict": result["verdict"]["code"]})
    return row


def require_fresh(db: Session, a: Assessment) -> None:
    snap = latest_snapshot(db, a.sme_id)
    if snap is None or snap.id != a.snapshot_id:
        raise AppError(409, "STALE_DATA", "Dữ liệu khách hàng đã thay đổi sau lần đánh giá này. Cần đánh giá lại")


def next_sme_id(db: Session) -> str:
    n = db.scalar(select(func.count()).select_from(Sme).where(Sme.source == "RM_NHAP")) or 0
    while db.get(Sme, f"KH{n + 1:05d}"):
        n += 1
    return f"KH{n + 1:05d}"


def snapshot_summary(s: Snapshot | None) -> dict | None:
    if s is None:
        return None
    p = s.payload
    return {"id": s.id, "version": s.version, "source": s.source_label, "created_at": s.created_at.isoformat(), "as_of": p["as_of"],
            "sha256": s.sha256, "counts": {k: len(p[k]) for k in ("weeks", "items", "receivables", "payables", "orders", "monthly")},
            "stale_days": (date.today() - date.fromisoformat(p["as_of"])).days}
