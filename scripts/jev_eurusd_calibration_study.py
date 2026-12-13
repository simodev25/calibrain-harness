"""Replay recorded Jev bracket forecasts at fixed calibration weights; never call a model."""

import argparse
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import statistics
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctb.calibration import MIN_FIT, bracket_vector
from ctb.ensemble import blend_sources, norm_weights
from ctb.kairos.questions import BRACKET_IDS, QUESTION_SET_VERSION


SYMBOL = "EURUSD.pro"
MODEL = "typesafe/jev-1.14"
TF = "15"
CUTOFF = datetime(2026, 12, 2, tzinfo=timezone.utc)
REFERENCE = "10662e9fb5c14435b2907f6f08b88b99"
GRID = (0., .25, .5, .75, 1.)
SIDES = ("long", "short")


@dataclass(frozen=True)
class Candidate:
    base: dict[str, float]
    jev: dict[str, float]
    outcome: str
    recorded_weight: float

    def brier(self, weight):
        used = blend_sources({"model": self.jev}, self.base, {"model": weight})
        return sum((used[k] - (k == self.outcome)) ** 2 for k in BRACKET_IDS)


@dataclass(frozen=True)
class Window:
    start: int
    end: int
    pair: tuple[Candidate, Candidate]


def _read_only(path):
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True))


def _window(start, end, labels, rates, answers, weights):
    if not labels or labels.get("unlabelable"):
        return None, "no_label"
    if not start < end:
        return None, "invalid_horizon"
    pair = []
    for side in SIDES:
        label = labels.get(side) or {}
        q = f"{side}_bracket"
        outcome = label.get("outcome")
        if label.get("ambiguous") is True:
            return None, "ambiguous"
        if label.get("ambiguous") is not False or outcome not in BRACKET_IDS:
            return None, "no_label"
        base = (rates or {}).get(q)
        p = ((answers or {}).get(q) or {}).get("probs")
        if bracket_vector(base) is None or bracket_vector(p) is None or q not in (weights or {}):
            return None, "missing_or_invalid_probabilities"
        used = norm_weights(weights[q])
        w = used.get("model")
        if set(used) != {"model"} or w is None or not 0 <= w <= 1:
            return None, "weight_not_comparable"
        pair.append(Candidate({k: base[k] for k in BRACKET_IDS}, {k: p[k] for k in BRACKET_IDS}, outcome, w))
    return Window(start, end, tuple(pair)), "eligible"


def read_demo(path):
    counts, result, markets = Counter(), [], set()
    with _read_only(path) as db:
        rows = db.execute(
            "SELECT ts,horizon_min,label_json,decision_json,market_id FROM decisions "
            "WHERE symbol=? AND model_id=? AND model_provider='openrouter' AND decision_tf=? "
            "AND qset_version=? AND probe IS NULL ORDER BY ts,id", (SYMBOL, MODEL, TF, QUESTION_SET_VERSION))
        for ts, h, raw_label, raw_decision, market in rows:
            counts["recorded"] += 1
            markets.add(market)
            d = json.loads(raw_decision) if raw_decision else {}
            if d.get("analysis_only") or not d.get("symmetrized") or d.get("members"):
                counts["manual_or_not_single_jev_with_mirror"] += 1
                continue
            if type(h) is not int or h <= 0:
                counts["invalid_horizon"] += 1
                continue
            start = int(ts * 1000)
            # Match the live labeler's minute rounding rather than using the raw request time.
            mature = ((start + 59_999) // 60_000 + h) * 60_000
            label = json.loads(raw_label) if raw_label else None
            row, key = _window(start, mature, label, (d.get("meta") or {}).get("base_rates"),
                               d.get("parsed_used"), d.get("weights"))
            counts[key] += 1
            if row:
                result.append(row)
    if len(markets) != 1 or None in markets:
        raise ValueError("Expected one broker scope for demo decisions")
    return result, counts


def read_backtest(path):
    counts, result = Counter(), []
    with _read_only(path) as db:
        r = db.execute("SELECT r.status,p.manifest,s.data FROM runs r JOIN previews p ON r.preview_id=p.id "
                       "JOIN preview_summaries s ON s.id=p.id WHERE r.id=?", (REFERENCE,)).fetchone()
        if (not r or r[0] != "completed" or json.loads(r[1]).get("model") != MODEL or
                (json.loads(r[2]).get("symbol"), json.loads(r[2]).get("timeframe")) != (SYMBOL, TF)):
            raise ValueError("Unexpected frozen reference replay")
        for raw, in db.execute("SELECT data FROM steps WHERE run_id=? ORDER BY ordinal", (REFERENCE,)):
            counts["recorded"] += 1
            step = json.loads(raw)
            f = step.get("forecast") or {}
            if step.get("model_status") != "ok" or not step.get("mature_ms"):
                counts["missing_or_invalid_forecast"] += 1
                continue
            row, key = _window(step["at_ms"], step["mature_ms"], f.get("label_json"),
                               ((f.get("decision_json") or {}).get("meta") or {}).get("base_rates"),
                               f.get("parsed_json"), (step.get("decision") or {}).get("weights"))
            counts[key] += 1
            if row:
                result.append(row)
    return result, counts


def _independent(rows):
    free = 0
    for row in sorted(rows, key=lambda x: x.start):
        if row.start >= free:
            yield row
            free = row.end


def _score(rows, weight, *, recorded=False):
    if not rows or (weight is None and not recorded):
        return None
    return statistics.mean(p.brier(p.recorded_weight if recorded else weight) for r in rows for p in r.pair)


def compare(rows, *, cutoff):
    fit_pool = [r for r in rows if r.end < cutoff]
    test_pool = [r for r in rows if r.start >= cutoff]
    fit = list(_independent(fit_pool))
    holdout = list(_independent(test_pool))
    scores = {w: _score(fit, w) for w in GRID}
    weight = min(scores, key=lambda w: (round(scores[w], 12), w)) if fit else None
    return {
        "fit": {"windows": len(fit), "eligible_before_independence": len(fit_pool),
                "purged_at_cutoff": len(rows) - len(fit_pool) - len(test_pool),
                "weight": weight, "brier_by_weight": scores},
        "holdout": {
            "windows": len(holdout), "paired_brackets": 2 * len(holdout),
            "eligible_before_independence": len(test_pool),
            "recorded_weight_counts_by_bracket": dict(Counter(p.recorded_weight for r in holdout for p in r.pair)),
            "score": {"historical": _score(holdout, 0.), "recorded_policy": _score(holdout, None, recorded=True),
                      "eurusd_fit": _score(holdout, weight), "raw_jev": _score(holdout, 1.)},
        },
        "enough_windows": min(len(fit), len(holdout)) >= MIN_FIT,
    }


def analyze(demo, backtest):
    cutoff = int(CUTOFF.timestamp() * 1000)
    result = {"symbol": SYMBOL, "timeframe": TF, "model": MODEL, "cutoff_utc": CUTOFF.isoformat(),
              "reference": REFERENCE, "new_model_calls": 0, "execution": "not tested",
              "minimum_windows_each_split": MIN_FIT, "cohorts": {}}
    for name, reader, file in (("demo_mirrored", read_demo, demo), ("backtest_no_mirror", read_backtest, backtest)):
        rows, counts = reader(file)
        result["cohorts"][name] = {"coverage": dict(counts), **compare(rows, cutoff=cutoff)}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("demo", type=Path)
    p.add_argument("backtest", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    result = analyze(a.demo, a.backtest)
    text = json.dumps(result, indent=2, allow_nan=False)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with a.out.open("x") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
