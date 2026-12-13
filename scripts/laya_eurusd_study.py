"""Export an offline EURUSD bracket experiment, then fit and score a separate Laya checkpoint."""
import argparse
from bisect import bisect_left
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import statistics
import sys
import zlib

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ctb.backtest.replay_models import BRACKETS, LAYA_VERSION, OPTIONS, REVISION, compact_market_state, probabilities


REFERENCE = "10662e9fb5c14435b2907f6f08b88b99"
PARTITIONS = {
    "train": ("2026-09-07", "2026-10-31"),
    "calibration": ("2026-11-02", "2026-11-14"),
    "test": ("2026-11-16", "2026-11-27"),
}


def utc_ms(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() * 1000)


def make_example(dataset, at, cutoff, state, meta, costs=None, *, label_minutes=1):
    from ctb.backtest.history import MINUTE
    from ctb.backtest.replay import _forecast
    from ctb.evaluation.labeler import bracket_outcome
    from ctb.kairos.questions import build_questions

    mature = at + meta["horizon_min"] * MINUTE
    if mature >= cutoff:
        return None, "boundary"
    if label_minutes == 1:
        forecast, _ = _forecast(dataset, at, meta, {}, costs)
        labels = forecast["label_json"]
        if labels is None:
            return None, "missing_m1"
    elif label_minutes == 5:
        step = 5 * MINUTE
        if at % step or meta["horizon_min"] % 5:
            return None, "unaligned_m5"
        bars = dataset.bars.get("5", ())
        n = meta["horizon_min"] // 5
        i = bisect_left(bars, at, key=lambda x: x.start_ms)
        path = bars[i:i+n]
        if len(path) != n or any((b.start_ms, b.end_ms) != (at+j*step, at+(j+1)*step)
                                 for j, b in enumerate(path)):
            return None, "missing_m5"
        series = [(b.start_ms, b.open, b.high, b.low, b.close) for b in path]
        labels = {side: bracket_outcome(series, meta["price"], side, meta["tp_bp"], meta["sl_bp"])
                  for side in ("long", "short")}
    else:
        raise ValueError("Unsupported label timeframe")
    if any(labels[side]["ambiguous"] for side in ("long", "short")):
        return None, "ambiguous"
    questions = build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"])
    try:
        baseline = probabilities({k: {"p": (meta.get("base_rates") or {}).get(k)} for k in BRACKETS}, "p")
    except ValueError:
        baseline = None
    return {
        "at_ms": at, "mature_ms": mature,
        "state": compact_market_state(state),
        "questions": {k: questions[k] for k in BRACKETS},
        "expected": {k: labels[k.split("_")[0]]["outcome"] for k in BRACKETS},
        "baseline": baseline,
    }, "labeled"


def non_overlapping(rows):
    free = 0
    for row in rows:
        if row["at_ms"] >= free:
            yield row
            free = row["mature_ms"]


