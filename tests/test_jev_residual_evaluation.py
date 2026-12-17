from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from research import jev_residual_evaluation as study
from research.jev_residual_shadow import Opportunity, Prediction, ShadowStore, record_opportunity
from test_jev_residual_shadow import START, choice_answer, snapshot

CLOSE = START + timedelta(days=19, hours=12)


def frozen(**changes):
    return study.FrozenRun(**({
        "id": "run", "session_dates": tuple((START + timedelta(days=i)).date() for i in range(20)),
        "closes_at": CLOSE, "min_response_coverage": 0.5,
        "min_path_coverage": 0.5, "min_scored_days": 1,
        "bootstrap_draws": 500,
    } | changes))


def opportunity(id="a", day=0, probabilities=(0.4, 0.6, 0.4), *, stop=10, hour=0):
    opened = START + timedelta(days=day, hours=hour)
    row = snapshot(id, bar_close_at=opened, available_at=opened, sl_bp=stop, p_base=probabilities[2])
    predictions = {
        arm: Prediction("error") if probability is None else Prediction("ok", probability, opened)
        for arm, probability in zip(("A", "B", "C"), probabilities)
    }
    return Opportunity("run", row, opened, predictions)


def outcome(row, *, direction=1, long_r=0.4, short_r=-0.2):
    return study.Outcome(row.snapshot.bar_close_at + timedelta(hours=4), direction, long_r, short_r)


def evaluate(rows, labels, *, run=None, at=CLOSE + timedelta(hours=4)):
    return study.evaluate(run or frozen(), rows, labels, as_of=at)


def test_evaluate_never_scores_before_close_or_final_horizon():
    row = opportunity("last", 19, hour=11)
    labels = {"last": outcome(row)}
    for at in (CLOSE - timedelta(seconds=1), CLOSE + timedelta(hours=2)):
        result = evaluate([row], labels, at=at)
        assert result.status == "not_ready"
        assert result.brier is result.nominal is result.stress is None


def test_evaluate_separates_label_path_response_and_direction_coverage():
    rows = [opportunity(), opportunity("b", 1, probabilities=(None, 0.5, 0.7)),
            opportunity("c", 2, probabilities=(0.3, None, 0.6))]
    result = evaluate(rows, {"a": outcome(rows[0]), "b": outcome(rows[1]),
                             "c": outcome(rows[2], long_r=None, short_r=None)})
    assert result.coverage.opportunities == result.coverage.labels == 3
    assert result.coverage.paths == 2
    assert result.coverage.valid == {"A": 2, "B": 2, "C": 3}
    assert result.coverage.path_pairs == {"B-A": 1, "B-C": 2}
    assert result.brier["B-A"].n == 1
    assert result.brier["B-A"].mean == pytest.approx(-0.2)
    assert result.brier["B-C"].n == 2
    assert result.direction_disagreements == {"B-A": 1, "B-C": 1}
    assert result.nominal.means == pytest.approx({"A": -0.1, "B": 0.2, "C": 0.1})
    assert result.stress.means == pytest.approx({"A": -0.15, "B": 0.15, "C": 0})


@pytest.mark.parametrize("skew", [timedelta(seconds=-1), timedelta(days=40)])
def test_evaluate_ignores_outcome_not_available_at_its_real_time(skew):
    row = opportunity()
    label = outcome(row)
    result = evaluate([row], {"a": replace(label, available_at=label.available_at + skew)})
    assert result.coverage.paths == result.coverage.labels == 0
    assert result.status == "inconclusive"
    assert result.nominal is result.stress is None


def test_evaluate_bootstraps_paired_utc_days_not_individual_trades():
    rows = [opportunity("a", stop=20), opportunity("b", stop=20),
            opportunity("c", 1, stop=20), opportunity("d", 1, stop=20)]
    labels = {row.snapshot.id: outcome(row, long_r=score, short_r=0) for row, score in
              zip(rows, (3, -1, 3, -1))}
    result = evaluate(rows, labels, run=frozen(min_scored_days=2))
    # Each day contains +3 and -1; sampling individual rows could sample only losers.
    assert result.nominal.lower == pytest.approx({"B": 1, "B-A": 1, "B-C": 1})
    assert result.status == "advance"


@pytest.mark.parametrize(("a", "c", "stop"), [(0.6, 0.4, 10), (0.5, 0.4, 2)])
def test_evaluate_does_not_advance_when_one_required_comparison_fails(a, c, stop):
    rows = [opportunity(probabilities=(a, 0.6, c), stop=stop),
            opportunity("b", 1, probabilities=(a, 0.6, c), stop=stop)]
    result = evaluate(rows, {row.snapshot.id: outcome(row) for row in rows})
    assert result.nominal.lower["B"] > 0
    assert result.status == "do_not_advance"


