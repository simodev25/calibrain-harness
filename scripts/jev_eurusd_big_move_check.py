"""Compare existing Jev big-move probabilities with historical frequencies; no new calls."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctb.backtest.replay import _forecast
from ctb.ensemble import blend_scalar, symmetrize
from scripts.jev_eurusd_fixed_check import _history, _week
from scripts.jev_eurusd_mirror_check import ORIGINAL_SHA, _interval, _mirrored, _original, _read_calls


def forecast_comparison(label, stop_bp, base, original, mirror):
    if not label or any(type(p) not in (int, float) or not 0 <= p <= 1 for p in (base, original, mirror)):
        return None
    up, down = label.get("max_up_pct"), label.get("max_down_pct")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (up, down, stop_bp)) or stop_bp <= 0:
        return None
    touched = up >= stop_bp / 100 or -down >= stop_bp / 100
    merged = symmetrize({"big_move": {"p": original}}, {"big_move": {"p": mirror}})["big_move"]["p"]
    blended = blend_scalar({"model": merged}, base, {"model": .5})
    return touched, (base - touched) ** 2, (blended - touched) ** 2


def score(history, data):
    a, b = data / "fixed-v1", data / "mirror-v1"
    original = _original(a / "frozen.json")
    mirrored = json.loads((b / "frozen.json").read_text())
    dataset = _history(history)
    if original["history_digest"] != dataset.digest or mirrored != _mirrored(original):
        raise ValueError("Frozen experiment inputs differ")
    original_calls, _ = _read_calls(a / "isolated.sqlite3", original["windows"])
    mirror_calls, _ = _read_calls(b / "isolated.sqlite3", mirrored["windows"])
    cohorts, excluded = defaultdict(list), Counter()
    for i, win in enumerate(original["windows"]):
        raw = original_calls.get(i, ({}, 0))[0]
        reflection = mirror_calls.get(i, ({}, 0))[0]
        if raw.get("status") != "ok" or reflection.get("status") != "ok":
            excluded["unmatched_response"] += 1
            continue
        meta = win["meta"]
        row, _ = _forecast(dataset, win["at"], meta, raw["parsed"], win["costs"])
        outcome = forecast_comparison(
            row["label_json"], meta["sl_bp"], meta["base_rates"].get("moved_at_least_one_stop_either_way"),
            raw["parsed"].get("big_move", {}).get("p"), reflection["parsed"].get("big_move", {}).get("p"))
        if outcome is None:
            excluded["invalid_probability_or_label"] += 1
        else:
            cohorts[_week(win["at"])].append(outcome)

    def summary(rows):
        if not rows:
            return None
        return {"windows": len(rows), "observed_moves": sum(r[0] for r in rows),
                "historical_brier": statistics.mean(r[1] for r in rows),
                "half_jev_mirrored_brier": statistics.mean(r[2] for r in rows),
                "gain_with_half_jev": statistics.mean(r[1]-r[2] for r in rows)}

    all_rows = [r for week in cohorts.values() for r in week]
    return {"plan_sha256": ORIGINAL_SHA, "weight": .5, "eligible_frozen_windows": len(original["windows"]),
            "new_model_calls": 0, "excluded": dict(excluded), "aggregate": summary(all_rows),
            "by_week": {week: summary(rows) for week, rows in cohorts.items()},
            "gain_week_block_interval_90": _interval(cohorts, 1),
            "execution": "not tested", "scope": "exploratory diagnostic on previously examined windows"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("history", type=Path)
    p.add_argument("data", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    text = json.dumps(score(a.history, a.data), indent=2, allow_nan=False)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
