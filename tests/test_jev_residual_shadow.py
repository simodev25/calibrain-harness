import os
import sqlite3
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from research import jev_residual_shadow as shadow

START = datetime(2026, 12, 21, 8, tzinfo=UTC)
END = START + timedelta(days=1)


def snapshot(id="a", minutes=0, **changes):
    close = START + timedelta(minutes=minutes)
    state = {
        "last_price": 1.2,
        "historical_base_rates": {
            "price_higher_at_horizon": 0.55,
            "long_bracket": {},
            "short_bracket": {},
            "return_distribution": {f"bin_{i}": 1 / 7 for i in range(7)},
        },
    }
    return shadow.Snapshot(**({
        "id": id, "symbol": "EURUSD.pro", "account_id": "fixture",
        "account_mode": "demo", "model_id": "typesafe/jev-1.14", "tf": "15",
        "horizon_min": 240, "bar_close_at": close, "available_at": close,
        "state": state, "p_base": 0.55, "sl_bp": 10, "tp_bp": 20,
        "has_event": True, "hard_gates_clear": True, "symmetrize": False,
    } | changes))


def select(rows):
    return shadow.select_candidates(
        rows, demo_account_id="fixture", symbols=frozenset({"EURUSD.pro", "EURCHF.pro"}),
        start=START, end=END, max_age=timedelta(seconds=30),
    )


def choice_answer(down, keep, up, *, winner=None):
    probabilities = {"revise_down": down, "keep_base": keep, "revise_up": up}
    return {
        "type": "choice", "probabilities": probabilities,
        "choice": winner if winner is not None else max(probabilities, key=probabilities.get),
    }


def test_candidate_nonoverlap_is_per_pair_and_respects_exact_boundary():
    rows = [snapshot("d", 240), snapshot("b", 15),
            snapshot("c", symbol="EURCHF.pro"), snapshot()]
    assert [r.id for r in select(rows)] == ["a", "c", "d"]


@pytest.mark.parametrize("changes", [
    {"symbol": "XAUUSD"}, {"account_id": "other"}, {"account_mode": "live"},
    {"model_id": "typesafe/jev-1.13"}, {"tf": "5"}, {"horizon_min": 239},
    {"hard_gates_clear": False}, {"hard_gates_clear": None}, {"has_event": False},
    {"available_at": START - timedelta(seconds=1)},
    {"available_at": START + timedelta(seconds=31)},
    {"available_at": START.replace(tzinfo=None)},
    {"p_base": float("nan")}, {"p_base": True}, {"p_base": 1.1},
    {"sl_bp": 0}, {"tp_bp": float("inf")}, {"symmetrize": None},
])
def test_candidate_rejects_out_of_scope_or_invalid(changes):
    assert select([snapshot(**changes)]) == []


def test_candidate_checks_both_times_and_accepts_maximum_lag():
    assert not select([snapshot(minutes=-1, available_at=START)])
    assert not select([snapshot(minutes=1440)])
    assert not select([snapshot(bar_close_at=END - timedelta(seconds=1), available_at=END)])
    assert select([snapshot(available_at=START + timedelta(seconds=30))])


def test_candidate_duplicate_is_idempotent_but_conflict_is_an_error():
    row = snapshot()
    assert select([row, row]) == [row]
    with pytest.raises(ValueError, match="conflicting"):
        select([row, replace(row, tp_bp=21)])


def test_candidate_rejects_apparent_freshness_across_fall_back():
    ny = ZoneInfo("America/New_York")
    close = datetime(2026, 11, 1, 1, 5, tzinfo=ny, fold=1)
    available = datetime(2026, 11, 1, 1, 5, 15, tzinfo=ny, fold=0)
    row = snapshot(bar_close_at=close, available_at=available)
    assert shadow.select_candidates(
        [row], demo_account_id="fixture", symbols=frozenset({row.symbol}),
        start=datetime(2026, 11, 1, tzinfo=UTC), end=datetime(2026, 11, 2, tzinfo=UTC),
        max_age=timedelta(seconds=30),
    ) == []


