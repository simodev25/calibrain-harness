"""Tick verdict for a Scraper clone: does the gold geometry predict this symbol?

Same method as docs/scraper-eth-tick-verdict.md, generalized to any per-symbol
tick cache (``data/tick-cache/<SYMBOL>/YYYY-MM-DD.pkl``). The tester M1 history
is the pivot warm-up; the cached executable ticks drive the replay. Offline
measurement only, no orders.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pickle
import random
import statistics as st
import sys
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from research.ea_analysis.scraper_gold import engine as eng

WARMUP_DAYS = 45
_DAY_M1: dict = {}


def _tape(cache: Path, day: dt.date):
    path = cache / f"{day}.pkl"
    return pickle.loads(path.read_bytes()) if path.exists() else None


def _day_m1_from_ticks(cache: Path, day: dt.date) -> dict:
    key = (str(cache), day)
    if key not in _DAY_M1:
        rows = {}
        tape = _tape(cache, day)
        for ms, bid, ask in tape or ():
            minute = ms // 60000 * 60000
            b = rows.get(minute)
            if b is None:
                rows[minute] = [round(bid * 100), round(bid * 100), round(bid * 100), round(bid * 100),
                                round((ask - bid) * 100), 1]
            else:
                b[1] = max(b[1], round(bid * 100))
                b[2] = min(b[2], round(bid * 100))
                b[3] = round(bid * 100)
                b[5] += 1
        _DAY_M1[key] = {m // 1000: (m // 1000, *v) for m, v in rows.items()}
    return _DAY_M1[key]


def _m1_rows(symbol, cache: Path, start_ms: int, end_ms: int, clock: BrokerClock) -> dict:
    """Tester M1 as UTC rows for the warm-up, falling back to tick-built M1."""
    wall_start, wall_end = round(clock.from_utc(start_ms / 1000)), round(clock.from_utc(end_ms / 1000))
    try:
        raw = eng.load_rows(clone.base.history_dir(symbol), wall_start, wall_end,
                            warmup_start=wall_start - WARMUP_DAYS * 86400)
    except FileNotFoundError:
        raw = {}
    rows = {}
    for wall, (_, o, h, l, c, sp, v) in raw.items():
        try:
            utc = round(clock.to_utc(wall))
        except Exception:  # noqa: BLE001  DST fold hour is ambiguous
            continue
        rows[utc] = (utc, o, h, l, c, sp, v)
    if not rows or max(rows) < end_ms // 1000 - 3600:
        rows = {}
        day = dt.datetime.fromtimestamp((start_ms - WARMUP_DAYS * 86400_000) / 1000, dt.timezone.utc).date()
        last = dt.datetime.fromtimestamp(end_ms / 1000, dt.timezone.utc).date()
        while day <= last:
            rows.update(_day_m1_from_ticks(cache, day))
            day += dt.timedelta(days=1)
    return rows


def replay_day(model: str, cache: Path, day: dt.date, *, params=None, engines="ABCD") -> dict:
    symbol = clone.CLONES[model]
    tape = _tape(cache, day)
    if not tape:
        return {"day": day, "trades": [], "note": "no ticks"}
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    start = int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()) * 1000
    end = start + 86_400_000
    rows = _m1_rows(symbol, cache, start, end, clock)
    base = dict(clone.PARAMS[model] if params is None else {**clone.PARAMS[model], **params})
    try:
        factor = clone.base.scale_factor(rows, symbol, before=start // 1000)
    except Exception:  # noqa: BLE001  not enough warm-up yet (e.g. the first cached day)
        return {"day": day, "trades": [], "note": "no_warmup"}
    trace, _balance = eng.replay(
        clone.base.scaled_rows(rows, factor), start=start // 1000, end=end // 1000, details=True, engines=engines,
        observed_ticks=[(ms, round(b * 100 * factor), round(a * 100 * factor)) for ms, b, a in tape],
        offsets=base["offsets"], trailing=base["trailing"], c_spread=base["c_spread"], d_spread=base["d_spread"],
        b_spread=base["b_spread"], c_sell_age=base["c_sell_age"], a_age=base["a_age"], d_age=base["d_age"],
        a_max_pending=base["a_max_pending"], a_occupancy=base["a_occupancy"], margin_phase=base["margin_phase"],
        weekend_block=base.get("weekend_block", True), swap_long=base["swap_long"], swap_short=base["swap_short"],
        swap_weekday=base["swap_weekday"], vol_min=base.get("vol_min"), session_time=clock.session_second)
    levels, live, reason, trades = {}, {}, {}, []
    for e in trace:
        kind, ref = e[1], e[2]
        if kind == "place_stop":
            levels[ref] = (e[3], e[7], e[8], e[5], "buy" if e[6] == "buy" else "sell")
        elif kind in ("sl_trigger", "tp_trigger", "market_close"):
            reason[ref] = kind
        elif kind == "deal_in":
            live[ref] = (e[0], e[3])
        elif kind == "deal_out" and ref in live:
            _opened, entry = live.pop(ref)
            px, sl, _tp, engine_name, side = levels[ref]
            risk = abs(px - sl)
            r = (1 if side == "buy" else -1) * (e[3] - entry) / risk if risk else 0.0
            trades.append({"engine": engine_name, "side": side, "opened": _opened, "closed": e[0],
                           "entry": entry, "exit": e[3], "r": r, "reason": reason.get(ref, "?")})
    return {"day": day, "trades": trades}


def _ci95(xs, seed=20261214, draws=20000):
    if len(xs) < 2:
        return None
    rng, n = random.Random(seed), len(xs)
    means = sorted(sum(rng.choices(xs, k=n)) / n for _ in range(draws))
    return [round(means[int(0.025 * draws)], 4), round(means[int(0.975 * draws)], 4)]


def verdict(model: str, cache: Path, days) -> dict:
    results = [replay_day(model, cache, d) for d in days]
    trades = [t for r in results for t in r["trades"]]
    rs = [t["r"] for t in trades]
    stops = sum(1 for t in trades if t["reason"] == "sl_trigger")
    wins = sum(1 for t in trades if t["r"] > 0)
    signed = [(1 if t["side"] == "buy" else -1) * (t["exit"] - t["entry"]) / t["entry"] * 100
              for t in trades if t["entry"]]
    by_engine = {}
    for t in trades:
        e = by_engine.setdefault(t["engine"], [0, 0.0])
        e[0] += 1
        e[1] += t["r"]
    return {"model": model, "symbol": clone.CLONES[model], "days": len(results),
            "days_with_ticks": sum(1 for r in results if r["trades"] or "note" not in r),
            "trades": len(trades), "net_r": round(sum(rs), 3),
            "mean_r": round(st.mean(rs), 4) if rs else None, "ci95_mean_r": _ci95(rs),
            "signed_edge_pct": round(st.mean(signed), 4) if signed else None, "ci95_signed_pct": _ci95(signed),
            "signed_positive_pct": round(100 * sum(x > 0 for x in signed) / len(signed), 1) if signed else None,
            "win_pct": round(100 * wins / len(trades), 1) if trades else None,
            "stop_pct": round(100 * stops / len(trades), 1) if trades else None,
            "by_engine": {k: {"trades": v[0], "net_r": round(v[1], 2)} for k, v in sorted(by_engine.items())}}


def cached_days(cache: Path):
    return sorted(dt.date.fromisoformat(p.stem) for p in cache.glob("*.pkl"))


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "scraper-btc"
    cache = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(f"data/tick-cache/{clone.CLONES[model]}")
    ds = cached_days(cache)
    if len(sys.argv) > 3:
        ds = [d for d in ds if d >= dt.date.fromisoformat(sys.argv[3])]
    if len(sys.argv) > 4:
        ds = [d for d in ds if d <= dt.date.fromisoformat(sys.argv[4])]
    print(json.dumps(verdict(model, cache, ds), indent=2))
