"""Replay executable entry quotes and conservative one-minute exits, in units of risk."""
from __future__ import annotations

import math
from bisect import bisect_left
from dataclasses import dataclass

from .history import Dataset, MINUTE


@dataclass(frozen=True)
class Signal:
    at_ms: int
    side: str
    sl_bp: float
    tp_bp: float
    horizon_min: int
    fee_bp: float = 0.0  # round-trip, excludes spread
    slip_bp: float = 0.0  # per market fill, excludes spread
    expires_ms: int = 30_000
    stop_slip_bp: float | None = None
    time_slip_bp: float | None = None

    def __post_init__(self):
        if (self.side not in ("long", "short", "flat") or self.at_ms % MINUTE or
                not all(math.isfinite(x) and 0 < x < 10_000 for x in (self.sl_bp, self.tp_bp)) or
                type(self.horizon_min) is not int or self.horizon_min < 1 or
                not 0 <= self.expires_ms < MINUTE or
                not all(math.isfinite(x) and 0 <= x < 10_000 for x in
                        (self.fee_bp, self.slip_bp, *(v for v in (self.stop_slip_bp, self.time_slip_bp) if v is not None)))):
            raise ValueError("Invalid execution signal")


@dataclass(frozen=True)
class Entry:
    status: str
    at_ms: int | None = None
    price: float | None = None
    midpoint: float | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ExitResult:
    status: str
    exit_ms: int | None = None
    price: float | None = None
    reason: str | None = None
    gross_r: float | None = None
    cost_r: float | None = None
    net_r: float | None = None
    ambiguous: bool = False


def _covered(dataset: Dataset, start: int, end: int) -> bool:
    intervals = dataset.tick_coverage
    i = bisect_left(intervals, (start + 1,)) - 1
    return i >= 0 and intervals[i][1] > end


def _ticks(dataset: Dataset, start: int, end: int):
    ticks = dataset.ticks
    i = bisect_left(ticks, (start,))
    while i < len(ticks) and ticks[i][0] <= end:
        yield ticks[i]
        i += 1


def simulate_entry(dataset: Dataset, signal: Signal, latency_ms: float) -> Entry:
    if signal.side == "flat":
        return Entry("no_trade", reason="flat")
    if not math.isfinite(latency_ms) or latency_ms < 0:
        return Entry("indeterminate", reason="unknown_latency")
    first, expires = signal.at_ms + math.ceil(latency_ms), signal.at_ms + signal.expires_ms
    if first > expires:
        return Entry("expired", reason="response_late")
    if not _covered(dataset, first, expires):
        return Entry("indeterminate", reason="missing_entry_ticks")
    for stamp, bid, ask in _ticks(dataset, first, expires):
        sign = 1 if signal.side == "long" else -1
        fill = (ask if sign == 1 else bid) * (1 + sign * signal.slip_bp / 10_000)
        return Entry("filled", stamp, fill, (bid + ask) / 2)
    return Entry("expired", reason="no_quote_before_expiry")


def _time_stop_open(entry_ms: int, signal: Signal) -> int:
    deadline = entry_ms + signal.horizon_min * MINUTE
    return (deadline + MINUTE - 1) // MINUTE * MINUTE


def occupancy_release_ms(dataset: Dataset, entry: Entry, signal: Signal) -> int | None:
    """When a possibly open trade can no longer occupy the simulation slot.

    Missing history still prevents attributing any price or P&L to the exit.
    If the entry itself is unknown, assume the latest possible fill.
    """
    latest_fill = entry.at_ms if entry.at_ms is not None else signal.at_ms + signal.expires_ms
    bars = dataset.bars.get("1", ())
    i = bisect_left(bars, _time_stop_open(latest_fill, signal), key=lambda bar: bar.start_ms)
    for j in range(i, len(bars)):
        if bars[j].spread_points is not None:
            return bars[j].start_ms
    return None


def simulate_exit(dataset: Dataset, entry: Entry, signal: Signal) -> ExitResult:
    if entry.status != "filled":
        return ExitResult(entry.status, reason=entry.reason)
    sign = 1 if signal.side == "long" else -1
    p = entry.price
    risk = p * signal.sl_bp / 10_000
    stop, target = p - sign * risk, p * (1 + sign * signal.tp_bp / 10_000)

    def hit(quote, level, target_side=False):
        return (quote - level) * sign >= 0 if target_side else (quote - level) * sign <= 0

    def close(at, quote, spread, reason, ambiguous=False):
        slip = {"target": 0, "stop": signal.stop_slip_bp, "time": signal.time_slip_bp}[reason]
        fill = quote * (1 - sign * (signal.slip_bp if slip is None else slip) / 10_000)
        midpoint = quote + sign * spread / 2
        gross = sign * (midpoint - entry.midpoint) / risk
        net = (sign * (fill - p) - p * signal.fee_bp / 10_000) / risk
        return ExitResult("closed", at, fill, reason, gross, gross - net, net, ambiguous)

    end = signal.at_ms + MINUTE
    if not _covered(dataset, entry.at_ms, end - 1):
        return ExitResult("indeterminate", reason="missing_entry_minute_ticks")
    for stamp, bid, ask in _ticks(dataset, entry.at_ms, end - 1):
        quote = bid if sign == 1 else ask
        if hit(quote, stop):
            return close(stamp, quote, ask - bid, "stop")
        if hit(quote, target, True):
            return close(stamp, target, ask - bid, "target")

    deadline = entry.at_ms + signal.horizon_min * MINUTE
    time_open = _time_stop_open(entry.at_ms, signal)
    bars = dataset.bars.get("1", ())
    i = bisect_left(bars, end, key=lambda candle: candle.start_ms)
    last_spread = None
    for start in range(end, time_open + 1, MINUTE):
        # A time-stop uses the executable quote at the next bar open, not that bar's close.
        if i >= len(bars) or bars[i].start_ms != start or bars[i].spread_points is None:
            return ExitResult("indeterminate", reason="missing_exit_candle_or_spread")
        bar = bars[i]
        i += 1
        last_spread = bar.spread_points * dataset.point
        shift = last_spread if sign < 0 else 0
        opening = bar.open + shift
        if start > deadline:
            return close(start, opening, last_spread, "time")
        if hit(opening, stop):
            return close(start, opening, last_spread, "stop")
        if hit(opening, target, True):
            return close(start, target, last_spread, "target")
        if start == deadline:
            return close(start, opening, last_spread, "time")
        adverse = (bar.low if sign == 1 else bar.high) + shift
        favorable = (bar.high if sign == 1 else bar.low) + shift
        stopped, won = hit(adverse, stop), hit(favorable, target, True)
        if stopped or won:
            if start < deadline < bar.end_ms:
                return ExitResult("indeterminate", reason="bracket_touch_near_time_stop")
            # The exact hit time is unknown; availability returns at the end of the bar.
            return close(bar.end_ms, stop if stopped else target, last_spread,
                         "stop" if stopped else "target", stopped and won)
    return ExitResult("indeterminate", reason="missing_deadline")