def test_opportunity_shares_state_and_has_a_no_call_reference(tmp_path):
    row = snapshot()
    calls = []

    def ask(arm, view, state, question):
        assert view == "real"
        assert state["last_price"] == 1.2
        assert state["historical_base_rates"]["price_higher_at_horizon"] == 0.55
        calls.append(arm)
        if arm == "A":
            assert question["type"] == "noul"
            assert "240 minutes" in question["instructions"]
            state["last_price"] = 99
            return 0.62, START
        assert question["type"] == "choice"
        assert set(question["criteria"]) == {"revise_down", "keep_base", "revise_up"}
        assert "240 minutes" in question["instructions"]
        return choice_answer(0.9, 0.1, 0), START

    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        shadow.record_opportunity("study", row, store=store, ask=ask, deadline=START)
        shadow.record_opportunity("study", row, store=store, ask=ask, deadline=START)
        [result] = store.read("study")
        with pytest.raises(ValueError, match="conflicting"):
            shadow.record_opportunity("study", replace(row, tp_bp=21), store=store, ask=ask, deadline=START)
    assert calls == ["A", "B"]
    assert result.snapshot == row
    assert {arm: prediction.p for arm, prediction in result.predictions.items()} == pytest.approx(
        {"A": 0.62, "B": 0.47, "C": 0.55},
    )


@pytest.mark.parametrize(("b", "status", "p"), [
    ((choice_answer(0, 1, 0), START), "ok", 0.55),
    ((0, START), "invalid", None), ((-0.08, START), "invalid", None),
    (None, "invalid", None),
    ((choice_answer(0, 1, 0), START.replace(tzinfo=None)), "invalid", None),
    ((choice_answer(0, 1, 0), START - timedelta(seconds=1)), "invalid", None),
    ((choice_answer(0, 1, 0), START + timedelta(seconds=1)), "late", None),
    (TimeoutError(), "error", None),
])
def test_opportunity_b_status_does_not_remove_other_arms(tmp_path, b, status, p):
    def ask(arm, *_):
        if arm == "A":
            return 0.62, START
        if isinstance(b, Exception):
            raise b
        return b

    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        shadow.record_opportunity("study", snapshot(), store=store, ask=ask, deadline=START)
        [result] = store.read("study")
    assert result.predictions["A"].p == 0.62
    assert result.predictions["C"].p == 0.55
    assert result.predictions["B"].status == status
    assert result.predictions["B"].p == p


@pytest.mark.parametrize("missing", [False, True])
def test_opportunity_mirrors_both_arms_without_single_leg_fallback(tmp_path, missing):
    calls = []

    def ask(arm, view, state, _):
        calls.append((arm, view))
        assert state["historical_base_rates"]["price_higher_at_horizon"] == (0.45 if view == "mirror" else 0.55)
        if arm == "B" and view == "mirror" and missing:
            return None
        return {("A", "real"): 0.62, ("A", "mirror"): 0.34,
                ("B", "real"): choice_answer(0.9, 0.1, 0),
                ("B", "mirror"): choice_answer(0, 0.2, 0.8)}[arm, view], START

    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        shadow.record_opportunity("study", snapshot(symmetrize=True), store=store, ask=ask, deadline=START)
        [result] = store.read("study")
    assert sorted(calls) == [("A", "mirror"), ("A", "real"), ("B", "mirror"), ("B", "real")]
    assert result.predictions["A"].p == 0.64
    assert result.predictions["B"].p == (None if missing else 0.48)
    assert result.predictions["B"].status == ("invalid" if missing else "ok")


def test_opportunity_recovery_after_crash_never_reissues_calls(tmp_path):
    def crash(arm, *_):
        if arm == "B":
            raise KeyboardInterrupt
        return 0.62, START

    path = tmp_path / "shadow.db"
    with shadow.ShadowStore(path) as store:
        with pytest.raises(KeyboardInterrupt):
            shadow.record_opportunity("study", snapshot(), store=store, ask=crash, deadline=START)
    with shadow.ShadowStore(path) as store:
        store.recover_interrupted("study")
        shadow.record_opportunity("study", snapshot(), store=store, ask=lambda *_: pytest.fail("retried"), deadline=START)
        [result] = store.read("study")
    assert result.predictions["A"].p == 0.62
    assert result.predictions["B"].status == "interrupted"
    assert result.predictions["C"].p == 0.55


@pytest.mark.parametrize("old_fixture", [False, True])
def test_opportunity_store_refuses_any_incompatible_db(tmp_path, old_fixture):
    path = tmp_path / "unrelated.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE unrelated (id)")
        if old_fixture:
            conn.execute("PRAGMA application_id = 0x4A465831")
    original = path.read_bytes()
    with pytest.raises(ValueError, match="not a Jev"):
        shadow.ShadowStore(path)
    assert path.read_bytes() == original


