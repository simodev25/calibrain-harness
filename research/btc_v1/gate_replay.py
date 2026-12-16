"""BTC V1 research — what does the V1 confirmation gate do to the BTC clone edge?

Mirrors `eth_v1_shadow_replay.replay` for BTCUSD: the clone's own `place_stop`
intents are fed through the same V1 `EntryGate` (double bid/ask confirmation,
spread <= 10% of R, signal <= 2 s, quote <= 1 s) that the live ETH pilot uses.
Read-only, no orders.

Run:  .venv/bin/python -B -m research.btc_v1.gate_replay [--first D --last D] [--fee 1]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from bisect import bisect_right
from collections import Counter
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from ctb.eth_pilot_planner import PilotPlanner
from ctb.eth_pilot_shadow import EthShadowBook
from ctb.eth_pilot_signal import EntryGate, Quote
from research.ea_analysis.scraper_gold.clone_tick_verdict import _m1_rows, _tape, cached_days

MODEL, SYMBOL = "scraper-btc", "BTCUSD"
CACHE = Path("data/tick-cache/BTCUSD")
DAY_S = 86_400
OUT = Path("research/btc_v1/gate_replay.json")


def replay(first: dt.date, last: dt.date, *, fee_bp: int = 1) -> dict:
    days = [d for d in cached_days(CACHE) if first <= d <= last]
    if not days:
        raise ValueError("no matching BTC tick archives")
    start = int(dt.datetime.combine(first, dt.time(), dt.timezone.utc).timestamp())
    end = int(dt.datetime.combine(last + dt.timedelta(days=1), dt.time(), dt.timezone.utc).timestamp())
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    rows = _m1_rows(SYMBOL, CACHE, start * 1000, end * 1000, clock)
    keys = sorted(rows)
    i = bisect_right(keys, start - 60)
    closed = {t: rows[t] for t in keys[:i]}
    factor = clone.base.scale_factor(closed, SYMBOL)
    planner = PilotPlanner(model=MODEL, symbol=SYMBOL, params=clone.PARAMS[MODEL],
                           session_time=clock.session_second, factor=factor, start_s=start)
    book = EthShadowBook("pivot", fee_bp=fee_bp)
    events: list[dict] = []
    ticks: list[tuple[int, int, int]] = []
    seen = 0
    last_ms = start * 1000 - 1
    oldest = 0
    for day in days:
        for ms, bid, ask in _tape(CACHE, day) or ():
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
                ticks = [t for t in ticks if t[0] >= ms - 7_200_000]
            q = Quote(ms, bid, ask)
            pivots = [] if gap else planner.live_intents(closed, ticks, q)
            events.extend(book.on_quote(q, ms, pivots))
    counts = Counter(e["kind"] for e in events)
    closed_events = [e for e in events if "net_r" in e]
    net = sum(e["net_r"] for e in closed_events)
    return {"window": [str(first), str(last)], "days": len(days), "sampled_quotes": seen,
            "counts": dict(counts), "closed": len(closed_events),
            "net_r": round(net, 3),
            "mean_r": round(net / len(closed_events), 4) if closed_events else None,
            "win_pct": round(100 * sum(e["net_r"] > 0 for e in closed_events) / len(closed_events), 1)
                       if closed_events else None,
            "by_session": _sessions(closed_events)}


def _sessions(events: list[dict]) -> dict:
    groups: dict[str, list] = {}
    for e in events:
        groups.setdefault(e["session"], []).append(e["net_r"])
    return {k: {"closed": len(v), "net_r": round(sum(v), 2)} for k, v in sorted(groups.items())}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--first", type=dt.date.fromisoformat, default=dt.date(2026, 9, 1))
    cli.add_argument("--last", type=dt.date.fromisoformat, default=dt.date(2026, 12, 11))
    cli.add_argument("--fee", type=int, default=1, choices=(1, 2))
    args = cli.parse_args()
    result = replay(args.first, args.last, fee_bp=args.fee)
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
