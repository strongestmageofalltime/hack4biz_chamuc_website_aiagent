"""Tính khoản tài trợ, nguồn trả nợ, biện pháp không vay và kiểm tra tiền về trễ. Hàm thuần."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import median
from typing import Mapping, Sequence

from . import eligibility as el
from .forecast import HORIZON_WEEKS, Position, Week, ceil_to, round_half_up, week_of, week_start

UNSECURED_REV_CAP = 2_000_000_000
SPIKE_RATIO = Decimal("1.5")
TIMING_OK, TIMING_CONFIRM, TIMING_LATE = "kip", "can_xac_nhan_gio", "tre"


@dataclass(frozen=True)
class Receipt:
    """Khoản thu dùng làm nguồn trả nợ. evidenced=False: chỉ thấy trong dự báo, chưa có chứng từ."""
    ref: str
    label: str
    on: date
    amount: int
    evidenced: bool
    confirmed: bool
    kind: str


@dataclass(frozen=True)
class Leg:
    product_id: str
    provider: str
    name: str
    group: str
    principal: int
    rate: Decimal
    fee_rate: Decimal
    fee_upfront: bool
    rate_basis: str
    draw: date
    repay: date
    days: int
    interest: int
    fee: int
    capacity: int | None

    @property
    def cost(self) -> int:
        return self.interest + self.fee


@dataclass(frozen=True)
class LoanOption:
    legs: tuple[Leg, ...]
    receipt: Receipt | None
    balances: tuple[int, ...]
    covers: bool
    shortfall: int
    timing: str
    problems: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def cost(self) -> int:
        return sum(x.cost for x in self.legs)

    @property
    def principal(self) -> int:
        return sum(x.principal for x in self.legs)

    @property
    def min_balance(self) -> int:
        return min(self.balances)


@dataclass(frozen=True)
class NonCredit:
    kind: str  # defer_payable | early_collection
    ref: str
    counterparty: str
    amount: int
    from_date: date
    to_date: date
    cost: int
    balances: tuple[int, ...]
    covers: bool
    clears_deficit: bool
    agreed: bool


def interest(principal: int, rate: Decimal, days: int) -> int:
    return round_half_up(Decimal(principal) * Decimal(rate) * days / 365)


def principal_for(need: int, fee_rate: Decimal, fee_upfront: bool, other_costs: int = 0) -> int:
    """Gốc cần vay để thực nhận đủ nhu cầu."""
    if not fee_upfront:
        return need
    if not 0 <= fee_rate < 1:
        raise ValueError("Tỷ lệ phí phải từ 0 đến dưới 1")
    return ceil_to(Decimal(need + other_costs) / (1 - Decimal(fee_rate)))


def reference_rate(case: Mapping, product: Mapping) -> Decimal:
    """Lãi suất nội suy theo tài liệu luật tham chiếu. Chỉ để tham khảo, không phải báo giá."""
    lo, hi = Decimal(product["lai_suat_nam_toi_thieu"]), Decimal(product["lai_suat_nam_toi_da"])
    k = {1: Decimal("0.15"), 2: Decimal("0.55"), 3: Decimal("0.85")}.get(int(case["nhom_no_cic"]), Decimal(1))
    if int(case["so_thang_hoat_dong"]) < 36:
        k = min(Decimal(1), k + Decimal("0.10"))
    return (lo + (hi - lo) * k).quantize(Decimal("0.0001"))


def pricing(case: Mapping, product: Mapping, quote: Mapping | None) -> tuple[Decimal | None, Decimal, bool, str]:
    """(lãi suất, phí, phí trừ trước, căn cứ). Mặc định dùng mức trần của danh mục."""
    if quote:
        return Decimal(str(quote["rate"])), Decimal(str(quote.get("fee", 0))), bool(quote.get("fee_upfront")), "bao_gia_rm"
    fee = Decimal(product["phi_khoan_vay_pct"])
    if product["nguon_tai_san"] == "han_muc_hien_huu":
        v = case.get("lai_suat_han_muc_hien_huu")
        return (Decimal(str(v)) if v not in (None, "") else None), fee, False, "han_muc_da_cap"
    return Decimal(product["lai_suat_nam_toi_da"]), fee, False, "tran_danh_muc"


def capacity(case: Mapping, product: Mapping) -> int | None:
    """Số tiền tối đa có thể dùng = min(trần sản phẩm, giá trị nguồn × tỷ lệ ứng)."""
    caps = []
    ceiling = int(product["han_muc_toi_da_vnd"])
    if product["nguon_tai_san"] != "han_muc_hien_huu":
        caps.append(ceiling)
    src = el.source_value(case, product)
    if src is not None:
        caps.append(int(Decimal(src) * Decimal(product["ty_le_ung_truoc"])))
    if product["ma_san_pham"] == "P-VPB-REV" and case.get("loai_tsbd") not in el.HARD | el.INVENTORY:
        caps.append(UNSECURED_REV_CAP)
    return min(caps) if caps else None


def find_receipts(as_of: date, weeks: Sequence[Week], receivables: Sequence[Mapping], orders: Sequence[Mapping],
                  harvest: date | None = None) -> list[Receipt]:
    """Khoản thu có thể trả nợ, chỉ nhận khoản nằm lọt trong dòng thu dự báo của tuần đó."""
    base = median([w.inflow for w in weeks])
    out: list[Receipt] = []

    def fits(on: date, amount: int) -> bool:
        w = week_of(as_of, on)
        return 1 <= w <= len(weeks) and 0 < amount <= weeks[w - 1].inflow

    for r in receivables:
        on = date.fromisoformat(r["expected"])
        if fits(on, r["amount"]):
            out.append(Receipt(r["ref"], f"Phải thu {r['ref']}", on, r["amount"], True, bool(r["confirmed"]), "receivable"))
    for o in orders:
        on, amount = date.fromisoformat(o["expected"]), o["amount"] - o.get("advance", 0)
        if fits(on, amount):
            out.append(Receipt(o["ref"], f"Hợp đồng {o['ref']}", on, amount, True, False, "order"))
    for w in weeks:
        extra = w.inflow - int(base)
        if base > 0 and w.inflow >= SPIKE_RATIO * Decimal(base) and not any(
                week_of(as_of, r.on) == w.index and r.amount >= extra * 0.8 for r in out):
            on = harvest if harvest and week_of(as_of, harvest) == w.index else w.end
            out.append(Receipt(f"THU-TUAN-{w.index}", f"Khoản thu lớn của tuần {w.index} trong dự báo", on, extra, False,
                               False, "forecast_spike"))
    return sorted(out, key=lambda r: (r.on, -r.amount))


def apply_loans(balances: Sequence[int], as_of: date, legs: Sequence[Leg]) -> list[int]:
    out = list(balances)
    for leg in legs:
        dw, rw = week_of(as_of, leg.draw), week_of(as_of, leg.repay)
        net_in = leg.principal - (leg.fee if leg.fee_upfront else 0)
        due = leg.principal + leg.interest + (0 if leg.fee_upfront else leg.fee)
        for i in range(len(out)):
            if i + 1 >= dw:
                out[i] += net_in
            if i + 1 >= rw:
                out[i] -= due
    return out


def timing(as_of: date, pos: Position, draw: date, critical: date | None) -> str:
    first = pos.first_negative_week or pos.first_below_buffer_week or 1
    start = week_start(as_of, first)
    deadline = critical if critical and week_of(as_of, critical) == first else None
    if deadline:
        return TIMING_LATE if draw > deadline else TIMING_CONFIRM if draw == deadline else TIMING_OK
    if draw <= start:
        return TIMING_OK
    return TIMING_CONFIRM if week_of(as_of, draw) == first else TIMING_LATE


def build_loan(as_of: date, case: Mapping, pos: Position, receipts: Sequence[Receipt], parts: Sequence[tuple[Mapping, int]],
               quotes: Mapping[str, Mapping], critical: date | None) -> LoanOption:
    """Dựng một phương án vay từ một hoặc nhiều sản phẩm. parts = [(sản phẩm, số tiền thực nhận cần có)]."""
    first = pos.first_negative_week or pos.first_below_buffer_week or 1
    problems: list[str] = []
    notes: list[str] = []

    def legs_for(receipt: Receipt | None) -> list[Leg] | None:
        legs = []
        for prod, amount in parts:
            rate, fee_rate, upfront, basis = pricing(case, prod, quotes.get(prod["ma_san_pham"]))
            if rate is None:
                return None
            cap = capacity(case, prod)
            gross = principal_for(amount, fee_rate, upfront)
            gross = gross if cap is None else min(gross, cap)
            draw = max(as_of + timedelta(days=int(prod["so_ngay_giai_ngan"])), week_start(as_of, first))
            repay = receipt.on if receipt else week_start(as_of, HORIZON_WEEKS) + timedelta(days=6)
            days = (repay - draw).days
            legs.append(Leg(prod["ma_san_pham"], prod["nha_cung_cap"], prod["ten_san_pham"], prod["nhom"], gross, rate, fee_rate,
                            upfront, basis, draw, repay, days, interest(gross, rate, max(days, 0)),
                            round_half_up(Decimal(gross) * fee_rate), cap))
        return legs

    invoice_based = any(p["nguon_tai_san"] in ("khoan_phai_thu", "chuoi_cung_ung") for p, _ in parts)
    tenor = min(int(p["ky_han_toi_da_ngay"]) for p, _ in parts)
    chosen, chosen_legs, too_long = None, None, False
    # Ưu tiên khoản thu đủ lớn để tự trả hết nợ, sau đó mới xét khoản thu nhỏ hơn kèm cảnh báo.
    for strict, r in [(True, r) for r in receipts] + [(False, r) for r in receipts]:
        if chosen_legs is not None:
            break
        if invoice_based and not (r.kind == "receivable" and r.confirmed):
            continue
        legs = legs_for(r)
        if legs is None:
            break
        if any(x.days < 1 for x in legs) or (strict and r.amount < sum(x.principal + x.cost for x in legs)):
            continue
        after = apply_loans(pos.balances, as_of, legs)
        rw = week_of(as_of, r.on)
        # Phần chưa tài trợ được là khoảng thiếu có sẵn của phương án, không tính là lỗi của nguồn trả nợ.
        if min(after[rw - 1:]) >= pos.buffer:
            if max(x.days for x in legs) > tenor:
                too_long = True
                continue
            chosen, chosen_legs = r, legs
    if chosen_legs is None:
        chosen_legs = legs_for(None)
        if chosen_legs is None:
            raise ValueError("Thiếu lãi suất hạn mức hiện hữu, RM cần nhập báo giá")
        problems.append("Nguồn thu trả nợ đến sau kỳ hạn tối đa của sản phẩm" if too_long else
                        "Không có khoản thu nào đủ để trả nợ mà số dư vẫn giữ trên mức an toàn")
        # Không có ngày trả hợp lệ: chỉ tính số dư khi tiền vay chưa phải trả, để thấy phần lỗ hổng còn lại.
        after = [b + sum(x.principal - (x.fee if x.fee_upfront else 0) for x in chosen_legs if week_of(as_of, x.draw) <= i)
                 for i, b in enumerate(pos.balances, 1)]
    else:
        after = apply_loans(pos.balances, as_of, chosen_legs)
        if not chosen.evidenced:
            notes.append("Nguồn trả nợ chỉ thấy trong dự báo, chưa có hóa đơn hoặc hợp đồng chứng minh")
        elif not chosen.confirmed:
            notes.append("Nguồn trả nợ chưa được khách hàng xác nhận")
        owed = sum(x.principal + x.interest + (0 if x.fee_upfront else x.fee) for x in chosen_legs)
        if chosen.amount < owed:
            notes.append("Khoản thu nhỏ hơn số phải trả, phần còn lại lấy từ số dư tài khoản")
    received = sum(x.principal - (x.fee if x.fee_upfront else 0) for x in chosen_legs)
    late = [timing(as_of, pos, x.draw, critical) for x in chosen_legs]
    when = TIMING_LATE if TIMING_LATE in late else TIMING_CONFIRM if TIMING_CONFIRM in late else TIMING_OK
    if when == TIMING_LATE:
        problems.append("Tiền về sau ngày phải chi")
    shortfall = max(0, pos.need - received)
    return LoanOption(tuple(chosen_legs), chosen, tuple(after), shortfall == 0, shortfall, when, tuple(problems), tuple(notes))


def shift_flow(balances: Sequence[int], as_of: date, amount: int, old: date, new: date, *, inflow: bool, cost: int = 0) -> list[int]:
    """Dời một khoản thu/chi từ ngày cũ sang ngày mới. cost trừ vào khoản thu tại ngày mới."""
    out, sign = list(balances), 1 if inflow else -1
    ow, nw = week_of(as_of, old), week_of(as_of, new)
    for i in range(1, len(out) + 1):
        if i >= ow:
            out[i - 1] -= sign * amount
        if i >= nw:
            out[i - 1] += sign * amount - cost
    return out


def non_credit_options(as_of: date, pos: Position, weeks: Sequence[Week], receivables: Sequence[Mapping],
                       payables: Sequence[Mapping], defer_days: int, discount: Decimal,
                       agreed: frozenset[str] = frozenset()) -> list[NonCredit]:
    """Mỗi hóa đơn là một phương án riêng. Chỉ xét hóa đơn nằm lọt trong dòng tiền dự báo của tuần đó."""
    if pos.need == 0:
        return []
    first = pos.first_negative_week or pos.first_below_buffer_week or 1
    out = []

    def add(kind: str, row: Mapping, old: date, new: date, cost: int, inflow: bool) -> None:
        b = shift_flow(pos.balances, as_of, row["amount"], old, new, inflow=inflow, cost=cost)
        if min(b) > pos.min_balance:
            out.append(NonCredit(kind, row["ref"], row["counterparty"], row["amount"], old, new, cost, tuple(b),
                                 min(b) >= pos.buffer, min(b) >= 0, row["ref"] in agreed))

    for p in payables:
        old = date.fromisoformat(p["due"])
        w = week_of(as_of, old)
        if 1 <= w <= pos.trough_week and p["amount"] <= weeks[w - 1].outflow and p["status"] != "qua_han":
            add("defer_payable", p, old, old + timedelta(days=defer_days), 0, False)
    target = max(week_start(as_of, first), as_of + timedelta(days=1))
    for r in receivables:
        old = date.fromisoformat(r["expected"])
        w = week_of(as_of, old)
        if first < w <= len(weeks) and r["amount"] <= weeks[w - 1].inflow and r["confirmed"]:
            add("early_collection", r, old, target, round_half_up(Decimal(r["amount"]) * discount), True)
    out.sort(key=lambda n: (not n.covers, not n.clears_deficit, n.cost, -min(n.balances)))
    return out[:6]


@dataclass(frozen=True)
class DelayResult:
    days: int
    new_date: date
    old_week: int
    new_week: int | None
    balances: tuple[int, ...]
    min_balance: int
    trough_week: int
    negative_weeks: tuple[int, ...]
    below_buffer_weeks: tuple[int, ...]
    uncollected: int = 0


def delay_test(balances: Sequence[int], as_of: date, on: date, amount: int, days: int, buffer: int) -> DelayResult:
    if days < 0:
        raise ValueError("Số ngày trễ không được âm")
    new = on + timedelta(days=days)
    b = shift_flow(balances, as_of, amount, on, new, inflow=True)
    nw = week_of(as_of, new)
    inside = nw <= len(balances)
    return DelayResult(days, new, week_of(as_of, on), nw if inside else None, tuple(b), min(b), b.index(min(b)) + 1,
                       tuple(i for i, x in enumerate(b, 1) if x < 0), tuple(i for i, x in enumerate(b, 1) if x < buffer),
                       0 if inside else amount)


def first_breach(balances: Sequence[int], as_of: date, on: date, amount: int, buffer: int) -> dict:
    """Số ngày trễ nhỏ nhất làm số dư cuối tuần thủng 0 và thủng mức an toàn."""
    end = week_start(as_of, len(balances)) + timedelta(days=7)
    result: dict = {"zero": None, "buffer": None}
    base = [i for i, x in enumerate(balances, 1) if x < buffer]
    for d in range(1, max(2, (end - on).days + 1)):
        r = delay_test(balances, as_of, on, amount, d, buffer)
        if result["zero"] is None and r.negative_weeks:
            result["zero"] = {"days": d, "week": r.negative_weeks[0]}
        new_low = [w for w in r.below_buffer_weeks if w not in base]
        if result["buffer"] is None and new_low:
            result["buffer"] = {"days": d, "week": new_low[0]}
        if result["zero"] and result["buffer"]:
            break
    return result
