"""Ghép dự báo, điều kiện sản phẩm và chi phí thành một khuyến nghị có dẫn chứng cho từng con số."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from itertools import combinations
from typing import Any, Mapping, Sequence

from . import eligibility as el
from . import financing as fin
from .forecast import CashItem, Week, analyze, intraweek_warnings, run_balances, safety_buffer, week_of, weeks_from_items

ENGINE_VERSION = "1.2.0"
# Ngày nghỉ trong 26 tuần kể từ ngày chốt 03/12/2026: ngân hàng và khách mua thường không chuyển tiền.
# Ngày lễ cố định theo Bộ luật Lao động 2019 Điều 112; Tết Nguyên đán theo thông báo lịch nghỉ năm 2027 của Bộ Nội vụ.
# Chỉ dùng để cảnh báo, không đổi ngày nhận hay trả tiền trong phép tính.
HOLIDAYS = (
    (date(2027, 1, 1), date(2027, 1, 1), "Tết Dương lịch"),
    (date(2027, 2, 4), date(2027, 2, 10), "Tết Nguyên đán"),
    (date(2027, 4, 16), date(2027, 4, 16), "Giỗ Tổ Hùng Vương (10/3 âm lịch)"),
    (date(2027, 4, 30), date(2027, 5, 1), "nghỉ lễ 30/4 và 1/5"),
)


QUOTE_NOTE = "Xin báo giá thật: chi phí đang tính theo mức lãi trần của danh mục minh họa"
# Câu viết cho RM, đổi lời khi doanh nghiệp đọc bản tư vấn. Nội dung giữ nguyên, chỉ bỏ ghi chú công việc nội bộ.
CUSTOMER_TEXT = {QUOTE_NOTE: "Lãi và phí ở trên ước tính theo mức lãi suất cao nhất của sản phẩm. Chi phí thực tế theo báo giá chính thức của tổ chức cấp vốn",
                 "Xác nhận giờ tiền về vì ngày nhận tiền sát hoặc trùng ngày phải chi":
                 "Ngày nhận tiền vay sát hoặc trùng ngày phải chi: chuyên viên sẽ cùng anh/chị xác nhận giờ tiền về",
                 "Cần các bên cấp vốn đồng ý cho vay cùng lúc": "Phương án gồm nhiều khoản vay, cần các tổ chức cấp vốn cùng đồng ý"}
# Ghi chú có mã hóa đơn: viết cho RM ("hỏi khách hàng…"), bản doanh nghiệp đọc nói thẳng với doanh nghiệp
_ASK = {"Trước khi vay, hỏi khách hàng trả sớm hóa đơn ": "Trước khi vay, anh/chị có thể đề nghị bên mua trả sớm hóa đơn ",
        "Trước khi vay, hỏi nhà cung cấp cho lùi hạn trả hóa đơn ": "Trước khi vay, anh/chị có thể đề nghị nhà cung cấp cho lùi hạn trả hóa đơn "}


def customer_text(condition: str) -> str:
    """Lời doanh nghiệp đọc cho một điều kiện viết cho RM; điều kiện không có bản riêng giữ nguyên."""
    if condition in CUSTOMER_TEXT:
        return CUSTOMER_TEXT[condition]
    for rm, sme in _ASK.items():
        if condition.startswith(rm):
            return sme + condition[len(rm):].replace(": nếu đồng ý thì không cần vay", ": nếu đối tác đồng ý thì không cần vay")
    return condition


def holiday(d: date) -> str | None:
    return next((label for a, b, label in HOLIDAYS if a <= d <= b), None)


def debt_ratios(total: int, revenue: int | None, ebitda: int | None) -> tuple[str | None, str | None]:
    """(tổng dư nợ / doanh thu 12 tháng, tổng dư nợ / EBITDA 12 tháng). EBITDA không dương thì không tính."""
    return (str((Decimal(total) / revenue).quantize(Decimal("0.001"))) if revenue else None,
            str((Decimal(total) / ebitda).quantize(Decimal("0.01"))) if ebitda and ebitda > 0 else None)


def trade_credit_cost(discount: Decimal, days: int) -> Decimal | None:
    """Chi phí năm tương đương của chiết khấu thanh toán sớm: d / (1 - d) × 365 / số ngày nhận sớm."""
    if days <= 0 or not 0 < discount < 1:
        return None
    return (discount / (1 - discount) * Decimal(365) / days).quantize(Decimal("0.0001"))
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


def _alternatives(snapshot: Mapping, result: dict, ev: Evidence, ncs: Sequence) -> list[dict]:
    """Việc nên làm thay cho khoản vay khi kết luận là không nên vay (đề bài mục 5.1: vốn chủ, điều khoản nhà cung cấp, thu tiền nhanh hơn).
    Chỉ là phép tính trên số liệu của hồ sơ, không đặt ngưỡng, không đổi kết luận. RM chọn và tự kiểm với khách hàng."""
    p, pos, out = snapshot["profile"], result["position"], []
    E = pos["evidence"]

    def add(kind: str, text: str, *keys: str) -> None:
        out.append({"kind": kind, "text": text, "evidence": list(keys)})

    if str(p.get("no_qua_han")) == "1":
        add("resolve_overdue", "Xử lý dứt điểm khoản nợ quá hạn với tổ chức tín dụng trước: khi còn nợ quá hạn, các kênh cấp vốn trong danh mục không nhận hồ sơ mới")
    if pos["deficit"]:
        add("owner_funds", "Bổ sung vốn chủ hoặc nguồn không phải nợ vay (thu hồi khoản cho vay chủ sở hữu, bán tài sản không dùng tới) đủ bù phần thiếu tiền thật trước tuần âm đầu tiên",
            E["deficit"], *([E["first_negative"]] if "first_negative" in E else []))
    ebitda = pos.get("ebitda_12m")
    if ebitda is not None and ebitda < 0:
        gap = -ebitda // 12 + (1 if -ebitda % 12 else 0)
        add("fix_margin", "Đưa hoạt động về hòa vốn trước khi cân nhắc vay: mỗi tháng cần giảm chi phí hoặc tăng lợi nhuận gộp ít nhất bằng mức lỗ bình quân tháng",
            E["ebitda"], ev.add("Mức cần cải thiện EBITDA mỗi tháng để hòa vốn", gap, "VND", "Tính toán", "EBITDA 12 tháng âm / 12, làm tròn lên"))
    overdue = [r for r in snapshot.get("receivables", []) if r.get("status") == "qua_han"]
    if overdue:
        add("collect_overdue", "Thu hồi các khoản phải thu đã quá hạn",
            ev.add("Phải thu quá hạn cần thu hồi", sum(r["amount"] for r in overdue), "VND", "Công nợ phải thu", f"cộng {len(overdue)} hóa đơn"))
    covering = [n for n in ncs if n.covers]
    if covering:
        add("partner_terms", f"Đề nghị đối tác dời ngày thanh toán: {len(covering)} biện pháp trong bảng biện pháp không vay đủ giữ số dư trên mức an toàn nếu đối tác đồng ý")
    elif ncs:
        add("partner_terms", "Đàm phán lùi hạn trả nhà cung cấp hoặc thu tiền sớm từ khách mua: từng biện pháp trong bảng chưa đủ một mình, cần kết hợp với các việc trên")
    else:
        add("partner_terms", "Đàm phán điều khoản thanh toán với nhà cung cấp và khách mua: hồ sơ chưa có hóa đơn nào dời ngày được để tính sẵn")
    return out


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
        "non_credit": [], "eligibility": [], "causes": [], "recommendation": None, "home_bank_alternative": None, "alternatives": [],
        "position": None, "intraweek": {"available": bool(items) and not snapshot.get("weeks"), "warnings": []},
        "evidence": ev.items,
    }

    def verdict(code: str, reasons: list[str]) -> dict:
        result["verdict"] = {"code": code, "title": VERDICTS[code], "reasons": reasons}
        if code == "do_not_borrow":
            result["alternatives"] = _alternatives(snapshot, result, ev, ncs)
        return result

    scoped = [q for q in products if el.in_scope(p, q, home_bank) is not False]
    checks = {q["ma_san_pham"]: el.evaluate(p, q, home_bank) for q in scoped}
    result["eligibility"] = [
        {"product_id": q["ma_san_pham"], "name": q["ten_san_pham"], "provider": q["nha_cung_cap"],
         "status": checks[q["ma_san_pham"]].status, "rate_status": q.get("co_so_lai_suat", ""),
         "reasons": [{"condition": r.condition, "status": r.status, "text": r.text, "note": r.note} for r in checks[q["ma_san_pham"]].reasons]}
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
        early = (n.from_date - n.to_date).days if n.kind == "early_collection" else 0
        annual = trade_credit_cost(Decimal(str(prm["early_discount"])), early) if early else None
        result["non_credit"].append({"annual_cost": None if annual is None else str(annual), "days_earlier": early or None,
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
                alt["blocking"] = [f"{e['name']}: {r['text']}" + (f" ({r['note']})" if r.get("note") else "") for e in result["eligibility"] if e["provider"] == home_bank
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
        metrics = None
        if kind == "loan":
            debt, rev, new = _int(p.get("du_no_hien_huu_vnd")), _int(p.get("doanh_thu_12_thang_vnd")), loans[index].principal
            # Ô dư nợ để trống là chưa khai báo, không phải không có nợ: không tính tổng và tỷ lệ
            total = None if debt is None else debt + new
            ratios = (None, None) if total is None else debt_ratios(total, rev, ebitda)
            metrics = {"existing_debt": debt, "new_principal": new, "total_debt": total, "revenue_12m": rev, "ebitda_12m": ebitda,
                       "debt_to_revenue": ratios[0], "debt_to_ebitda": ratios[1],
                       "note": ("Chưa khai báo dư nợ hiện hữu nên chưa tính được tổng nghĩa vụ nợ. Cần tra cứu CIC. " if debt is None else "")
                       + "Chỉ số tham khảo để RM và bộ phận thẩm định xem xét. Ngưỡng chấp nhận do chính sách tín dụng của ngân hàng quy định, hệ thống không tự đặt ngưỡng.",
                       "evidence": {} if total is None else {"total": ev.add("Tổng dư nợ sau khi vay", total, "VND", "Tính toán", "dư nợ hiện hữu + số tiền vay mới")}}
        result["recommendation"] = {"kind": kind, "index": index, "conditions": conditions, "risks": risks, "documents": docs, "benefit": benefit,
                                    "debt_metrics": metrics}

    def loan_conditions(o: fin.LoanOption, record: bool = True) -> tuple[list[str], list[str]]:
        c = list(o.notes)
        if o.timing == fin.TIMING_CONFIRM and not prm["time_confirmed"]:
            c.append("Xác nhận giờ tiền về vì ngày nhận tiền sát hoặc trùng ngày phải chi")
        if any(x.rate_basis == "tran_danh_muc" for x in o.legs):
            c.append(QUOTE_NOTE)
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
        for x in o.legs:
            if holiday(x.draw):
                risks.append(f"Ngày nhận tiền dự kiến {x.draw:%d/%m/%Y} rơi vào {holiday(x.draw)}: cần hỏi ngân hàng lịch giải ngân thực tế")
        if o.receipt and holiday(o.receipt.on):
            risks.append(f"Ngày thu {o.receipt.label} ({o.receipt.on:%d/%m/%Y}) rơi vào {holiday(o.receipt.on)}: tiền có thể về sau kỳ nghỉ, xem phép thử tiền về trễ")
        debt = _int(p.get("du_no_hien_huu_vnd"))
        if debt is None:
            risks.append("Chưa khai báo dư nợ hiện hữu: chưa biết tổng nghĩa vụ nợ và lịch trả gốc. Cần tra cứu CIC trước khi đề xuất")
        elif debt:
            amount = f"{debt:,}".replace(",", ".")
            risks.append(f"Dự báo chỉ gồm lãi của dư nợ hiện hữu {amount} đồng, chưa gồm trả gốc: kết quả giả định khoản này được gia hạn "
                         "hoặc giải ngân lại. Cần xác nhận lịch trả gốc với tổ chức cho vay")
        if o.receipt:
            br = fin.first_breach(o.balances, as_of, o.receipt.on, o.receipt.amount, buffer)
            if record:
                result["first_breach"] = br
            if br["zero"] and record:
                ev.add("Số ngày trễ đầu tiên làm số dư âm", br["zero"]["days"], "days", "Kiểm tra tiền về trễ")
            if br["zero"]:
                risks.append(f"{o.receipt.label} là nguồn trả nợ: về trễ {br['zero']['days']} ngày thì số dư cuối tuần {br['zero']['week']} bị âm")
        return c, risks

    # Rủi ro riêng của từng phương án, để bản tư vấn chọn khác phương án đứng đầu vẫn mang đủ rủi ro
    for i, o in enumerate(loans):
        result["options"][i]["risks"] = loan_conditions(o, record=False)[1] if not o.problems else []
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


SENSITIVITY_STEPS = (1, 2, 3, 5, 10, 15, 20)


def _is_receivable(ref: str, keep: set[str]) -> bool:
    # Excel có thể tách một hóa đơn thành nhiều dòng "HD01#2"; số hóa đơn tự chứa "#" vẫn được nhận
    return ref in keep or ref.rsplit("#", 1)[0] in keep


def scale_inflows(snapshot: Mapping, factor: Decimal) -> dict:
    """Bản sao số liệu với dòng thu theo tuần nhân factor. Với lịch thu chi nhập từ Excel (items), dòng thu trùng số hóa đơn
    phải thu giữ nguyên: đó là chứng từ, không phải dự báo. Dataset ban tổ chức không có items nên toàn bộ dòng thu tuần giảm đều."""
    keep = {r["ref"] for r in snapshot.get("receivables", [])}
    out = dict(snapshot)
    out["weeks"] = [dict(w, inflow=int(Decimal(w["inflow"]) * factor)) for w in snapshot.get("weeks", [])]
    out["items"] = [dict(i, amount=int(Decimal(i["amount"]) * factor)) if i["direction"] == "in" and not _is_receivable(i["ref"], keep) else i
                    for i in snapshot.get("items", [])]
    return out


def inflow_sensitivity(snapshot: Mapping, products: Sequence[Mapping], params: Mapping | None, home_bank: str, base_code: str) -> dict:
    """Mức thu thấp hơn dự báo nhỏ nhất (trong SENSITIVITY_STEPS, %) làm kết luận đổi. Chỉ để RM biết kết luận vững tới đâu:
    không đổi kết luận, không đặt ngưỡng. Kiểm trên 1.350 hồ sơ (23/12/2026): thu giảm 1% đổi 6,3% kết luận, giảm 5% đổi 45,7%."""
    steps = list(SENSITIVITY_STEPS)
    if base_code == "insufficient_data":
        return {"steps": steps, "held_pct": None, "pct": None, "to": None}
    held = 0
    for pct in SENSITIVITY_STEPS:
        code = assess(scale_inflows(snapshot, Decimal(100 - pct) / 100), products, params, home_bank)["verdict"]["code"]
        if code != base_code:
            # Chỉ biết kết luận đổi ở đâu đó trong khoảng (held_pct, pct], không phải đúng tại pct
            return {"steps": steps, "held_pct": held, "pct": pct, "to": code, "to_title": VERDICTS[code]}
        held = pct
    return {"steps": steps, "held_pct": held, "pct": None, "to": None}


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
