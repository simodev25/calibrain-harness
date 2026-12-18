import os
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone

import pytest

from research.jev_choice_shadow import (
    ChoiceOutcome,
    ChoicePrediction,
    ChoiceShadowStore,
    ChoiceSnapshot,
)


RUN = "choice-2027-01"
CLOSE = datetime(2027, 1, 4, 8, tzinfo=UTC)


def snapshot(**changes):
    row = ChoiceSnapshot(
        id="7",
        symbol="EURUSD.pro",
        account_id="mt5:demo",
        account_mode="demo",
        model_id="typesafe/jev-1.14",
        tf="15",
        horizon_min=240,
        bar_close_at=CLOSE.astimezone(timezone(timedelta(hours=1))),
        available_at=CLOSE + timedelta(seconds=5),
        state={
            "instrument": "EURUSD.pro",
            "last_price": 1.2,
            "historical_base_rates": {"price_higher_at_horizon": 0.47},
        },
        p_base=0.47,
        reference_price=1.2,
        events=("range_break_up",),
        hard_gates=(),
        quality_gates=("model drift detected",),
        model_drift=True,
        quote={"source_time_s": CLOSE.timestamp() + 4, "bid": 1.1999, "ask": 1.2001},
    )
    return replace(row, **changes)


def prediction(**changes):
    row = ChoicePrediction(
        status="ok",
        p=0.51,
        received_at=CLOSE + timedelta(seconds=7),
        raw_response={"id": "req-1", "model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe"},
        usage={"cost": 0.00002},
        latency_ms=125.0,
        cost_usd="0.00002",
    )
    return replace(row, **changes)


def outcome(**changes):
    row = ChoiceOutcome(
        observed_at=CLOSE + timedelta(minutes=240, seconds=3),
        source_time_s=(CLOSE + timedelta(minutes=240, seconds=2)).timestamp(),
        bid=1.2009,
        ask=1.2011,
        midpoint=1.201,
        direction=1,
    )
    return replace(row, **changes)


def test_new_journal_is_private_and_round_trips_utc_records(tmp_path):
    path = tmp_path / "shadow.db"
    with ChoiceShadowStore(path) as store:
        assert store.reserve(RUN, snapshot(), CLOSE + timedelta(seconds=30))
        store.finish(RUN, "7", prediction())
        store.label(RUN, "7", outcome())
        row, = store.read(RUN)

    assert os.stat(path).st_mode & 0o777 == 0o600
    assert row.snapshot.bar_close_at == CLOSE
    assert row.snapshot.events == ("range_break_up",)
    assert row.snapshot.model_drift is True
    assert row.deadline == CLOSE + timedelta(seconds=30)
    assert row.prediction == prediction()
    assert row.outcome == outcome()


def test_existing_unrelated_file_is_never_created_over_or_migrated(tmp_path):
    path = tmp_path / "unrelated.db"
    path.write_bytes(b"not sqlite")
    with pytest.raises(FileExistsError):
        ChoiceShadowStore(path)
    assert path.read_bytes() == b"not sqlite"

    other = tmp_path / "other.db"
    sqlite3.connect(other).close()
    with pytest.raises(ValueError, match="not a Choice shadow journal"):
        ChoiceShadowStore(other, resume=True)
    assert sqlite3.connect(other).execute("select count(*) from sqlite_master").fetchone() == (0,)


def test_reservation_is_idempotent_but_conflicting_snapshot_fails(tmp_path):
    with ChoiceShadowStore(tmp_path / "shadow.db") as store:
        due = CLOSE + timedelta(seconds=30)
        assert store.reserve(RUN, snapshot(), due)
        assert store.reserve(RUN, snapshot(), due) is False
        with pytest.raises(ValueError, match="conflicting reservation"):
            store.reserve(
                RUN,
                snapshot(quote={"source_time_s": CLOSE.timestamp() + 4, "bid": 1.1998, "ask": 1.2002}),
                due,
            )


def test_prediction_and_label_are_write_once(tmp_path):
    with ChoiceShadowStore(tmp_path / "shadow.db") as store:
        store.reserve(RUN, snapshot(), CLOSE + timedelta(seconds=30))
        store.finish(RUN, "7", prediction())
        with pytest.raises(ValueError, match="already finished"):
            store.finish(RUN, "7", prediction(p=0.52))
        store.label(RUN, "7", outcome())
        with pytest.raises(ValueError, match="already labelled"):
            store.label(RUN, "7", outcome(direction=0))


def test_recovery_marks_pending_interrupted_and_never_reopens_it(tmp_path):
    path = tmp_path / "shadow.db"
    with ChoiceShadowStore(path) as store:
        store.reserve(RUN, snapshot(), CLOSE + timedelta(seconds=30))
    with ChoiceShadowStore(path, resume=True) as store:
        store.recover_interrupted(RUN)
        assert store.read(RUN)[0].prediction.status == "interrupted"
        with pytest.raises(ValueError, match="already finished"):
            store.finish(RUN, "7", prediction())


@pytest.mark.parametrize(
    "row",
    [
        lambda: snapshot(bar_close_at=CLOSE.replace(tzinfo=None)),
        lambda: snapshot(available_at=CLOSE.replace(tzinfo=None)),
        lambda: snapshot(p_base=float("nan")),
        lambda: snapshot(reference_price=float("inf")),
        lambda: snapshot(state={"last_price": float("nan")}),
    ],
)
def test_snapshot_rejects_naive_or_non_finite_data(row):
    with pytest.raises(ValueError):
        row()


@pytest.mark.parametrize(
    "row",
    [
        lambda: prediction(p=float("nan")),
        lambda: prediction(received_at=CLOSE.replace(tzinfo=None)),
        lambda: prediction(latency_ms=float("inf")),
        lambda: outcome(observed_at=CLOSE.replace(tzinfo=None)),
        lambda: outcome(midpoint=float("nan")),
        lambda: outcome(direction=2),
    ],
)
def test_prediction_and_outcome_reject_invalid_values(row):
    with pytest.raises(ValueError):
        row()
