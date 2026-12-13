from dataclasses import replace

from ctb.backtest.history import Candle, MINUTE
from scripts.laya_eurusd_study import make_example, non_overlapping
from test_backtest_jobs import dataset


def test_export_labels_both_sides_without_model_answers_or_future_input():
    d = dataset()
    at = d.candidates[0]
    d = replace(d, bars={"1": (
        Candle(at - MINUTE, at, 100, 103, 97, 100, 20, 1),
        Candle(at, at + MINUTE, 100, 100.25, 100, 100.2, 20, 1),
        Candle(at + MINUTE, at + 2 * MINUTE, 100.2, 100.25, 100.2, 100.25, 20, 1),
    )})
    state = {"last_price": 100, "trade_plan": {"max_holding_minutes": 2,
             "long_stop_pct_below_entry": .1, "long_target_pct_above_entry": .2}}
    meta = {"price": 100, "horizon_min": 2, "sl_bp": 10, "tp_bp": 20}
    row, status = make_example(d, at, at + 3 * MINUTE, state, meta)
    assert status == "labeled"
    assert row["expected"] == {"long_bracket": "target_first", "short_bracket": "stop_first"}
    assert "100.25" not in row["state"]
    assert set(row["questions"]) == set(row["expected"])
    assert make_example(d, at, at + 2 * MINUTE, state, meta) == (None, "boundary")
    assert make_example(replace(d, bars={"1": d.bars["1"][:-1]}), at, at + 3 * MINUTE,
                        state, meta) == (None, "missing_m1")
    both = replace(d.bars["1"][1], low=99.75)
    assert make_example(replace(d, bars={"1": (both, d.bars["1"][2])}), at, at + 3 * MINUTE,
                        state, meta) == (None, "ambiguous")


def test_test_windows_never_overlap_and_keep_both_sides_together():
    rows = [{"at_ms": 10, "mature_ms": 20}, {"at_ms": 18, "mature_ms": 25},
            {"at_ms": 20, "mature_ms": 26}, {"at_ms": 27, "mature_ms": 40}]
    assert list(non_overlapping(rows)) == [rows[i] for i in (0, 2, 3)]


def test_m5_sensitivity_requires_every_bar_and_refuses_same_bar_double_hit():
    d = dataset()
    at = d.candidates[0]
    step = 5 * MINUTE
    clear = Candle(at, at + step, 100, 100.25, 100, 100.2, 20, 1)
    last = Candle(at + step, at + 2 * step, 100.2, 100.25, 100.2, 100.25, 20, 1)
    d = replace(d, bars={"5": (clear, last)})
    state = {"last_price": 100, "trade_plan": {"max_holding_minutes": 10,
             "long_stop_pct_below_entry": .1, "long_target_pct_above_entry": .2}}
    meta = {"price": 100, "horizon_min": 10, "sl_bp": 10, "tp_bp": 20}
    row, status = make_example(d, at, at + 3 * step, state, meta, label_minutes=5)
    assert status == "labeled"
    assert row["expected"] == {"long_bracket": "target_first", "short_bracket": "stop_first"}
    assert make_example(replace(d, bars={"5": (clear,)}), at, at + 3 * step, state, meta,
                        label_minutes=5) == (None, "missing_m5")
    assert make_example(replace(d, bars={"5": (replace(clear, low=99.75), last)}), at,
                        at + 3 * step, state, meta, label_minutes=5) == (None, "ambiguous")


def test_recorded_jev_is_kept_separate_from_model_inputs():
    from ctb.kairos.questions import build_questions
    from scripts.laya_eurusd_recheck import recorded_example

    at = 1_700_000_000_000
    times = (2, 20, 10)
    state = {"last_price": 100, "trade_plan": {"max_holding_minutes": times[0],
             "long_stop_pct_below_entry": .1, "long_target_pct_above_entry": .2}}
    p = {"neither": .1, "stop_first": .2, "target_first": .7}
    answers = {k: {"probs": p} for k in ("long_bracket", "short_bracket")}
    step = {"model_status": "ok", "at_ms": at, "mature_ms": at + 2 * MINUTE, "forecast": {
        "label_json": {k: {"ambiguous": False, "outcome": "stop_first"} for k in ("long", "short")},
        "decision_json": {"meta": {"base_rates": dict.fromkeys(answers, p)}},
        "parsed_json": answers,
    }}
    saved = {"state": state, "questions": build_questions(times[2], times[1], times[0])}
    item = recorded_example(step, saved, at + 3 * MINUTE)
    assert set(item["input"]) == {"state", "questions"}
    assert set(item["expected"]) == set(item["jev"]) == set(item["input"]["questions"])
    step["forecast"]["label_json"]["short"]["ambiguous"] = True
    assert recorded_example(step, saved, at + 3 * MINUTE) is None
