"""BTC V1 research — what does a market entry through the V1 gate actually cost?

The clone enters with a STOP order and the archive cannot resolve its fill. A
market entry has an observable price, so this measures the one number that
decides whether the market-entry route is viable: the price penalty of waiting
for the gate's double confirmation and then buying at the ask (or selling at the
bid), against the SAME placements the clone makes.

It does not re-simulate exits. It measures the entry penalty, which is what the
budget (2.5 bp of price) has to absorb, plus the throughput the gate costs.

Run:  .venv/bin/python -B -m research.btc_v1.gate_entry_cost [--stride N] [--all]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from ctb.eth_pilot_signal import EntryGate, Intent, Quote
from research.ea_analysis.scraper_gold import engine as eng
from research.ea_analysis.scraper_gold.clone_tick_verdict import _m1_rows, _tape, cached_days

MODEL, SYMBOL = "scraper-btc", "BTCUSD"
CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/gate_entry_cost.json")
#: The archive has no reception time; the reviewer's nominal scenario is +250 ms.
RECEPTION_DELAY_MS = 250


def day_cost(day: dt.date) -> dict:
    empty = {"day": str(day), "placements": 0, "confirmed": 0, "penalty_bp": [], "delay_s": [],
             "severities": {}, "no_warmup": False}
    tape = _tape(CACHE, day)
    if not tape:
        return empty
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    start = int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()) * 1000
    end = start + 86_400_000
    rows = _m1_rows(SYMBOL, CACHE, start, end, clock)
    base = dict(clone.PARAMS[MODEL])
    try:
        factor = clone.base.scale_factor(rows, SYMBOL, before=start // 1000)
    except Exception:  # noqa: BLE001
        return {**empty, "no_warmup": True}
    trace, _ = eng.replay(
        clone.base.scaled_rows(rows, factor), start=start // 1000, end=end // 1000, details=True,
        observed_ticks=[(ms, round(b * 100 * factor), round(a * 100 * factor)) for ms, b, a in tape],
        offsets=base["offsets"], trailing=base["trailing"], c_spread=base["c_spread"], d_spread=base["d_spread"],
        b_spread=base["b_spread"], c_sell_age=base["c_sell_age"], a_age=base["a_age"], d_age=base["d_age"],
        a_max_pending=base["a_max_pending"], a_occupancy=base["a_occupancy"], margin_phase=base["margin_phase"],
        weekend_block=base.get("weekend_block", True), swap_long=base["swap_long"], swap_short=base["swap_short"],
        swap_weekday=base["swap_weekday"], vol_min=base.get("vol_min"), session_time=clock.session_second)
    scale = 100 * factor
    placements = defaultdict(list)      # second -> [Intent]
    engine_fills = {}                    # ref -> (second, price)
    for e in trace:
        if e[1] == "place_stop":
            ref, price, side, sl = e[2], e[3], e[6], e[7]
            risk = abs(price - sl)
            if not risk:
                continue
            intent = Intent(ref=str(ref), armed_ms=int(e[0]) * 1000,
                            side=1 if side == "buy" else -1,
                            level=price / scale, risk=risk / scale, volume=1.0)
            placements[int(e[0])].append(intent)
        elif e[1] == "deal_in":
            engine_fills[str(e[2])] = (int(e[0]), e[3] / scale)

    ticks_by_sec = defaultdict(list)
    for ms, bid, ask in tape:
        ticks_by_sec[ms // 1000].append((ms, bid, ask))

    gate = EntryGate(start // 1000 - 1)
    second = min(ticks_by_sec) if ticks_by_sec else 0
    last_second = max(ticks_by_sec) if ticks_by_sec else 0
    ready = {}
    severities: dict[str, int] = {}
    armed_total = 0
    while second <= last_second:
        for intent in placements.get(second, ()):
            if gate.arm(intent):
                armed_total += 1
        for ms, bid, ask in ticks_by_sec.get(second, ()):
            for d in gate.on_quote(Quote(ms, bid, ask), ms + RECEPTION_DELAY_MS):
                severities[d.kind] = severities.get(d.kind, 0) + 1
                if d.kind == "ready" and d.intent is not None:
                    price = ask if d.intent.side == 1 else bid
                    ready[d.intent.ref] = (ms, price, d.intent.level, d.intent.risk)
        second += 1

    penalty_bp, delay_s = [], []
    for ref, (ready_ms, price, level, risk) in ready.items():
        penalty_bp.append((price - level) / level * 10_000)
        fill = engine_fills.get(ref)
        if fill:
            delay_s.append(ready_ms / 1000 - fill[0])
    return {"day": str(day), "placements": armed_total, "confirmed": len(ready),
            "penalty_bp": penalty_bp, "delay_s": delay_s, "severities": severities}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=8)
    cli.add_argument("--all", action="store_true")
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    days = cached_days(CACHE) if args.all else cached_days(CACHE)[::args.stride]

    pen, delay, sev = [], [], {}
    placements = confirmed = 0
    per_day = []
    for d in days:
        r = day_cost(d)
        placements += r["placements"]; confirmed += r["confirmed"]
        pen += r["penalty_bp"]; delay += r["delay_s"]
        for k, v in r["severities"].items():
            sev[k] = sev.get(k, 0) + v
        per_day.append({"day": r["day"], "placements": r["placements"], "confirmed": r["confirmed"]})

    def pct(xs, q):
        return round(sorted(xs)[int(q * (len(xs) - 1))], 3) if xs else None

    report = {
        "days": len(days), "placements": placements, "confirmed": confirmed,
        "confirmation_rate_pct": round(100 * confirmed / placements, 1) if placements else None,
        "entry_penalty_bp_mean": round(st.mean(pen), 3) if pen else None,
        "entry_penalty_bp_median": round(st.median(pen), 3) if pen else None,
        "entry_penalty_bp_p90": pct(pen, 0.90),
        "entry_penalty_bp_p99": pct(pen, 0.99),
        "delay_after_engine_fill_s_median": round(st.median(delay), 2) if delay else None,
        "delay_after_engine_fill_s_p90": pct(delay, 0.90),
        "cost_break_even_bp": 2.513,
        "penalty_over_break_even_pct_of_confirmed": round(100 * sum(x > 2.513 for x in pen) / len(pen), 1)
        if pen else None,
        "gate_severities": dict(sorted(sev.items())),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({**report, "per_day": per_day}, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
