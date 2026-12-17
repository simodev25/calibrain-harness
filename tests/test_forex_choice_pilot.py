import asyncio
import hashlib
import json
from types import SimpleNamespace

import pytest

from ctb import forex_choice as pilot
from ctb import engine as engine_mod
from ctb.config import Settings
from test_openrouter import Reply, Session


def state():
    return {"last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": 0.48},
            "trend_by_timeframe": {"15m": {"return_last_bar_pct": 0.2, "ticket": 7}},
            "open_position": {"ticket": 42}, "account": "private"}


def reply(*, model="typesafe/jev-1.14-20261014", winner="revise_up", truncated=False):
    return Reply(200, {"id": "fixture", "model": model, "provider": "TypeSafe", "truncated": truncated,
                       "usage": {"cost": 0.000022218}, "answers": {"residual_direction": {"type": "choice",
                           "choice": winner, "probabilities": {"revise_down": 0, "keep_base": 0, "revise_up": 1}}}})


def run(path, http, *, ready=lambda: True, now=901):
    return asyncio.run(pilot.assess(http, path, "EURUSD.pro", 900_000, state(), ready=ready, clock=lambda: now))


def test_pilot_one_pinned_request_durable_no_resend_and_no_private_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-fixture")
    session = Session(reply())
    p = tmp_path / "pilot.db"
    result = run(p, session)
    assert result.status == "ok" and result.p == 0.58 and result.base == 0.48
    assert result.agrees("long", 0.05) and not result.agrees("short", 0.05)
    assert run(p, session).status == "budget_or_duplicate"
    [(url, kw)] = session.requests
    assert url.endswith("/api/v1/systemone") and kw["allow_redirects"] is False
    body = json.loads(kw["data"])
    assert body["model"] == "typesafe/jev-1.14-20261014"
    assert body["provider"]["only"] == ["typesafe"] and body["provider"]["allow_fallbacks"] is False
    assert list(body["questions"]) == ["residual_direction"]
    assert body["state"]["trend_by_timeframe"]["15m"] == {"return_last_bar_pct": 0.2}
    assert not any(word in kw["data"] for word in ("private", "ticket", "open_position", "synthetic"))


@pytest.mark.parametrize("failure", ["unknown_route", "rate_limit"])
def test_pilot_unknown_bill_or_route_latches_across_other_pairs_and_restarts(tmp_path, monkeypatch, failure):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-fixture")
    session = Session(reply(model="unknown") if failure == "unknown_route" else Reply(429, {}))
    path = tmp_path / "pilot.db"
    result = run(path, session)
    assert result.status == "billing_unverified" and not result.agrees("long", 0)
    result = asyncio.run(pilot.assess(session, path, "EURJPY.pro", 1800_000, state(),
                                      ready=lambda: True, clock=lambda: 1801))
    assert result.status == "budget_or_duplicate"
    assert len(session.requests) == 1


