import asyncio
from unittest.mock import AsyncMock

from aiohttp.test_utils import TestClient, TestServer
import pytest

from ctb.config import Settings, save_env
from ctb.server import make_app
from ctb.supervisor.provider import SupervisorModel
from ctb.supervisor.worker import ModelReply, SupervisorConfig
from test_supervisor_worker import engine_fixture


class FixtureClient:
    catalogue = (SupervisorModel("fixture/a", "Fixture A"), SupervisorModel("fixture/b", "Fixture B"))
    configured = True

    async def analyze(self, *_):
        raise AssertionError("reading/saving settings must not request a model")


def app_fixture(tmp_path):
    engine, trade_id, _ = engine_fixture(tmp_path)
    engine.start = AsyncMock()
    engine.stop = AsyncMock()
    engine.supervisor.client = FixtureClient()
    engine.supervisor.clock = lambda: 1101
    return engine, trade_id


def test_supervisor_settings_isolated_and_persisted(tmp_path, monkeypatch):
    monkeypatch.setenv("CTB_SUPERVISOR_ENABLED", "0")
    monkeypatch.setenv("CTB_SUPERVISOR_MODEL", "")
    path = tmp_path / ".env"
    path.write_text("CTB_TRADING_ENABLED=true\nCTB_OPENROUTER_MODEL=typesafe/jev-1.14\n")
    monkeypatch.setattr("ctb.server.save_env", lambda data: save_env(data, path))

    async def run():
        engine, _ = app_fixture(tmp_path)
        prior = engine.s.trading_enabled, engine.s.model_id
        async with TestClient(TestServer(make_app(engine))) as http:
            response = await (await http.get("/api/supervisor")).json()
            assert response["mode"] == "observation" and response["enabled"] is False
            assert [m["id"] for m in response["models"]] == ["fixture/a", "fixture/b"]
            for body in ({"enabled":True,"model_id":"https://external"}, {"enabled":1,"model_id":"fixture/a"},
                         {"enabled":False,"model_id":"fixture/a","execute":True}):
                assert (await http.post("/api/supervisor/settings", json=body)).status == 400
            engine.supervisor.client.configured = False
            assert (await http.post("/api/supervisor/settings", json={"enabled":True,"model_id":"fixture/a"})).status == 409
            engine.supervisor.client.configured = True
            response = await http.post("/api/supervisor/settings", json={"enabled":True,"model_id":"fixture/b"})
            assert response.status == 200 and (await response.json())["model_id"] == "fixture/b"
            assert Settings().supervisor_enabled is True and Settings().supervisor_model_id == "fixture/b"
            assert (engine.s.trading_enabled, engine.s.model_id) == prior
            assert "CTB_TRADING_ENABLED=true" in path.read_text()
            def fail(_):
                raise OSError("temporary path not writable")
            monkeypatch.setattr("ctb.server.save_env", fail)
            response = await http.post("/api/supervisor/settings", json={"enabled":False,"model_id":"fixture/a"})
            assert response.status == 503
            assert engine.supervisor.config == SupervisorConfig(True, "fixture/b")
        engine.db.conn.close()
    asyncio.run(run())


def test_history_is_paged_and_market_scoped(tmp_path):
    async def run():
        engine, trade_id = app_fixture(tmp_path)
        for i in range(27):
            assert engine.supervisor.journal.claim(engine.s.market_id, "fixture/a", trade_id, 5000*i, 1)
        async with TestClient(TestServer(make_app(engine))) as http:
            path = f"/api/supervisor/history?trade_id={trade_id}"
            response = await (await http.get(path)).json()
            assert len(response["items"]) == 25 and response["next_before_id"] == 3
            page = await (await http.get(path+"&before_id=3")).json()
            assert [x["id"] for x in page["items"]] == [2, 1] and page["next_before_id"] is None
            assert (await http.get(path+"&before_id=0")).status == 400
            assert (await http.get("/api/supervisor/history?trade_id=300")).status == 404
            engine.store.context["market_id"] = "mt5:foreign"
            assert (await http.get(path)).status == 404
            assert (await (await http.get("/api/supervisor")).json())["positions"] == []
        engine.db.conn.close()
    asyncio.run(run())


def test_stop_all_broadcasts_to_existing_and_new_websockets(tmp_path):
    async def run():
        engine, _ = app_fixture(tmp_path)
        release = asyncio.Event()

        async def fake_kill(reason):
            engine.executor.halted_reason = reason
            await release.wait()
            return {"ok": True, "unresolved": []}

        async def stop_state(ws):
            async with asyncio.timeout(2):
                while (message := await ws.receive_json())["kind"] != "stop_all":
                    pass
                return message["data"]["pending"]

        engine.executor.kill = fake_kill
        async with TestClient(TestServer(make_app(engine))) as http:
            async with http.ws_connect("/ws") as existing:
                assert await stop_state(existing) is False
                request = asyncio.create_task(http.post("/api/kill", json={}))
                try:
                    assert await stop_state(existing) is True
                    async with http.ws_connect("/ws") as new:
                        assert await stop_state(new) is True
                        release.set()
                        assert (await request).ok
                        assert await stop_state(existing) is False
                        assert await stop_state(new) is False
                finally:
                    release.set()
                    await request
        engine.db.conn.close()
    asyncio.run(run())


@pytest.mark.parametrize("body,clock,expected", [
    ({"action":"sell", "volume":10}, 1101, "invalid"),
    ({"action":"hold","sl":None,"tp":None,"reason":"Hold for now","evidence_ids":[]}, 1300, "stale"),
])
def test_cached_status_failed_is_not_a_current_recommendation(tmp_path, body, clock, expected):
    async def run():
        engine, trade_id = app_fixture(tmp_path)
        w = engine.supervisor
        reply = asyncio.get_running_loop().create_future()

        class PendingClient(FixtureClient):
            async def analyze(self, *_):
                return await reply

        w.client = PendingClient()
        w.configure(SupervisorConfig(True, "fixture/a"))
        await w.step()
        await asyncio.sleep(0)
        w.clock = lambda: clock
        engine.executor.last_sync = engine.store["TEST"].last_update = clock
        reply.set_result(ModelReply(body, 1, 50, None))
        await asyncio.sleep(0)
        async with TestClient(TestServer(make_app(engine))) as http:
            view = await (await http.get("/api/supervisor")).json()
            assert view["positions"][0]["latest"]["status"] == expected
            assert view["positions"][0]["latest"]["current"] is False
        await w.stop()
        engine.db.conn.close()
    asyncio.run(run())
