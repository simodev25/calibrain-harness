"""Export calendar checks already observed by Calibrain, not revised calendars."""
from __future__ import annotations

import json
import math
import sqlite3
from contextlib import closing
from itertools import groupby
from pathlib import Path

from ..market.economic_calendar import CONTEXT_VERSION, MAX_AGE_S, SOURCE, WINDOW_S, _event_window
from .history import Period

MAX_CARRY_S = 15 * 60


def _number(x):
    return type(x) in (float, int) and math.isfinite(x)


def _when(ts, check):
    fetched, age = check.get("fetched_at"), check.get("age_s")
    if _number(fetched) and _number(age) and age >= 0:
        ts = max(ts, fetched + age)
    return math.ceil(ts * 1000)


def _decode(raw):
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _expiry(check, published, symbol):
    if (check.get("symbol") != symbol or check.get("source") != SOURCE
            or check.get("context_version") != CONTEXT_VERSION or check.get("status") != "healthy"
            or check.get("available") is not True or type(check.get("blocked")) is not bool):
        return None
    fields = [check.get(k) for k in ("fetched_at", "age_s", "coverage_start", "coverage_end")]
    if not all(_number(v) for v in fields):
        return None
    fetched, age, first, last = fields
    at = published / 1000
    if age < 0 or fetched > at or first + WINDOW_S > at or last - WINDOW_S <= at:
        return None
    limit = min(fetched + MAX_AGE_S, last - WINDOW_S, at + MAX_CARRY_S)
    events, active = check.get("events"), check.get("active_events")
    if not isinstance(events, list) or not isinstance(active, list) or bool(active) != check["blocked"]:
        return None
    if check["blocked"]:
        resume = check.get("resume_after")
        if not _number(resume):
            return None
        limit = min(limit, resume)
    try:
        for event in events:
            if not isinstance(event, dict) or not isinstance(event.get("title"), str) or not _number(event.get("time")):
                return None
            start, end = _event_window(event)
            if start <= at <= end and not check["blocked"]:
                return None
            if at < start:
                limit = min(limit, start)
    except (OverflowError, OSError, ValueError):
        return None
    return math.floor(limit * 1000)


def export_calendar(db_path: str | Path, *, market_id: str, symbol: str, period: Period) -> list[dict]:
    if not market_id.startswith("mt5:") or not symbol or len(symbol) > 80:
        raise ValueError("Select an exact MT5 market identifier and symbol")
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        rows = conn.execute("""
            SELECT ts, CASE WHEN json_valid(state_json)
                            THEN json_extract(state_json, '$.economic_calendar') END,
                       CASE WHEN json_valid(decision_json)
                            THEN json_extract(decision_json, '$.meta.calendar_risk') END
            FROM decisions
            WHERE market_id = ? AND symbol = ? AND probe IS NULL AND ts < ?
            ORDER BY ts
        """, (market_id, symbol, period.end_ms / 1000))
        observations = []
        earliest = period.start_ms - MAX_CARRY_S * 1000
        for ts, state, final in rows:
            if not _number(ts):
                continue
            raw_checks = [raw for raw in (state, final) if raw is not None] or [None]
            for raw in raw_checks:
                check = _decode(raw)
                at = _when(ts, check)
                if earliest <= at < period.end_ms:
                    observations.append((at, check))
    ordered = []
    for at, group in groupby(sorted(observations, key=lambda x: x[0]), key=lambda x: x[0]):
        checks = [check for _, check in group]
        ends = [_expiry(check, at, symbol) for check in checks]
        states = {check.get("blocked") is True for check in checks}
        # A conflicting or invalid check cuts off a prior observation, but
        # does not create a new covered interval.
        covered = len(states) == 1 and all(end is not None for end in ends)
        ordered.append((at, min(ends) if covered else at, True in states))
    archive = []
    for i, (at, expiry, blocked) in enumerate(ordered):
        next_check = ordered[i + 1][0] if i + 1 < len(ordered) else period.end_ms
        start, end = max(at, period.start_ms), min(expiry, next_check, period.end_ms)
        if start < end:
            archive.append({"symbol": symbol, "market_id": market_id, "start_ms": start, "end_ms": end, "published_ms": at,
                            "blocked": blocked, "source": f"{SOURCE} (recorded local check)"})
    return archive
