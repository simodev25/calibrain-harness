"""Recheck the frozen EURUSD trial on additional weeks without fitting anything."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import statistics
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctb.backtest.replay_models import BRACKETS, LAYA_VERSION, OPTIONS, bracket_input, compact_market_state, probabilities
from scripts.laya_eurusd_study import REFERENCE, brier, export, non_overlapping, utc_ms


EXTRA = {"older_m5": ("2026-07-20", "2026-08-31"), "older_m1": ("2026-08-31", "2026-09-07")}
FORWARD = ("2026-11-27", "2026-12-04")
BASE_HASH = "891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c"
CANDIDATE_HASH = "d98a6a041091eea8472e7d6c037f3a79ae4dde8577c9ad0eea6a64c981f4c561"
CANDIDATE_CONFIG = "4e3be033f19a277721a27341e21fc71751c3ddc7ebf3406254a7937c664386e2"


def recorded_example(step, saved, cutoff):
    forecast = step.get("forecast") or {}
    labels = forecast.get("label_json")
    at, mature = step["at_ms"], step.get("mature_ms")
    if step["model_status"] != "ok" or labels is None or mature is None or not at < mature < cutoff:
        return None
    expected = {}
    for q in BRACKETS:
        label = labels.get(q.split("_")[0], {})
        if label.get("ambiguous") is not False or label.get("outcome") not in OPTIONS:
            return None
        expected[q] = label["outcome"]
    source = bracket_input(saved)
    if source is None:
        return None
    rates = forecast["decision_json"]["meta"]["base_rates"]
    try:
        baseline = probabilities({k: {"p": (rates or {}).get(k)} for k in BRACKETS}, "p")
        jev = probabilities(forecast.get("parsed_json"), "probs")
    except ValueError:
        return None
    return {"at_ms": at, "mature_ms": mature, "expected": expected,
            "input": {"state": compact_market_state(source["state"]), "questions": source["questions"]},
            "baseline": baseline, "jev": jev}


def prepare(history, journal, out):
    export(history, journal, out, partitions=EXTRA, label_minutes={"older_m5": 5})
    start, end = map(utc_ms, FORWARD)
    candidates = []
    with closing(sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT s.data,c.input FROM steps s JOIN calls c USING(run_id,ordinal) "
                          "WHERE s.run_id=? ORDER BY s.ordinal", (REFERENCE,))
        for raw, payload in rows:
            step = json.loads(raw)
            if start <= step["at_ms"] < end:
                row = recorded_example(step, json.loads(payload) if payload else None, end)
                if row is not None:
                    candidates.append(row)
    with (out / "forward_reference.jsonl").open("x") as f:
        kept = list(non_overlapping(candidates))
        for row in kept:
            f.write(json.dumps(row, allow_nan=False) + "\n")
    print({"forward_labeled_and_paired": len(candidates), "non_overlapping": len(kept)}, flush=True)


def score(data, base, trial, out):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      TOKENIZERS_PARALLELISM="false")
    from importlib.metadata import version
    import torch
    from laya.common import TEMP_MIN, TEMP_MAX, uses_parallel_layout
    from laya.train import calibration_records, evaluate_records, items_from_rows, load_checkpoint, read_data

    def digest(path):
        with path.open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()

    candidate = trial / "candidate"
    pinned = {base / "model.safetensors": BASE_HASH, candidate / "model.safetensors": CANDIDATE_HASH,
              candidate / "rl_agent_config.json": CANDIDATE_CONFIG}
    if version("laya") != LAYA_VERSION or any(digest(k) != v for k, v in pinned.items()):
        raise ValueError("Unexpected checkpoint or calibration")
    fitted_base = json.loads((trial / "attribution.json").read_text())["original_recalibration"]
    torch.set_num_threads(2)
    device = torch.device("cpu")
    cohorts = {k: read_data(str(data / f"{k}.jsonl")) for k in (*EXTRA, "forward_reference")}
    outputs = {}
    all_rows = []
    for name, rows in cohorts.items():
        if rows != list(non_overlapping(rows)):
            raise ValueError(f"{name} contains overlapping label windows")
        paired = [r for r in rows if r["baseline"] is not None]
        begin = len(all_rows)
        all_rows.extend(paired)
        outputs[name] = {"windows": len(paired), "missing_baseline": len(rows) - len(paired), "begin": begin}

    def evaluate(path):
        model, tokenizer, cfg = load_checkpoint(str(path))
        m, h = cfg["max_len"], cfg["head_max_len"]
        examples = [{**(r["input"] if "input" in r else {"state": r["state"], "questions": r["questions"]}),
                     "expected": r["expected"]} for r in all_rows]
        items, skipped = items_from_rows(tokenizer, examples, m, h)
        if skipped or len(items) != 2 * len(all_rows) or any(len(x["state_ids"]) > m - h - 8 for x in items):
            raise ValueError("Missing or truncated model input")
        return calibration_records(model, tokenizer, items, device, m, h, batch_size=4,
                                   parallel=uses_parallel_layout(cfg)), cfg

    original, source = evaluate(base)
    trained, target = evaluate(candidate)
    clamp = lambda value: max(TEMP_MIN, min(TEMP_MAX, value))
    for name, group in outputs.items():
        start, n = group.pop("begin"), group["windows"]
        if not n:
            continue
        indices = list(range(start, start + n))

        def summarize(ids):
            sub = [all_rows[i] for i in ids]
            take = lambda records: [records[2*i+j] for i in ids for j in (0, 1)]
            err = lambda records, temp, options: evaluate_records(take(records), temp, options)["brier"]
            values = {
                "laya_original": err(original, [clamp(v) for v in source["temperature"]],
                                     {k: clamp(v) for k, v in source["temperature_by_options"].items()}),
                "laya_recalibrated_only": err(original, fitted_base["temperature"], fitted_base["temperature_by_options"]),
                "laya_trained": err(trained, target["temperature"], target["temperature_by_options"]),
                "historical_frequencies": statistics.mean(x for r in sub for x in brier(r)),
            }
            if name == "forward_reference":
                values["jev_recorded"] = statistics.mean(x for r in sub for x in brier({**r, "baseline": r["jev"]}))
            return {"windows": len(ids), "brier": values,
                    "labels": dict(Counter(v for r in sub for v in r["expected"].values()))}

        weeks = defaultdict(list)
        for i in indices:
            week = datetime.fromtimestamp(all_rows[i]["at_ms"]/1000, timezone.utc).strftime("%G-W%V")
            weeks[week].append(i)
        group.update(summarize(indices), weeks={week: summarize(ids) for week, ids in weeks.items()})

    summary = {"checkpoint_sha256": CANDIDATE_HASH, "calibration_sha256": CANDIDATE_CONFIG,
               "cohorts": outputs, "execution": "not tested"}
    with out.open("x") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(summary, indent=2), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    for cmd, args in (("prepare", ("history", "journal", "out")), ("score", ("data", "base", "trial", "out"))):
        parser = commands.add_parser(cmd)
        for a in args:
            parser.add_argument(a, type=Path)
    kwargs = vars(p.parse_args())
    command = kwargs.pop("command")
    (prepare if command == "prepare" else score)(**kwargs)


if __name__ == "__main__":
    main()