def export(history, journal, out, *, partitions=PARTITIONS, label_minutes=None):
    from ctb.analytics import MarketModels
    from ctb.backtest.context import build_replay_context
    from ctb.backtest.history import HOUR
    from ctb.backtest.journal import _dataset
    from ctb.backtest.replay import PROFILE_FIELDS, _costs
    from ctb.config import Settings

    with gzip.open(history, "rb") as f:
        dataset = _dataset(zlib.compress(f.read()))
    if dataset.digest != dataset.sealed().digest or (dataset.request.symbol, dataset.request.timeframe) != ("EURUSD.pro", "15"):
        raise ValueError("Invalid frozen EURUSD.pro M15 history")
    with closing(sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        raw, = db.execute("SELECT p.manifest FROM previews p JOIN runs r ON r.preview_id=p.id WHERE r.id=?", (REFERENCE,)).fetchone()
    profile = json.loads(raw)["profile"]
    settings = Settings(venue="mt5", decision_tf="15", entry_mode="taker",
                        **{k: profile[k] for k in PROFILE_FIELDS if k in profile})
    summary = {"history_digest": dataset.digest, "profile_source": REFERENCE, "warnings": dataset.warnings, "partitions": {}}
    out.mkdir()
    for split, dates in partitions.items():
        resolution = (label_minutes or {}).get(split, 1)
        start, end = map(utc_ms, dates)
        if dataset.request.period.start_ms > start or dataset.request.period.end_ms < end:
            raise ValueError(f"History does not cover {split}")
        rows, counts, free = [], Counter(), 0
        for at in dataset.candidates:
            if not start <= at < end:
                continue
            if split == "train" and at % HOUR:
                counts["not_hourly"] += 1
                continue
            if split != "train" and at < free:
                counts["overlap_not_evaluated"] += 1
                continue
            costs = _costs(dataset, at, settings)
            context = build_replay_context(dataset, at, settings, position=None, costs=costs,
                                           calendar_risk=None, models_factory=MarketModels)
            if context is None:
                counts["no_context"] += 1
                continue
            row, status = make_example(dataset, at, end, *context, costs, label_minutes=resolution)
            counts[status] += 1
            if row is not None:
                rows.append(row)
                free = row["mature_ms"]
        with (out / f"{split}.jsonl").open("x") as f:
            for row in rows:
                f.write(json.dumps(row, allow_nan=False) + "\n")
        summary["partitions"][split] = {
            "range_utc_end_exclusive": dates, "label_minutes": resolution, "counts": dict(counts), "written": len(rows),
            "non_overlapping_written": sum(1 for _ in non_overlapping(rows)),
            "missing_historical_baseline": sum(r["baseline"] is None for r in rows),
            "labels": dict(Counter(v for r in rows for v in r["expected"].values())),
        }
        print(f"{split}: {len(rows)} decision windows exported", file=sys.stderr, flush=True)
    (out / "dataset.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def brier(row):
    return [sum((row["baseline"][key][label] - (row["expected"][key] == label)) ** 2 for label in OPTIONS)
            for key in BRACKETS]


def train_and_score(data, base, out, device_name):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      TOKENIZERS_PARALLELISM="false")
    from importlib.metadata import version
    import torch
    from laya.calibrate import MIN_TYPE_N, fit_temperature_map
    from laya.common import TEMP_MIN, TEMP_MAX, uses_parallel_layout
    from laya.train import (TrainConfig, calibration_records, evaluate_records, items_from_rows,
                            load_checkpoint, read_data, save_checkpoint, train_model)

    if version("laya") != LAYA_VERSION or base.name != REVISION:
        raise ValueError("Unexpected Laya version or checkpoint revision")
    with (base / "model.safetensors").open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != "891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c":
            raise ValueError("Unexpected Laya weights")
    torch.set_num_threads(2)
    device = torch.device(device_name)
    if device.type == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS unavailable")
    model, tok, cfg = load_checkpoint(str(base))
    model.to(device)
    max_len, head_len = cfg["max_len"], cfg["head_max_len"]
    parallel = uses_parallel_layout(cfg)

    def items(rows):
        examples, skipped = items_from_rows(tok, rows, max_len, head_len)
        if skipped or len(examples) != 2 * len(rows) or not examples:
            raise ValueError(f"Incomplete Laya inputs: {skipped}")
        if any(len(x["state_ids"]) > max_len - head_len - 8 for x in examples):
            raise ValueError("Compact market state exceeds the reserved token budget")
        return examples

    def records(examples):
        return calibration_records(model, tok, examples, device, max_len, head_len, batch_size=4, parallel=parallel)

    def partition(name):
        rows = read_data(str(data / f"{name}.jsonl"))
        start, end = map(utc_ms, PARTITIONS[name])
        if any(not start <= r["at_ms"] < r["mature_ms"] < end for r in rows):
            raise ValueError(f"{name} contains a label outside its chronological window")
        return rows

    train_rows, cal_rows = partition("train"), partition("calibration")
    if len(cal_rows) * 2 < MIN_TYPE_N or len(cal_rows) != len(list(non_overlapping(cal_rows))):
        raise ValueError("Insufficient independent windows to calibrate the choice head")
    started_config = TrainConfig(epochs=1, micro_batch=4, grad_accum=4, freeze_encoder=True,
                                 loss="soft-ce", head_lr=1e-4, amp=False)
    out.mkdir()
    print(f"Training on {len(train_rows)} decisions on {device}; calibrating separately on {len(cal_rows)}.", flush=True)
    loss = train_model(model, tok, items(train_rows), started_config, device, max_len, head_len, parallel=parallel)
    fitted = fit_temperature_map(records(items(cal_rows)))
    candidate = str(out / "candidate")
    save_checkpoint(model, tok, dict(cfg, temperature=fitted["temperature"],
                    temperature_by_options=fitted["temperature_by_options"]), candidate)

    # Open the untouched split only after fitting and saving. No hyperparameter selection on it.
    final_rows = [r for r in partition("test") if r["baseline"] is not None]
    final_items = items(final_rows)
    if len(final_rows) != len(list(non_overlapping(final_rows))):
        raise ValueError("Overlapping final windows")
    del model
    model, tok, _ = load_checkpoint(candidate)
    model.to(device)
    trained = evaluate_records(records(final_items), fitted["temperature"], fitted["temperature_by_options"])
    del model
    model, tok, _ = load_checkpoint(str(base))
    model.to(device)
    clamp = lambda value: max(TEMP_MIN, min(TEMP_MAX, value))
    original = evaluate_records(records(final_items), [clamp(v) for v in cfg["temperature"]],
                                {k: clamp(v) for k, v in cfg.get("temperature_by_options", {}).items()})
    summary = {"test_windows": len(final_rows), "paired_questions": len(final_items), "loss_by_epoch": loss,
               "brier": {"laya_original": original["brier"], "laya_trained": trained["brier"],
                         "historical_frequencies": statistics.mean(v for r in final_rows for v in brier(r))},
               "jev": "No recorded matched forecasts in the untouched period",
               "calibration_windows": len(cal_rows), "temperatures": fitted, "execution": "not tested"}
    (out / "scores.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("export")
    for key in ("history", "journal", "out"):
        e.add_argument(key, type=Path)
    t = sub.add_parser("train")
    for key in ("data", "base", "out"):
        t.add_argument(key, type=Path)
    t.add_argument("--device", choices=("mps", "cpu"), default="cpu")
    a = p.parse_args()
    result = export(a.history, a.journal, a.out) if a.command == "export" else train_and_score(a.data, a.base, a.out, a.device)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
