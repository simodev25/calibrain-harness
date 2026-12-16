"""BTC V1 research — T1/T2: stability, concentration, drawdown, session and regime attribution.

Reads the trade cache (research/btc_v1/trades.json); no replay, no orders.
The clone's geometry is fixed, so no parameter is fitted on any window: the
purge/embargo discipline applies to the parameter search in T3 only.
Run:  .venv/bin/python -B -m research.btc_v1.analyze
"""
from __future__ import annotations

import datetime as dt
import json
import math
import statistics as st
from pathlib import Path

from research.btc_v1 import collect

OUT = Path("research/btc_v1/stability.json")


def _stats(trades: list[dict]) -> dict:
    rs = [t["r"] for t in trades]
    signed = [(1 if t["side"] == "buy" else -1) * (t["exit"] - t["entry"]) / t["entry"] * 100
              for t in trades if t["entry"]]
    return {
        "trades": len(trades),
        "net_r": round(sum(rs), 3),
        "mean_r": round(st.mean(rs), 4) if rs else None,
        "win_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1) if rs else None,
        "signed_edge_pct": round(st.mean(signed), 4) if signed else None,
    }


def _equity(trades: list[dict]) -> dict:
    """Cumulative R curve in trade order; max drawdown and longest losing streak."""
    ordered = sorted(trades, key=lambda t: (t["opened"], t["closed"]))
    peak = total = mdd = 0.0
    streak = worst = 0
    for t in ordered:
        total += t["r"]
        peak = max(peak, total)
        mdd = min(mdd, total - peak)
        streak = streak + 1 if t["r"] < 0 else 0
        worst = max(worst, streak)
    return {"final_r": round(total, 3), "max_drawdown_r": round(mdd, 3), "longest_loss_streak": worst}


def _blocks(trades: list[dict], key) -> list[dict]:
    groups: dict = {}
    for t in trades:
        groups.setdefault(key(t), []).append(t)
    return [{"block": k, **_stats(v), **_equity(v)} for k, v in sorted(groups.items())]


def _concentration(trades: list[dict]) -> dict:
    rs = sorted((t["r"] for t in trades), reverse=True)
    net = sum(rs)
    top5 = sum(rs[:5])
    gross_win = sum(r for r in rs if r > 0)
    return {
        "net_r": round(net, 3),
        "net_without_top5": round(net - top5, 3),
        "top5_share_pct": round(100 * top5 / net, 1) if net else None,
        "largest_win_r": round(rs[0], 2) if rs else None,
        "top5_share_of_gross_wins_pct": round(100 * top5 / gross_win, 1) if gross_win else None,
    }


def _by(trades: list[dict], fn) -> dict:
    groups: dict = {}
    for t in trades:
        groups.setdefault(fn(t), []).append(t)
    return {k: _stats(v) for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}


def main() -> None:
    trades = collect.load()
    days = sorted({t["day"] for t in trades})
    by_day = {d: [t for t in trades if t["day"] == d] for d in days}

    # Equal-trade-count blocks: 10 consecutive segments in trade order.
    ordered = sorted(trades, key=lambda t: (t["opened"], t["closed"]))
    n = len(ordered)
    k = 10
    size = max(1, n // k)
    segments = [ordered[i * size:(i + 1) * size] for i in range(k)]
    if n % size:
        segments[-1].extend(ordered[k * size:])

    hour = lambda t: dt.datetime.fromtimestamp(t["opened"], dt.timezone.utc).hour
    weekday = lambda t: dt.datetime.fromtimestamp(t["opened"], dt.timezone.utc).strftime("%a")
    month = lambda t: t["day"][:7]

    report = {
        "trades": n,
        "days": len(days),
        "overall": {**_stats(trades), **_equity(trades)},
        "concentration": _concentration(trades),
        "deciles": [{**_stats(s), **_equity(s)} for s in segments],
        "by_month": _blocks(trades, month),
        "by_hour_utc": _by(trades, hour),
        "by_weekday": _by(trades, weekday),
        "by_engine": _by(trades, lambda t: t["engine"]),
        "by_exit_reason": _by(trades, lambda t: t["reason"]),
    }
    positive = sum(1 for s in segments if sum(t["r"] for t in s) > 0)
    report["deciles_positive"] = f"{positive}/{len(segments)}"
    months_pos = sum(1 for m in report["by_month"] if m["net_r"] > 0)
    report["months_positive"] = f"{months_pos}/{len(report['by_month'])}"

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("trades", "days", "overall", "concentration", "deciles_positive", "months_positive")},
                     indent=2))
    print("\ndeciles (net R):", [s["net_r"] for s in report["deciles"]])
    print("by_engine:", json.dumps(report["by_engine"]))
    print("by_hour_utc net R:", {k: v["net_r"] for k, v in report["by_hour_utc"].items()})
    print("by_weekday net R:", {k: v["net_r"] for k, v in report["by_weekday"].items()})
    print("by_exit_reason:", {k: {"n": v["trades"], "net_r": v["net_r"]} for k, v in report["by_exit_reason"].items()})
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
