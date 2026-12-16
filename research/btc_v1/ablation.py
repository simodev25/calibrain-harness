"""BTC V1 research — H05 ablation: remove the trailing stop, keep SL/TP.

Top-ranked candidate from the hypothesis registry. The engine's trailing is
driven by `limits[(engine, side)] = (gain, step)`; setting a huge gain makes the
trail never activate while the initial SL and TP stay untouched (the registry
warns that `trailing={}` would just restore the defaults). Same train/test split
and embargo as `sensitivity.py`: nothing is chosen on the evaluation slice.

Run:  .venv/bin/python -B -m research.btc_v1.ablation [--stride 4]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics as st
from pathlib import Path

from ctb.backtest.scraper_clone import PARAMS
from research.ea_analysis.scraper_gold import clone_tick_verdict as V

MODEL = "scraper-btc"
CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/ablation.json")
NEVER = 10 ** 9


def no_trailing() -> dict:
    return {"trailing": {key: (NEVER, NEVER) for key in PARAMS[MODEL]["trailing"]}}


def measure(days: list[dt.date], params: dict) -> dict:
    rs = []
    for d in days:
        r = V.replay_day(MODEL, CACHE, d, params=params or None)
        rs += [t["r"] for t in r["trades"]]
    if not rs:
        return {"trades": 0, "net_r": 0.0}
    ordered = sorted(rs)
    return {"trades": len(rs), "net_r": round(sum(rs), 3),
            "mean_r": round(st.mean(rs), 4),
            "worst_decile_mean_r": round(st.mean(ordered[:max(1, len(ordered) // 10)]), 4),
            "win_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1)}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=4)
    args = cli.parse_args()

    days = V.cached_days(CACHE)[::args.stride]
    cut = int(len(days) * 0.6)
    train, test = days[:cut], days[cut + 1:]  # one-day embargo

    base_train, base_test = measure(train, {}), measure(test, {})
    ab_train, ab_test = measure(train, no_trailing()), measure(test, no_trailing())

    report = {
        "model": MODEL, "stride": args.stride, "train_days": len(train), "test_days": len(test),
        "baseline": {"train": base_train, "test": base_test},
        "no_trailing": {"train": ab_train, "test": ab_test},
        "delta_net_r": {"train": round(ab_train["net_r"] - base_train["net_r"], 3),
                        "test": round(ab_test["net_r"] - base_test["net_r"], 3)},
        "delta_worst_decile_r": {"train": round(ab_train["worst_decile_mean_r"] - base_train["worst_decile_mean_r"], 4),
                                 "test": round(ab_test["worst_decile_mean_r"] - base_test["worst_decile_mean_r"], 4)},
    }
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
