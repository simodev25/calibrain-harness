"""ETH tick research harness: replay the Scraper clone on cached executable ticks.

The M1 tape lies (it reconstructs an intrabar path the market never took). This
harness drives the validated engine with real imported ticks instead, over a
cache of per-day tick files, with the tester M1 history only as the pivot
warm-up. Nothing here trades: it is an offline measurement tool.
"""
from __future__ import annotations

import datetime as dt
import pickle
from dataclasses import replace
from pathlib import Path

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from research.ea_analysis.scraper_gold import engine as eng

CACHE = Path("data/tick-cache/ETHUSD")
WARMUP_DAYS = 45


_DAY_M1: dict = {}


def _day_m1(day) -> dict:
    """M1 bars (UTC seconds, cents) for one cached day, built once from its ticks."""
    if day not in _DAY_M1:
        rows = {}
        path = CACHE / f"{day}.pkl"
        if path.exists():
            for ms, bid, ask in pickle.loads(path.read_bytes()):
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
        _DAY_M1[day] = {m // 1000: (m // 1000, *v) for m, v in rows.items()}
    return _DAY_M1[day]


def _m1_from_ticks(clock, first_ms: int, end_ms: int) -> dict:
    """Merged tick-derived M1 rows for a UTC window (2025 has no tester M1)."""
    import datetime as _dt
    out = {}
    day = _dt.datetime.fromtimestamp(first_ms / 1000, _dt.timezone.utc).date()
    last = _dt.datetime.fromtimestamp(end_ms / 1000, _dt.timezone.utc).date()
    while day <= last:
        out.update(_day_m1(day))
        day += _dt.timedelta(days=1)
    return out


def _m1_utc(symbol: str, start_ms: int, end_ms: int, clock: BrokerClock) -> dict:
    """Tester M1 (broker wall) as UTC rows, so it shares the tick time axis."""
    # The tester history is broker wall time; the request bounds are UTC.
    wall_start = round(clock.from_utc(start_ms / 1000))
    wall_end = round(clock.from_utc(end_ms / 1000))
    try:
        raw = eng.load_rows(clone.base.history_dir(symbol), wall_start, wall_end,
                            warmup_start=wall_start - WARMUP_DAYS * 86400)
    except FileNotFoundError:
        # No tester M1 for this period (2025): build it from the cached ticks.
        return _m1_from_ticks(clock, start_ms - WARMUP_DAYS * 86_400_000, end_ms)
    rows = {}
    for wall, (_, o, h, l, c, sp, v) in raw.items():
        try:
            utc = round(clock.to_utc(wall))
        except Exception:  # noqa: BLE001  (the DST fold hour is ambiguous; skip it)
            continue
        rows[utc] = (utc, o, h, l, c, sp, v)
    if not rows or max(rows) < end_ms // 1000 - 3600:
        return _m1_from_ticks(clock, start_ms - WARMUP_DAYS * 86_400_000, end_ms)
    return rows


def replay_day(model: str, day: dt.date, *, params: dict | None = None, engines: str = "ABCD") -> dict:
    """Replay one cached day on real ticks; returns the trades and the realized R."""
    symbol = clone.CLONES[model]
    tape = pickle.loads((CACHE / f"{day}.pkl").read_bytes())
    if not tape:
        return {"day": day, "trades": [], "net_r": 0.0, "note": "no ticks"}
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    start = int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()) * 1000
    end = start + 86_400_000
    rows = _m1_utc(symbol, start, end, clock)
    base = dict(clone.PARAMS[model] if params is None else {**clone.PARAMS[model], **params})
    factor = clone.base.scale_factor(rows, symbol, before=start // 1000)
    trace, balance = eng.replay(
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
            opened, entry = live.pop(ref)
            px, sl, tp, engine_name, side = levels[ref]
            risk = abs(px - sl)
            r = (1 if side == "buy" else -1) * (e[3] - entry) / risk if risk else 0.0
            trades.append({"engine": engine_name, "side": side, "opened": opened, "closed": e[0],
                           "r": r, "reason": reason.get(ref, "?")})
    return {"day": day, "trades": trades, "net_r": round(sum(t["r"] for t in trades), 4),
            "net_usd": round((balance - 1_000_000) / 100, 2)}


def cached_days() -> list[dt.date]:
    return sorted(dt.date.fromisoformat(p.stem) for p in CACHE.glob("*.pkl"))


def summarize(results: list[dict]) -> dict:
    trades = [t for r in results for t in r["trades"]]
    wins = [t for t in trades if t["r"] > 0]
    return {"days": len(results), "trades": len(trades), "net_r": round(sum(t["r"] for t in trades), 3),
            "win_pct": round(100 * len(wins) / len(trades), 1) if trades else None}
