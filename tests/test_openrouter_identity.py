"""Model-version isolation and non-destructive upgrades, without external APIs."""
import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

from ctb import config, engine as engine_mod, runs
from ctb.calibration import Calibrator, MIN_FIT, PRIOR_W
from ctb.config import Settings
from ctb.db import DB, SCHEMA
from ctb.engine import Engine
from ctb.evaluation import metrics, validation
from ctb.kairos.client import KairosError, KairosResult, SystemOneClient
from ctb.models import get


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("CTB_OPENROUTER_MODEL", "typesafe/jev-1.14")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setattr(engine_mod, "save_env", lambda updates: config.save_env(updates, tmp_path / ".env"))
    s = Settings(db_path=tmp_path / "ctb.db")
    e = Engine(s)
    e.session = None  # no live calls in identity tests
    e.kairos = SystemOneClient(s.model_spec, e.session)
    e.run = runs.ensure(e.db, s)
    yield e
    e.db.conn.close()


def test_upgrade_preserves_unknown_model_and_history(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.execute("INSERT INTO decisions(ts,symbol,model_meta_json) VALUES(1,'BTCUSDT','{}')")
        conn.execute("INSERT INTO runs(name,started_ts,config_json) VALUES('historic',1,'{}')")
    for _ in range(2):
        db = DB(path)
        row = db.one("SELECT * FROM decisions")
        assert row["symbol"] == "BTCUSDT"
        assert row["model_provider"] == "kairos"
        assert row["model_id"] is None
        assert db.one("SELECT name FROM runs")["name"] == "historic"
        db.conn.close()


def test_switch_starts_run_clears_stale_validation_and_uses_shared_key(engine):
    e = engine
    old_run = e.run["id"]
    e.validation = {"old": True}
    e.validated = {"BTCUSDT": {"ok": True}}
    e.drift_state = {"alarm": True}
    e.calibrator.overrides = {"direction": "drift"}
    result = asyncio.run(e.set_model("typesafe/jev-1.13"))
    assert result["model_id"] == "typesafe/jev-1.13"
    assert result["model_provider"] == "openrouter"
    assert e.kairos.url == "https://openrouter.ai/api/v1/systemone"
    assert e.kairos.model == "typesafe/jev-1.13"
    assert e.run["id"] != old_run
    assert e.db.one("SELECT ended_ts FROM runs WHERE id=?", (old_run,))["ended_ts"] is not None
    assert not e.validation and not e.validated and not e.drift_state
    assert not e.calibrator.overrides
    assert e.calibrator.weights["direction"] == {"model": PRIOR_W}
    assert "sk-or-test" not in str(result)
    again = asyncio.run(e.set_model("typesafe/jev-1.13"))
    assert again["unchanged"]


@pytest.mark.parametrize("status", ["open", "opening"])
def test_switch_rejects_open_bot_trades(engine, status):
    engine.db.insert("trades", {"symbol": "BTCUSDT", "side": "long", "status": status})
    with pytest.raises(ValueError, match="open bot trades"):
        asyncio.run(engine.set_model("typesafe/jev-1.13"))
    assert engine.s.model_id == "typesafe/jev-1.14"


def test_switch_rejects_unconfigured_or_unknown_model(engine, monkeypatch):
    with pytest.raises(ValueError, match="unsupported model"):
        asyncio.run(engine.set_model("typesafe/jev-router"))
    monkeypatch.delenv("OPENROUTER_API_KEY")
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        asyncio.run(engine.set_model("typesafe/jev-1.13"))
    assert engine.s.model_id == "typesafe/jev-1.14"


def test_switch_rejects_inflight_decisions(engine):
    engine.inflight.add("BTCUSDT")
    with pytest.raises(ValueError, match="in.flight"):
        asyncio.run(engine.set_model("typesafe/jev-1.13"))


def test_restart_resumes_only_matching_model_identity(engine):
    e = engine
    original = e.run["id"]
    assert runs.ensure(e.db, e.s)["id"] == original
    e.s.model_id = "typesafe/jev-1.13"
    changed = runs.ensure(e.db, e.s)
    assert changed["id"] != original
    assert changed["config_json"]["model_id"] == "typesafe/jev-1.13"
    e.db.update("runs", changed["id"], {"config_json": {"venue": e.s.venue, "model_provider": "jev"}})
    assert runs.ensure(e.db, e.s)["id"] != changed["id"]


def test_restart_model_change_does_not_reassign_open_trades(engine):
    engine.db.insert("trades", {"symbol": "BTCUSDT", "side": "long", "status": "open"})
    original = engine.run["id"]
    engine.s.model_id = "typesafe/jev-1.13"
    with pytest.raises(ValueError, match="open bot trades"):
        runs.ensure(engine.db, engine.s)
    assert runs.current(engine.db)["id"] == original


def test_probe_task_blocks_switch_until_its_old_model_work_finishes(engine):
    async def run():
        gate = asyncio.Event()
        task = asyncio.create_task(gate.wait())
        engine.probe_tasks.add(task)
        try:
            with pytest.raises(ValueError, match="in.flight"):
                await engine.set_model("typesafe/jev-1.13")
        finally:
            gate.set()
            await task
        result = await engine.set_model("typesafe/jev-1.13")
        assert result["model_id"] == "typesafe/jev-1.13"
    asyncio.run(run())


def test_model_id_isolates_calibration_metrics_and_validation(engine):
    db = engine.db
    for model_id, count, run in [("typesafe/jev-1.14", MIN_FIT + 2, 1), ("typesafe/jev-1.13", 1, 2), (None, 1, 3)]:
        for i in range(count):
            db.insert("decisions", {
                "ts": 10000 * (i + 1), "symbol": "BTCUSDT", "qset_version": "perp-v2.0", "decision_tf": "5",
                "horizon_min": 1, "sl_bp": 50, "model_provider": "openrouter", "model_id": model_id, "run_id": run,
                "parsed_json": {"direction": {"p": 0.9}}, "request_bytes": 100,
                "decision_json": {"meta": {"base_rates": {"price_higher_at_horizon": 0.5}}},
                "label_json": {"return_pct": 0.1 if i % 2 else -0.1, "max_up_pct": 0, "max_down_pct": 0},
            })
    selected = {"id": "typesafe/jev-1.14"}
    cal = Calibrator(db, tf_fn=lambda: "5", provider_fn=lambda: "openrouter", model_fn=lambda: selected["id"])
    assert cal.refit()["direction"] == {"model": 0.0}
    selected["id"] = "typesafe/jev-1.13"
    assert cal.maybe_refit()["direction"] == {"model": PRIOR_W}
    m = metrics.compute(db, model="openrouter", model_id=selected["id"])
    assert m["ops"]["requests"] == 1
    assert validation.compute(db, model="openrouter", model_id=selected["id"])["decisions"] == 1
    assert len(validation.load(db, model_id=selected["id"])) == 1
    assert metrics.compute(db, run_id=3)["ops"]["requests"] == 1  # historical unknown identity remains visible


def test_model_filters_apply_to_trade_and_probe_statistics(engine):
    db = engine.db
    for i, model_id in enumerate(("typesafe/jev-1.14", "typesafe/jev-1.13"), 1):
        fields = {"ts": i, "symbol": "BTCUSDT", "model_provider": "openrouter", "model_id": model_id,
                  "parsed_json": {"direction": {"p": 0.5}}, "request_bytes": 100}
        rid = db.insert("decisions", fields)
        db.insert("decisions", {**fields, "probe": "repeat", "probe_of": rid})
        db.insert("trades", {"decision_id": rid, "symbol": "BTCUSDT", "side": "long",
                             "status": "closed", "realized_pnl": i * 10, "risk_usd": 1, "ev_r": 0.2})
    m = metrics.compute(db, model="openrouter", model_id="typesafe/jev-1.13")
    assert m["trading"]["closed"] == 1
    assert m["trading"]["net_pnl_usdt"] == 20
    assert m["consistency"]["repeat_probes"] == 1
    assert validation.compute(db, model="openrouter", model_id="typesafe/jev-1.13")["execution"]["trades"] == 1


def test_auxiliary_direct_models_and_news_are_disabled(engine):
    engine.s.ensemble = ["kairos", "jev"]
    engine._build_members()
    assert engine.members == {}
    engine.s.kairos_news_enabled = True  # even an old in-memory override cannot bypass capability
    asyncio.run(engine.on_news({"id": "test"}))
    assert engine.db.query("SELECT * FROM news") == []


def test_decisions_and_probes_record_requested_identity_even_on_error(engine, monkeypatch):
    async def failed(*args, **kwargs):
        raise KairosError("auth", "no access", request_id="failed-check")
    monkeypatch.setattr(engine.kairos, "ask", failed)
    meta = {"price": 100, "sl_bp": 50, "tp_bp": 75, "horizon_min": 120}
    async def run():
        row = await engine._ask("BTCUSDT", {}, {}, meta, probe=None)
        await engine._store_probe("BTCUSDT", {}, {}, meta, {"error": KairosError("auth", "no access")},
                                  probe="mirror_pair", probe_of=row["id"])
    asyncio.run(run())
    for row in engine.db.query("SELECT * FROM decisions"):
        assert row["model_id"] == "typesafe/jev-1.14"
        assert row["model_provider"] == "openrouter"
        assert row["error_kind"] == "auth"


def test_only_openrouter_key_can_be_saved(engine, tmp_path):
    for provider in ("kairos", "jev"):
        with pytest.raises(ValueError, match="OpenRouter"):
            asyncio.run(engine.set_model_key(provider, "old-key"))
    assert not (tmp_path / ".env").exists()
    # A failed connectivity check is not reported as success and the saved secret never returns.
    async def failed(*args, **kwargs):
        raise KairosError("auth", "no access")
    engine.kairos.ask = failed
    # The method rebuilds a client; patch the network boundary, not the persistence side effect.
    engine._model_client = lambda *args: engine.kairos
    result = asyncio.run(engine.set_model_key("openrouter", "sk-or-test"))
    assert result["ok"] is False
    assert "no access" in result["error"]
    assert (tmp_path / ".env").read_text() == "OPENROUTER_API_KEY=sk-or-test\n"


def test_legacy_open_positions_start_management_only_and_migrate_after_flat(engine, monkeypatch):
    e = engine
    e.s.venue, e.s.market_id = "mt5", "mt5:test"
    old_run = e.run["id"]
    e.db.update("runs", old_run, {"config_json": {"venue": e.s.venue, "model_provider": "kairos",
                                                "model_id": "DMIND/Kairos", "market_id": "mt5:test"}})
    trade = e.db.insert("trades", {"run_id": old_run, "symbol": "BTCUSDT", "side": "long", "status": "open",
                                   "market_id": "mt5:test", "venue": "mt5"})
    e.s.trading_enabled = True
    started = []
    class MCP:
        connected = True
        def __init__(self, *args, **kwargs): pass
        async def start(self): pass
        async def stop(self): pass
    async def warmup(_feed):
        _feed.store.context.update(market_id="mt5:test", broker_account={"mode": "demo"})
    async def start_executor():
        started.append(True)
        e.executor = SimpleNamespace(sync_error=None)
    monkeypatch.setattr(engine_mod, "Mt5McpClient", MCP)
    monkeypatch.setattr(engine_mod.Mt5Feed, "warmup", warmup)
    monkeypatch.setattr(e, "_start_executor", start_executor)
    async def run():
        try:
            await e.start()
            assert started == [True]
            assert e.model_recovery is True
            assert e.run["id"] == old_run
            assert e.s.trading_enabled is False
            assert await e.decide("BTCUSDT") is None
            assert e.budget.used() == 0
            assert e._maybe_finish_model_recovery() is False
            e.db.update("trades", trade, {"status": "closed"})
            assert e._maybe_finish_model_recovery() is True
            assert e.model_recovery is False
            assert e.run["id"] != old_run
            assert e.run["config_json"]["model_id"] == "typesafe/jev-1.14"
            assert e.db.one("SELECT run_id FROM trades WHERE id=?", (trade,))["run_id"] == old_run
            assert e.s.trading_enabled is False
        finally:
            await e.stop()
    asyncio.run(run())


@pytest.mark.parametrize("answer", [{}, {"is_check": None}, {"is_check": 1}, {"is_check": []},
                                   {"is_check": {"noul": None}}, {"is_check": {"noul": float("nan")}},
                                   {"is_check": {"noul": -0.1}}, {"is_check": {"noul": 1.1}},
                                   {"is_check": {"noul": True}}, {"is_check": {"type": "choice", "noul": 0.9}}])
def test_connectivity_rejects_missing_or_invalid_typed_answer(engine, monkeypatch, answer):
    async def ask(*args, **kwargs):
        return KairosResult(answers=answer, usage={}, metadata={"request_id": "check-id"},
                            latency_ms=1, attempts=1, request_bytes=10)
    monkeypatch.setattr(engine.kairos, "ask", ask)
    result = asyncio.run(engine.test_model())
    assert result["ok"] is False
    assert result["error_kind"] == "malformed_response"
    assert result["request_id"] == "check-id"
