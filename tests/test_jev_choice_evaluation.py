import json
from datetime import UTC, date, datetime, timedelta

import pytest

from research import jev_choice_evaluation as ev
from research.jev_choice_shadow import (
    ChoiceOpportunity, ChoiceOutcome, ChoicePrediction, ChoiceShadowStore, ChoiceSnapshot,
)
from test_jev_forex_observer import MARKET

RUN = "choice-2027-01"
SESSIONS = tuple(date(2027, 1, day) for day in (
    4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22, 25, 26, 27, 28, 29,
))
CLOSES_AT = datetime(2027, 1, 29, 23, tzinfo=UTC)
AS_OF = datetime(2027, 1, 30, 6, tzinfo=UTC)


def frozen_run(**changes):
    return ev.FrozenChoiceRun(
        changes.get("id", RUN), changes.get("session_dates", SESSIONS),
        changes.get("closes_at", CLOSES_AT),
        **{k: v for k, v in changes.items() if k not in ("id", "session_dates", "closes_at")},
    )


def close_of(day):
    return datetime.combine(SESSIONS[day], datetime.min.time(), tzinfo=UTC) + timedelta(hours=8)


def opportunity(index, *, day=0, close=None, p_base=0.5, p_choice=0.5, direction=1, status="ok",
                cost="0.00002", latency=100.0, run_id=RUN, symbol="EURUSD.pro"):
    close = close or close_of(day)
    shot = ChoiceSnapshot(
        id=str(index), symbol=symbol, account_id=MARKET, account_mode="demo",
        model_id="typesafe/jev-1.14", tf="15", horizon_min=240,
        bar_close_at=close, available_at=close + timedelta(seconds=5),
        state={"last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": p_base}},
        p_base=p_base, reference_price=1.2, events=("range_break_up",), hard_gates=(),
        quality_gates=(), model_drift=False, quote={"bid": 1.2, "ask": 1.2},
    )
    answered = status == "ok"
    pred = ChoicePrediction(status, p_choice if answered else None,
                            close + timedelta(seconds=7) if answered else None,
                            cost_usd=cost if answered else None, latency_ms=latency)
    outcome = None
    if answered:
        mature = close + timedelta(minutes=240)
        outcome = ChoiceOutcome(mature + timedelta(seconds=3), mature.timestamp() + 2,
                                1.2, 1.2, 1.2, direction)
    return ChoiceOpportunity(run_id, shot, close + timedelta(seconds=30), pred, outcome)


def rows_per_day(count=5, **kwargs):
    return [opportunity(day * 100 + i, day=day, **kwargs)
            for day in range(len(SESSIONS)) for i in range(count)]


def test_not_ready_before_every_window_matures():
    assert ev.evaluate(frozen_run(), rows_per_day(), as_of=CLOSES_AT - timedelta(days=1)).status == "not_ready"


def test_non_interpretable_when_coverage_or_days_are_insufficient():
    thin = [opportunity(i, day=0, p_choice=0.9, direction=1) for i in range(20)]
    assert ev.evaluate(frozen_run(), thin, as_of=AS_OF).status == "non_interpretable"

    answered = rows_per_day(p_choice=0.9, direction=1)
    unanswered = [opportunity(9000 + day, day=day, status="error") for day in range(19)]
    result = ev.evaluate(frozen_run(), answered + unanswered, as_of=AS_OF)
    assert result.status == "non_interpretable"
    assert result.coverage.answered == len(answered)


def test_promising_when_choice_clearly_beats_the_baseline():
    result = ev.evaluate(frozen_run(), rows_per_day(p_base=0.5, p_choice=0.9, direction=1), as_of=AS_OF)
    assert result.status == "promising"
    assert result.brier.mean == pytest.approx(-0.24)  # (0.9-1)^2 - (0.5-1)^2
    assert result.brier.upper < 0
    assert result.coverage.scored_days == len(SESSIONS)


