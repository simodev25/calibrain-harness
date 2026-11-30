"""Point-in-time walk-forward on independent windows; no feed or broker required."""

from pathlib import Path

import pytest

from ctb.db import DB
from ctb.evaluation.report import validation_section
from ctb.evaluation.validation import load, walk_forward


def decision(ts, symbol="A"):
    def probs(target):
        return {"target_first": target, "stop_first": 1 - target, "neither": 0.0}

    return {
        "ts": ts, "symbol": symbol, "horizon_min": 1, "tp_bp": 50, "sl_bp": 50,
        "labeled_at": ts + 180,
        "parsed_json": {q: {"probs": probs(0.5)} for q in ("long_bracket", "short_bracket")},
        "decision_json": {
            "meta": {"cost_bp": 0, "base_rates": {q: probs(0.5) for q in ("long_bracket", "short_bracket")}},
            "parsed_used": {"long_bracket": {"probs": probs(0.75)}, "short_bracket": {"probs": probs(0.25)}},
        },
        "label_json": {"long": {"outcome": "target_first"}, "short": {"outcome": "stop_first"},
                       "long_r": 1, "short_r": -1},
    }


def test_training_cutoff_applies_to_every_symbol_and_the_final_m1_close():
    # First test decision is at 900.5. Different symbols keep overlapping horizons independent.
    train = [decision(ts, str(i)) for i, ts in enumerate((0, 120, 240, 360, 480, 600, 780.5, 780.25))]
    train[0].update(horizon_min=20, labeled_at=100)      # timestamp alone cannot shorten the horizon
    train[1]["labeled_at"] = 900.501                     # mature bars, label backfilled just too late
    train[2]["labeled_at"] = 900.5                       # exactly at the cutoff: usable
    train[3]["horizon_min"] = None                      # no way to establish maturity
    train[4]["labeled_at"] = None                       # mature, but availability was never recorded
    train[6].update(horizon_min=2, labeled_at=None)      # nominal end 900.5; final M1 closes at 960
    train[7].update(horizon_min=2, labeled_at=850)       # final M1 also closes at 960
    test = [decision(900.5 + 300 * i) for i in range(8)]

    db = DB(Path(":memory:"))
    try:
        for d in reversed(train + test):
            db.insert("decisions", d)
        fold, = walk_forward(load(db), folds=1)["folds"]
    finally:
        db.conn.close()

    assert fold["train_windows"] == 2
    assert fold["purged_train_windows"] == 6
    assert fold["test_windows"] == 8


def test_recorded_label_can_count_at_m1_close_only_if_the_nominal_horizon_has_elapsed():
    train = [decision(60 * i, str(i)) for i in range(4)]
    train += [dict(decision(840, "recent"), labeled_at=None),       # closed at 900, no recorded availability
              dict(decision(840, "on_time"), labeled_at=900),      # recorded and exactly mature
              dict(decision(840.001, "off_grid"), labeled_at=900),  # final M1 closes at 960
              dict(decision(840.0005, "sub_ms"), labeled_at=900)]   # M1 uses ms, nominal horizon still open
    test = [decision(900 + 300 * i) for i in range(8)]
    fold, = walk_forward(train + test, folds=1)["folds"]
    assert fold["train_windows"] == 5


@pytest.mark.parametrize("backfilled", [True, False], ids=["recorded-late", "availability-unknown"])
def test_unavailable_outcomes_cannot_change_learned_weights(backfilled):
    ds = [decision(i * 300, "A" if i % 2 else "B") for i in range(128)]
    for d in ds[32:64]:
        if backfilled:
            d["labeled_at"] = ds[-1]["ts"]
        else:
            del d["labeled_at"]
        # If both halves were fitted, a 50/50 outcome makes the base alone optimal.
        d["label_json"].update(long={"outcome": "stop_first"}, short={"outcome": "target_first"},
                               long_r=-1, short_r=1)
    for d in ds[64:]:
        d["labeled_at"] = None  # their eventual outcomes remain valid for retrospective OOS scoring
    fold, = walk_forward(ds, folds=1)["folds"]
    assert (fold["weight_model"], fold["oos_bracket_skill"]) == (1.0, 0.75)
    assert (fold["train_windows"], fold["purged_train_windows"], fold["test_windows"], fold["policy_trades"]) == (32, 32, 64, 64)


