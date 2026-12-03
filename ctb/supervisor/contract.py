"""The model describes a recommendation; only local code can validate it."""
from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import math
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .context import Dossier

ACTIONS = ("hold", "adjust", "close", "abstain")
PROPOSAL_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["action", "sl", "tp", "reason", "evidence_ids"],
    "properties": {
        "action": {"type": "string", "enum": list(ACTIONS)},
        "sl": {"type": ["number", "null"]}, "tp": {"type": ["number", "null"]},
        "reason": {"type": "string"},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
    },
}


def number(value: object) -> bool:
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def positive(value: object) -> bool:
    return number(value) and value > 0


def minutes_remaining(deadline: float | None, as_of: float) -> int | None:
    """Clock for both live and archived views. A partial remaining minute rounds up."""
    return max(0, math.ceil((deadline - as_of) / 60)) if positive(deadline) and number(as_of) else None


# The server owns the countdown. Reject explicit countdowns in English model prose,
# without rejecting ordinary evidence such as '5 minute bars' or '25 minutes ago'.
_DURATION = r"\d+(?:[.,]\d+)?\s*(?:hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s|days?|d)\b"
_COUNTDOWN = re.compile(
    rf"{_DURATION}\s+(?:left|remaining|to go|(?:until|before|to) (?:the )?(?:deadline|time[- ]stop|expiry|exit))\b"
    rf"|\b(?:time remaining|remaining time|deadline in|expires in|time[- ]stop in)\s*(?:is|:)?\s*{_DURATION}", re.I)


@dataclass(frozen=True)
class PositionSnapshot:
    market_id: str
    trade_id: int
    ticket: int
    symbol: str
    side: str
    qty: float
    opened_ts: float
    deadline_ts: float
    entry: float
    sl: float | None
    tp: float | None
    bid: float
    ask: float
    quote_ts: float
    tick_size: float | None
    point: float | None
    stops_level: float | None
    freeze_level: float | None
    upnl: float | None
    currency: str | None
    risk_amount: float | None = None
    initial_sl: float | None = None
    initial_tp: float | None = None
    broker_revision: int | None = None

    def fingerprint(self) -> tuple:
        return (self.market_id, self.trade_id, self.ticket, self.symbol, self.side, self.qty,
                self.opened_ts, self.deadline_ts, self.entry, self.sl, self.tp, self.broker_revision)

    def fresh(self, now: float) -> bool:
        return (self.side in ("long", "short") and positive(self.bid) and positive(self.ask)
                and self.bid <= self.ask and positive(self.quote_ts) and 0 <= now-self.quote_ts <= 30
                and positive(self.deadline_ts) and now < self.deadline_ts)


@dataclass(frozen=True)
class Proposal:
    action: str
    sl: float | None
    tp: float | None
    reason: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class Verdict:
    status: str
    reason: str
    proposal: Proposal | None = None
    expires_at: float | None = None


def parse_proposal(raw: object) -> Proposal:
    if not isinstance(raw, dict) or raw.keys() != PROPOSAL_SCHEMA["properties"].keys():
        raise ValueError("unexpected_proposal_fields")
    action, sl, tp, reason, refs = (raw[k] for k in PROPOSAL_SCHEMA["required"])
    if action not in ACTIONS or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 400:
        raise ValueError("invalid_proposal")
    if any(v is not None and not positive(v) for v in (sl, tp)):
        raise ValueError("invalid_price")
    if (action == "adjust") != (sl is not None or tp is not None):
        raise ValueError("inconsistent_proposal_levels")
    if (not isinstance(refs, list) or len(refs) > 5
            or any(not isinstance(v, str) or not 1 <= len(v) <= 64 for v in refs)
            or len(set(refs)) != len(refs)):
        raise ValueError("invalid_evidence_ids")
    return Proposal(action, sl, tp, reason.strip(), tuple(refs))


def _dec(value: float) -> Decimal:
    return Decimal(str(value))


def validate_proposal(p: Proposal, dossier: Dossier, live: PositionSnapshot, *, now: float,
                      previously_used_extension_ids: frozenset[str] = frozenset()) -> Verdict:
    expires = min(dossier.captured_at+120, dossier.snapshot.deadline_ts)
    if (not dossier.captured_at <= now < expires or not live.fresh(now)
            or live.fingerprint() != dossier.snapshot.fingerprint()):
        return Verdict("stale", "snapshot_changed_or_expired", expires_at=expires)
    if _COUNTDOWN.search(p.reason):
        return Verdict("invalid", "use_server_countdown", expires_at=expires)
    evidence = {v.id: v for v in dossier.evidence}
    if not set(p.evidence_ids) <= evidence.keys():
        return Verdict("invalid", "unknown_evidence", expires_at=expires)
    if p.action == "abstain":
        return Verdict("abstain", p.reason, p, expires)
    if p.action != "adjust":
        return Verdict("accepted", p.reason, p, expires)
    if (not all(positive(v) for v in (live.sl, live.tp, live.tick_size, live.point))
            or not all(number(v) and v >= 0 for v in (live.stops_level, live.freeze_level))):
        return Verdict("invalid", "missing_protection_or_broker_metadata", expires_at=expires)
    long = live.side == "long"
    sign = 1 if long else -1
    grid = _dec(live.tick_size)
    rounding = ROUND_CEILING if long else ROUND_FLOOR
    def on_grid(price: float) -> Decimal:
        return (_dec(price)/grid).to_integral_value(rounding=rounding)*grid
    # SL locks more; TP rounds toward the executable quote, not farther away.
    sl = on_grid(p.sl) if p.sl is not None else _dec(live.sl)
    tp = ((_dec(p.tp)/grid).to_integral_value(rounding=ROUND_FLOOR if long else ROUND_CEILING)*grid
          if p.tp is not None else _dec(live.tp))
    old_sl, old_tp = _dec(live.sl), _dec(live.tp)
    quote = _dec(live.bid if long else live.ask)
    distance = _dec(max(live.stops_level, live.freeze_level))*_dec(live.point)
    if sl <= 0 or tp <= 0 or (sl-old_sl)*sign < 0 or (sl, tp) == (old_sl, old_tp):
        return Verdict("invalid", "stop_widened_or_unchanged", expires_at=expires)
    sl_gap, tp_gap = (quote-sl)*sign, (tp-quote)*sign
    if (sl_gap <= 0 or tp_gap <= 0 or (p.sl is not None and sl_gap < distance)
            or (p.tp is not None and tp_gap < distance)):
        return Verdict("invalid", "broker_distance_or_quote_side", expires_at=expires)
    if (tp-old_tp)*sign > 0 and not any(
            ref not in previously_used_extension_ids and evidence[ref].at > live.opened_ts
            and evidence[ref].kind != "entry_decision" for ref in p.evidence_ids):
        return Verdict("invalid", "tp_extension_needs_new_evidence", expires_at=expires)
    normalized = replace(p, sl=float(sl) if sl != old_sl else None, tp=float(tp) if tp != old_tp else None)
    return Verdict("accepted", p.reason, normalized, expires)
