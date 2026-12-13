"""Pair a new mirrored answer with each archived answer from the fixed-weight Jev study."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import statistics
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctb.backtest.replay import _forecast
from ctb.calibration import bracket_vector
from ctb.ensemble import symmetrize
from ctb.features import mirror_state
from scripts.jev_eurusd_calibration_study import SIDES, _read_only, _window
from scripts.jev_eurusd_fixed_check import _history, _week


ORIGINAL_SHA = "61e00e18b58901918b849b9c94eb0285bf0b444407a2add9124ade9f2dfae02d"
MODELS = ("historical", "half_jev_original", "half_jev_mirrored")


def mirror_payload(original):
    return {"state": mirror_state(original["state"]), "questions": original["questions"]}


def paired_brier(at, mature, labels, rates, original, mirror):
    current = {side+"_bracket": .5 for side in SIDES}
    for q in current:
        if bracket_vector((mirror.get(q) or {}).get("probs")) is None:
            return None, "invalid_mirror_brackets"
    a, status = _window(at, mature, labels, rates, original, current)
    if not a:
        return None, status
    b, status = _window(at, mature, labels, rates, symmetrize(original, mirror), current)
    if not b:
        return None, status
    return (statistics.mean(p.brier(0.) for p in a.pair),
            statistics.mean(p.brier(.5) for p in a.pair),
            statistics.mean(p.brier(.5) for p in b.pair)), "eligible"


def _original(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError("Original sampling plan does not match the fixed study")
    return json.loads(raw)


def _mirrored(data):
    return {**data, "source_plan_sha256": ORIGINAL_SHA,
            "windows": [{**w, "input": mirror_payload(w["input"])} for w in data["windows"]]}


def prepare(original, out):
    data = _original(original)
    reflected = _mirrored(data)
    if any(w["input"] == m["input"] for w, m in zip(data["windows"], reflected["windows"])):
        raise ValueError("Mirroring produced an unchanged state; stop before sending requests")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x") as f:
        json.dump(reflected, f, ensure_ascii=False, allow_nan=False)
    print({"mirror_inputs": len(reflected["windows"]), "source": ORIGINAL_SHA}, flush=True)


def _read_calls(journal, windows):
    with _read_only(journal) as db:
        run, = db.execute("SELECT id,status,max_cost_microusd FROM runs").fetchall()
        calls = {}
        for i, inp, raw, bound in db.execute("SELECT ordinal,input,outcome,bound FROM calls WHERE run_id=?", (run[0],)):
            if not 0 <= i < len(windows) or json.loads(inp) != windows[i]["input"]:
                raise ValueError("A recorded request differs from the frozen input")
            calls[i] = (json.loads(raw) if raw else {}, bound)
    return calls, {"status": run[1], "ceiling_microusd": run[2], "attempts": len(calls),
                   "confirmed_microusd": sum(r.get("charge_microusd") or 0 for r, _ in calls.values()),
                   "uncertain_microusd": sum(b for r, b in calls.values() if r.get("charge_microusd") is None)}


def _summary(rows):
    return {"windows": len(rows), "brier": dict(zip(MODELS, map(statistics.mean, zip(*rows))))}


def _interval(weeks, comparator):
    if len(weeks) < 5:
        return None
    rng = random.Random(7)
    blocks = list(weeks.values())
    estimates = sorted(statistics.mean(r[comparator]-r[2] for block in rng.choices(blocks, k=len(blocks)) for r in block)
                       for _ in range(5000))
    return [estimates[250], estimates[4749]]


def score(history, original, original_journal, mirror, mirror_journal, out):
    data = _original(original)
    mirrored = json.loads(mirror.read_bytes())
    dataset = _history(history)
    if data["history_digest"] != dataset.digest or mirrored != _mirrored(data):
        raise ValueError("History or mirror transformation has changed")
    orig, orig_cost = _read_calls(original_journal, data["windows"])
    reflect, mirror_cost = _read_calls(mirror_journal, mirrored["windows"])
    weeks, excluded = defaultdict(list), Counter()
    for i, w in enumerate(data["windows"]):
        a = orig.get(i, ({}, 0))[0]
        b = reflect.get(i, ({}, 0))[0]
        if a.get("status") != "ok" or b.get("status") != "ok":
            excluded["unmatched_or_invalid_response"] += 1
            continue
        f, _ = _forecast(dataset, w["at"], w["meta"], a["parsed"], w["costs"])
        row, reason = paired_brier(w["at"], w["mature"], f["label_json"], w["meta"]["base_rates"],
                                  a["parsed"], b["parsed"])
        if row is None:
            excluded[reason] += 1
        else:
            weeks[_week(w["at"])].append(row)
    all_rows = [r for week_rows in weeks.values() for r in week_rows]
    summary = {"original_plan_sha256": ORIGINAL_SHA,
               "mirror_plan_sha256": hashlib.sha256(mirror.read_bytes()).hexdigest(),
               "original_reused": orig_cost["attempts"], "mirror_usage": mirror_cost, "excluded": dict(excluded),
               "aggregate": _summary(all_rows) if all_rows else None,
               "weeks": {week: _summary(rows) for week, rows in weeks.items()},
               "gain_of_mirror_week_block_interval_90": {"vs_historical": _interval(weeks, 0),
                                                         "vs_original_half": _interval(weeks, 1)},
               "execution": "not tested"}
    with out.open("x") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(summary, indent=2, allow_nan=False), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="mode", required=True)
    for mode, keys in (("prepare", ("original", "out")),
                       ("score", ("history", "original", "original_journal", "mirror", "mirror_journal", "out"))):
        command = subs.add_parser(mode)
        for key in keys:
            command.add_argument(key, type=Path)
    args = vars(p.parse_args())
    mode = args.pop("mode")
    (prepare if mode == "prepare" else score)(**args)


if __name__ == "__main__":
    main()
