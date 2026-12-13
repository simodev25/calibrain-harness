"""Checks against synthetic opportunities only; no broker, runner or data access."""

from datetime import date, timedelta
from math import e, sqrt
from statistics import NormalDist

import pytest

from research.lab.statistics import block_test, curve, holm, metrics, selection_diagnostics


def _row(day, side=None, net=None, notional=None):
    return {"day": day, "side": side, "net": net, "notional": notional}


def test_metrics_distinguish_abstentions_break_evens_and_unknown_exits():
    rows = [
        _row("2024-12-26", 0, 0.0),
        _row("2024-12-27", 1, 50.0, 300.0),
        _row("2024-12-30", 1, 0.0, 300.0),
        _row("2024-12-31", -1, None, 250.0),
        _row("2025-01-02", -1, -25.0, 250.0),
    ]
    score = metrics(rows, capital=1_000)

    assert score["observations"] == 4
    assert score["coverage"] == 0.8
    assert score["trades"] == 3
    assert score["active_weeks"] == 2  # December 30 and January 2 share an ISO week.
    assert score["net_usd"] == 25.0
    assert score["net_return"] == 0.025
    assert score["mean_usd"] == 6.25
    assert score["expectancy_usd"] == pytest.approx(25 / 3)
    assert score["profit_factor"] == 2.0
    assert score["max_drawdown"] == pytest.approx(1 / 42)
    assert score["sharpe"] == pytest.approx(sqrt(252) * 6.25 / sqrt(2968.75 / 3))
    assert score["sortino"] == pytest.approx(sqrt(252) / 2)
    assert score["calmar"] == pytest.approx(66.15)
    assert score["turnover"] == pytest.approx(2.2)  # Counts known entry even when exit is unknown.


def test_unknown_sample_and_observed_cash_do_not_have_the_same_score():
    unknown = metrics([_row("2025-01-02")])
    cash = metrics([_row("2025-01-02", 0, 0.0), _row("2025-01-03", 0, 0.0)])

    assert unknown["observations"] == 0 and unknown["coverage"] == 0.0
    assert unknown["net_usd"] is unknown["mean_usd"] is unknown["max_drawdown"] is None
    assert unknown["turnover"] is None
    assert cash["observations"] == 2 and cash["coverage"] == 1.0
    assert cash["net_usd"] == cash["max_drawdown"] == cash["turnover"] == 0.0
    assert cash["sharpe"] is cash["sortino"] is cash["calmar"] is None
    assert cash["profit_factor"] is cash["expectancy_usd"] is None


def test_missing_fill_notional_cannot_be_reported_as_zero_turnover():
    score = metrics([_row("2025-01-02", -1, -25.0)])
    assert score["trades"] == 1
    assert score["turnover"] is None


def test_curve_leaves_null_gap_and_draws_down_from_starting_capital():
    rows = [
        _row("2025-01-02", -1, -10.0, 50.0),
        _row("2025-01-03", 1, None, 50.0),
        _row("2025-01-06", 1, 20.0, 50.0),
        _row("2025-01-07", -1, -33.0, 50.0),
    ]
    assert curve(rows, capital=100) == [
        ["2025-01-02", 90.0, 0.1],
        ["2025-01-03", None, None],
        ["2025-01-06", 110.0, 0.0],
        ["2025-01-07", 77.0, 0.3],
    ]


def _weekly(values):
    monday = date(2024, 12, 23)
    return {(monday + timedelta(weeks=i)).isoformat(): value for i, value in enumerate(values)}


def test_bootstrap_uses_four_week_windows_and_a_centered_one_sided_tail():
    values = _weekly([1, 2, 4, 8, 16, 32, 64, 128])
    positive = block_test(values, seed=15)
    assert positive == block_test(dict(reversed(list(values.items()))), seed=15)
    # Moving block means: 3.75, 7.5, 15, 30, 60. Averaging two blocks
    # has about 4% mass on each extreme; none exceeds twice 31.875.
    assert positive["blocks"] == 5
    assert positive["mean_usd"] == 31.875
    assert (positive["low"], positive["high"]) == (3.75, 60.0)
    assert positive["p"] == pytest.approx(1 / 2001)
    negative = block_test({day: -value for day, value in values.items()}, seed=15)
    assert negative["p"] == 1.0
    assert (negative["low"], negative["high"]) == (-60.0, -3.75)


