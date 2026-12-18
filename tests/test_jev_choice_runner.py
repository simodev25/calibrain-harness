import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from research import jev_choice_runner as runner
from research import jev_forex_observer as obs
from research.jev_choice_budget import ChoiceBudgetLedger
from research.jev_choice_shadow import ChoiceShadowStore
from research.jev_forex_observer import Study
from test_jev_choice_budget import START
from test_jev_forex_observer import MARKET

RUN = "choice-2027-01"
BAR = int(START.timestamp())  # 2027-01-04 08:00 UTC, inside the frozen window
CLOSE = datetime.fromtimestamp(BAR, UTC)

VALID_RAW = {"model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe", "id": "req-1"}
VALID_ANSWER = {"type": "choice", "choice": "revise_up",
                "probabilities": {"revise_down": 0.2, "keep_base": 0.2, "revise_up": 0.6}}


def observation(**changes):
    return {
        "symbol": "EURUSD.pro", "decision_id": 7, "first_seen_s": BAR + 5, "horizon_min": 240,
        "admissible": True, "market_event": True, "hard_gates_clear": True, "p_base": 0.47,
        "reference_price": 1.2, "sl_bp": 10.0, "tp_bp": 15.0,
        "events": ["range_break_up"], "hard_gates": [],
        "quality_gates": ["model drift detected (direction)"], "model_drift": True,
        "quote": {"source_time_s": BAR + 4, "seen_s": BAR + 5, "bid": 1.1999, "ask": 1.2001},
        "state": {"instrument": "EURUSD.pro", "last_price": 1.2,
                  "historical_base_rates": {"price_higher_at_horizon": 0.47}},
    } | changes


def reply(**changes):
    return SimpleNamespace(
        raw=VALID_RAW | changes.get("raw", {}),
        answers={"residual_direction": changes.get("answer", VALID_ANSWER)},
        usage=changes.get("usage", {"cost": 0.000022218}),
        attempts=changes.get("attempts", 1),
    )


def clock_at(now):
    return lambda: now


def dispatch(tmp_path, row, *, now, ask):
    with ChoiceBudgetLedger(tmp_path / "budget.db") as book, ChoiceShadowStore(tmp_path / "shadow.db") as store:
        sid = asyncio.run(runner.dispatch_choice(row, CLOSE, store, book, RUN, ask,
                                                 market_id=MARKET, clock=clock_at(now)))
        return sid, store.read(RUN), book.summary()


def test_dispatch_sends_only_the_frozen_choice_question(tmp_path):
    seen = []

    async def ask(state, questions):
        seen.append((state, questions))
        return reply()

    sid, rows, summary = dispatch(tmp_path, observation(), now=BAR + 6, ask=ask)
    assert sid == "7"
    assert len(seen) == 1
    state, questions = seen[0]
    assert list(questions) == ["residual_direction"]
    assert questions["residual_direction"]["type"] == "choice"
    assert "synthetic" not in questions["residual_direction"]["instructions"]
    assert state == {"instrument": "EURUSD.pro", "last_price": 1.2,
                     "historical_base_rates": {"price_higher_at_horizon": 0.47}}
    row, = rows
    assert row.snapshot.model_drift is True and row.snapshot.quality_gates == ("model drift detected (direction)",)
    assert row.prediction.status == "ok"
    assert row.prediction.p == pytest.approx(0.51)  # base 0.47 + min(0.10, b, 1-b) * margin 0.4
    assert row.prediction.received_at == datetime.fromtimestamp(BAR + 6, UTC)
    assert row.prediction.cost_usd == "0.000022218"
    assert row.prediction.raw_response["id"] == "req-1"
    assert summary == {"reserved_calls": 1, "known_cost_usd": "0.000022218", "unresolved": 0, "halted": False}


def test_dispatch_skips_a_quoteless_or_ineligible_observation(tmp_path):
    async def ask(*_):
        raise AssertionError("an ineligible observation must not reach the model")

    for index, row in enumerate((observation(quote=None), observation(admissible=False),
                                 observation(market_event=False), observation(hard_gates_clear=False),
                                 observation(events=[]))):
        case = tmp_path / str(index)
        case.mkdir()
        sid, rows, summary = dispatch(case, row, now=BAR + 6, ask=ask)
        assert sid is None and rows == []
        assert summary["reserved_calls"] == 0


