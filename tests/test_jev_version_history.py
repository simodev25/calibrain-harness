import json
import sqlite3
import asyncio
from decimal import Decimal
from pathlib import Path

import pytest

from research.jev_version_history import (
    HistoryLedger,
    collect,
    freeze_manifest,
    load_api_key,
    load_cohort,
    preflight_model,
)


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


def reply(model, *, provider="TypeSafe", cost=0.00002, answer=None, truncated=False):
    return {
        "id": f"response-{model}",
        "model": model,
        "provider": provider,
        "usage": {"cost": cost},
        "truncated": truncated,
        "answers": {
            "residual_direction": answer or {
                "type": "choice",
                "choice": "keep_base",
                "probabilities": {"revise_down": 0.2, "keep_base": 0.6, "revise_up": 0.2},
            }
        },
    }


def one_row_cohort(tmp_path):
    source = tmp_path / "source.db"
    make_db(source, [row(1)])
    return load_cohort(source)


def test_preflight_pins_dated_typesafe_identity_and_same_question(tmp_path):
    cohort = one_row_cohort(tmp_path)
    ledger = HistoryLedger(tmp_path / "journal.db", cohort.sha256)
    payloads = []

    async def ask(payload):
        payloads.append(payload)
        resolved = {
            "typesafe/jev-1.14-20261014": "typesafe/jev-1.14-20261014",
            "typesafe/jev-1.16": "typesafe/jev-1.16-20261216",
        }[payload["model"]]
        return reply(resolved)

    async def run():
        old = await preflight_model(
            ledger, ask, "J14", "typesafe/jev-1.14-20261014",
            "typesafe/jev-1.14-20261014", cohort.rows[0],
        )
        new = await preflight_model(
            ledger, ask, "J16", "typesafe/jev-1.16",
            "typesafe/jev-1.16-", cohort.rows[0],
        )
        return old, new

    assert asyncio.run(run()) == ("typesafe/jev-1.14-20261014", "typesafe/jev-1.16-20261216")
    assert ledger.models() == {
        "J14": "typesafe/jev-1.14-20261014",
        "J16": "typesafe/jev-1.16-20261216",
    }
    assert payloads[0]["state"] == payloads[1]["state"]
    assert payloads[0]["questions"] == payloads[1]["questions"]
    assert payloads[0]["provider"] == {"only": ["typesafe"], "allow_fallbacks": False,
                                       "max_price": {"prompt": 0.05, "completion": 0}}


def test_ledger_restart_skips_duplicate_collection_call(tmp_path):
    cohort = one_row_cohort(tmp_path)
    path = tmp_path / "journal.db"
    ledger = HistoryLedger(path, cohort.sha256)
    ledger.pin_model("J14", "typesafe/jev-1.14-20261014")
    calls = []

    async def ask(payload):
        calls.append(payload)
        return reply(payload["model"])

    asyncio.run(collect(cohort, ledger, ask, arms=("J14",), concurrency=2))
    restarted = HistoryLedger(path, cohort.sha256)
    asyncio.run(collect(cohort, restarted, ask, arms=("J14",), concurrency=2))

    assert len(calls) == 1
    result = restarted.results()["J14", 1]
    assert result.status == "ok"
    assert result.p == 0.4
    assert result.cost == Decimal("0.00002")


def test_invalid_answer_is_settled_without_imputation_or_lock(tmp_path):
    cohort = one_row_cohort(tmp_path)
    ledger = HistoryLedger(tmp_path / "journal.db", cohort.sha256)
    ledger.pin_model("J16", "typesafe/jev-1.16-20261216")

    async def ask(payload):
        return reply(payload["model"], answer={
            "type": "choice", "choice": "keep_base",
            "probabilities": {"revise_down": 0.8, "keep_base": 0.8, "revise_up": -0.6},
        })

    asyncio.run(collect(cohort, ledger, ask, arms=("J16",)))

    result = ledger.results()["J16", 1]
    assert result.status == "invalid"
    assert result.p is None
    assert ledger.locked is False


@pytest.mark.parametrize("bad_reply", [
    reply("typesafe/jev-1.16-20261216", provider="Other"),
    reply("typesafe/jev-1.14-20261014"),
    reply("typesafe/jev-1.16-20261216", cost=None),
])
def test_uncertain_identity_or_billing_locks_new_calls(tmp_path, bad_reply):
    cohort = one_row_cohort(tmp_path)
    ledger = HistoryLedger(tmp_path / "journal.db", cohort.sha256)
    ledger.pin_model("J16", "typesafe/jev-1.16-20261216")
    calls = 0

    async def ask(payload):
        nonlocal calls
        calls += 1
        return bad_reply

    asyncio.run(collect(cohort, ledger, ask, arms=("J16",)))
    asyncio.run(collect(cohort, ledger, ask, arms=("J16",)))

    assert calls == 1
    assert ledger.locked is True
    assert ledger.results()["J16", 1].status == "uncertain"


def test_transport_timeout_locks_without_retry(tmp_path):
    cohort = one_row_cohort(tmp_path)
    ledger = HistoryLedger(tmp_path / "journal.db", cohort.sha256)
    ledger.pin_model("J14", "typesafe/jev-1.14-20261014")
    calls = 0

    async def ask(payload):
        nonlocal calls
        calls += 1
        raise TimeoutError

    asyncio.run(collect(cohort, ledger, ask, arms=("J14",)))

    assert calls == 1
    assert ledger.locked is True
    assert ledger.results()["J14", 1].status == "uncertain"


def test_budget_and_attempt_cap_refuse_reservation(tmp_path):
    ledger = HistoryLedger(
        tmp_path / "journal.db", "a" * 64, max_calls=1, max_usd=Decimal("0.00010"),
    )

    assert ledger.reserve("collect", 1, "J14", "model", Decimal("0.00010"))
    assert not ledger.reserve("collect", 2, "J14", "model", Decimal("0.00001"))
    assert ledger.locked is False


def test_transport_loads_owner_env_file_without_overwriting_process_key(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("OPENROUTER_API_KEY=file-secret\n")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert load_api_key(env_file) == "file-secret"
    monkeypatch.setenv("OPENROUTER_API_KEY", "process-secret")
    assert load_api_key(env_file) == "process-secret"
