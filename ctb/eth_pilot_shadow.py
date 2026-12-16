"""ETH V1 range signal and paired simulator. No broker client or write path."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, sqrt

from .eth_pilot_signal import BACKUP_TP_R, POSITION_HOLD_MS, EntryGate, Intent, Quote

SLOT_MS = 15 * 60_000
ARM_WINDOW_MS = 10_000
EXIT_TOLERANCE_MS = 5_000


def session_utc(ms: int) -> str:
    hour = ms // 3_600_000 % 24
    return "00–08" if hour < 8 else "08–13" if hour < 13 else "13–21" if hour < 21 else "21–24"


class EthRangePlanner:
    """ETH-only breakout: use closed bid M1 bars, not Gold pivot geometry."""

    def __init__(self, start_ms: int = 0):
        self.last_slot = start_ms - 1

    def live_intents(self, rows, quote: Quote) -> list[Intent]:
        slot = quote.ms - quote.ms % SLOT_MS
        if slot <= self.last_slot or quote.ms - slot > ARM_WINDOW_MS:
            return []
        self.last_slot = slot
        end = slot // 1000
        bars = [rows.get(t) for t in range(end - 61 * 60, end, 60)]
        if any(b is None or b[6] <= 0 or not all(isfinite(x) and x > 0 for x in b[2:5])
               or not b[3] <= b[4] <= b[2] for b in bars):
            return []
        squared_moves = sum((b[4] - a[4]) ** 2 for a, b in zip(bars, bars[1:]))
        risk = sqrt(squared_moves / 60 * 15) / 100
        if not isfinite(risk) or risk <= 0:
            return []
        upper = max(b[2] for b in bars[1:]) / 100 + 0.1 * risk
        lower = min(b[3] for b in bars[1:]) / 100 - 0.1 * risk
        # Unit placeholder for EntryGate validation, never interpreted as a lot.
        return [Intent(f"eth-range-v1:{slot}:{side}", quote.ms, side, level, risk, 1.0)
                for side, level, eligible in ((1, upper, quote.ask < upper), (-1, lower, 0 < lower < quote.bid))
                if eligible]


@dataclass(frozen=True)
class ShadowPosition:
    intent: Intent
    entered_ms: int
    price: float


class EthShadowBook:
    """One independent virtual position with the V1 entry gate."""

    def __init__(self, arm: str, *, fee_bp: int = 1):
        if fee_bp not in (1, 2):
            raise ValueError("ETH shadow fees must be 1 or 2 bp")
        self.arm, self.fee_bp = arm, fee_bp
        self.gate: EntryGate | None = None
        self.position: ShadowPosition | None = None

    def on_quote(self, quote: Quote, now_ms: int, intents: list[Intent]) -> list[dict]:
        if (not EntryGate._valid(quote) or not 0 <= now_ms - quote.ms <= EntryGate.QUOTE_STALE_MS
                or self.gate is not None and quote.ms <= self.gate.watermark):
            return []
        if self.gate is None:
            self.gate = EntryGate(quote.ms)
        gate = self.gate
        events: list[dict] = []

        def emit(kind, intent, **extra):
            events.append({"arm": self.arm, "kind": kind, "ms": quote.ms, "ref": intent.ref,
                           "session": session_utc(intent.armed_ms), "side": intent.side, **extra})

        if quote.ms - gate.watermark > gate.GAP_MS:
            for intent in gate.armed.values():
                emit("unmeasured_signal", intent)
            gate.on_quote(quote, now_ms)
            if self.position is not None:
                emit("unmeasured_exit", self.position.intent)
                self.position = None
            return events

        was_open = self.position is not None
        if self.position is not None:
            pos = self.position
            i = pos.intent
            price = quote.bid if i.side == 1 else quote.ask
            leg = i.side * (price - i.level)
            age = quote.ms - pos.entered_ms
            if age > POSITION_HOLD_MS + EXIT_TOLERANCE_MS:
                emit("unmeasured_exit", i)
                self.position = None
            else:
                kind = ("stop" if leg <= -i.risk else "backup_tp" if leg >= BACKUP_TP_R * i.risk
                        else "time_exit" if age >= POSITION_HOLD_MS else None)
                if kind:
                    cost = (pos.price + price) * self.fee_bp / 20_000
                    emit(kind, i, price=price, net_r=(i.side * (price - pos.price) - cost) / i.risk)
                    self.position = None

        for i in intents:
            if i.armed_ms == quote.ms and gate.arm(i):
                emit("armed", i, level=i.level, risk=i.risk)
        for decision in gate.on_quote(quote, now_ms):
            i = decision.intent
            if i is None:
                continue
            if decision.kind != "ready":
                emit(decision.kind, i)
                continue
            if was_open or self.position is not None:
                emit("busy", i)
            elif now_ms - decision.confirmed_at_ms > gate.SIGNAL_STALE_MS:
                emit("stale_dropped", i)
            else:
                price = quote.ask if i.side == 1 else quote.bid
                self.position = ShadowPosition(i, quote.ms, price)
                emit("entry", i, price=price, spread=quote.ask - quote.bid,
                     confirmed_at_ms=decision.confirmed_at_ms)
        return events


class EthV1Shadow:
    """Pair candidate and reference on the same live or historical quotes."""

    def __init__(self, start_ms: int = 0, *, fee_bp: int = 1):
        self.planner = EthRangePlanner(start_ms)
        self.range = EthShadowBook("range", fee_bp=fee_bp)
        self.pivot = EthShadowBook("pivot", fee_bp=fee_bp)

    def on_quote(self, rows, quote: Quote, now_ms: int, pivot: list[Intent], *, gap: bool = False) -> list[dict]:
        if gap:
            # A resume tick cannot create an entry opportunity in the interrupted slot.
            self.planner.last_slot = quote.ms - quote.ms % SLOT_MS
        candidate = [] if gap else self.planner.live_intents(rows, quote)
        return self.range.on_quote(quote, now_ms, candidate) + self.pivot.on_quote(quote, now_ms, pivot)
