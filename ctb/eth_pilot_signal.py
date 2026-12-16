"""Causal entry gate for the ETHUSD demo pilot. No broker client, no orders.

The gate turns an armed intent (a confirmed pivot level and its risk) into a
single, timestamped submission decision. It is deliberately separate from the
retrospective replay: it only accepts quotes that arrive *after* the arming
tick, it re-checks the level and the spread at the moment of submission, and it
refuses a confirmation that has gone stale. Nothing here sends an order; the
caller owns the broker boundary and must journal a ``ready`` decision before
submitting.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite

POSITION_HOLD_MS = 15 * 60_000
BACKUP_TP_R = 10.0
ENTRY_END_MS = int(datetime(2026, 12, 20, 23, 59, tzinfo=timezone.utc).timestamp() * 1000)


@dataclass(frozen=True)
class Intent:
    ref: str
    armed_ms: int
    side: int          # +1 long, -1 short
    level: float
    risk: float        # 1R in price units
    volume: float      # broker lots, already sized by the caller


@dataclass(frozen=True)
class Quote:
    ms: int
    bid: float
    ask: float


@dataclass(frozen=True)
class Decision:
    kind: str
    intent: Intent | None = None
    confirmed_at_ms: int | None = None


class EntryGate:
    #: The level is watched for this long after arming; a slower move is not a signal.
    ARM_MS = 3_600_000
    #: From the first entry-side crossing, both sides must confirm within this window.
    CONFIRM_MS = 60_000
    #: A confirmation is submitted only after this delay, never on the confirmation tick.
    LATENCY_MS = 500
    #: A confirmation older than this is stale: a fresh quote must not revive it.
    SIGNAL_STALE_MS = 2_000
    #: A quote older than this is not a live tick and cannot drive a submission.
    QUOTE_STALE_MS = 1_000
    #: A hole longer than this invalidates every armed intent instead of bridging it.
    GAP_MS = 30_000
    #: Widest admissible spread, as a fraction of the intent's risk (1R).
    SPREAD_R = 0.10

    def __init__(self, watermark_ms: int):
        if type(watermark_ms) is not int:
            raise ValueError("watermark must be an integer UTC millisecond")
        self.watermark = watermark_ms
        self.armed: dict[str, Intent] = {}
        self.confirmed: dict[str, int] = {}
        self.first_cross: dict[str, int] = {}

    # -- arming ---------------------------------------------------------
    def arm(self, intent: Intent) -> bool:
        """Arm one intent. Returns False (never raises) for a replay or a duplicate ref."""
        self._check(intent)
        if intent.armed_ms < self.watermark:
            return False                       # a signal from before the last quote is a replay
        if intent.ref in self.armed:
            return False
        self.armed[intent.ref] = intent
        return True

    @staticmethod
    def _check(intent: Intent) -> None:
        if not isinstance(intent.ref, str) or not intent.ref:
            raise ValueError("ref must be a non-empty string")
        if type(intent.armed_ms) is not int:
            raise ValueError("armed_ms must be an integer")
        if intent.side not in (1, -1):
            raise ValueError("side must be +1 or -1")
        for name, value in (("level", intent.level), ("risk", intent.risk), ("volume", intent.volume)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")

    # -- quote processing ----------------------------------------------
    def on_quote(self, quote: Quote, now_ms: int) -> list[Decision]:
        """Advance the gate with one received quote; return the decisions it closes."""
        if not self._valid(quote):
            self._advance(quote.ms)
            return [Decision("invalid_quote")]
        if now_ms - quote.ms > self.QUOTE_STALE_MS:
            self._advance(quote.ms)
            self._forget_all()
            return [Decision("quote_stale")]
        if quote.ms - self.watermark > self.GAP_MS:
            self._advance(quote.ms)
            self._forget_all()
            return [Decision("quote_gap")]
        self._advance(quote.ms)
        out: list[Decision] = []
        for ref, intent in list(self.armed.items()):
            if quote.ms <= intent.armed_ms:
                continue                        # only ticks strictly after arming may confirm
            if quote.ms - intent.armed_ms > self.ARM_MS:
                out.append(self._drop(ref, Decision("expired", intent)))
                continue
            if ref not in self.confirmed:
                first = self.first_cross.get(ref)
                if first is not None and quote.ms - first > self.CONFIRM_MS:
                    out.append(self._drop(ref, Decision("not_confirmed", intent)))
                elif self._both_crossed(intent, quote) and self._spread_ok(intent, quote):
                    self.confirmed[ref] = quote.ms
                    self.first_cross.pop(ref, None)
                elif self._entry_crossed(intent, quote):
                    self.first_cross.setdefault(ref, quote.ms)
                continue
            age = quote.ms - self.confirmed[ref]
            if age > self.SIGNAL_STALE_MS:
                out.append(self._drop(ref, Decision("confirmation_stale", intent)))
            elif age >= self.LATENCY_MS:
                if self._both_crossed(intent, quote) and self._spread_ok(intent, quote):
                    out.append(self._drop(ref, Decision("ready", intent, self.confirmed[ref])))
                else:
                    out.append(self._drop(ref, Decision("requote_rejected", intent)))
        return out

    # -- helpers --------------------------------------------------------
    @staticmethod
    def _valid(quote: Quote) -> bool:
        return (type(quote.ms) is int
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) and isfinite(v)
                        for v in (quote.bid, quote.ask))
                and 0 < quote.bid <= quote.ask)

    def _advance(self, ms: int) -> None:
        if ms > self.watermark:
            self.watermark = ms

    def _forget_all(self) -> None:
        self.armed.clear()
        self.confirmed.clear()
        self.first_cross.clear()

    def _drop(self, ref: str, decision: Decision) -> Decision:
        self.armed.pop(ref, None)
        self.confirmed.pop(ref, None)
        self.first_cross.pop(ref, None)
        return decision

    @staticmethod
    def _entry_crossed(intent: Intent, quote: Quote) -> bool:
        return quote.ask >= intent.level if intent.side == 1 else quote.bid <= intent.level

    @staticmethod
    def _both_crossed(intent: Intent, quote: Quote) -> bool:
        if intent.side == 1:
            return quote.bid > intent.level and quote.ask > intent.level
        return quote.bid < intent.level and quote.ask < intent.level

    @staticmethod
    def _spread_ok(intent: Intent, quote: Quote) -> bool:
        return quote.ask - quote.bid <= EntryGate.SPREAD_R * intent.risk + 1e-10
