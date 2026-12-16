"""BTC V1 research — B1 valuation: revalue the clone's own placements at the observable quote.

The research engine books a triggered stop at the order's own level and a
protective exit at the exact SL/TP. Real execution pays the crossed quote. B1
keeps the same placements, triggers and levels and changes only the *booked
prices*:

- entry at the executable side of the tick that actually crosses the level,
- SL exit at the liquidable side of the tick that triggers the **active** stop
  (the trailing stop moves, so the initial SL is not the threshold),
- TP at its level (a limit order gets no price improvement),
- market exit unchanged: the engine already books the liquidable quote.

Trigger matching uses the engine's own rounded cents comparison, with no silent
fallback: a fill whose triggering tick cannot be identified is counted, not
guessed.

Corrections after the adversarial review: active-SL threshold, market-exit
passthrough, exact tick matching, no fallback, paired B0/B1 on the same cohort,
`--out` so scenarios never overwrite each other.

Run:  .venv/bin/python -B -m research.btc_v1.fill_realism [--stride N] [--all]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from research.ea_analysis.scraper_gold import engine as eng
from research.ea_analysis.scraper_gold.clone_tick_verdict import _m1_rows, _tape, cached_days

MODEL, SYMBOL = "scraper-btc", "BTCUSD"
CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/fill_realism.json")


def _ticks_by_second(tape) -> dict[int, list[tuple[int, float, float]]]:
    out: dict[int, list] = {}
    for ms, bid, ask in tape:
        out.setdefault(ms // 1000, []).append((ms, bid, ask))
    return out


def _subsample(tape, step_s: int):
    """Keep the first tick of every ``step_s`` whole seconds; step 1 is the full band."""
    if step_s <= 1:
        return tape
    out, last = [], None
    for ms, bid, ask in tape:
        second = ms // 1000
        if last is None or second - last >= step_s:
            out.append((ms, bid, ask))
            last = second
    return out


def trigger_predicate(side: str, level: float, scale: float, *, entry: bool):
    """The engine's own test, in rounded scaled cents.

    ``entry`` compares the executable side against the placed level (a stop
    order); otherwise it compares against the ACTIVE stop level, which the
    trailing stop moves.
    """
    if entry:
        return ((lambda b, a: round(a * scale) >= level) if side == "buy"
                else (lambda b, a: round(b * scale) <= level))
    return ((lambda b, a: round(b * scale) <= level) if side == "buy"
            else (lambda b, a: round(a * scale) >= level))


def match_trigger(tick_list, predicate):
    """The first tick in the second that triggers, or None — never a guess."""
    return next(((ms, b, a) for ms, b, a in tick_list if predicate(b, a)), None)


def day_b1(day: dt.date, step_s: int = 1) -> dict:
    empty = {"day": str(day), "r_b0": [], "r_b1": [], "entry_adv": [], "exit_adv": [],
             "skipped": 0, "unmatched": 0, "flagged_prior_cross": 0}
    tape = _tape(CACHE, day)
    if not tape:
        return empty
    tape = _subsample(tape, step_s)
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    start = int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()) * 1000
    end = start + 86_400_000
    rows = _m1_rows(SYMBOL, CACHE, start, end, clock)
    base = dict(clone.PARAMS[MODEL])
    try:
        factor = clone.base.scale_factor(rows, SYMBOL, before=start // 1000)
    except Exception:  # noqa: BLE001  not enough warm-up yet (the earliest cached days)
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
    ticks = _ticks_by_second(tape)
    day_ticks = sorted((ms, b, a) for ms, b, a in tape)
    day_ms = [ms for ms, _, _ in day_ticks]

    def prior_satisfies(ms: int, predicate) -> bool:
        """True when the immediately preceding archived tick already satisfies the test."""
        from bisect import bisect_left
        j = bisect_left(day_ms, ms)
        if j == 0:
            return False
        _, pb, pa = day_ticks[j - 1]
        return predicate(pb, pa)

    orders: dict = {}   # ref -> (side, level_scaled)
    fills: dict = {}
    r_b0, r_b1, entry_adv, exit_adv = [], [], [], []
    skipped = unmatched = flagged = 0
    for e in trace:
        kind, ref = e[1], e[2]
        if kind == "place_stop":
            orders[ref] = (e[6], e[3], e[7])                # side, level, initial SL (scaled cents)
        elif kind == "deal_in" and ref in orders:
            side, level, sl0 = orders[ref]
            risk = abs(level - sl0)                         # R0 = |placed level - initial SL|
            tick_list = ticks.get(int(e[0]))
            if not tick_list or not risk:
                skipped += 1
                continue
            # Match the engine exactly: it compares the rounded scaled ask/bid to the level.
            predicate = trigger_predicate(side, level, scale, entry=True)
            hit = match_trigger(tick_list, predicate)
            if hit is None:
                unmatched += 1
                continue
            ms, bid, ask = hit
            if prior_satisfies(ms, predicate):
                flagged += 1
            entry_b1 = (ask if side == "buy" else bid) * scale
            fills[ref] = (side, risk, e[3], entry_b1)
        elif kind in ("sl_trigger", "tp_trigger", "market_close") and ref in fills:
            side, risk, entry_b0, entry_b1 = fills.pop(ref)
            tick_list = ticks.get(int(e[0]))
            if not tick_list:
                skipped += 1
                continue
            if kind == "market_close":
                # The engine already booked the liquidable quote for this tick.
                exit_b1 = e[3]
            elif kind == "tp_trigger":
                exit_b1 = e[3]          # a limit order fills at its level, no improvement
            else:
                # The ACTIVE stop level is what the engine booked, not the initial SL.
                predicate = trigger_predicate(side, e[3], scale, entry=False)
                hit = match_trigger(tick_list, predicate)
                if hit is None:
                    unmatched += 1
                    continue
                ms, bid, ask = hit
                if prior_satisfies(ms, predicate):
                    flagged += 1
                exit_b1 = (bid if side == "buy" else ask) * scale
            sign = 1 if side == "buy" else -1
            r0 = sign * (e[3] - entry_b0) / risk
            r1 = sign * (exit_b1 - entry_b1) / risk
            r_b0.append(r0)
            r_b1.append(r1)
            entry_adv.append(-sign * (entry_b1 - entry_b0) / risk)   # negative = adverse
            exit_adv.append(-sign * (e[3] - exit_b1) / risk)         # negative = adverse
    return {"day": str(day), "r_b0": r_b0, "r_b1": r_b1,
            "entry_adv": entry_adv, "exit_adv": exit_adv,
            "skipped": skipped, "unmatched": unmatched, "flagged_prior_cross": flagged}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=6)
    cli.add_argument("--all", action="store_true", help="every cached day")
    cli.add_argument("--subsample", type=int, default=1, help="keep one tick per N seconds")
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    days = cached_days(CACHE) if args.all else cached_days(CACHE)[::args.stride]

    r_b0, r_b1, ea, xa, per_day = [], [], [], [], []
    skipped = no_warmup = unmatched = flagged = 0
    for d in days:
        r = day_b1(d, args.subsample)
        no_warmup += bool(r.get("no_warmup"))
        r_b0 += r["r_b0"]; r_b1 += r["r_b1"]; ea += r["entry_adv"]; xa += r["exit_adv"]
        skipped += r["skipped"]; unmatched += r["unmatched"]; flagged += r["flagged_prior_cross"]
        per_day.append({"day": r["day"], "n": len(r["r_b0"]),
                        "b0": round(sum(r["r_b0"]), 3), "b1": round(sum(r["r_b1"]), 3)})

    def summary(xs):
        if not xs:
            return None
        xs = sorted(xs)
        return {"n": len(xs), "mean_r": round(st.mean(xs), 4), "median_r": round(st.median(xs), 4),
                "p10_r": round(xs[int(0.1 * (len(xs) - 1))], 4),
                "p90_r": round(xs[int(0.9 * (len(xs) - 1))], 4),
                "share_adverse_over_0p1r_pct": round(100 * sum(x < -0.1 for x in xs) / len(xs), 1)}

    report = {
        "model": MODEL, "days": len(days), "subsample_s": args.subsample,
        "trades_paired": len(r_b0), "skipped_no_quote": skipped, "days_without_warmup": no_warmup,
        "unmatched_trigger_ticks": unmatched, "fills_with_prior_cross": flagged,
        "net_r_b0_paired": round(sum(r_b0), 3), "net_r_b1_paired": round(sum(r_b1), 3),
        "mean_r_b0_paired": round(st.mean(r_b0), 4) if r_b0 else None,
        "mean_r_b1_paired": round(st.mean(r_b1), 4) if r_b1 else None,
        "delta_r_per_trade": round(st.mean(r_b1) - st.mean(r_b0), 4) if r_b0 and r_b1 else None,
        "win_pct_b0": round(100 * sum(x > 0 for x in r_b0) / len(r_b0), 1) if r_b0 else None,
        "win_pct_b1": round(100 * sum(x > 0 for x in r_b1) / len(r_b1), 1) if r_b1 else None,
        "mean_r_b1_after_1bp": round(st.mean(r_b1) - 0.026, 4) if r_b1 else None,
        "entry_slippage": summary(ea), "exit_slippage": summary(xa),
        "b1_positive_days": f"{sum(1 for d in per_day if d['b1'] > 0)}/{len(per_day)}",
        "b0_positive_days": f"{sum(1 for d in per_day if d['b0'] > 0)}/{len(per_day)}",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({**report, "per_day": per_day}, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
