import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

from aiohttp.test_utils import TestClient, TestServer
import pytest

from ctb.cross_asset import demo_pilot as pilot
from ctb.cross_asset.data import market_key
from ctb.cross_asset.demo_pilot import quote_feed_state
from ctb.cross_asset.research import Journal, Protocol


@pytest.mark.parametrize("connected,age,expected",[
    (False,1,"SOURCE_UNAVAILABLE"), (True,18,"CONNECTED_QUOTES_STALE"),
    (True,1,"FRESH_DEMO_QUOTES"), (True,-1,"SOURCE_UNAVAILABLE"),
])
def test_stale_probe_never_keeps_live_label(connected,age,expected):
    payload={"checked_at":100-age,"verified_demo":True,"quotes":{"aa":96,"bb":80,"cc":96}}
    state=quote_feed_state(payload,now=100,bridge_connected=connected)
    assert state["status"]==expected
    assert state["fresh"]==(2 if expected=="FRESH_DEMO_QUOTES" else 0)


def test_no_verified_demo_stays_unavailable_even_with_fresh_ticks():
    assert quote_feed_state({"checked_at":100,"verified_demo":False,"quotes":{"aa":100}},
                            now=100,bridge_connected=True)["status"]=="SOURCE_UNAVAILABLE"


DEMO = {"mode": "demo", "read_only": True, "account_id": "fixture:1", "server": "fixture"}


def test_workspace_refuses_unmarked_existing_db_before_broker(tmp_path, monkeypatch):
    @asynccontextmanager
    async def source(_):
        pytest.fail("must refuse the workspace before opening the broker bridge")
        yield

    monkeypatch.setattr("ctb.cross_asset.runtime.broker_source", source)
    archive = tmp_path / "terminal.sqlite3.xasset.sqlite3"
    archive.write_bytes(b"not pilot owned")
    with pytest.raises(ValueError, match="unmarked"):
        asyncio.run(pilot.create_app(SimpleNamespace(workspace=tmp_path, port=8813, campaign=False)))
    assert archive.read_bytes() == b"not pilot owned"


def test_pilot_predictions_are_explicit_and_workspace_has_no_other_services(tmp_path, monkeypatch):
    @asynccontextmanager
    async def source(_):
        async def account():
            return DEMO
        yield SimpleNamespace(account=account)

    monkeypatch.setattr("ctb.cross_asset.runtime.broker_source", source)
    monkeypatch.setattr(pilot.DemoPilot, "start", lambda self: None)

    async def scenario():
        args = SimpleNamespace(workspace=tmp_path / "pilot", port=8813, campaign=False)
        async with TestClient(TestServer(await pilot.create_app(args))) as client:
            assert await (await client.get(pilot.BASE + "/predictions")).json() == {
                "items": [], "status": "NOT_QUALIFIED"}
            assert (await client.post("/api/trading", json={})).status == 403
            assert (await client.get("/ws")).status == 403
            terminal = await (await client.get("/api/overview")).json()
            assert terminal["session_mode"] == "xasset_demo_pilot"
            assert terminal["settings"]["symbols"] == [i.provider_symbol for i in pilot.FX]
            assert terminal["settings"]["decision_tf_minutes"] == 5
        assert not (args.workspace / "terminal.sqlite3").exists()
        assert not list(args.workspace.glob("*backtest*"))

    asyncio.run(scenario())


@pytest.mark.parametrize("changed", [{**DEMO, "account_id": "fixture:2"}, {**DEMO, "mode": "blocked"}])
def test_other_account_blocks_collector_before_any_candles(tmp_path, changed):
    class Client:
        connected = True
        stopped = False

        async def call(self, name, args=None):
            assert name == "account"
            return changed

        async def stop(self):
            self.stopped = True

    journal = Journal(tmp_path / "pilot.sqlite3")
    runtime = pilot.DemoPilot(None, journal, expected_market=market_key(DEMO))
    client = runtime._source = Client()
    asyncio.run(runtime._collect(int(pilot.time.time())))
    assert runtime.identity_blocked and runtime.market is None and client.stopped


def test_existing_campaign_is_not_retried_after_restart(tmp_path):
    journal = Journal(tmp_path / "pilot.sqlite3")
    market = market_key(DEMO)
    p = Protocol(market, 5, 0, 86400 * 2, tuple(i.instrument_id for i in pilot.FX), budget=8, seed=37)
    ident = journal.start("demo-pilot-first-campaign", p)
    runtime = pilot.DemoPilot(None, journal, expected_market=market, with_llm=True)
    runtime.market = market
    runtime._source = SimpleNamespace(connected=True)
    runtime.collection = {"instruments": {i.instrument_id: {"status": "OK"} for i in pilot.FX}}
    asyncio.run(runtime._work_once(object()))
    assert runtime.campaign_status == "ALREADY_RECORDED"
    assert journal.run(ident)["stage"] == "OBSERVE"


def test_feed_exposes_last_fresh_expiry():
    payload = {"checked_at": 100, "verified_demo": True, "quotes": {"a": 88, "b": 96}}
    state = quote_feed_state(payload, now=101, bridge_connected=True)
    assert state["fresh"] == 2 and state["expires_at"] == 110


def test_probe_keeps_other_symbols_when_a_quote_is_missing(tmp_path, monkeypatch):
    class Client:
        connected = True

        async def call(self, name, args=None):
            if name == "account":
                return DEMO
            symbol = args["symbol"]
            if symbol == "GBPUSD.pro":
                raise pilot.Mt5ToolError("No quote for GBPUSD.pro")
            return {"symbol": symbol, "stale": False, "bid": 100, "ask": 101, "time_ms": 100000}

    runtime = pilot.DemoPilot(None, Journal(tmp_path / "pilot.sqlite3"), expected_market=market_key(DEMO))
    runtime._source = Client()
    runtime.market = market_key(DEMO)
    monkeypatch.setattr(pilot.time, "time", lambda: 101)
    asyncio.run(runtime._probe_quotes())
    assert runtime.overview()["pilot_feed"]["fresh"] == 2
    assert runtime.overview()["pilot_feed"]["stale"] == 1


def test_workspace_can_reopen_its_own_journal_not_another_identity(tmp_path, monkeypatch):
    current = DEMO

    @asynccontextmanager
    async def source(_):
        async def account():
            return current
        yield SimpleNamespace(account=account)

    monkeypatch.setattr("ctb.cross_asset.runtime.broker_source", source)
    args = SimpleNamespace(workspace=tmp_path / "pilot", port=8813, campaign=False)
    asyncio.run(pilot.create_app(args))
    asyncio.run(pilot.create_app(args))
    current = {**DEMO, "account_id": "fixture:2"}
    with pytest.raises(pilot.IdentityBlocked):
        asyncio.run(pilot.create_app(args))
