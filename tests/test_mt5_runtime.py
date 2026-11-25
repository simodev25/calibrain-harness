import asyncio

from ctb import engine as module
from ctb.config import Settings


def test_runtime_failure_stays_observe_only_without_any_bybit_fallback(tmp_path, monkeypatch):
    class Offline:
        connected = False
        error = "offline fixture"
        def __init__(self, *args, **kwargs): pass
        async def start(self): raise RuntimeError("offline fixture")
        async def stop(self): pass
    def forbidden(*args, **kwargs):
        raise AssertionError("Bybit must not be instantiated")
    monkeypatch.setattr(module, "Mt5McpClient", Offline, raising=False)
    monkeypatch.setattr(module, "BybitPublicFeed", forbidden, raising=False)
    monkeypatch.setattr(module, "BybitClient", forbidden, raising=False)
    s = Settings(db_path=tmp_path / "runtime.db", venue="mt5", symbols=["EURUSD.pro"], trading_enabled=True)
    e = module.Engine(s)
    async def run():
        try:
            await e.start()
            assert not e.s.trading_enabled
            assert "offline" in e.mt5_error
            assert await e.decide("EURUSD.pro") is None
        finally:
            await e.stop()
            e.db.conn.close()
    asyncio.run(run())


def test_stale_decision_bar_blocks_requests_even_when_quote_is_fresh(tmp_path):
    import time
    from types import SimpleNamespace as NS
    from ctb.market.store import Bar
    e = module.Engine(Settings(db_path=tmp_path/"stale.db", venue="mt5", symbols=["EURUSD.pro"], decision_tf="1"))
    e.mcp, e.kairos = NS(connected=True), NS(configured=True)
    e.store.ws_connected = True
    e.store["EURUSD.pro"].ticker = {"quote_stale": False}
    e.store["EURUSD.pro"].bars["1"] = [Bar(int((time.time()-300)*1000), 1, 1, 1, 1, 1, None)]
    assert asyncio.run(e.decide("EURUSD.pro")) is None
    assert e.budget.used() == 0
    e.db.conn.close()
