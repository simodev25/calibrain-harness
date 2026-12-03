import asyncio

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.journal import BacktestJournal
from ctb.backtest.routes import register_backtest_routes
from ctb.backtest.service import BacktestService
from test_backtest_jobs import dataset


def test_preview_is_read_only_and_invalid_scope_or_budget_do_not_start_jobs(tmp_path):
    async def run():
        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), None)
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ["TEST.pro"], clock=lambda: 1796342400)
        async with TestClient(TestServer(app)) as c:
            p = {"symbol": "TEST.pro", "start": "2026-12-03", "end": "2026-12-03", "timeframe": "5"}
            assert (await c.post("/api/backtests/preview", json={**p, "symbol": "TEST"})).status == 400
            assert (await c.post("/api/backtests/preview", json={**p, "timeframe": "1"})).status == 400
            info = await (await c.post("/api/backtests/preview", json=p)).json()
            assert info["symbol"] == "TEST.pro" and not info["launchable"]
            payload = {"preview_id": info["id"], "idempotency_key": "test", "max_calls": 1}
            assert (await c.post("/api/backtests/runs", json=payload)).status == 400
            res = await c.post("/api/backtests/runs", json={**payload, "max_cost_microusd": 100})
            assert (res.status, (await res.json())["error"]) == (409, "price_unavailable")
            assert (await c.get("/api/backtests/runs/no/journal?limit=5000")).status == 400
            assert await (await c.get("/api/backtests/runs")).json() == []
        await svc.close()
    asyncio.run(run())
