"""Explore ETH V1 candidate vs reference using archived ticks; never connects to MT5."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from ctb.eth_pilot_planner import PilotPlanner
from ctb.eth_pilot_shadow import EthV1Shadow, session_utc
from ctb.eth_pilot_signal import EntryGate, Quote
from .clone_tick_verdict import _m1_rows, _tape, cached_days


MODEL, SYMBOL = "scraper-eth", "ETHUSD"
DAY_S = 86_400


def summarize(events) -> dict:
    report: dict = {}
    for event in events:
        arm = report.setdefault(event["arm"], {})
        for session in ("all", event["session"]):
            part = arm.setdefault(session, {"counts": Counter(), "closed": 0, "net_r": None})
            part["counts"][event["kind"]] += 1
            if "net_r" in event:
                part["closed"] += 1
                part["net_r"] = (part["net_r"] or 0) + event["net_r"]
    return report


def replay(cache: Path, first: date, last: date, *, entry_diagnostic=False) -> dict:
    if first > last:
        raise ValueError("Invalid date range")
    days = [d for d in cached_days(cache) if first <= d <= last]
    if not days:
        raise ValueError("No matching ETH tick archives")
    start = int(datetime.combine(first, time(), timezone.utc).timestamp())
    end = int(datetime.combine(last + timedelta(days=1), time(), timezone.utc).timestamp())
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    rows = _m1_rows(SYMBOL, cache, start * 1000, end * 1000, clock)
    keys = sorted(rows)
    i = bisect_right(keys, start - 60)
    closed = {t: rows[t] for t in keys[:i]}
    factor = clone.base.scale_factor(closed, SYMBOL)
    proxy = PilotPlanner(model=MODEL, symbol=SYMBOL, params=clone.PARAMS[MODEL],
                         session_time=clock.session_second, factor=factor, start_s=start)
    books = {fee: EthV1Shadow(start * 1000, fee_bp=fee) for fee in (1, 2)}
    events: dict[int, list[dict]] = {fee: [] for fee in books}
    audit = None
    if entry_diagnostic:
        from .eth_v1_entry_diagnostic import EntryDiagnostic
        audit = EntryDiagnostic()
    ticks: list[tuple[int, int, int]] = []
    seen = 0
    last_ms = start * 1000 - 1
    oldest = 0
    for day in days:
        for ms, bid, ask in _tape(cache, day) or ():
            # First archived quote per UTC second; this approximates rather than
            # reproduces RPC sampling and excludes queue time / native fill effects.
            if not start * 1000 < ms < end * 1000 or ms // 1000 <= last_ms // 1000:
                continue
            seen += 1
            second = ms // 1000
            while i < len(keys) and keys[i] + 60 <= second:
                closed[keys[i]] = rows[keys[i]]
                i += 1
            while oldest < i and keys[oldest] < second - 45 * DAY_S:
                del closed[keys[oldest]]
                oldest += 1
            gap = ms - last_ms > EntryGate.GAP_MS
            last_ms = ms
            if gap:
                ticks.clear()
            ticks.append((ms, round(bid * 100), round(ask * 100)))
            if len(ticks) > 20_000:
                ticks = [tick for tick in ticks if tick[0] >= ms - 7_200_000]
            q = Quote(ms, bid, ask)
            pivots = [] if gap else proxy.live_intents(closed, ticks, q)
            for fee, book in books.items():
                batch = book.on_quote(closed, q, ms, pivots, gap=gap)
                events[fee].extend(batch)
                if fee == 1 and audit is not None:
                    audit.observe(q, batch)
    for fee, book in books.items():
        for arm in (book.range, book.pivot):
            if arm.position:
                events[fee].append({"arm": arm.arm, "kind": "open_at_end",
                                    "session": session_utc(arm.position.intent.armed_ms)})
            if arm.gate:
                events[fee].extend({"arm": arm.arm, "kind": "signal_at_end",
                                    "session": session_utc(i.armed_ms)} for i in arm.gate.armed.values())
    report = {"days_cached": [str(d) for d in days], "sampled_quotes": seen,
              "by_cost_bp": {fee: summarize(values) for fee, values in events.items()}}
    if audit is not None:
        report["entry_diagnostic"] = audit.report()
    return report


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first", type=date.fromisoformat)
    cli.add_argument("last", type=date.fromisoformat)
    cli.add_argument("--cache", type=Path, default=Path("data/tick-cache/ETHUSD"))
    cli.add_argument("--entry-diagnostic", action="store_true")
    args = cli.parse_args()
    result = replay(args.cache, args.first, args.last, entry_diagnostic=args.entry_diagnostic)
    print(json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False))


if __name__ == "__main__":
    main()
