"""Bounded opt-in historical research on distinct completed UTC windows."""
from __future__ import annotations

from hashlib import sha256

from ..backtest.history import canonical
from .research import AutomaticScheduleBlocked, Protocol

DAY = 86400


def schedule_completed_window(journal, market, symbols, minutes, interval_days, *, now, budget=12):
    if not 7 <= interval_days <= 60 or interval_days * 1440 // minutes > 20_000:
        raise ValueError("Unsupported XASSET automatic cadence")
    width = interval_days * DAY
    stop = now // width * width
    begin = stop - width
    if begin < 0:
        return {"status": "INSUFFICIENT_COVERAGE"}
    protocol = Protocol(market, minutes, begin, stop, tuple(symbols), budget=budget)
    key = "auto-" + sha256(canonical([market, minutes, begin, stop])).hexdigest()[:32]
    status = {"start": begin, "stop": stop}
    try:
        run = journal.start(key, protocol, automatic=True)
    except PermissionError:
        return {**status, "status": "RESERVED_HOLDOUT"}
    except AutomaticScheduleBlocked as exc:
        return {**status, "status": str(exc)}
    state = journal.run(run)["status"]
    return {**status, "status": "SCHEDULED" if state == "RUNNING" else state, "id": run}
