"""Bounded, allowlisted and time-scoped position context for the model."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any

from .contract import PositionSnapshot, minutes_remaining, number, positive

EVENTS = {
    "execution_warning": {"quote_stale", "spread_high", "sync_error"},
    "calendar_risk": {"blocked", "clear", "unavailable"},
    "broker_fill": {"adjusted", "confirmed"},
}
ENTRY_REASONS = {"entry_signal", "strict", "exploration"}


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    kind: str
    at: float
    fields: dict[str, Any]


@dataclass(frozen=True)
class Dossier:
    version: int
    captured_at: float
    snapshot: PositionSnapshot
    evidence: tuple[EvidenceItem, ...]
    missing: tuple[str, ...]

    def model_payload(self) -> dict:
        p = self.snapshot
        position = {k: getattr(p, k) for k in ("symbol", "side", "qty", "opened_ts", "deadline_ts",
                    "entry", "sl", "tp", "initial_sl", "initial_tp", "bid", "ask", "quote_ts",
                    "upnl", "currency", "risk_amount", "tick_size", "point", "stops_level", "freeze_level")}
        position.update(minutes_remaining=minutes_remaining(p.deadline_ts, self.captured_at),
                        minutes_elapsed=max(0, int((self.captured_at-p.opened_ts)//60)),
                        spread=p.ask-p.bid, pnl_r=p.upnl/p.risk_amount
                        if number(p.upnl) and positive(p.risk_amount) else None)
        payload = {"version": self.version, "as_of": self.captured_at, "position": position,
                   "missing": list(self.missing), "evidence": [
                       {"id": x.id, "type": x.kind, "at": x.at, "data": x.fields} for x in self.evidence]}
        if len(json.dumps(payload, ensure_ascii=True, allow_nan=False).encode()) > 16*1024:
            raise ValueError("context_too_large")
        return payload


def build_dossier(snapshot: PositionSnapshot, *, now: float, decision, bars, events, headlines, calendar) -> Dossier:
    items, missing = [], []

    def add(kind, at, data, article_id=None):
        # Refreshes and equivalent log/snapshot facts share a single evidence ID.
        identity = [kind, at, data]
        if kind=='headline' and isinstance(article_id,str) and len(article_id)==32:
            identity=[kind,'article_version',article_id]
        if kind == "calendar":
            identity[1] = None
        elif kind == "calendar_risk":
            identity = (["calendar", None, {"blocked": data["code"] == "blocked"}]
                        if data["code"] in ("blocked", "clear") else [kind, None, data])
        fingerprint = json.dumps(identity, sort_keys=True, ensure_ascii=True, allow_nan=False)
        ident = hashlib.sha256(fingerprint.encode()).hexdigest()[:24]
        items.append(EvidenceItem(ident, kind, at, data))

    def recent(data, limit, earliest):
        eligible = [r for r in data if isinstance(r, dict) and number(r.get("at")) and earliest <= r["at"] <= now]
        return sorted(eligible, key=lambda r: r["at"])[-limit:]

    if (isinstance(decision, dict) and decision.get("trade_id") == snapshot.trade_id
            and decision.get("market_id") == snapshot.market_id and decision.get("side") == snapshot.side
            and number(decision.get("at")) and decision["at"] <= snapshot.opened_ts):
        fields = {k: decision[k] for k in ("bracket_ev_r", "p_target", "p_stop", "cost_bp")
                  if number(decision.get(k))}
        if decision.get("reason_code") in ENTRY_REASONS:
            fields["reason_code"] = decision["reason_code"]
        add("entry_decision", decision["at"], fields)
    else:
        missing.append("entry_decision")
    for row in recent(bars, 20, 0):
        data = {k: row[k] for k in ("open", "high", "low", "close") if positive(row.get(k))}
        if "close" in data:
            add("bar", row["at"], data)
    for row in recent(events, 10, snapshot.opened_ts):
        kind, code = row.get("kind"), row.get("code")
        if isinstance(kind, str) and isinstance(code, str) and code in EVENTS.get(kind, set()):
            add(kind, row["at"], {"code": code})
    for row in recent(headlines, 5, snapshot.opened_ts):
        title, source = row.get("title"), row.get("source")
        if isinstance(title, str) and title.strip():
            add("headline", row["at"], {"title": " ".join(title.split())[:160],
                                        "source": source[:40] if isinstance(source, str) else None},row.get('article_id'))
    if (isinstance(calendar, dict) and number(calendar.get("at")) and 0 < calendar["at"] <= now
            and type(calendar.get("blocked")) is bool):
        add("calendar", calendar["at"], {"blocked": calendar["blocked"]})
    for label, kinds in (("bars", {"bar"}), ("events", set(EVENTS)), ("headlines", {"headline"}), ("calendar", {"calendar"})):
        if not any(v.kind in kinds for v in items):
            missing.append(label)
    if not (isinstance(decision, dict) and any("cost_bp" in v.fields for v in items)):
        missing.append("costs")
    unique = {v.id: v for v in sorted(items, key=lambda v: v.at)}
    return Dossier(2, now, snapshot, tuple(sorted(unique.values(), key=lambda v: v.at)), tuple(missing))
