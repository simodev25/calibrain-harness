"""Filtered evaluation downloads, using only the local API and temporary SQLite data."""
import asyncio
import json
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest

from ctb import server
from test_openrouter_api import serve


NOW = 1_800_000_000


def report_metrics(md):
    return json.loads(md.split("## Raw metrics\n\n```json\n", 1)[1].split("\n```", 1)[0])


def seed(engine):
    base = {
        "ts": NOW - 60, "symbol": "EURUSD.pro", "decision_tf": "5",
        "qset_version": "perp-v2.0", "model_provider": "openrouter",
        "model_id": engine.s.model_id, "market_id": engine.s.market_id,
        "run_id": engine.run["id"], "request_bytes": 100,
        "parsed_json": {"direction": {"p": 0.5}},
    }
    variants = [
        {}, {"symbol": "OLDUSDT"}, {"decision_tf": "15"}, {"ts": NOW - 7 * 3600},
        {"qset_version": "perp-v1.0"}, {"model_id": "typesafe/jev-1.13"},
        {"market_id": "bybit:historic"}, {"run_id": 999},
    ]
    for i, fields in enumerate(variants, 1):
        decision_id = engine.db.insert("decisions", {**base, **fields})
        engine.db.insert("trades", {
            "decision_id": decision_id, "run_id": fields.get("run_id", base["run_id"]),
            "symbol": fields.get("symbol", base["symbol"]), "side": "long", "status": "closed",
            "realized_pnl": i, "ev_r": 0.2, "currency": "EUR", "venue": "mt5",
        })


@pytest.mark.parametrize("filters,expected", [
    ({"symbol": "EURUSD.pro"}, 5),
    ({"tf": "5"}, 5),
    ({"hours": "6"}, 5),
    ({"qset": "perp-v2"}, 5),
    ({"model_id": "typesafe/jev-1.13"}, 1),
    ({"symbol": "EURUSD.pro", "tf": "5", "hours": "6", "qset": "perp-v2"}, 2),
    ({}, 6),
])
def test_download_uses_the_same_subset_as_metrics(tmp_path, monkeypatch, filters, expected):
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: NOW))

    async def check(client, engine):
        seed(engine)
        query = urlencode(filters)
        metrics = await (await client.get("/api/metrics?" + query)).json()
        response = await client.get("/api/report?" + query)
        assert response.status == 200
        md = await response.text()
        exported = report_metrics(md)
        assert metrics["ops"]["requests"] == expected
        assert exported["ops"]["requests"] == expected
        assert exported["generated_from"] == metrics["generated_from"]
        assert exported["trading"] == metrics["trading"]
        assert exported["validation"]["decisions"] == expected
        assert exported["validation"]["execution"]["trades"] == expected
        assert exported["filters"] == metrics["filters"]
        assert "## Evaluation scope" in md
        assert "Content-Disposition" in response.headers
        assert not (tmp_path / "model_report.md").exists()

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_historical_download_keeps_run_identity_and_filters_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: NOW))

    async def check(client, engine):
        seed(engine)
        run = engine.run["id"]
        engine.db.update("runs", run, {"config_json": {
            "venue": "demo", "model_provider": "kairos", "symbols": ["OLDUSDT"],
            "decision_tf": "15", "qset": "perp-v1",
        }})
        engine.db.conn.execute(
            "UPDATE decisions SET market_id='bybit:historic', model_provider='kairos', model_id=NULL WHERE run_id=?",
            (run,),
        )
        engine.db.conn.commit()
        query = urlencode({"run": run, "symbol": "OLDUSDT", "tf": "5", "hours": "6", "qset": "perp-v2"})
        metrics = await (await client.get("/api/metrics?" + query)).json()
        md = await (await client.get("/api/report?" + query)).text()
        exported = report_metrics(md)
        assert metrics["ops"]["requests"] == exported["ops"]["requests"] == 1
        assert exported["validation"]["decisions"] == exported["validation"]["execution"]["trades"] == 1
        assert exported["generated_from"]["model_id"] is None
        assert exported["generated_from"]["market_id"] is None
        prose = md.split("## Raw metrics")[0]
        assert "Bybit" in prose and "OLDUSDT" in prose
        assert engine.s.model_id not in prose and "Active model" not in prose
        assert "perp-v2" in prose and "6" in prose

    asyncio.run(serve(tmp_path, monkeypatch, check))


@pytest.mark.parametrize("query", [
    "run=abc", "run=0", "run=-1", "run=99999", "hours=abc", "hours=nan",
    "hours=inf", "hours=-1", "hours=0", "tf=999", "qset=perp-v%",
    "qset=unknown", "symbol=UNKNOWN", "model_id=unknown", "model=unknown",
    "hours=6&hours=24", "hours=1e100", "hours=1e308",
])
def test_evaluation_routes_reject_invalid_filters(tmp_path, monkeypatch, query):
    async def check(client, engine):
        for route in ("metrics", "report", "validation"):
            response = await client.get(f"/api/{route}?{query}")
            assert response.status == 400, (route, query, await response.text())
            assert (await response.json())["error"]

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_report_get_does_not_overwrite_existing_file(tmp_path, monkeypatch):
    target = tmp_path / "model_report.md"
    target.write_text("user-authored report", encoding="utf-8")

    async def check(client, engine):
        response = await client.get("/api/report")
        assert response.status == 200
        assert target.read_text(encoding="utf-8") == "user-authored report"

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_validation_endpoint_observes_symbol_question_set_and_time(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: NOW))

    async def check(client, engine):
        seed(engine)
        response = await client.get("/api/validation?symbol=EURUSD.pro&qset=perp-v2&hours=6&tf=5")
        assert response.status == 200
        validation = await response.json()
        assert validation["decisions"] == 2
        assert validation["execution"]["trades"] == 2

    asyncio.run(serve(tmp_path, monkeypatch, check))


def test_known_empty_scopes_are_valid_even_for_retired_run_configuration(tmp_path, monkeypatch):
    async def check(client, engine):
        run = engine.run["id"]
        engine.db.update("runs", run, {"config_json": {
            "venue": "demo", "symbols": ["RETIREDUSDT"], "model_id": "retired/model",
            "model_provider": "kairos", "decision_tf": "5", "qset": "perp-v1",
        }})
        for route in ("metrics", "report", "validation"):
            for query in ("qset=perp-v2.0", urlencode({
                "run": run, "symbol": "RETIREDUSDT", "model_id": "retired/model",
            })):
                response = await client.get(f"/api/{route}?{query}")
                assert response.status == 200, (route, await response.text())
                data = report_metrics(await response.text()) if route == "report" else await response.json()
                assert data.get("ops", {}).get("requests", data.get("decisions")) == 0

    asyncio.run(serve(tmp_path, monkeypatch, check))