def test_opportunity_rejects_deadline_or_baseline_mismatch_before_calls(tmp_path):
    def ask(*_):
        pytest.fail("ineligible opportunity called predictor")

    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        for row, deadline in ((snapshot(p_base=0.56), START), (snapshot(), START + timedelta(hours=4))):
            with pytest.raises(ValueError):
                shadow.record_opportunity("study", row, store=store, ask=ask, deadline=deadline)
        assert not store.read("study")


@pytest.mark.parametrize(("base", "answer", "expected"), [
    (0.52, choice_answer(0.1, 0.2, 0.7), 0.57),
    (0.52, choice_answer(0.7, 0.2, 0.1), 0.47),
    (0.52, choice_answer(0.1, 0.6, 0.3), 0.52),
    (0.52, choice_answer(0.1, 0.45, 0.45, winner="revise_up"), 0.52),
    (0.52, choice_answer(0.49, 0.02, 0.49, winner="revise_down"), 0.52),
    (0.95, choice_answer(0, 0, 1), 1),
    (0.05, choice_answer(1, 0, 0), 0),
    (0.4, choice_answer(0, 0, 1), 0.5),
    (0.52, choice_answer(0.1, 0.2, 0.698), 0.5698997995991983),
    (0.52, choice_answer(0.1, 0.2, 0.702), 0.5700998003992016),
])
def test_opportunity_choice_conversion_preserves_specified_bounds_and_ties(tmp_path, base, answer, expected):
    row = snapshot(p_base=base)
    row.state["historical_base_rates"]["price_higher_at_horizon"] = base
    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        shadow.record_opportunity(
            "study", row, store=store, deadline=START,
            ask=lambda arm, *_: ((0.62 if arm == "A" else answer), START),
        )
        [result] = store.read("study")
    assert result.predictions["B"].status == "ok"
    assert result.predictions["B"].p == pytest.approx(expected, abs=1e-15, rel=0)


@pytest.mark.parametrize("answer", [
    {"type": "noul", "noul": 0.9},
    choice_answer(0.1, 0.2, 0.7) | {"type": "score"},
    choice_answer(0.1, 0.2, 0.7, winner="keep_base"),
    choice_answer(0.1, 0.2, 0.7, winner=["revise_up"]),
    choice_answer(0.1, 0.2, 0.7) | {"probabilities": {"revise_up": 1}},
    choice_answer(0, 0, 1) | {"probabilities": {"revise_down": 0, "keep_base": 0, "revise_up": 1, "other": 0}},
    choice_answer(0.1, 0.2, 0.697999999999),
    choice_answer(0.1, 0.2, 0.702000000001),
    choice_answer(0, 0, 0),
    choice_answer(-0.02, 0.42, 0.6),
    choice_answer(0, 0, True),
    choice_answer(0, 0, float("inf")),
    choice_answer(0, 0, float("nan")),
    choice_answer(0, 0, 1) | {"probabilities": {"revise_down": 0, "keep_base": 0, "revise_up": "1"}},
])
def test_opportunity_choice_invalid_is_never_imputed_with_reference(tmp_path, answer):
    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        shadow.record_opportunity(
            "study", snapshot(), store=store, deadline=START,
            ask=lambda arm, *_: ((0.62 if arm == "A" else answer), START),
        )
        [result] = store.read("study")
    assert result.predictions["B"].status == "invalid"
    assert result.predictions["B"].p is None
    assert result.predictions["C"].p == 0.55


def test_fixture_import_does_not_consume_supervised_restart(tmp_path):
    restart = tmp_path / ".restart-env.json"
    original = '{"CTB_VENUE":"demo"}'
    restart.write_text(original)
    subprocess.run(
        [sys.executable, "-B", "-c", "import research.jev_residual_shadow"],
        env=dict(os.environ, CTB_HOME=str(tmp_path), CTB_SUPERVISED="1"),
        check=True,
    )
    assert restart.is_file() and restart.read_text() == original
    assert not (tmp_path / ".env").exists()


def test_fixture_mirror_refuses_a_supervised_runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("CTB_SUPERVISED", "1")
    with shadow.ShadowStore(tmp_path / "shadow.db") as store:
        with pytest.raises(ValueError, match="isolated fixture"):
            shadow.record_opportunity(
                "study", snapshot(symmetrize=True), store=store, deadline=START,
                ask=lambda *_: pytest.fail("fixture predictor called in supervised runtime"),
            )
        assert not store.read("study")