@pytest.mark.parametrize("n,weight,skill", [(8, 0.5, 0.4375), (32, 1.0, 0.75)])
def test_test_skill_and_policy_use_the_calibrated_weight_and_symmetrized_answers(n, weight, skill):
    fold, = walk_forward([decision(i * 300) for i in range(2 * n)], folds=1)["folds"]
    # Base 0.5; probability of the right outcome after blending: 0.625 (prior) or 0.75 (fit).
    assert (fold["weight_model"], fold["oos_bracket_skill"]) == (weight, skill)
    assert (fold["policy_trades"], fold["policy_mean_r"], fold["base_only_trades"]) == (n, 1.0, 0)


def test_backfill_enters_only_a_later_fold_and_skipped_fold_adds_no_trades_or_scores():
    ds = [decision(300 * i) for i in range(24)]
    for d in ds[:8]:
        d["labeled_at"] = ds[16]["ts"]
    wf = walk_forward(ds, folds=2)
    first, second = wf["folds"]

    assert (first["train_windows"], first["test_windows"]) == (0, 0)
    assert (first["purged_train_windows"], first["skipped_test_windows"]) == (8, 8)
    assert first["weight_model"] is first["oos_bracket_skill"] is first["policy_mean_r"] is None
    assert first["policy_trades"] == first["base_only_trades"] == 0
    assert (second["train_windows"], second["test_windows"]) == (16, 8)
    assert (wf["oos_bracket_skill"], wf["oos_policy_trades"], wf["oos_policy_total_r"]) == (0.4375, 8, 8.0)


@pytest.mark.parametrize("empty_set", ["train", "test"])
def test_unusable_brackets_leave_a_renderable_skipped_fold_without_a_score(empty_set):
    ds = [decision(i * 300) for i in range(16)]
    for d in (ds[:8] if empty_set == "train" else ds[8:]):
        d["decision_json"]["meta"].pop("base_rates")
    wf = walk_forward(ds, folds=1)
    fold, = wf["folds"]

    assert wf["oos_bracket_skill"] is None
    assert wf["oos_policy_total_r"] is None
    assert fold["test_windows"] == 0
    assert fold["skipped_test_windows"] == 8
    assert fold["skipped_train_windows"] == (8 if empty_set == "train" else 0)
    assert fold["purged_train_windows"] == 0
    assert fold["train_windows"] == (0 if empty_set == "train" else 8)
    lines = validation_section({"walk_forward": wf, "labelled": 16, "decisions": 16,
                                "independent_windows": 16, "method": "", "per_symbol": {}})
    header = next(i for i, line in enumerate(lines) if line.startswith("| Fold |"))
    row = dict(zip(lines[header].strip("| ").split(" | "), lines[header + 2].strip("| ").split(" | "), strict=True))
    assert row["Status"].startswith("skipped") and row["OOS skill"] == "n/a"
    assert row["Test scored"] == "0" and row["Test skipped"] == "8"


def test_partial_test_windows_contribute_only_the_observations_available():
    ds = [decision(i * 300) for i in range(16)]
    del ds[9]["decision_json"]["parsed_used"]["short_bracket"]
    ds[13]["decision_json"]["meta"].pop("base_rates")
    del ds[14]["label_json"]["long_r"]
    fold, = walk_forward(ds, folds=1)["folds"]
    assert (fold["test_windows"], fold["skipped_test_windows"], fold["test_bracket_rows"]) == (7, 1, 13)
    assert (fold["policy_windows"], fold["policy_trades"]) == (5, 5)
    assert fold["oos_bracket_skill"] == 0.4375
