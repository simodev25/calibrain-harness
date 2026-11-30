from ctb.calibration import Calibrator, fit_brackets
from ctb.db import DB
from ctb.evaluation import metrics
from ctb.evaluation.report import observations


def decision(ts):
    # Model predicts target, base predicts stop. Against target (long) and neither
    # (short), their pooled Brier minimum is at model weight 0.75.
    target = {"target_first": 1., "stop_first": 0., "neither": 0.}
    stop = {"target_first": 0., "stop_first": 1., "neither": 0.}
    return {"symbol": "X", "ts": ts, "horizon_min": 1, "qset_version": "perp-v2.0", "request_bytes": 100,
            "parsed_json": {"long_bracket": {"probs": target.copy()}, "short_bracket": {"probs": target.copy()},
                            "direction": {"p": 1.}},
            "decision_json": {"meta": {"base_rates": {"long_bracket": stop.copy(), "short_bracket": stop.copy(),
                                                    "price_higher_at_horizon": 0.5}}},
            "label_json": {"long": {"outcome": "target_first"}, "short": {"outcome": "neither"}, "return_pct": 1.}}


def test_29_scorable_windows_keep_prior_even_with_58_rows(tmp_path):
    db = DB(tmp_path / "cal.db")
    for i in range(30):
        d = decision(60 * i)
        if i == 29:
            d["parsed_json"] = {"direction": {"p": 1.}}
        db.insert("decisions", d)
    cal = Calibrator(db)
    weights = cal.refit()
    assert weights["long_bracket"] == weights["short_bracket"] == {"model": 0.5}
    bracket = cal.report["bracket"]
    assert not bracket["fitted"] and bracket["independent_windows"] == 29 and bracket["n"] == 58
    assert bracket["best_w"] == 0.75 and bracket["w"] == 0.5
    assert weights["direction"] == {"model": 1.0}  # all 30 direction answers are scorable


def test_one_scorable_side_counts_once_and_missing_sides_do_not_count():
    decisions = [decision(60 * i) for i in range(33)]
    del decisions[29]["decision_json"]["meta"]["base_rates"]["short_bracket"]  # long still counts
    del decisions[30]["label_json"]["long"]
    decisions[30]["label_json"]["short"]["outcome"] = "unknown"
    del decisions[31]["parsed_json"]["long_bracket"]["probs"]["neither"]
    decisions[31]["parsed_json"]["short_bracket"]["probs"]["target_first"] = None
    decisions[32]["label_json"] = {"unlabelable": True}

    r = fit_brackets(decisions)
    assert (r["independent_windows"], r["n"], r["fitted"]) == (30, 59, True)
    assert r["weights"] == {"model": 0.75} and r["w"] == 0.75
    assert r["brier_model"] == 0.9831  # 29 incorrect shorts (Brier 2) / 59 rows


def test_empty_brackets_return_applicable_prior():
    r = fit_brackets([], ("model", "extra"))
    assert (r["n"], r["independent_windows"], r["fitted"]) == (0, 0, False)
    assert r["weights"] == {"model": 0.5} and r["w"] == 0.5


def test_ensemble_needs_30_jointly_scorable_windows_before_replacing_primary_fit(tmp_path):
    db = DB(tmp_path / "ensemble.db")
    cal = Calibrator(db, sources_fn=lambda: ("model", "extra"))
    for i in range(31):
        d = decision(60 * i)
        if i:
            d["decision_json"]["members"] = {"extra": {
                "long_bracket": d["parsed_json"]["long_bracket"],
                "short_bracket": {"probs": {"target_first": 0., "stop_first": 0., "neither": 1.}},
            }}
        db.insert("decisions", d)
        if i == 29:
            assert cal.refit()["short_bracket"] == {"model": 0.75}
    assert cal.refit()["long_bracket"] == {"model": 0., "extra": 1.}
    assert cal.report["bracket"]["independent_windows"] == 30


def test_evaluation_bracket_weights_use_shared_fit_on_independent_windows(tmp_path):
    db = DB(tmp_path / "metrics.db")
    for i in range(30):
        d = decision(30 * i)
        if i % 2:  # overlapping decisions are scored, but do not influence the shared weight
            d["label_json"]["short"]["outcome"] = "stop_first"
        if i == 1:
            del d["parsed_json"]["short_bracket"]
        db.insert("decisions", d)

    report = metrics.compute(db)["vs_base_rates"]
    long, short = report["long_bracket"], report["short_bracket"]
    assert (long["n"], long["brier_model"], long["brier_base_rates"]) == (30, 0., 2.)
    assert (short["n"], short["brier_model"], short["brier_base_rates"]) == (29, 2., 1.0345)
    # Score the SAME best blend on each side, not each side's own optimum.
    assert long["brier_best_blend"] == 0.125 and short["brier_best_blend"] == 1.3836
    for r in (long, short):
        assert (r["independent_windows"], r["fitted"]) == (15, False)
        assert (r["best_w"], r["best_weights"]) == (0.75, {"model": 0.75})
        assert (r["w"], r["weights"]) == (0.5, {"model": 0.5})


def test_evaluation_can_report_weights_with_incomplete_bracket_records(tmp_path):
    db = DB(tmp_path / "partial.db")
    missing_label, missing_forecast = decision(0), decision(60)
    del missing_label["label_json"]["short"]
    del missing_forecast["parsed_json"]["long_bracket"]["probs"]["target_first"]
    for d in (missing_label, missing_forecast):
        db.insert("decisions", d)

    m = metrics.compute(db)
    r = m["vs_base_rates"]["long_bracket"]
    assert (r["independent_windows"], r["n"], r["w"]) == (2, 1, 0.5)
    assert m["model_quality"]["long_bracket"]["n"] == m["model_quality"]["short_bracket"]["n"] == 1


def test_unlabelable_record_cannot_reserve_a_valid_decisions_window(tmp_path):
    db = DB(tmp_path / "sampling.db")
    db.insert("decisions", {**decision(0), "label_json": {"unlabelable": True}})
    for i in range(30):
        db.insert("decisions", decision(30 + 60 * i))

    cal = Calibrator(db)
    cal.refit()
    m = metrics.compute(db)
    for r in (cal.report["bracket"], m["vs_base_rates"]["short_bracket"]):
        assert (r["independent_windows"], r["fitted"], r["weights"]) == (30, True, {"model": 0.75})


def test_dashboard_findings_handle_a_perfect_baseline_on_one_side(tmp_path):
    db = DB(tmp_path / "findings.db")
    for i in range(30):
        d = decision(30 * i)
        d["label_json"]["short"]["outcome"] = "stop_first"
        db.insert("decisions", d)

    lines = observations(metrics.compute(db))  # part of the dashboard metrics response
    short = next(line for line in lines if line.startswith("short_bracket vs"))
    assert "skill n/a" in short and "30 scores" in short and "15 independent windows" in short
