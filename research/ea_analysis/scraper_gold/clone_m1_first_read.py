"""First read: replay each Scraper clone on the tester M1 history, offline.

This is NOT a verdict. The M1 tape reconstructs an intrabar path the market
never took, and on ETH it turned a tick-measured loss into an apparent gain
(docs/scraper-eth-tick-verdict.md). It is only a cheap first look at whether
the clones behave like the ETH one before a real tick sample is collected.
Nothing here trades.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

from ctb.backtest import scraper_clone as clone
from ctb.broker.mt5_clock import BrokerClock
from research.ea_analysis.scraper_gold import engine as eng

WINDOW = (dt.datetime(2026, 2, 16, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc))


def trades_from(trace):
    """Realized R per trade, same extraction as eth_tick_research.replay_day."""
    levels, live, reason, out = {}, {}, {}, []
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
            out.append({"engine": engine_name, "side": side, "r": r, "reason": reason.get(ref, "?")})
    return out


def read(model):
    symbol = clone.CLONES[model]
    start = int(WINDOW[0].timestamp()) * 1000
    end = int(WINDOW[1].timestamp()) * 1000
    clock = BrokerClock("Europe/Warsaw", "OANDATMS-MT5")
    rows = eng.load_rows(clone.base.history_dir(symbol), start // 1000, end // 1000,
                         warmup_start=start // 1000 - 45 * 86400)
    if not rows:
        return {"model": model, "error": "no_m1_history"}
    factor = clone.base.scale_factor(rows, symbol, before=start // 1000)
    trace, balance, _cash, _f = clone.run_period(model, start, end, rows=rows, session_time=clock.session_second)
    trades = trades_from(trace)
    net = sum(t["r"] for t in trades)
    stops = sum(1 for t in trades if t["reason"] == "sl_trigger")
    wins = sum(1 for t in trades if t["r"] > 0)
    return {"model": model, "symbol": symbol, "m1_rows": len(rows), "factor": round(factor, 4),
            "trades": len(trades), "net_r": round(net, 2),
            "win_pct": round(100 * wins / len(trades), 1) if trades else None,
            "stop_pct": round(100 * stops / len(trades), 1) if trades else None,
            "net_usd": round((balance - 1_000_000) / 100, 2)}


if __name__ == "__main__":
    models = sys.argv[1:] or list(clone.CLONES)
    print(json.dumps([read(m) for m in models], indent=2))