def test_degrading_when_choice_clearly_loses_to_the_baseline():
    result = ev.evaluate(frozen_run(), rows_per_day(p_base=0.5, p_choice=0.1, direction=1), as_of=AS_OF)
    assert result.status == "degrading"
    assert result.brier.lower > 0


def test_neutral_when_the_interval_contains_zero():
    good = [opportunity(day * 100 + i, day=day, p_base=0.5, p_choice=0.9, direction=1)
            for day in range(10) for i in range(5)]
    bad = [opportunity(10000 + day * 100 + i, day=day + 10, p_base=0.5, p_choice=0.3, direction=1)
           for day in range(10) for i in range(5)]
    result = ev.evaluate(frozen_run(), good + bad, as_of=AS_OF)
    assert result.status == "neutral"
    assert result.brier.lower <= 0 <= result.brier.upper


def test_reports_paired_log_loss_crossings_calibration_and_operations():
    rows = [
        opportunity(1, day=0, p_base=0.5, p_choice=0.6, direction=1, cost="0.00003", latency=120.0),
        opportunity(2, day=1, p_base=0.5, p_choice=0.4, direction=0, cost="0.00001", latency=80.0),
        opportunity(3, day=2, p_base=0.5, p_choice=0.5, direction=1, status="error", latency=50.0),
    ]
    result = ev.evaluate(frozen_run(min_scored_days=2, min_response_coverage=0.5, min_label_coverage=0.5),
                         rows, as_of=AS_OF)
    assert result.coverage == ev.Coverage(3, 2, 2, 2)
    assert result.log_loss.n == 2 and result.log_loss.mean is not None
    assert result.crossings == {"choice_up": 1, "choice_down": 1, "base_up": 0, "base_down": 0}
    assert result.calibration[6].count == 1 and result.calibration[6].observed == pytest.approx(1.0)
    assert result.operations == {"errors": 1, "latency_mean_ms": pytest.approx(250 / 3), "cost_usd": "0.00004"}


def test_rejects_a_duplicate_opportunity():
    duplicate = opportunity(1, day=0)
    with pytest.raises(ValueError, match="out-of-window, duplicate, or foreign"):
        ev.evaluate(frozen_run(), [duplicate, duplicate], as_of=AS_OF)


def test_rejects_a_foreign_run_id():
    with pytest.raises(ValueError, match="out-of-window, duplicate, or foreign"):
        ev.evaluate(frozen_run(), [opportunity(1, day=0, run_id="other-run")], as_of=AS_OF)


def test_rejects_a_close_outside_the_frozen_sessions():
    outside = opportunity(1, close=datetime(2027, 2, 1, 8, tzinfo=UTC))
    with pytest.raises(ValueError, match="out-of-window, duplicate, or foreign"):
        ev.evaluate(frozen_run(), [outside], as_of=AS_OF)


def test_rejects_a_run_that_is_not_the_frozen_shape():
    with pytest.raises(ValueError, match="invalid frozen Choice run"):
        ev.FrozenChoiceRun(RUN, SESSIONS[:19], CLOSES_AT)
    with pytest.raises(ValueError, match="invalid frozen Choice run"):
        ev.FrozenChoiceRun(RUN, SESSIONS, CLOSES_AT.replace(tzinfo=None))


def test_evaluation_cli_reports_a_verdict_for_an_empty_store(tmp_path, capsys):
    store_path = tmp_path / "store.db"
    with ChoiceShadowStore(store_path):
        pass
    code = ev.main(["--run-id", RUN, "--store", str(store_path),
                    "--session-dates", ",".join(day.isoformat() for day in SESSIONS),
                    "--closes-at", "2027-01-29T23:00:00+00:00",
                    "--as-of", "2027-01-30T06:00:00+00:00"])
    printed = json.loads(capsys.readouterr().out)
    assert code == 0 and printed["status"] == "non_interpretable"
