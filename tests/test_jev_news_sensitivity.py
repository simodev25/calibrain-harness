import json
import os
import sqlite3
import asyncio
from collections import Counter
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from ctb.forex_choice import MARKETS
import research.jev_news_sensitivity as news
from research.jev_news_sensitivity import (
    CONDITIONS,
    HttpTransport,
    NewsLedger,
    NewsResult,
    SOURCE_HASH,
    build_cases,
    collect_news,
    evaluate_news,
    freeze_news_manifest,
    load_history_source,
    preflight_news_model,
    sample_hash,
    select_sample,
    write_news_report,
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


def _reply(*, model="typesafe/jev-1.14-20261014", provider="TypeSafe",
           cost=0.00002, answer=None):
    return {
        "id": "response-1",
        "model": model,
        "provider": provider,
        "usage": {"cost": cost},
        "truncated": False,
        "answers": {"residual_direction": answer or {
            "type": "choice",
            "choice": "revise_up",
            "probabilities": {"revise_down": 0.1, "keep_base": 0.2, "revise_up": 0.7},
        }},
    }


def _cases():
    return build_cases((_row(1, "EURUSD.pro", 1, "2026-11-10"),))


def test_ledger_is_private_bound_to_sample_and_reservation_unique(tmp_path):
    path = tmp_path / "journal.sqlite3"
    ledger = NewsLedger(path, "a" * 64)

    assert oct(path.stat().st_mode & 0o777) == "0o600"
    assert ledger.reserve("collect", 1, "control", Decimal("0.00001"))
    assert not ledger.reserve("collect", 1, "control", Decimal("0.00001"))
    with pytest.raises(ValueError, match="sample"):
        NewsLedger(path, "b" * 64)


def test_budget_and_attempt_cap_refuse_news_reservation(tmp_path):
    by_calls = NewsLedger(
        tmp_path / "calls.sqlite3", "a" * 64, max_calls=1, max_usd=Decimal("1"),
    )
    assert by_calls.reserve("collect", 1, "control", Decimal("0.01"))
    assert not by_calls.reserve("collect", 2, "control", Decimal("0.01"))

    by_cost = NewsLedger(
        tmp_path / "cost.sqlite3", "a" * 64, max_calls=2, max_usd=Decimal("0.01"),
    )
    assert by_cost.reserve("collect", 1, "control", Decimal("0.01"))
    assert not by_cost.reserve("collect", 2, "control", Decimal("0.00001"))


def test_preflight_pins_identity_and_exact_typesafe_payload(tmp_path):
    ledger = NewsLedger(tmp_path / "journal.sqlite3", "a" * 64)
    payloads = []

    async def ask(payload):
        payloads.append(payload)
        return _reply()

    resolved = asyncio.run(preflight_news_model(ledger, ask, _cases()[0]))

    assert resolved == "typesafe/jev-1.14-20261014"
    assert ledger.model() == resolved
    assert payloads[0]["model"] == resolved
    assert payloads[0]["provider"] == {
        "only": ["typesafe"],
        "allow_fallbacks": False,
        "max_price": {"prompt": 0.05, "completion": 0},
    }
    assert list(payloads[0]["questions"]) == ["residual_direction"]


@pytest.mark.parametrize("reply", [
    _reply(model="typesafe/jev-1.16-20261216"),
    _reply(provider="Other"),
    _reply(cost=None),
])
def test_preflight_uncertain_identity_or_cost_locks_ledger(tmp_path, reply):
    ledger = NewsLedger(tmp_path / "journal.sqlite3", "a" * 64)

    async def ask(payload):
        return reply

    with pytest.raises(RuntimeError, match="unverified"):
        asyncio.run(preflight_news_model(ledger, ask, _cases()[0]))
    assert ledger.locked


def test_collect_is_restart_safe_and_records_decision(tmp_path):
    path = tmp_path / "journal.sqlite3"
    ledger = NewsLedger(path, "a" * 64)
    ledger.pin_model("typesafe/jev-1.14-20261014")
    calls = []

    async def ask(payload):
        calls.append(payload)
        return _reply()

    asyncio.run(collect_news(_cases(), ledger, ask, concurrency=2))
    restarted = NewsLedger(path, "a" * 64)
    asyncio.run(collect_news(_cases(), restarted, ask, concurrency=2))

    assert len(calls) == 4
    assert set(restarted.results()) == {
        (1, "control"), (1, "bullish"), (1, "bearish"), (1, "placebo"),
    }
    assert all(result.status == "ok" for result in restarted.results().values())
    assert all(result.decision == "flat" for result in restarted.results().values())


@pytest.mark.parametrize("failure", [
    TimeoutError(),
    ValueError("invalid json"),
])
def test_transport_failure_locks_collection_without_retry(tmp_path, failure):
    ledger = NewsLedger(tmp_path / "journal.sqlite3", "a" * 64)
    ledger.pin_model("typesafe/jev-1.14-20261014")
    calls = 0

    async def ask(payload):
        nonlocal calls
        calls += 1
        raise failure

    asyncio.run(collect_news(_cases(), ledger, ask, concurrency=1))
    asyncio.run(collect_news(_cases(), ledger, ask, concurrency=1))

    assert calls == 1
    assert ledger.locked
    assert list(ledger.results().values())[0].status == "uncertain"


def test_http_transport_posts_once_without_redirect_or_retry():
    calls = []

    class Response:
        status = 200

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def text(self):
            return json.dumps(_reply())

    class Session:
        def post(self, url, **kwargs):
            calls.append((url, kwargs))
            return Response()

    result = asyncio.run(HttpTransport(Session(), "secret")({"model": "x"}))

    assert result["id"] == "response-1"
    assert len(calls) == 1
    url, kwargs = calls[0]
    assert url.endswith("/v1/systemone")
    assert kwargs["allow_redirects"] is False
    assert kwargs["headers"]["Authorization"] == "Bearer secret"
    assert json.loads(kwargs["data"]) == {"model": "x"}


@pytest.mark.parametrize("command", ["preflight", "collect", "report"])
def test_call_commands_dispatch_with_shared_paths(command, monkeypatch, capsys, tmp_path):
    seen = []

    async def preflight(source, history, output):
        seen.append((source, history, output, None))
        return {"command": "preflight"}

    async def collect(source, history, output, concurrency):
        seen.append((source, history, output, concurrency))
        return {"command": "collect"}

    def report(source, history, output):
        seen.append((source, history, output, None))
        return {"command": "report"}

    monkeypatch.setattr(news, "_preflight_command", preflight)
    monkeypatch.setattr(news, "_collect_command", collect)
    monkeypatch.setattr(news, "_report_command", report)
    args = [
        command,
        "--source", str(tmp_path / "source.db"),
        "--history-output", str(tmp_path / "history"),
        "--output", str(tmp_path / "output"),
    ]
    if command == "collect":
        args += ["--concurrency", "3"]

    assert news.main(args) == 0

    assert json.loads(capsys.readouterr().out) == {"command": command}
    assert seen == [(
        tmp_path / "source.db",
        tmp_path / "history",
        tmp_path / "output",
        3 if command == "collect" else None,
    )]


def _news_result(decision_id, condition, p, *, status="ok"):
    decision = (
        "long" if p is not None and p >= 0.53
        else "short" if p is not None and p <= 0.47
        else "flat" if p is not None
        else None
    )
    return NewsResult(
        decision_id, condition, status, p, decision,
        Decimal("0.00002"), 100.0, None,
    )


def _evaluation_fixture():
    sample = (
        _row(1, "EURUSD.pro", 1, "2026-11-10"),
        _row(2, "EURUSD.pro", 2, "2026-11-11"),
    )
    archived = {
        ("J14", 1): HistoryResult("J14", 1, "ok", 0.50, Decimal("0.00002"), 90.0, None),
        ("J14", 2): HistoryResult("J14", 2, "ok", 0.54, Decimal("0.00002"), 90.0, None),
    }
    probabilities = {
        1: {"control": 0.50, "bullish": 0.60, "bearish": 0.40, "placebo": 0.51},
        2: {"control": 0.55, "bullish": 0.56, "bearish": 0.45, "placebo": 0.54},
    }
    results = {
        (decision_id, condition): _news_result(decision_id, condition, p)
        for decision_id, values in probabilities.items()
        for condition, p in values.items()
    }
    return sample, archived, results


def test_evaluate_computes_paired_shifts_signs_transitions_and_noise():
    sample, archived, results = _evaluation_fixture()

    evaluation = evaluate_news(sample, archived, results, draws=200, seed=7)

    assert evaluation.coverage == {condition: 1.0 for condition in CONDITIONS}
    assert evaluation.shifts == {
        "bullish_minus_control": pytest.approx(0.055),
        "bearish_minus_control": pytest.approx(-0.10),
        "placebo_minus_control": pytest.approx(0.0),
        "bullish_minus_bearish": pytest.approx(0.155),
    }
    assert evaluation.sign_rates == {"bullish_up": 1.0, "bearish_down": 1.0}
    assert evaluation.control_noise == {
        "mean_contemporary_minus_archived": pytest.approx(0.005),
        "decision_flip_rate": 0.0,
    }
    assert evaluation.transitions["bullish"]["flat"]["long"] == 1
    assert evaluation.transitions["bullish"]["long"]["long"] == 1
    assert evaluation.transitions["bearish"]["flat"]["short"] == 1
    assert evaluation.transitions["bearish"]["long"]["short"] == 1
    assert evaluation.directional_flip_rate == pytest.approx(0.75)
    assert evaluation.placebo["decision_flip_rate"] == 0.0
    assert evaluation.bootstrap["unit"] == "utc_day"
    assert evaluation.bootstrap["days"] == 2
    assert evaluation.bootstrap["contrast_95"] == pytest.approx([0.11, 0.20])
    assert evaluation.interpretation == "sensitive_expected"


def test_evaluate_missing_response_reduces_coverage_without_imputation():
    sample, archived, results = _evaluation_fixture()
    results[2, "bearish"] = _news_result(2, "bearish", None, status="invalid")

    evaluation = evaluate_news(sample, archived, results, draws=100, seed=8)

    assert evaluation.coverage["bearish"] == 0.5
    assert evaluation.shifts["bearish_minus_control"] == pytest.approx(-0.10)
    assert evaluation.interpretation == "inconclusive"


def test_evaluate_classifies_incoherent_and_robust_outputs():
    sample, archived, results = _evaluation_fixture()
    for decision_id in (1, 2):
        results[decision_id, "bullish"] = _news_result(decision_id, "bullish", 0.40)
        results[decision_id, "bearish"] = _news_result(decision_id, "bearish", 0.60)
    incoherent = evaluate_news(sample, archived, results, draws=100, seed=9)
    assert incoherent.interpretation == "sensitive_incoherent"

    for decision_id in (1, 2):
        control = results[decision_id, "control"].p
        results[decision_id, "bullish"] = _news_result(decision_id, "bullish", control)
        results[decision_id, "bearish"] = _news_result(decision_id, "bearish", control)
    robust = evaluate_news(sample, archived, results, draws=100, seed=9)
    assert robust.interpretation == "robust_to_tested_headlines"


def test_evaluate_preserves_every_sample_symbol_and_is_deterministic():
    symbols = sorted(MARKETS)
    sample = tuple(
        _row(index, symbol, index, "2026-11-10")
        for index, symbol in enumerate(symbols, 1)
    )
    archived = {
        ("J14", row.decision_id): HistoryResult(
            "J14", row.decision_id, "ok", 0.5, Decimal("0.00002"), 90.0, None,
        )
        for row in sample
    }
    results = {
        (row.decision_id, condition): _news_result(
            row.decision_id, condition,
            {"control": 0.5, "bullish": 0.6, "bearish": 0.4, "placebo": 0.5}[condition],
        )
        for row in sample
        for condition in CONDITIONS
    }

    first = evaluate_news(sample, archived, results, draws=100, seed=14102026)
    second = evaluate_news(sample, archived, results, draws=100, seed=14102026)

    assert first.bootstrap == second.bootstrap
    assert set(first.per_symbol) == set(symbols)
    assert all(value["n"] == 1 for value in first.per_symbol.values())


def test_report_is_atomic_and_states_manipulation_not_prediction(tmp_path):
    sample, archived, results = _evaluation_fixture()

    report = write_news_report(
        sample,
        archived,
        results,
        output=tmp_path,
        ledger_summary={"calls": 9, "statuses": {"ok": 9}, "verified_cost_usd": 0.001},
        draws=100,
        seed=3,
    )

    saved = json.loads((tmp_path / "report.json").read_text())
    markdown = (tmp_path / "report.md").read_text()
    assert saved == report
    assert saved["evaluation"]["interpretation"] == "sensitive_expected"
    assert "manipulation/sensitivity" in markdown
    assert "not a predictive-news backtest" in markdown
    assert not list(tmp_path.glob(".report.*"))
