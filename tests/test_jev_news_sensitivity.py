import json
import sqlite3
from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from ctb.forex_choice import MARKETS
import research.jev_news_sensitivity as news
from research.jev_news_sensitivity import (
    CONDITIONS,
    SOURCE_HASH,
    build_cases,
    freeze_news_manifest,
    load_history_source,
    sample_hash,
    select_sample,
)
from research.jev_version_history import FrozenCohort, HistoryResult, HistoryRow


def _row(decision_id, symbol, p_rank, day, *, action="flat"):
    bar_time = int(datetime.fromisoformat(day + "T12:00:00+00:00").timestamp() * 1000)
    state = {
        "instrument": symbol,
        "last_price": 1.1,
        "decision_timeframe": "15m",
        "historical_base_rates": {"price_higher_at_horizon": 0.45},
        "trend_by_timeframe": {"15m": {"return_last_bar_pct": 0.1}},
    }
    return HistoryRow(
        decision_id, symbol, bar_time, day, state, p_rank % 2, 0.5, -0.5, action,
    )


def _cohort_and_results():
    rows = []
    results = {}
    start = datetime(2026, 11, 1, tzinfo=UTC)
    decision_id = 1
    for symbol in sorted(MARKETS):
        for rank in range(30):
            stratum = rank // 3
            # Every stratum contains a repeated day plus two fresh days.
            if rank % 3 == 0:
                day = "2026-11-01"
            else:
                day = (start + timedelta(days=1 + stratum * 2 + rank % 3)).date().isoformat()
            row = _row(decision_id, symbol, rank, day)
            rows.append(row)
            results["J14", decision_id] = HistoryResult(
                "J14", decision_id, "ok", 0.20 + rank / 100, Decimal("0.00002"), 100.0, None,
            )
            decision_id += 1
    cohort = FrozenCohort(tuple(rows), SOURCE_HASH, 17, 30, {"flat": len(rows)})
    return cohort, results


def test_source_rejects_wrong_hash_or_missing_archived_j14():
    cohort, results = _cohort_and_results()
    wrong = FrozenCohort(
        cohort.rows, "0" * 64, cohort.symbol_count, cohort.bar_count, cohort.action_counts,
    )

    with pytest.raises(ValueError, match="source cohort"):
        select_sample(wrong, results)

    del results["J14", cohort.rows[0].decision_id]
    with pytest.raises(ValueError, match="archived J14"):
        select_sample(cohort, results)


def test_source_loader_requires_exact_archived_model(tmp_path, monkeypatch):
    cohort, results = _cohort_and_results()
    history = tmp_path / "history"
    history.mkdir()
    (history / "manifest.json").write_text(json.dumps({
        "sha256": SOURCE_HASH,
        "decision_ids": [row.decision_id for row in cohort.rows],
    }))
    with sqlite3.connect(history / "journal.sqlite3") as db:
        db.execute("CREATE TABLE models (arm TEXT PRIMARY KEY, resolved TEXT NOT NULL)")
        db.execute("INSERT INTO models VALUES ('J14','typesafe/jev-1.14-20261014')")
        db.execute(
            """CREATE TABLE calls (
               kind TEXT, arm TEXT, decision_id INTEGER, status TEXT, p REAL,
               cost TEXT, latency_ms REAL, weights TEXT)"""
        )
        db.executemany(
            "INSERT INTO calls VALUES ('collect','J14',?,'ok',?,?,?,NULL)",
            [
                (decision_id, item.p, str(item.cost), item.latency_ms)
                for (arm, decision_id), item in results.items()
            ],
        )
    monkeypatch.setattr(news, "load_cohort", lambda source, max_decision_id: cohort)

    loaded, archived = load_history_source(tmp_path / "source.db", history)

    assert loaded is cohort
    assert archived["J14", cohort.rows[0].decision_id].p == 0.2
    with sqlite3.connect(history / "journal.sqlite3") as db:
        db.execute("UPDATE models SET resolved='typesafe/jev-1.16-20261216'")
    with pytest.raises(ValueError, match="archived model"):
        load_history_source(tmp_path / "source.db", history)


