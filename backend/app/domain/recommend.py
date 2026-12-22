"""Ghép dự báo, điều kiện sản phẩm và chi phí thành một khuyến nghị có dẫn chứng cho từng con số."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from itertools import combinations
from typing import Any, Mapping, Sequence

from . import eligibility as el
from . import financing as fin
from .forecast import CashItem, Week, analyze, intraweek_warnings, run_balances, safety_buffer, week_of, weeks_from_items

ENGINE_VERSION = "1.0.0"
MIN_COVERAGE = Decimal("0.70")
DEFAULT_PARAMS = {"quotes": {}, "defer_days": 30, "early_discount": "0.02", "agreed": [], "time_confirmed": False,
                  "structural_confirmed": False}
REQUIRED = {
    "tien_kha_dung_vnd": "Tiền khả dụng tại ngày chốt", "chi_phi_van_hanh_thang_vnd": "Chi phí vận hành tháng",
    "nhom_no_cic": "Nhóm nợ CIC", "no_qua_han": "Tình trạng nợ quá hạn", "doanh_thu_12_thang_vnd": "Doanh thu 12 tháng",
}
VERDICTS = {
    "no_gap": "Không cần vốn",
    "buffer_only": "Chỉ thiếu tiền dự phòng",
    "non_credit": "Xử lý không cần vay",
    "borrow": "Nên vay",
    "borrow_with_conditions": "Nên vay, kèm điều kiện",
    "do_not_borrow": "Không nên vay",
    "insufficient_data": "Chưa đủ dữ liệu",
}
GROUP_DOCS = {
    "bao_thanh_toan": ["Hóa đơn và hợp đồng của khoản phải thu", "Văn bản khách mua xác nhận công nợ"],
    "tai_tro_don_hang": ["Hợp đồng hoặc đơn đặt hàng đã ký", "Dự toán chi phí thực hiện hợp đồng"],
    "tai_tro_chuoi": ["Xác nhận tham gia chương trình chuỗi của người mua", "Hóa đơn được người mua chấp nhận"],
    "xuat_khau": ["Bộ chứng từ xuất khẩu", "Hợp đồng ngoại thương"],
    "nong_nghiep": ["Giấy tờ đất hoặc kho nông sản", "Kế hoạch thu hoạch và tiêu thụ"],
    "tmdt": ["Báo cáo doanh thu chờ thanh toán của sàn"],
    "thau_chi": ["Phương án sử dụng vốn"], "vay_von_luu_dong": ["Phương án sử dụng vốn"],
    "han_muc_san_co": ["Đề nghị giải ngân theo hợp đồng hạn mức"], "fintech": ["Phương án sử dụng vốn"],
}


class Evidence:
    """Mọi con số trong kết quả đều có mã dẫn chứng. AI chỉ được trích theo mã."""

    def __init__(self) -> None:
        self.items: dict[str, dict] = {}

    def add(self, label: str, value: Any, unit: str, source: str, formula: str = "") -> str:
        key = f"E{len(self.items) + 1}"
        if isinstance(value, (date, Decimal)):
            value = str(value)
        self.items[key] = {"label": label, "value": value, "unit": unit, "source": source, "formula": formula}
        return key


def _int(v: Any) -> int | None:
    return None if v in (None, "") else int(v)


def _day(v: Any) -> date | None:
    return date.fromisoformat(v) if v else None


def _weeks(snapshot: Mapping, as_of: date) -> tuple[list[Week], list[CashItem]]:
    items = [CashItem(i["ref"], date.fromisoformat(i["on"]), i["direction"], i["amount"], i.get("kind", ""),
                      i.get("counterparty", "")) for i in snapshot.get("items", [])]
    if snapshot.get("weeks"):
        return [Week(w["index"], date.fromisoformat(w["start"]), date.fromisoformat(w["end"]), w["inflow"], w["outflow"])
                for w in snapshot["weeks"]], items
    return (weeks_from_items(as_of, items) if items else []), items


def _leg_json(x: fin.Leg) -> dict:
    return {"product_id": x.product_id, "provider": x.provider, "name": x.name, "group": x.group, "principal": x.principal,
            "rate": str(x.rate), "fee_rate": str(x.fee_rate), "fee_upfront": x.fee_upfront, "rate_basis": x.rate_basis,
            "draw": x.draw.isoformat(), "repay": x.repay.isoformat(), "days": x.days, "interest": x.interest, "fee": x.fee,
            "capacity": x.capacity}


def _loan_json(o: fin.LoanOption, need: int) -> dict:
    r = o.receipt
    return {
        "legs": [_leg_json(x) for x in o.legs], "products": [x.product_id for x in o.legs],
        "providers": sorted({x.provider for x in o.legs}), "principal": o.principal, "cost": o.cost,
        "total_due": sum(x.principal + x.interest + (0 if x.fee_upfront else x.fee) for x in o.legs),
        "covers": o.covers, "shortfall": o.shortfall, "coverage": str((Decimal(need - o.shortfall) / need).quantize(Decimal("0.001"))),
        "timing": o.timing, "problems": list(o.problems), "notes": list(o.notes),
        "min_balance": o.min_balance, "trough_week": o.balances.index(o.min_balance) + 1, "balances": list(o.balances),
        "receipt": None if r is None else {"ref": r.ref, "label": r.label, "on": r.on.isoformat(), "amount": r.amount,
                                           "evidenced": r.evidenced, "confirmed": r.confirmed, "kind": r.kind},
    }


def _causes(snapshot: Mapping, weeks: Sequence[Week], pos, ev: Evidence, as_of: date) -> list[dict]:
    """Dấu hiệu tính được từ số liệu. Đây là gợi ý để RM xác minh, không phải kết luận nhân quả."""
    p, out = snapshot["profile"], []

    def add(text: str, *keys: str) -> None:
        out.append({"text": text, "evidence": list(keys)})

    base = sorted(w.outflow for w in weeks)[len(weeks) // 2]
    big = max(weeks[:pos.trough_week], key=lambda w: w.outflow)
    if pos.need and big.outflow >= Decimal("1.5") * base:
        add("Có một tuần chi lớn bất thường trước khi số dư chạm đáy",
            ev.add(f"Tổng chi tuần {big.index}", big.outflow, "VND", "Dự báo tuần"),
            ev.add("Mức chi tuần ở giữa kỳ dự báo", base, "VND", "Dự báo tuần", "trung vị chi 26 tuần"))
        related = [a for a in snapshot["payables"] if week_of(as_of, date.fromisoformat(a["due"])) == big.index]
        if related:
            top = max(related, key=lambda a: a["amount"])
            add("Khoản phải trả lớn nhất đến hạn trong tuần đó",
                ev.add(f"Phải trả {top['ref']}", top["amount"], "VND", f"Phải trả {top['ref']}"),
                ev.add(f"Hạn trả {top['ref']}", top["due"], "date", f"Phải trả {top['ref']}"))
    monthly = snapshot.get("monthly") or []
    if monthly:
        total = sum(m["ebitda"] for m in monthly)
        if total < 0:
            add("Hoạt động kinh doanh đang lỗ trước lãi vay và khấu hao trong các tháng gần đây",
                ev.add("Tổng EBITDA các tháng đã có", total, "VND", "Báo cáo tháng", f"cộng {len(monthly)} tháng"))
    overdue = [r for r in snapshot["receivables"] if r["status"] == "qua_han"]
    if overdue:
        add("Có khoản phải thu đã quá hạn chưa thu được",
            ev.add("Phải thu quá hạn", sum(r["amount"] for r in overdue), "VND", "Công nợ phải thu", f"cộng {len(overdue)} hóa đơn"))
    rec = snapshot["receivables"]
    if rec:
        by: dict[str, int] = {}
        for r in rec:
            by[r["counterparty"]] = by.get(r["counterparty"], 0) + r["amount"]
        share = Decimal(max(by.values())) / sum(by.values())
        if share >= Decimal("0.4") and len(by) > 1:
            add("Phải thu tập trung vào một khách hàng",
                ev.add("Tỷ trọng khách hàng lớn nhất trong phải thu", share.quantize(Decimal("0.001")), "ratio", "Công nợ phải thu"))
    limit, unused = _int(p.get("han_muc_tong_vnd")), _int(p.get("han_muc_chua_dung_vnd"))
    if limit and unused is not None and unused < limit * 0.1:
        add("Hạn mức hiện có đã dùng gần hết",
            ev.add("Hạn mức chưa dùng", unused, "VND", "Hồ sơ khách hàng"), ev.add("Tổng hạn mức", limit, "VND", "Hồ sơ khách hàng"))
    debt = _int(p.get("du_no_hien_huu_vnd"))
    if debt:
        add("Đang có dư nợ vay", ev.add("Dư nợ hiện hữu", debt, "VND", "Hồ sơ khách hàng"))
    return out


def assess(snapshot: Mapping, products: Sequence[Mapping], params: Mapping | None = None, home_bank: str = "VPBank") -> dict:
    prm = {**DEFAULT_PARAMS, **(params or {})}
    p = snapshot["profile"]
    as_of = date.fromisoformat(snapshot["as_of"])
    ev = Evidence()
    weeks, items = _weeks(snapshot, as_of)
    missing = [label for k, label in REQUIRED.items() if p.get(k) in (None, "")]
    if len(weeks) != 26:
        missing.append("Dự báo đủ 26 tuần")
    result: dict[str, Any] = {
        "engine_version": ENGINE_VERSION, "as_of": as_of.isoformat(), "params": prm, "missing": missing, "weeks": [], "options": [],
        "non_credit": [], "eligibility": [], "causes": [], "recommendation": None, "home_bank_alternative": None,
        "position": None, "intraweek": {"available": bool(items) and not snapshot.get("weeks"), "warnings": []},
        "evidence": ev.items,
    }

    def verdict(code: str, reasons: list[str]) -> dict:
        result["verdict"] = {"code": code, "title": VERDICTS[code], "reasons": reasons}
        return result

    scoped = [q for q in products if el.in_scope(p, q, home_bank) is not False]
    checks = {q["ma_san_pham"]: el.evaluate(p, q, home_bank) for q in scoped}
    result["eligibility"] = [
        {"product_id": q["ma_san_pham"], "name": q["ten_san_pham"], "provider": q["nha_cung_cap"],
         "status": checks[q["ma_san_pham"]].status, "rate_status": q.get("co_so_lai_suat", ""),
         "reasons": [{"condition": r.condition, "status": r.status, "text": r.text} for r in checks[q["ma_san_pham"]].reasons]}
        for q in scoped]
    if missing:
        return verdict("insufficient_data", ["Còn thiếu: " + ", ".join(missing)])

    opening = _int(p["tien_kha_dung_vnd"])
    buffer = safety_buffer(_int(p["chi_phi_van_hanh_thang_vnd"]))
    balances = run_balances(opening, weeks)
    pos = analyze(opening, balances, buffer)
    result["weeks"] = [{"index": w.index, "start": w.start.isoformat(), "end": w.end.isoformat(), "inflow": w.inflow,
                        "outflow": w.outflow, "balance": b,
                        "evidence": ev.add(f"Số dư cuối tuần {w.index}", b, "VND", "Dự báo tuần", "số dư trước + thu - chi")}
                       for w, b in zip(weeks, balances)]
    if result["intraweek"]["available"]:
        result["intraweek"]["warnings"] = [{**w, "date": w["date"].isoformat()} for w in intraweek_warnings(as_of, opening, items)]
    ebitda = sum(m["ebitda"] for m in snapshot["monthly"]) if len(snapshot.get("monthly") or []) >= 12 else None
    E = {
        "opening": ev.add("Tiền khả dụng tại ngày chốt", opening, "VND", "Hồ sơ khách hàng"),
        "min": ev.add("Số dư thấp nhất", pos.min_balance, "VND", "Dự báo tuần", "nhỏ nhất trong 26 tuần"),
        "trough": ev.add("Tuần số dư thấp nhất", pos.trough_week, "week", "Dự báo tuần"),
        "deficit": ev.add("Thiếu tiền thật", pos.deficit, "VND", "Tính toán", "max(0, -số dư thấp nhất)"),
        "buffer": ev.add("Mức tiền an toàn", buffer, "VND", "Tính toán", "max(30 triệu, 14 ngày chi phí vận hành)"),
        "need": ev.add("Nhu cầu vốn gồm dự phòng", pos.need, "VND", "Tính toán", "làm tròn lên triệu của (mức an toàn - số dư thấp nhất)"),
        "final": ev.add("Số dư cuối tuần 26", balances[-1], "VND", "Dự báo tuần"),
    }
    if pos.first_negative_week:
        E["first_negative"] = ev.add("Tuần âm đầu tiên", pos.first_negative_week, "week", "Dự báo tuần")
    if ebitda is not None:
        E["ebitda"] = ev.add("EBITDA 12 tháng", ebitda, "VND", "Báo cáo tháng", "cộng 12 tháng")
    result["position"] = {
        "opening": opening, "min_balance": pos.min_balance, "trough_week": pos.trough_week, "deficit": pos.deficit,
        "buffer": buffer, "need": pos.need, "first_negative_week": pos.first_negative_week,
        "first_below_buffer_week": pos.first_below_buffer_week, "recovers": pos.recovers, "final_balance": balances[-1],
        "ebitda_12m": ebitda, "evidence": E,
        "episodes": [{"start_week": e.start_week, "end_week": e.end_week, "trough": e.trough, "trough_week": e.trough_week,
                      "recovery_week": e.recovery_week} for e in pos.episodes]}
    result["causes"] = _causes(snapshot, weeks, pos, ev, as_of)
    if pos.need == 0:
        return verdict("no_gap", ["Số dư dự báo luôn cao hơn mức an toàn trong 26 tuần"])

    # Biện pháp không vay
    ncs = fin.non_credit_options(as_of, pos, weeks, snapshot["receivables"], snapshot["payables"], int(prm["defer_days"]),
                                 Decimal(str(prm["early_discount"])), frozenset(prm["agreed"]))
    for n in ncs:
        result["non_credit"].append({
            "kind": n.kind, "ref": n.ref, "counterparty": n.counterparty, "amount": n.amount, "from": n.from_date.isoformat(),
            "to": n.to_date.isoformat(), "cost": n.cost, "covers": n.covers, "clears_deficit": n.clears_deficit, "agreed": n.agreed,
            "min_balance": min(n.balances), "balances": list(n.balances),
            "evidence": {"amount": ev.add(f"Giá trị {n.ref}", n.amount, "VND", n.ref),
                         "min": ev.add(f"Số dư thấp nhất nếu dời {n.ref}", min(n.balances), "VND", "Tính toán"),
                         "cost": ev.add(f"Chi phí khi dời {n.ref}", n.cost, "VND", "Tính toán", "giá trị × tỷ lệ chiết khấu")}})

    # Phương án vay
    receipts = fin.find_receipts(as_of, weeks, snapshot["receivables"], snapshot["orders"], _day(p.get("ngay_thu_vu_du_kien")))
    critical = _day(p.get("ngay_chi_trong_yeu"))
    eligible = [q for q in scoped if checks[q["ma_san_pham"]].status == el.PASS]
    loans: list[fin.LoanOption] = []
    skipped: list[str] = []
    for q in eligible:
        try:
            loans.append(fin.build_loan(as_of, p, pos, receipts, [(q, pos.need)], prm["quotes"], critical))
        except ValueError as exc:
            skipped.append(f"{q['ma_san_pham']}: {exc}")

    def valid(o: fin.LoanOption) -> bool:
        return not o.problems

    def rank(o: fin.LoanOption) -> tuple:
        return o.cost, -o.min_balance

    if not any(valid(o) and o.covers for o in loans):
        by_id = {q["ma_san_pham"]: q for q in eligible}
        partial = [o for o in loans if valid(o)]
        for a, b in combinations(sorted(partial, key=lambda o: Decimal(o.cost) / max(1, o.principal)), 2):
            qa, qb = by_id[a.legs[0].product_id], by_id[b.legs[0].product_id]
            if qa["nguon_tai_san"] == qb["nguon_tai_san"]:
                continue  # Không dùng một nguồn cho hai khoản vay
            first_net = pos.need - a.shortfall
            if a.shortfall and first_net > 0:
                combo = fin.build_loan(as_of, p, pos, receipts, [(qa, first_net), (qb, a.shortfall)], prm["quotes"], critical)
                if valid(combo) and combo.covers:
                    loans.append(combo)
    loans.sort(key=lambda o: (not (valid(o) and o.covers), not valid(o), o.shortfall, *rank(o)))
    for o in loans:
        j = _loan_json(o, pos.need)
        name = " + ".join(j["products"])
        j["evidence"] = {
            "principal": ev.add(f"Số tiền vay {name}", o.principal, "VND", "Tính toán", "min(nhu cầu, trần, nguồn × tỷ lệ ứng)"),
            "cost": ev.add(f"Tổng chi phí {name}", o.cost, "VND", "Tính toán", "gốc × lãi × ngày / 365 + phí"),
            "min": ev.add(f"Số dư thấp nhất sau khi vay {name}", o.min_balance, "VND", "Tính toán"),
            "draw": ev.add(f"Ngày nhận tiền {name}", max(x.draw for x in o.legs), "date", "Tính toán"),
            "product": ev.add("Sản phẩm", name, "text", "Danh mục sản phẩm")}
        if o.receipt:
            j["evidence"]["repay"] = ev.add(f"Ngày trả {name}", o.receipt.on, "date", o.receipt.ref)
            j["evidence"]["receipt"] = ev.add(f"Nguồn trả nợ {name}", o.receipt.label, "text", o.receipt.ref)
            j["evidence"]["receipt_amount"] = ev.add(f"Giá trị {o.receipt.label}", o.receipt.amount, "VND", o.receipt.ref)
        j["reference_rates"] = {}
        for x in o.legs:
            q = next(q for q in eligible if q["ma_san_pham"] == x.product_id)
            if q["nguon_tai_san"] != "han_muc_hien_huu":
                j["reference_rates"][x.product_id] = str(fin.reference_rate(p, q))
        result["options"].append(j)
    result["skipped"] = skipped

    agreed = [i for i, n in enumerate(ncs) if n.agreed and n.covers]
    usable = [i for i, o in enumerate(loans) if valid(o) and o.covers]
    top_loan = usable[0] if usable else None

    # Ngân hàng nhà khi phương án đứng đầu của hồ sơ thị trường là đơn vị khác
    if p["pham_vi_tu_van"] == "thi_truong":
        def is_home(o: fin.LoanOption) -> bool:
            return all(x.provider == home_bank for x in o.legs)
        if top_loan is None or not is_home(loans[top_loan]):
            home = [i for i, o in enumerate(loans) if is_home(o)]
            alt: dict[str, Any] = {"bank": home_bank, "option": home[0] if home else None, "blocking": []}
            if home:
                h = loans[home[0]]
                alt["blocking"] = list(h.problems) + ([] if h.covers else ["Không đủ phủ toàn bộ nhu cầu"])
                if top_loan is not None:
                    t = loans[top_loan]
                    alt["extra_cost"] = h.cost - t.cost
                    alt["evidence"] = ev.add(f"Chênh lệch chi phí của {home_bank} so với phương án đứng đầu", h.cost - t.cost, "VND", "Tính toán")
                    leg = h.legs[0]
                    if len(h.legs) == 1 and leg.days > 0 and not alt["blocking"]:
                        rate = Decimal(t.cost - leg.fee) * 365 / leg.principal / leg.days
                        alt["break_even_rate"] = str(rate.quantize(Decimal("0.0001"))) if rate > 0 else None
            else:
                alt["blocking"] = [f"{e['name']}: {r['text']}" for e in result["eligibility"] if e["provider"] == home_bank
                                   for r in e["reasons"]] or ["Không có sản phẩm trong phạm vi"]
            result["home_bank_alternative"] = alt

    def recommend(kind: str, index: int, conditions: list[str], risks: list[str]) -> None:
        docs = [{"name": d["name"], "status": d["status"], "source": "Checklist hồ sơ"} for d in snapshot.get("documents", [])]
        if kind == "loan":
            for g in dict.fromkeys(x.group for x in loans[index].legs):
                docs += [{"name": n, "status": "can_xac_minh", "source": "Gợi ý theo loại sản phẩm"} for n in GROUP_DOCS.get(g, [])]
        benefit = None
        margin = p.get("loi_nhuan_gop_pct")
        cost = loans[index].cost if kind == "loan" else ncs[index].cost
        if margin not in (None, "") and 0 < Decimal(str(margin)) < 1 and pos.deficit:
            m = Decimal(str(margin))
            gross = fin.round_half_up(Decimal(pos.deficit) / (1 - m) * m)
            benefit = {"gross_profit": gross, "cost": cost, "net": gross - cost,
                       "note": "Ước tính với giả định phần tiền thiếu dùng để mua hàng bán ra ở biên lợi nhuận gộp hiện tại. RM cần xác nhận.",
                       "evidence": {"gross": ev.add("Lợi nhuận gộp ước tính giữ được", gross, "VND", "Ước tính", "thiếu hụt / (1 - biên) × biên"),
                                    "net": ev.add("Lợi ích ròng ước tính", gross - cost, "VND", "Ước tính", "lợi nhuận gộp giữ được - chi phí")}}
        result["recommendation"] = {"kind": kind, "index": index, "conditions": conditions, "risks": risks, "documents": docs, "benefit": benefit}

    def loan_conditions(o: fin.LoanOption) -> tuple[list[str], list[str]]:
        c = list(o.notes)
        if o.timing == fin.TIMING_CONFIRM and not prm["time_confirmed"]:
            c.append("Xác nhận giờ tiền về vì ngày nhận tiền sát hoặc trùng ngày phải chi")
        if any(x.rate_basis == "tran_danh_muc" for x in o.legs):
            c.append("Xin báo giá thật: chi phí đang tính theo mức lãi trần của danh mục minh họa")
        lacking = [d["name"] for d in snapshot.get("documents", []) if d["status"] != "co_san"]
        if lacking:
            c.append("Bổ sung giấy tờ: " + ", ".join(lacking))
        cheaper = next((n for n in ncs if n.covers and not n.agreed and n.cost < o.cost), None)
        if cheaper:
            who = "nhà cung cấp cho lùi hạn trả" if cheaper.kind == "defer_payable" else "khách hàng trả sớm"
            c.append(f"Trước khi vay, hỏi {who} hóa đơn {cheaper.ref}: nếu đồng ý thì không cần vay")
        if len(o.legs) > 1:
            c.append("Cần các bên cấp vốn đồng ý cho vay cùng lúc")
        risks = []
        if o.receipt:
            br = fin.first_breach(o.balances, as_of, o.receipt.on, o.receipt.amount, buffer)
            result["first_breach"] = br
            if br["zero"]:
                ev.add("Số ngày trễ đầu tiên làm số dư âm", br["zero"]["days"], "days", "Kiểm tra tiền về trễ")
                risks.append(f"{o.receipt.label} là nguồn trả nợ: về trễ {br['zero']['days']} ngày thì số dư cuối tuần {br['zero']['week']} bị âm")
        return c, risks

    if ebitda is not None and ebitda < 0 and not pos.recovers:
        why = ["EBITDA 12 tháng âm và số dư không phục hồi trong 26 tuần: vay thêm chỉ làm tăng nợ, không xử lý được nguyên nhân"]
        if not prm["structural_confirmed"]:
            why.append("RM cần xác nhận lại với khách hàng trước khi kết luận")
        return verdict("do_not_borrow", why)
    if agreed and (top_loan is None or ncs[agreed[0]].cost <= loans[top_loan].cost):
        recommend("non_credit", agreed[0], ["Có văn bản đồng ý của đối tác trước ngày phải chi"], [])
        return verdict("non_credit", ["Đối tác đã đồng ý dời ngày, đủ giữ số dư trên mức an toàn với chi phí thấp hơn khoản vay"])
    if pos.deficit == 0:
        if top_loan is not None:
            result["buffer_option"] = top_loan
        return verdict("buffer_only", ["Số dư không âm, chỉ thấp hơn mức an toàn. Chưa có thiếu hụt thật để phải vay"])
    if top_loan is not None:
        c, r = loan_conditions(loans[top_loan])
        recommend("loan", top_loan, c, r)
        why = ["Phủ đủ nhu cầu, kịp ngày cần tiền, có nguồn trả nợ và chi phí thấp nhất trong các phương án đạt yêu cầu"]
        return verdict("borrow_with_conditions" if c else "borrow", why)
    best = next((i for i, o in enumerate(loans) if valid(o)), None)
    if best is not None and Decimal(pos.need - loans[best].shortfall) / pos.need >= MIN_COVERAGE:
        c, r = loan_conditions(loans[best])
        ev.add("Phần còn thiếu sau khi vay", loans[best].shortfall, "VND", "Tính toán")
        c.insert(0, "Có vốn chủ hoặc nguồn khác cho phần còn thiếu trước khi nhận khoản vay")
        recommend("loan", best, c, r)
        return verdict("borrow_with_conditions", ["Không phương án nào phủ đủ nhu cầu; phương án tốt nhất phủ được phần lớn"])
    if any(c.status == el.VERIFY for c in checks.values()) and not eligible:
        return verdict("insufficient_data", ["Chưa xác minh đủ điều kiện của các sản phẩm còn lại"])
    if not eligible:
        why = ["Không sản phẩm nào trong phạm vi nhận hồ sơ này"]
    elif best is None:
        why = ["Các sản phẩm đủ điều kiện hồ sơ đều vướng thời điểm nhận tiền hoặc không có nguồn trả nợ"]
    else:
        why = ["Các sản phẩm đủ điều kiện phủ dưới 70% nhu cầu, vay cũng không xử lý được thiếu hụt"]
    if any(n.covers for n in ncs):
        why.append("Có biện pháp không vay đủ xử lý thiếu hụt nếu đối tác đồng ý, xem bảng biện pháp không vay")
    return verdict("do_not_borrow", why)


def simulate_delay(result: Mapping, option_index: int | None, days: Sequence[int]) -> dict:
    """Kiểm tra trễ cho khoản thu dùng để trả nợ của phương án được chọn."""
    if option_index is None or not 0 <= option_index < len(result["options"]):
        raise ValueError("Phương án không tồn tại")
    o = result["options"][option_index]
    if not o["receipt"]:
        raise ValueError("Phương án này không có nguồn trả nợ để kiểm tra")
    as_of, on, amount = date.fromisoformat(result["as_of"]), date.fromisoformat(o["receipt"]["on"]), o["receipt"]["amount"]
    buffer = result["position"]["buffer"]
    out = []
    for d in days:
        r = fin.delay_test(o["balances"], as_of, on, amount, d, buffer)
        out.append({"days": d, "new_date": r.new_date.isoformat(), "old_week": r.old_week, "new_week": r.new_week,
                    "balances": list(r.balances), "min_balance": r.min_balance, "trough_week": r.trough_week,
                    "negative_weeks": list(r.negative_weeks), "below_buffer_weeks": list(r.below_buffer_weeks),
                    "uncollected": r.uncollected})
    return {"receipt": o["receipt"], "scenarios": out, "first_breach": fin.first_breach(o["balances"], as_of, on, amount, buffer)}