def test_bootstrap_estimates_mean_per_paired_day_not_mean_of_weekly_means():
    values = _weekly([10, 0, 0, 0, 0, 0, 0, 0])
    values.update({f"2024-12-{day}": 10 for day in range(24, 28)})
    result = block_test(values, seed=15)
    assert result["observations"] == 12
    assert result["mean_usd"] == pytest.approx(50 / 12)
    # Largest resample is two copies of the first block: $100, 16 opportunities.
    assert (result["low"], result["high"]) == (0.0, 6.25)


def test_bootstrap_neither_zero_fills_nor_compresses_a_missing_calendar_week():
    values = _weekly([1, 2, 4, 8, None, 16, 32, 64, 128])
    result = block_test(values, seed=15)
    assert result == block_test({day: v for day, v in values.items() if v is not None}, seed=15)
    assert (result["weeks"], result["observed_weeks"], result["blocks"]) == (9, 8, 6)
    assert result["mean_usd"] == 31.875
    assert result["p"] is not None


@pytest.mark.parametrize("values,mean,reason", [
    ({}, None, "no_observations"),
    (_weekly([None] * 12), None, "no_observations"),
    (_weekly([None, -1, 1] * 3), 0.0, "insufficient_observed_weeks"),
    (_weekly([0] * 8), 0.0, "degenerate_bootstrap"),
    (_weekly([2.2] * 8), 2.2, "degenerate_bootstrap"),
    (_weekly([0, 1] * 4), 0.5, "degenerate_bootstrap"),
])
def test_bootstrap_returns_no_inference_without_enough_distinct_block_evidence(values, mean, reason):
    score = block_test(values)
    assert score["mean_usd"] == mean
    assert score["low"] is score["high"] is score["p"] is None
    assert score["reason"] == reason


def test_bootstrap_does_not_treat_roundoff_as_evidence_with_unequal_week_counts():
    start = date(2025, 1, 6)
    values = {
        (start + timedelta(weeks=w, days=d)).isoformat(): (0.1, 0.8)[d % 2]
        for w in range(8)
        for d in range(4 if w == 0 else 2)
    }
    # Every weekly subtotal has the same exact binary-rational mean. The
    # differing observation counts can still round to different float means.
    score = block_test(values)
    assert score["mean_usd"] == pytest.approx(0.45)
    assert score["low"] is score["high"] is score["p"] is None
    assert score["reason"] == "degenerate_bootstrap"


def test_holm_counts_unavailable_slots_and_preserves_step_down_monotonicity():
    adjusted = holm({"second": 0.019, "missing": None, "large": 0.8, "third": 0.02, "first": 0.01})
    assert adjusted == pytest.approx({
        "second": 0.076, "missing": None, "large": 1.0, "third": 0.076, "first": 0.05,
    })


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1])
def test_holm_rejects_invalid_p_instead_of_allowing_it_to_pass(value):
    with pytest.raises(ValueError):
        holm({"invalid": value})


def test_dsr_uses_unannualized_weekly_sharpe_and_all_six_frozen_trials():
    panels = {"a": _weekly([1, 3] * 8), "b": _weekly([0, 2] * 8), "undefined": _weekly([0] * 16)}
    score = selection_diagnostics(panels, trial_count=6)

    # Both symmetric two-point weekly distributions have skewness 0 and
    # Pearson kurtosis 1; sample volatility is sqrt(16/15) for both.
    gauss = NormalDist()
    gamma = 0.5772156649015329
    sigma_trial = sqrt(15 / 32)
    benchmark = sigma_trial * ((1 - gamma) * gauss.inv_cdf(5 / 6) + gamma * gauss.inv_cdf(1 - 1 / (6 * e)))
    assert score["trial_count"] == 6
    assert score["dsr_benchmark"] == pytest.approx(benchmark)
    assert score["dsr"]["b"] == pytest.approx(gauss.cdf((sqrt(15 / 16) - benchmark) * sqrt(15)))
    assert score["dsr"]["a"] > score["dsr"]["b"]
    assert score["dsr"]["undefined"] is None
    assert score["dsr_reasons"]["undefined"] == "zero_weekly_variance"
    assert score["pbo"] is None  # The CSCV universe itself is only partly supplied.
    assert score["pbo_reason"] == "incomplete_trial_family"


