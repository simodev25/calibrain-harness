import pytest

from ctb.backtest.report import performance, forecast_verdict, make_report


def test_zero_is_known_and_drawdown_uses_only_chronological_closes():
    rows = [{"exit_ms": 400, "net_r": -2, "status": "closed"},
            {"exit_ms": 100, "net_r": 1, "status": "closed"},
            {"status": "indeterminate"},
            {"exit_ms": 200, "net_r": 0, "status": "closed"}]
    r = performance(rows)
    assert r["net_r"] == -1 and r["drawdown_r"] == 2 and r["closed"] == 3 and r["indeterminate"] == 1
    assert r["curve"] == [[100, 1], [200, 1], [400, -1]]
    assert performance([{"status": "no_trade"}])["net_r"] == 0
    assert performance([{"status": "indeterminate"}])["net_r"] is None


def test_forecast_does_not_promote_insufficient_or_inconclusive_results():
    assert forecast_verdict([(1, 2)] * 29)["verdict"] == "insufficient"
    assert forecast_verdict([(1, 2), (2, 1)] * 15)["verdict"] == "inconclusive"
    assert forecast_verdict([(1, 2)] * 30)["verdict"] == "skill"


def test_provider_failure_never_turns_an_unknown_decision_into_known_zero():
    r = make_report([{"at_ms": 100, "model_status": "invalid", "action": None}], None, 1)
    assert r["partial"]
    assert r["segments"]["all"]["scenarios"]["original"]["net_r"] is None


def test_unprocessed_control_is_unknown_but_observed_flat_is_zero():
    row = {"at_ms": 100, "model_status": "ok", "outcomes": {
        k: {"status": "no_trade"} for k in ("original", "positive_explore", "reference")
    }}
    r = make_report([row], 200, 2, candidates=(100, 200))
    assert r["segments"]["control"]["scenarios"]["original"]["net_r"] is None
    assert r["segments"]["control"]["scenarios"]["original"]["partial"]
    assert r["segments"]["tuning"]["scenarios"]["original"]["net_r"] == 0
    assert not r["segments"]["tuning"]["scenarios"]["original"]["partial"]
