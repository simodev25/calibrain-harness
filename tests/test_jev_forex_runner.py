import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from research import jev_forex_observer as obs
from research import jev_forex_runner as runner
from research.jev_forex_budget import BudgetLedger
from research.jev_forex_observer import FX, Study
from research.jev_residual_shadow import ShadowStore
from test_jev_forex_budget import START
from test_jev_forex_observer import MARKET

RUN = "run-2027-01"
BAR = int(START.timestamp())  # 2027-01-04 08:00 UTC, inside the frozen window
CLOSE = datetime.fromtimestamp(BAR, UTC)


def observation(**changes):
    return {
        "symbol": "EURUSD.pro", "decision_id": 7, "first_seen_s": BAR + 5, "horizon_min": 240,
        "admissible": True, "market_event": True, "hard_gates_clear": True, "p_base": 0.47,
        "reference_price": 1.2, "sl_bp": 10.0, "tp_bp": 15.0,
        "state": {"last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": 0.47}},
    } | changes


def clock_at(now):
    return lambda: now


def test_snapshot_for_keeps_only_admissible_proven_fields():
    snap = runner.snapshot_for(RUN, observation(), CLOSE, MARKET)
    assert (snap.id, snap.account_id, snap.account_mode, snap.model_id, snap.tf, snap.horizon_min) == (
        "7", MARKET, "demo", "typesafe/jev-1.14", "15", 240)
    assert snap.available_at == datetime.fromtimestamp(BAR + 5, UTC)
    assert snap.has_event is True and snap.hard_gates_clear is True and snap.symmetrize is False


def test_runner_refuses_to_start_without_a_qualified_source(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        with pytest.raises(PermissionError, match="not qualified"):
            runner.require_qualified(journal, [])


def test_runner_requires_three_qualifying_closes_before_any_spend(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        for offset, count in enumerate((17, 17, 16)):
            journal.write(BAR + 900 * offset, [{"symbol": s, "status": "on_time" if i < count else "missing"}
                                               for i, s in enumerate(FX)])
        assert runner.require_qualified(journal, [BAR, BAR + 900, BAR + 1800]) is True


def test_runner_refuses_when_any_required_close_is_below_threshold(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        for offset, count in enumerate((17, 15, 17)):
            journal.write(BAR + 900 * offset, [{"symbol": s, "status": "on_time" if i < count else "missing"}
                                               for i, s in enumerate(FX)])
        with pytest.raises(PermissionError, match="not qualified"):
            runner.require_qualified(journal, [BAR, BAR + 900, BAR + 1800])


def _dispatch(tmp_path, rows, *, now, ask, book):
    with obs.Journal(tmp_path / "observer.db") as journal, ShadowStore(tmp_path / "shadow.db") as store:
        journal.write(BAR, rows)
        ids = asyncio.run(runner.dispatch_close(
            journal, store, book, Study(MARKET, FX), RUN, CLOSE, ask, clock=clock_at(now)))
        return ids, store.read(RUN)


def test_runner_persists_one_opportunity_per_admissible_pair_and_charges_only_a_and_b(tmp_path):
    charged = []

    async def ask(state, questions):
        key, = questions
        charged.append(key)
        answer = {"type": "noul", "noul": 0.45} if key == "direction" else {
            "type": "choice", "choice": "keep_base",
            "probabilities": {"revise_up": 0.2, "keep_base": 0.6, "revise_down": 0.2},
        }
        return SimpleNamespace(
            raw={"model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe", "id": f"r-{key}"},
            answers={key: answer}, usage={"cost": 0.000022218}, attempts=1,
        )

    with BudgetLedger(tmp_path / "budget.db") as book:
        ids, rows = _dispatch(tmp_path, [observation()], now=BAR + 6, ask=ask, book=book)
        summary = book.summary()
    assert ids == ["7"]
    assert sorted(charged) == ["direction", "residual_direction"]
    assert summary["known_cost_usd"] == "0.000044436"
    predictions = rows[0].predictions
    assert predictions["A"].p == 0.45 and predictions["B"].p == 0.47
    assert predictions["C"].p == 0.47 and predictions["C"].status == "ok"


def test_runner_skips_a_pair_whose_observed_state_is_not_admissible(tmp_path):
    async def ask(*_):
        raise AssertionError("an inadmissible pair must not reach the model")

    with BudgetLedger(tmp_path / "budget.db") as book:
        ids, rows = _dispatch(tmp_path, [observation(admissible=False, market_event=False)],
                              now=BAR + 6, ask=ask, book=book)
        assert book.summary()["reserved_calls"] == 0
    assert ids == [] and rows == []


def test_runner_marks_an_undispatchable_reservation_interrupted_not_charged_twice(tmp_path):
    async def ask(*_):
        raise AssertionError("a reservation outside the deadline must not call the model")

    with BudgetLedger(tmp_path / "budget.db") as book:
        ids, rows = _dispatch(tmp_path, [observation()], now=BAR + 31, ask=ask, book=book)
        assert book.summary()["reserved_calls"] == 0
    assert ids == []
    assert {rows[0].predictions[arm].status for arm in ("A", "B")} == {"interrupted"}


def test_runner_entrypoint_stays_locked_without_explicit_unlock(tmp_path, monkeypatch):
    monkeypatch.delenv("JEV_FOREX_RUN_APPROVED", raising=False)
    with pytest.raises(PermissionError, match="not approved"):
        runner.main(["--run-id", RUN, "--journal", str(tmp_path / "o.db"),
                     "--store", str(tmp_path / "s.db"), "--budget", str(tmp_path / "b.db"),
                     "--market-id", MARKET, "--first-close", str(BAR), "--closes", "3"])
