import json
import sqlite3
from pathlib import Path

import pytest

from research.jev_version_history import freeze_manifest, load_cohort


SYMBOL = "EURUSD.pro"


def state(*, price=1.1):
    return {
        "last_price": price,
        "historical_base_rates": {"price_higher_at_horizon": 0.4},
        "trend_by_timeframe": {
            "5m": {"return_last_bar_pct": 0.01, "ignored": "secret"},
            "15m": {"return_last_bar_pct": 0.02, "rsi14": 55.0},
            "1h": {"return_last_bar_pct": -0.03},
            "4h": {"return_last_bar_pct": 0.04},
        },
        "positions": [{"ticket": 123}],
    }


def make_db(path: Path, rows):
    db = sqlite3.connect(path)
    db.execute(
        """CREATE TABLE decisions (
            id INTEGER PRIMARY KEY, symbol TEXT, bar_time INTEGER, state_json TEXT,
            label_json TEXT, decision_json TEXT, action TEXT, decision_tf TEXT,
            horizon_min INTEGER, probe TEXT
        )"""
    )
    db.executemany("INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    db.close()


def row(id, *, symbol=SYMBOL, bar=1797004800000, raw_state=None, label=None,
        decision='{"action":"long"}', action="long", tf="15", horizon=240, probe=None):
    return (
        id,
        symbol,
        bar,
        json.dumps(state() if raw_state is None else raw_state),
        json.dumps({"return_pct": 0.25, "long_r": 1.5, "short_r": -1.0} if label is None else label),
        decision,
        action,
        tf,
        horizon,
        probe,
    )


def test_cohort_sanitizes_labels_orders_rows_and_has_stable_hash(tmp_path):
    first = tmp_path / "first.db"
    second = tmp_path / "second.db"
    rows = [
        row(2, bar=1797005700000, action="short",
            label={"return_pct": -0.1, "long_r": -0.3, "short_r": 0.2}),
        row(1),
    ]
    make_db(first, rows)
    make_db(second, list(reversed(rows)))

    cohort = load_cohort(first)
    same = load_cohort(second)

    assert [item.decision_id for item in cohort.rows] == [1, 2]
    assert cohort.sha256 == same.sha256
    assert cohort.symbol_count == 1
    assert cohort.bar_count == 2
    assert cohort.action_counts == {"long": 1, "short": 1}
    assert cohort.rows[0].up == 1
    assert cohort.rows[0].long_r == 1.5
    assert cohort.rows[0].short_r == -1.0
    assert cohort.rows[0].utc_day == "2026-12-11"
    assert cohort.rows[0].state == {
        "instrument": SYMBOL,
        "last_price": 1.1,
        "decision_timeframe": "15m",
        "historical_base_rates": {"price_higher_at_horizon": 0.4},
        "trend_by_timeframe": {
            "5m": {"return_last_bar_pct": 0.01},
            "15m": {"return_last_bar_pct": 0.02, "rsi14": 55.0},
            "1h": {"return_last_bar_pct": -0.03},
            "4h": {"return_last_bar_pct": 0.04},
        },
    }


@pytest.mark.parametrize(
    "bad",
    [
        row(2, decision=None),
        row(2, label=None, decision='{"action":"flat"}')[:-6]
        + (None,)
        + row(2)[-5:],
        row(2, raw_state={"last_price": 1.1}),
        row(2, label={"long_r": 1.0}),
        row(2, tf="5"),
        row(2, horizon=1440),
        row(2, probe="mirror_pair"),
        row(2, symbol="XAUUSD.pro"),
    ],
)
def test_cohort_excludes_nonprimary_or_malformed_rows(tmp_path, bad):
    path = tmp_path / "history.db"
    make_db(path, [row(1), bad])

    cohort = load_cohort(path)

    assert [item.decision_id for item in cohort.rows] == [1]


def test_cohort_manifest_is_atomic_and_refuses_conflict(tmp_path):
    path = tmp_path / "history.db"
    out = tmp_path / "result"
    make_db(path, [row(1)])
    cohort = load_cohort(path)

    manifest = freeze_manifest(cohort, out)
    assert json.loads(manifest.read_text())["sha256"] == cohort.sha256
    assert freeze_manifest(cohort, out) == manifest

    make_db(tmp_path / "other.db", [row(3)])
    with pytest.raises(ValueError, match="conflicting"):
        freeze_manifest(load_cohort(tmp_path / "other.db"), out)


def test_cohort_cutoff_excludes_labels_added_after_freeze(tmp_path):
    path = tmp_path / "history.db"
    make_db(path, [row(1), row(2)])

    cohort = load_cohort(path, max_decision_id=1)

    assert [item.decision_id for item in cohort.rows] == [1]
