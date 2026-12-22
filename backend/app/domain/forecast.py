"""Dự báo số dư 26 tuần. Hàm thuần: không đọc cơ sở dữ liệu, tiền là số nguyên đồng."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from typing import Iterable, Sequence

HORIZON_WEEKS = 26
BUFFER_FLOOR = 30_000_000
BUFFER_DAYS = 14


def round_half_up(value: Decimal, unit: int = 1) -> int:
    return int((Decimal(value) / unit).quantize(Decimal(1), rounding=ROUND_HALF_UP)) * unit


def ceil_to(value: Decimal | int, unit: int = 1) -> int:
    return int((Decimal(value) / unit).quantize(Decimal(1), rounding=ROUND_CEILING)) * unit


@dataclass(frozen=True)
class Week:
    index: int
    start: date
    end: date
    inflow: int
    outflow: int


@dataclass(frozen=True)
class CashItem:
    """Một khoản thu hoặc chi có ngày cụ thể trong lịch do RM nhập."""
    ref: str
    on: date
    direction: str  # "in" | "out"
    amount: int
    kind: str = ""
    counterparty: str = ""


@dataclass(frozen=True)
class Episode:
    start_week: int
    end_week: int
    trough: int
    trough_week: int
    recovery_week: int | None  # None = ngoài kỳ quan sát


@dataclass(frozen=True)
class Position:
    opening: int
    balances: tuple[int, ...]
    min_balance: int
    trough_week: int
    first_negative_week: int | None
    first_below_buffer_week: int | None
    episodes: tuple[Episode, ...]
    deficit: int
    buffer: int
    need: int

    @property
    def recovers(self) -> bool:
        return all(e.recovery_week is not None for e in self.episodes)


def week_start(as_of: date, index: int) -> date:
    return as_of + timedelta(days=7 * (index - 1))


def week_of(as_of: date, day: date) -> int:
    """Tuần chứa ngày; tuần 1 bắt đầu đúng ngày chốt. Có thể < 1 hoặc > 26."""
    return (day - as_of).days // 7 + 1


def weeks_from_items(as_of: date, items: Iterable[CashItem], horizon: int = HORIZON_WEEKS) -> list[Week]:
    inflow, outflow = [0] * horizon, [0] * horizon
    for it in items:
        w = week_of(as_of, it.on)
        if 1 <= w <= horizon:
            (inflow if it.direction == "in" else outflow)[w - 1] += it.amount
    return [Week(i + 1, week_start(as_of, i + 1), week_start(as_of, i + 1) + timedelta(days=6), inflow[i], outflow[i])
            for i in range(horizon)]


def run_balances(opening: int, weeks: Sequence[Week]) -> list[int]:
    out, b = [], opening
    for w in weeks:
        b += w.inflow - w.outflow
        out.append(b)
    return out


def safety_buffer(monthly_opex: int) -> int:
    raw = Decimal(monthly_opex) * BUFFER_DAYS / 30
    return round_half_up(max(Decimal(BUFFER_FLOOR), raw), 1000)


def analyze(opening: int, balances: Sequence[int], buffer: int) -> Position:
    if not balances:
        raise ValueError("Không có tuần dự báo nào")
    low = min(balances)
    trough = balances.index(low) + 1
    episodes: list[Episode] = []
    start = None
    for i, b in enumerate(list(balances) + [None], start=1):
        negative = b is not None and b < 0
        if negative and start is None:
            start = i
        elif not negative and start is not None:
            span = balances[start - 1:i - 1]
            m = min(span)
            episodes.append(Episode(start, i - 1, m, start + list(span).index(m), i if b is not None else None))
            start = None
    return Position(
        opening=opening,
        balances=tuple(balances),
        min_balance=low,
        trough_week=trough,
        first_negative_week=next((i for i, b in enumerate(balances, 1) if b < 0), None),
        first_below_buffer_week=next((i for i, b in enumerate(balances, 1) if b < buffer), None),
        episodes=tuple(episodes),
        deficit=max(0, -low),
        buffer=buffer,
        need=ceil_to(max(0, buffer - low), 1_000_000),
    )


def intraweek_warnings(as_of: date, opening: int, items: Iterable[CashItem], horizon: int = HORIZON_WEEKS) -> list[dict]:
    """Tuần kết thúc dương nhưng có ngày bị âm. Trong cùng ngày, chi được tính trước thu (thận trọng)."""
    inside = [i for i in items if 1 <= week_of(as_of, i.on) <= horizon]
    inside.sort(key=lambda i: (i.on, 0 if i.direction == "out" else 1))
    balance, low = opening, {}
    closing = dict(enumerate(run_balances(opening, weeks_from_items(as_of, inside, horizon)), 1))
    for it in inside:
        balance += it.amount if it.direction == "in" else -it.amount
        w = week_of(as_of, it.on)
        if balance < 0 and balance < low.get(w, (0, None, None))[0]:
            low[w] = (balance, it.on, it.ref)
    return [{"week": w, "date": d, "balance": b, "item_ref": ref, "closing": closing[w]}
            for w, (b, d, ref) in sorted(low.items()) if closing[w] >= 0]