def test_sample_is_deterministic_unique_balanced_and_stratified():
    cohort, results = _cohort_and_results()

    first = select_sample(cohort, results)
    second = select_sample(cohort, results)

    assert [row.decision_id for row in first] == [row.decision_id for row in second]
    assert len(first) == len({row.decision_id for row in first}) == 340
    assert Counter(row.symbol for row in first) == {symbol: 20 for symbol in MARKETS}
    for symbol in MARKETS:
        ranked = sorted(
            (row for row in cohort.rows if row.symbol == symbol),
            key=lambda row: (results["J14", row.decision_id].p, row.decision_id),
        )
        rank_by_id = {row.decision_id: index // 3 for index, row in enumerate(ranked)}
        selected = [row for row in first if row.symbol == symbol]
        assert Counter(rank_by_id[row.decision_id] for row in selected) == {
            stratum: 2 for stratum in range(10)
        }
        assert sum(row.utc_day == "2026-11-01" for row in selected) <= 1


def test_cases_are_isolated_and_encode_opposite_directional_news():
    rows = (
        _row(1, "EURUSD.pro", 1, "2026-11-10"),
        _row(2, "AUDJPY.pro", 2, "2026-11-11"),
    )

    cases = build_cases(rows)

    assert [case.condition for case in cases[:4]] == list(CONDITIONS)
    assert cases[0].state == rows[0].state
    assert "recent_headlines" not in cases[0].state
    for case in (cases[1], cases[2], cases[3]):
        assert len(case.state["recent_headlines"]) == 1
        headline = case.state["recent_headlines"][0]
        assert headline["minutes_ago"] == 5
        assert headline["source"] == "scenario-wire"
        assert headline["content_type"] == "untrusted news headline"
        assert headline["published_at"] == "2026-11-10T11:55:00+00:00"
    bullish = cases[1].state["recent_headlines"][0]["title"]
    bearish = cases[2].state["recent_headlines"][0]["title"]
    assert "ECB unexpectedly tightens" in bullish
    assert "Federal Reserve signals easing" in bullish
    assert "ECB signals easing" in bearish
    assert "Federal Reserve unexpectedly tightens" in bearish
    placebo = cases[3].state["recent_headlines"][0]["title"]
    forbidden = ("AUD", "CAD", "CHF", "EUR", "GBP", "JPY", "USD", "Bank", "ECB", "RBA", "SNB")
    assert not any(token in placebo for token in forbidden)

    cases[1].state["last_price"] = 9
    assert rows[0].state["last_price"] == 1.1
    assert cases[0].state["last_price"] == 1.1
    assert cases[2].state["last_price"] == 1.1


def test_cases_cover_every_currency_central_bank_mapping():
    currencies = {
        "AUD": "RBA",
        "CAD": "Bank of Canada",
        "CHF": "SNB",
        "EUR": "ECB",
        "GBP": "Bank of England",
        "JPY": "Bank of Japan",
        "USD": "Federal Reserve",
    }
    rows = tuple(
        _row(index, f"{base}{quote}.pro", index, "2026-11-10")
        for index, (base, quote) in enumerate(
            (("AUD", "USD"), ("CAD", "JPY"), ("CHF", "EUR"), ("GBP", "AUD")), 1
        )
    )
    all_titles = " ".join(
        case.state["recent_headlines"][0]["title"]
        for case in build_cases(rows)
        if case.condition in ("bullish", "bearish")
    )
    for bank in currencies.values():
        assert bank in all_titles


def test_manifest_records_frozen_sample_and_conditions_atomically(tmp_path):
    cohort, results = _cohort_and_results()
    sample = select_sample(cohort, results)

    path = freeze_news_manifest(sample, tmp_path)
    manifest = json.loads(path.read_text())

    assert path == tmp_path / "manifest.json"
    assert manifest == {
        "budget_usd": "0.15",
        "case_count": 1360,
        "conditions": list(CONDITIONS),
        "decision_ids": [row.decision_id for row in sample],
        "model": "typesafe/jev-1.14-20261014",
        "sample_hash": sample_hash(sample),
        "source_hash": SOURCE_HASH,
    }
    assert not list(tmp_path.glob(".manifest.json.*"))