def test_evaluate_stress_can_remove_only_one_paired_improvement():
    rows = [opportunity(f"{day}-{side}", day, probabilities=p, stop=stop, hour=hour)
            for day in (0, 1)
            for side, p, stop, hour in (("x", (0.5, 0.6, 0.4), 4, 0), ("y", (0.6, 0.5, 0.4), 20, 5))]
    labels = {row.snapshot.id: outcome(row, long_r=0.4 if row.snapshot.sl_bp == 4 else 0.23, short_r=-1)
              for row in rows}
    result = evaluate(rows, labels)
    assert result.nominal.lower["B-A"] > 0
    assert result.stress.lower["B"] > 0
    assert result.stress.lower["B-A"] < 0 and result.stress.lower["B-C"] > 0
    assert result.status == "do_not_advance"


def test_evaluate_insufficient_responses_or_days_suppress_economic_results():
    row = opportunity(probabilities=(None, 0.6, 0.4))
    labels = {"a": outcome(row)}
    for run in (frozen(), frozen(min_response_coverage=0, min_scored_days=2)):
        result = evaluate([row], labels, run=run)
        assert result.status == "inconclusive"
        assert result.coverage.paths == 1
        assert result.nominal is result.stress is None


def test_evaluate_rejects_mixed_runs_and_duplicate_ids():
    row = opportunity()
    for rows in ([replace(row, run_id="other")], [row, row]):
        with pytest.raises(ValueError):
            evaluate(rows, {})


def test_evaluate_maturity_uses_four_elapsed_hours_across_spring_forward():
    ny = ZoneInfo("America/New_York")
    opened = datetime(2027, 3, 14, 0, 30, tzinfo=ny)  # 05:30 UTC
    row = opportunity()
    row = replace(row, snapshot=replace(row.snapshot, bar_close_at=opened, available_at=opened), deadline=opened)
    run = frozen(
        session_dates=tuple((opened.date() - timedelta(days=i)) for i in reversed(range(20))),
        closes_at=datetime(2027, 3, 14, 6, tzinfo=UTC),
    )
    assert evaluate([row], {}, run=run, at=datetime(2027, 3, 14, 9, tzinfo=UTC)).status == "not_ready"


def test_evaluate_admits_predeclared_deadline_after_closure():
    at = CLOSE - timedelta(seconds=1)
    row = opportunity("last")
    row = replace(row, snapshot=replace(row.snapshot, bar_close_at=at, available_at=at),
                  deadline=CLOSE + timedelta(seconds=30))
    result = evaluate([row], {"last": outcome(row)})
    assert result.coverage.paths == 1


def test_evaluate_cannot_advance_without_predictions_on_the_proven_paths():
    rows = [opportunity("a", probabilities=(None, 0.6, 0.4)),
            opportunity("b", 1, probabilities=(None, 0.6, 0.4)),
            opportunity("c", 1), opportunity("d", 2)]
    labels = {row.snapshot.id: outcome(row) for row in rows[:2]}
    result = evaluate(rows, labels)
    assert result.coverage.valid["A"] == result.coverage.paths == 2
    assert result.coverage.path_pairs == {"B-A": 0, "B-C": 2}
    assert result.status == "inconclusive"
    assert result.nominal is None


def test_evaluate_does_not_infer_confidence_from_a_single_scored_day():
    row = opportunity()
    result = evaluate([row], {"a": outcome(row)}, run=frozen(min_scored_days=1))
    assert result.status == "inconclusive"
    assert result.nominal is None


def test_evaluate_choice_from_journal_keeps_failed_predictions_in_economic_denominator(tmp_path):
    path = tmp_path / "study.db"
    with ShadowStore(path) as store:
        for day, answer in enumerate((choice_answer(0, 0, 1), 0.02)):
            row = snapshot(str(day), day * 1440, p_base=0.48)
            row.state["historical_base_rates"]["price_higher_at_horizon"] = 0.48
            record_opportunity(
                "run", row, store=store, deadline=row.available_at,
                ask=lambda arm, *_: ((0.4 if arm == "A" else answer), row.available_at),
            )
    with ShadowStore(path) as store:
        rows = store.read("run")
    labels = {row.snapshot.id: outcome(row) for row in rows}
    assert evaluate(rows, labels, at=CLOSE - timedelta(seconds=1)).status == "not_ready"
    result = evaluate(rows, labels)
    assert result.coverage.valid == {"A": 2, "B": 1, "C": 2}
    assert result.coverage.paths == result.coverage.opportunities == 2
    assert result.brier["B-C"].n == 1
    assert result.brier["B-C"].mean == pytest.approx(-0.094)
    assert result.nominal.means == pytest.approx({"A": -0.2, "B": 0.2, "C": -0.2})
    assert result.stress.means["B"] == pytest.approx(0.15)