def test_pilot_does_not_send_without_verified_scope_or_near_expiry(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-fixture")
    session = Session(reply())
    path = tmp_path / "pilot.db"
    assert run(path, session, ready=lambda: False).status == "scope_unverified"
    assert run(path, session, now=929).status == "expired"
    assert not session.requests and not path.exists()


def test_pilot_truncated_answer_is_not_a_permission_to_enter(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-fixture")
    result = run(tmp_path / "pilot.db", Session(reply(truncated=True)))
    assert result.status == "invalid" and not result.agrees("long", 0)


def test_pilot_target_is_exact_and_does_not_affect_other_routes():
    for symbol in ("GOLD.pro", "ETHUSD", "US100.pro", "NZDUSD.pro"):
        assert not pilot.in_scope(symbol, "typesafe/jev-1.14", "15", 240)
    assert not pilot.in_scope("EURUSD.pro", "typesafe/jev-1.13", "15", 240)
    assert not pilot.in_scope("EURUSD.pro", "typesafe/jev-1.14", "5", 240)
    assert not pilot.in_scope("EURUSD.pro", "typesafe/jev-1.14", "15", 120)
    assert pilot.in_scope("EURUSD.pro", "typesafe/jev-1.14", "15", 240)


@pytest.mark.parametrize("symbol,mode,enable,execute,event,reply_factory,want,requests,verdict", [
    ("EURUSD.pro", "demo", True, True, True, reply, True, 1, "pass"),
    ("EURUSD.pro", "demo", True, True, True, lambda: reply(winner="keep_base"), False, 1, "veto"),
    ("EURUSD.pro", "real", True, True, True, reply, False, 0, "veto"),
    ("EURUSD.pro", "demo", False, True, True, reply, True, 0, None),
    ("EURUSD.pro", "demo", True, False, True, reply, False, 0, None),
    ("EURUSD.pro", "demo", True, True, False, reply, False, 0, None),
    ("NZDUSD.pro", "demo", True, True, True, reply, True, 0, None),
    ("GBPUSD.pro", "switched_before", True, True, True, reply, False, 0, "veto"),
    ("GBPUSD.pro", "switched_during", True, True, True, reply, False, 1, "veto"),
    ("GBPUSD.pro", "drift_during", True, True, True, reply, False, 1, "veto"),
    ("GBPUSD.pro", "old_bridge", True, True, True, reply, False, 0, "veto"),
])
def test_engine_pilot_veto_only_preserves_bracket_and_uses_verified_demo_scope(
        tmp_path, monkeypatch, symbol, mode, enable, execute, event, reply_factory, want, requests, verdict):
    mid = "mt5:" + hashlib.sha256(b"fixture-demo").hexdigest()[:20]
    if enable:
        monkeypatch.setenv("CTB_FOREX_CHOICE_DEMO_MARKET", mid)
    else:
        monkeypatch.delenv("CTB_FOREX_CHOICE_DEMO_MARKET", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-fixture")
    monkeypatch.setattr(engine_mod, "time", SimpleNamespace(time=lambda: 901))
    s = Settings(db_path=tmp_path / "production.db", venue="mt5", market_id=mid, symbols=[symbol],
                 decision_tf="15", exploration_mode=True, direction_source="model", trade_trigger="events",
                 require_big_move=False, require_validated=False, explore_min_lean_r=0, min_direction_margin=0.05,
                 symmetrize=False, kill_file=tmp_path / "kill")
    s.trading_enabled = True
    eng = engine_mod.Engine(s)
    orders = []

    async def open_order(**kw):
        orders.append(kw)
        return {"ok": True}

    eng.executor = SimpleNamespace(account={"mode": mode, "account_id": "fixture-demo",
                                           "protected_entry_deadline": mode != "old_bridge",
                                           "time_basis": {"server": "OANDATMS-MT5", "timezone": "Europe/Warsaw"}},
                                   sync_error=None, halted_reason=None, last_sync=900,
                                   position_summary=lambda _: None, open=open_order)
    account_reads = []

    async def broker_call(name):
        assert name == "account"
        account_reads.append(name)
        if mode == "switched_before" or (mode == "switched_during" and eng.session.requests):
            return eng.executor.account | {"account_id": "different-demo"}
        return eng.executor.account

    if mode != "real":
        eng.executor.account["mode"] = "demo"
    eng.mcp = SimpleNamespace(connected=True, call=broker_call)
    eng.store.ws_connected = True
    eng.store.context["market_id"] = mid
    response = reply_factory()
    if mode == "drift_during":
        class DriftReply(Reply):
            async def text(self):
                eng.drift_state = {"alarm": True}
                return await super().text()
        response = DriftReply(response.status, response.body)
    eng.session = Session(response)
    s.drift_action = "pause"
    eng.probe_rate = 0
    eng._analysis_ready = lambda _: True
    eng.calendar_risk = lambda _: {"blocked": False}
    monkeypatch.setattr(engine_mod, "build_state", lambda *a, **k: (state(), {
        "sl_bp": 10, "tp_bp": 20, "cost_bp": 0, "price": 1.2, "bar_close_time": 900_000,
        "horizon_min": 240, "events": ["range_break_up"] if event else [],
    }))

    async def baseline(*a, **k):
        row = {"ts": 901, "symbol": symbol, "market_id": mid, "parsed_json": {
            "long_bracket": {"probs": {"target_first": 0.6, "stop_first": 0.2, "neither": 0.2}},
            "short_bracket": {"probs": {"target_first": 0.2, "stop_first": 0.6, "neither": 0.2}},
            "direction": {"p": 0.45}, "setup_quality": {"score": 1},
        }}
        return row | {"id": eng.db.insert("decisions", row)}

    eng._ask = baseline
    try:
        row = asyncio.run(eng.decide(symbol, execute=execute))
        assert row["decision_json"]["p_up_raw"] == 0.45
        assert len(eng.session.requests) == requests and bool(orders) is want
        if orders:
            kw, = orders
            assert kw["side"] == "long" and kw["sl_bp"] == 10 and kw["tp_bp"] == 20
            assert kw["signal_expires_at"] == 930 and kw["exploration"] is True
            assert kw.get("native_deadline", False) is (verdict == "pass")
            assert kw.get("jev_entry", False) is (symbol == "EURUSD.pro")
        receipt = row["decision_json"].get("forex_choice")
        assert (receipt["result"] if receipt else None) == verdict
        if receipt:
            assert receipt["baseline_action"] == "long"
            assert receipt["baseline_strict_action"] == "flat" and receipt["baseline_exploration"] is True
        if verdict == "pass":
            assert len(account_reads) == 2
        if verdict == "veto":
            assert row["action"] == "flat" and row["decision_json"]["gate_kinds"]["filters"]
    finally:
        eng.db.conn.close()