def test_dsr_does_not_assume_zero_selection_penalty_with_one_estimable_trial():
    panels = {"a": _weekly([1, 3] * 8), "unknown": _weekly([None] * 16)}
    score = selection_diagnostics(panels, trial_count=6)
    assert score["dsr_benchmark"] is None
    assert score["dsr"] == {"a": None, "unknown": None}
    assert score["dsr_reasons"]["a"] == "insufficient_trial_sharpes"
    assert score["dsr_reasons"]["unknown"] == "insufficient_complete_weeks"


def test_cscv_uses_all_70_four_of_eight_dated_block_splits():
    a = [1, 3] * 4 + [-2, 0] * 4
    panels = {"a": _weekly(a), "b": _weekly([-v for v in a])}
    score = selection_diagnostics(panels, trial_count=2)

    # Four positive and four negative blocks. The IS winner remains the OOS
    # winner only for the 6*6 allocations with two positive blocks per half.
    assert score["cscv_block_weeks"] == [2] * 8
    assert score["cscv_splits"] == 70
    assert score["pbo"] == pytest.approx(34 / 70)
    assert score["pbo_reason"] is None


def test_cscv_preserves_calendar_blocks_even_when_whole_weeks_are_omitted():
    a = _weekly([2, 4] * 4 + [None] * 8 + [2, 4] * 4)
    b = {d: -v if v is not None else None for d, v in a.items()}
    panels = {"a": a, "b": b}
    dropped = {key: {d: v for d, v in panel.items() if v is not None} for key, panel in panels.items()}
    score = selection_diagnostics(panels, trial_count=2)
    assert score == selection_diagnostics(dropped, trial_count=2)
    assert score["cscv_block_weeks"] == [3, 3, 2, 0, 0, 2, 3, 3]
    assert score["pbo"] is None
    assert score["pbo_reason"] == "empty_cscv_block"


def test_cscv_requires_all_scheduled_days_to_be_known_in_a_common_week():
    a = _weekly([1, 2] * 4)
    b = _weekly([-1, -2] * 4)
    a["2024-12-24"] = 0.0  # Known abstention in a; absent data for b, not zero.
    score = selection_diagnostics({"a": a, "b": b}, trial_count=2)
    assert score["complete_weeks"] == {"a": 8, "b": 7}
    assert score["cscv_block_weeks"] == [0] + [1] * 7
    assert score["pbo"] is None


@pytest.mark.parametrize("flat", [True, False], ids=["zero-split-variance", "unresolved-selection-ties"])
def test_cscv_does_not_silently_drop_undefined_trials_or_splits(flat):
    a = _weekly([1, 3] * 8)
    b = _weekly([0] * 16) if flat else a
    score = selection_diagnostics({"a": a, "b": b}, trial_count=2)
    assert score["pbo"] is None
    assert score["pbo_reason"] == "undefined_cscv_splits"
    assert score["cscv_splits"] == 0
    assert score["dsr_benchmark"] is None


def test_selection_does_not_turn_rounded_sharpe_ties_into_a_unique_winner():
    # Merely rescaling the same outcomes cannot change Sharpe or identify
    # a winner. Decimal floats can otherwise introduce a tie-breaking ULP.
    a = _weekly([1, 3] * 8)
    b = {day: value / 10 for day, value in a.items()}
    score = selection_diagnostics({"a": a, "b": b}, trial_count=2)
    assert score["dsr"] == {"a": None, "b": None}
    assert score["dsr_benchmark"] is None
    assert score["pbo"] is None
    assert score["cscv_undefined_splits"]["tied_is_winners"] == 70