def test_dispatch_never_overlaps_the_same_pair(tmp_path):
    calls = []

    async def ask(state, questions):
        calls.append(questions)
        return reply()

    with ChoiceBudgetLedger(tmp_path / "budget.db") as book, ChoiceShadowStore(tmp_path / "shadow.db") as store:
        first = asyncio.run(runner.dispatch_choice(observation(), CLOSE, store, book, RUN, ask,
                                                   market_id=MARKET, clock=clock_at(BAR + 6)))
        second = asyncio.run(runner.dispatch_choice(observation(decision_id=8), CLOSE, store, book, RUN, ask,
                                                    market_id=MARKET, clock=clock_at(BAR + 6)))
        rows = store.read(RUN)
    assert first == "7" and second is None
    assert len(calls) == 1
    assert sorted(r.prediction.status for r in rows) == ["error", "ok"]


def test_dispatch_outside_the_deadline_makes_no_call(tmp_path):
    async def ask(*_):
        raise AssertionError("a late dispatch must not call the model")

    sid, rows, summary = dispatch(tmp_path, observation(), now=BAR + 31, ask=ask)
    assert sid is None and rows == []
    assert summary["reserved_calls"] == 0


@pytest.mark.parametrize("changes", [
    {"raw": {"provider": "OtherProvider"}},
    {"raw": {"model": "typesafe/jev-1.13"}},
    {"raw": {"id": ""}},
    {"attempts": 2},
])
def test_dispatch_rejects_non_identity_responses_and_halts(tmp_path, changes):
    async def ask(state, questions):
        return reply(**changes)

    sid, rows, summary = dispatch(tmp_path, observation(), now=BAR + 6, ask=ask)
    assert sid == "7"
    assert rows[0].prediction.status == "error"
    assert summary["halted"] is True
    assert summary["unresolved"] == 1  # an unknown bill is left auditable, never guessed


def test_dispatch_marks_a_malformed_choice_answer_invalid_without_halting(tmp_path):
    async def ask(state, questions):
        return reply(answer={"type": "choice", "choice": "keep_base",
                             "probabilities": {"revise_down": 0.5}})

    sid, rows, summary = dispatch(tmp_path, observation(), now=BAR + 6, ask=ask)
    assert sid == "7"
    assert rows[0].prediction.status == "invalid"
    assert rows[0].prediction.p is None
    assert summary["halted"] is False


def test_dispatch_treats_a_transport_error_as_unknown_bill(tmp_path):
    async def ask(state, questions):
        raise RuntimeError("network dropped mid-request")

    sid, rows, summary = dispatch(tmp_path, observation(), now=BAR + 6, ask=ask)
    assert sid == "7"
    assert rows[0].prediction.status == "error"
    assert summary["unresolved"] == 1 and summary["halted"] is True


