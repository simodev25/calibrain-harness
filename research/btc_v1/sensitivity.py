"""BTC V1 research — T3: parameter sensitivity with an honest train/test split.

The clone geometry is fixed, but a research candidate would have to pick
parameters somewhere. This tests, for each parameter group, whether a small
perturbation is better on a *training* slice and whether that survives on a
held-out slice separated by an embargo day. No parameter is chosen on the test
slice. Read-only, no orders.

Run:  .venv/bin/python -B -m research.btc_v1.sensitivity [--stride 4]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from ctb.backtest.scraper_clone import PARAMS
from research.ea_analysis.scraper_gold import clone_tick_verdict as V

MODEL = "scraper-btc"
CACHE = Path("data/tick-cache/BTCUSD")
OUT = Path("research/btc_v1/sensitivity.json")
FACTORS = (0.8, 0.9, 1.1, 1.2)


def _scale_map(values: dict, f: float) -> dict:
    out = {}
    for k, v in values.items():
        if isinstance(v, (list, tuple)):
            out[k] = tuple(round(x * f) for x in v)
        elif isinstance(v, (int, float)):
            out[k] = round(v * f)
        else:
            out[k] = v
    return out


def perturbations() -> dict[str, dict]:
    """Group-level scaling: offsets, trailing, spread gates, ages."""
    base = PARAMS[MODEL]
    out = {"baseline": {}}
    for f in FACTORS:
        tag = f"{f:.1f}".replace(".", "")
        out[f"offsets_x{tag}"] = {"offsets": _scale_map(base["offsets"], f)}
        out[f"trailing_x{tag}"] = {"trailing": _scale_map(base["trailing"], f)}
        out[f"gates_x{tag}"] = {k: round(base[k] * f) for k in ("c_spread", "d_spread", "b_spread")}
        out[f"ages_x{tag}"] = {k: round(base[k] * f) for k in ("c_sell_age", "a_age", "d_age")}
    return out


def measure(days: list[dt.date], params: dict) -> dict:
    rs, n = [], 0
    for d in days:
        r = V.replay_day(MODEL, CACHE, d, params=params or None)
        for t in r["trades"]:
            rs.append(t["r"])
            n += 1
    return {"trades": n, "net_r": round(sum(rs), 3)}


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stride", type=int, default=4, help="sample every Nth cached day")
    args = cli.parse_args()

    days = V.cached_days(CACHE)[::args.stride]
    cut = int(len(days) * 0.6)
    train, test = days[:cut], days[cut + 1:]  # +1 day embargo between slices

    base_train, base_test = measure(train, {}), measure(test, {})
    rows = []
    for name, params in perturbations().items():
        tr = base_train if name == "baseline" else measure(train, params)
        te = base_test if name == "baseline" else measure(test, params)
        rows.append({
            "config": name,
            "train_net_r": tr["net_r"], "train_delta": round(tr["net_r"] - base_train["net_r"], 3),
            "test_net_r": te["net_r"], "test_delta": round(te["net_r"] - base_test["net_r"], 3),
            "trades": tr["trades"],
        })
    report = {"model": MODEL, "stride": args.stride, "train_days": len(train), "test_days": len(test),
              "baseline_train_net_r": base_train["net_r"], "baseline_test_net_r": base_test["net_r"],
              "configs": rows}
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for r in rows:
        print(json.dumps(r))
    print(f"\nbaseline train {base_train['net_r']} R over {len(train)} days | "
          f"test {base_test['net_r']} R over {len(test)} days")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