def test_runner_requires_three_qualifying_closes(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        for offset, count in enumerate((17, 17, 16)):
            journal.write(BAR + 900 * offset,
                          [{"symbol": s, "status": "on_time" if i < count else "missing",
                            "admissible": i == 0} for i, s in enumerate(obs.FX)])
        assert runner.require_qualified(journal, [BAR, BAR + 900, BAR + 1800]) is True


def test_runner_refuses_when_a_required_close_is_below_threshold(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        for offset, count in enumerate((17, 15, 17)):
            journal.write(BAR + 900 * offset, [{"symbol": s, "status": "on_time" if i < count else "missing"}
                                               for i, s in enumerate(obs.FX)])
        with pytest.raises(PermissionError, match="not qualified"):
            runner.require_qualified(journal, [BAR, BAR + 900, BAR + 1800])


def test_runner_entrypoint_stays_locked_without_explicit_unlock(tmp_path, monkeypatch):
    monkeypatch.delenv("JEV_CHOICE_SHADOW_APPROVED", raising=False)
    with pytest.raises(PermissionError, match="not approved"):
        runner.main(["--run-id", RUN, "--market-id", MARKET,
                     "--journal", str(tmp_path / "o.db"), "--store", str(tmp_path / "s.db"),
                     "--budget", str(tmp_path / "b.db"), "--first-close", str(BAR), "--closes", "3"])


def test_dispatch_close_reads_the_sealed_bar_and_keeps_one_record_per_pair(tmp_path):
    seen = []

    async def ask(state, questions):
        seen.append(questions)
        return reply()

    with obs.Journal(tmp_path / "observer.db") as journal, \
            ChoiceBudgetLedger(tmp_path / "budget.db") as book, \
            ChoiceShadowStore(tmp_path / "shadow.db") as store:
        journal.write(BAR, [
            observation(),
            observation(symbol="EURJPY.pro", decision_id=9),
            observation(symbol="GBPUSD.pro", decision_id=10, admissible=False),
        ])
        ids = asyncio.run(runner.dispatch_close(journal, store, book, Study(MARKET, obs.FX), RUN, CLOSE,
                                                ask, clock=clock_at(BAR + 6)))
        rows = store.read(RUN)
    assert sorted(ids) == ["7", "9"]
    assert len(seen) == 2
    assert {r.snapshot.symbol for r in rows} == {"EURUSD.pro", "EURJPY.pro"}


def test_snapshot_for_keeps_only_admissible_proven_fields():
    snap = runner.snapshot_for(observation(), CLOSE, MARKET)
    assert (snap.id, snap.account_id, snap.account_mode, snap.model_id, snap.tf, snap.horizon_min) == (
        "7", MARKET, "demo", "typesafe/jev-1.14", "15", 240)
    assert snap.available_at == datetime.fromtimestamp(BAR + 5, UTC)
    assert snap.events == ("range_break_up",) and snap.model_drift is True
    with pytest.raises(ValueError):
        runner.snapshot_for(observation(quote=None), CLOSE, MARKET)


def test_run_creates_the_store_and_budget_when_missing(tmp_path, monkeypatch):
    journal_path = tmp_path / "observer.db"
    with obs.Journal(journal_path) as journal:
        for offset in range(3):
            journal.write(BAR - 900 + 900 * offset,
                          [{"symbol": s, "status": "on_time", "admissible": i == 0}
                           for i, s in enumerate(obs.FX)])

    async def no_observe(*args, **kwargs):
        return []

    async def no_dispatch(*args, **kwargs):
        return []

    monkeypatch.setattr(runner, "observe_bar", no_observe)
    monkeypatch.setattr(runner, "dispatch_close", no_dispatch)
    monkeypatch.setattr(runner, "provider_client", lambda session: SimpleNamespace(ask=None))

    args = SimpleNamespace(market_id=MARKET, journal=journal_path, store=tmp_path / "store.db",
                           budget=tmp_path / "budget.db", run_id=RUN, first_close=BAR, closes=1)
    assert asyncio.run(runner._run(args)) == {"closes": 1, "dispatched": 0}
    assert args.store.exists() and args.budget.exists()
    # A second start must resume the same journals, not recreate or reject them.
    assert asyncio.run(runner._run(args)) == {"closes": 1, "dispatched": 0}


def test_run_refuses_a_foreign_store_or_budget(tmp_path, monkeypatch):
    journal_path = tmp_path / "observer.db"
    with obs.Journal(journal_path) as journal:
        for offset in range(3):
            journal.write(BAR - 900 + 900 * offset,
                          [{"symbol": s, "status": "on_time", "admissible": i == 0}
                           for i, s in enumerate(obs.FX)])
    (tmp_path / "store.db").write_bytes(b"not a study journal")

    async def no_observe(*args, **kwargs):
        return []

    monkeypatch.setattr(runner, "observe_bar", no_observe)
    monkeypatch.setattr(runner, "provider_client", lambda session: SimpleNamespace(ask=None))
    args = SimpleNamespace(market_id=MARKET, journal=journal_path, store=tmp_path / "store.db",
                           budget=tmp_path / "budget.db", run_id=RUN, first_close=BAR, closes=1)
    with pytest.raises(ValueError, match="not a Choice shadow journal"):
        asyncio.run(runner._run(args))


def test_runner_requires_at_least_one_admissible_state_before_any_spend(tmp_path):
    with obs.Journal(tmp_path / "observer.db") as journal:
        for offset in range(3):
            journal.write(BAR + 900 * offset,
                          [{"symbol": s, "status": "on_time", "admissible": False} for s in obs.FX])
        with pytest.raises(PermissionError, match="no admissible"):
            runner.require_qualified(journal, [BAR, BAR + 900, BAR + 1800])
