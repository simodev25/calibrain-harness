"""Loopback SMC browser check: real close events from synthetic MT5 bars, no broker or model network."""
import asyncio
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp import ClientSession
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from ctb.market.mt5 import Mt5Feed
from ctb.market.store import Bar, SymbolState
from ctb.server import make_app
from test_smc_engine import _bars
from test_smc_plan import sell_scenario
from test_supervisor_routes import app_fixture

SYMBOL = "TEST"
BUY_SYMBOL = "TESTBUY"
PROJECTED = "TESTPROJECTION"
TEXTS = {"setupName": "Stub setup", "headline": "Stub headline", "insights": ["one", "two"],
         "recommendationDetail": "Stub detail",
         "marketStatus": {"title": "Watching the zone", "headline": "Retest",
                          "detail": "The key confirmation level is 101.00.", "waitingFor": "A reaction"}}


class StubNarrator:
    def __init__(self, *_):
        pass

    async def narrate(self, _snapshot):
        return dict(TEXTS)


async def main(armed=False, refuse=False):
    from ctb.smc import engine as smc_engine
    from ctb.smc.execution import ExunuIntent
    real_stage = smc_engine.stage
    remote, errors, writes = [], [], []
    submissions = []
    sent = asyncio.Event()

    def stage(ctx):
        scenario = sell_scenario("awaiting_retrace" if ctx.price == 95.5 else "ready")
        # The SELL paths exercise real spread/tick-aware planning before the
        # broker fixture. Keep the synthetic crossed BUY to test chart state.
        signal = real_stage(replace(scenario, entry_costs=ctx.entry_costs) if ctx.price != 50 else scenario)
        if ctx.price == 50:
            signal.direction = "BUY"
            signal.plan = {**signal.plan, "entry": 51, "sl": 49, "tp1": 53, "tp2": 55}
        return signal

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        with TemporaryDirectory(prefix="smc-analysis-") as directory:
            engine, _ = app_fixture(Path(directory))
            engine.s.venue = "mt5"
            engine.s.trading_enabled, engine.s.mt5_allow_trading, engine.s.allow_short = armed, True, True
            engine.s.mt5_commission_bp = 0.
            engine.kairos = SimpleNamespace(provider="openrouter", spec=engine.s.model_spec, model=engine.s.model_id, configured=True)
            engine.executor.account_view = lambda: None
            engine.executor.execution_blocker = lambda: None
            engine.executor.daily_pnl = lambda: 0
            engine.mcp.error, engine.mcp.tools = None, {"place_exunu_pending", "exunu_order_state"}
            engine.executor.client = engine.mcp
            engine.executor._entry_lock = asyncio.Lock()
            engine.executor._entry_guard_reason = lambda _symbol: None
            async def sync():
                pass
            engine.executor.sync = sync
            engine.s.symbols = [SYMBOL, BUY_SYMBOL, PROJECTED]
            engine.store.symbols = engine.s.symbols
            bars15, bars240 = _bars(260, 900), _bars(700, 14400)
            offset = int(time.time() * 1000) - 1_800_000 - bars15[-1].t
            for name, price in ((SYMBOL, 96.5), (BUY_SYMBOL, 50.0), (PROJECTED, 95.5)):
                st = engine.store.state.setdefault(name, SymbolState(name))
                st.source, st.last_update = "mt5", time.time()
                st.instrument = {"digits": 2, "point": .01, "trade_tick_size": .01, "path": f"PRO\\Noble\\{name}"}
                st.bars["15"] = [Bar(b.t + offset, b.o, b.h, b.l, b.c, b.v, None, True) for b in bars15]
                st.bars["240"] = bars240
                st.ticker = {"lastPrice": price, "bid1Price": price - 0.1, "ask1Price": price + 0.1,
                             "quote_stale": False}

            async def broker_fixture(method, params=None, *, before_send=None):
                if before_send and (reason := before_send()):
                    return {"status": "not_submitted", "reason": reason}
                if method in {"place_exunu_pending", "exunu_order_state"}:
                    intent = ExunuIntent(**{k: params[k] for k in ("market_id", "symbol", "close_ms", "direction")},
                                         entry=params.get("entry", 0), stop_loss=params.get("stop_loss", 0),
                                         take_profit=params.get("take_profit", 0))
                    ticket = 72 if intent.symbol == PROJECTED else 71
                    if method == "exunu_order_state":
                        return {"status": "submitted" if params["action"] == "read" else "cancelled",
                                "request_comment": intent.comment, "ticket": ticket}
                    if intent.symbol == BUY_SYMBOL:  # BUY entry in this fixture is already crossed.
                        return {"status": "not_submitted", "reason": "entry crossed"}
                    submissions.append(intent)
                    if len(submissions) == 2:
                        sent.set()
                    if refuse and intent.symbol == SYMBOL:
                        return {"status": "not_submitted", "reason": "Entry already reached"}
                    return {"status": "submitted", "request_comment": intent.comment, "ticket": ticket}
                if method == "account":
                    return engine.executor.account
                assert method in {"quote", "candles"}, (method, params)
                st = engine.store[params["symbol"]]
                if method == "quote":
                    return {"last": st.ticker["lastPrice"], "bid": st.ticker["bid1Price"],
                            "ask": st.ticker["ask1Price"], "time_ms": int(time.time() * 1000),
                            "stale": False, "age_s": 0}
                if params["timeframe"] != "15":
                    return []
                close = int(time.time())
                last = st.bars["15"][-1]
                return [{"time": close - 900, "close_time": close, "open": last.o, "high": last.h,
                         "low": last.l, "close": last.c, "tick_volume": last.v}]

            engine.mcp.call = broker_fixture
            engine.feed = Mt5Feed(engine.store, engine.mcp)
            try:
                with patch("ctb.cross_asset.runtime.Runtime.open", return_value=None), \
                        patch.object(smc_engine, "stage", stage), \
                        patch("ctb.smc.narrate.SmcNarrator", StubNarrator):
                    async with TestServer(make_app(engine)) as server:
                        origin = str(server.make_url("/")).rstrip("/")
                        context = await browser.new_context(viewport={"width": 1600, "height": 1000})

                        async def route_http(route):
                            if route.request.method not in {"GET", "HEAD"}:
                                writes.append((route.request.method, route.request.url))
                            if route.request.url.startswith(origin + "/api/order-book/"):
                                await route.fulfill(status=404, json={"error":"No depth in fixture"})
                            elif route.request.url.startswith(origin + "/"):
                                await route.continue_()
                            else:
                                remote.append(route.request.url)
                                await route.abort()

                        await context.route("**/*", route_http)
                        await context.add_init_script("""
                            window.smcBeepCount = 0;
                            const start = OscillatorNode.prototype.start;
                            OscillatorNode.prototype.start = function (...args) {
                              window.smcBeepCount += 1;
                              return start.apply(this, args);
                            };
                        """)
                        page = await context.new_page()
                        initial_404 = asyncio.Event()
                        page.on("response", lambda r: initial_404.set()
                                if r.url == f"{origin}/api/smc/{SYMBOL}" and r.status == 404 else None)
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        await page.goto(origin)
                        await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Monitor", exact=True).click()
                        group = page.get_by_role("group", name="Chart timeframe")
                        await group.get_by_role("button", name="15m", exact=True).click()
                        button = page.get_by_role("button", name="New analysis")
                        await expect(button).to_be_enabled()
                        chart = page.locator(".chart-host").first
                        await expect(chart.locator("canvas").first).to_be_visible()
                        await asyncio.wait_for(initial_404.wait(), 10)
                        card = page.locator(".smc-track")
                        await expect(card).to_have_count(0)
                        await expect(page.locator(".wl-smc")).to_have_count(0)
                        await page.get_by_role("button", name="Sound OFF", exact=True).click()
                        await expect(page.get_by_role("button", name="Sound ON", exact=True)).to_be_visible()
                        assert await page.evaluate("window.smcBeepCount") == 0
                        await engine.feed.poll_once()
                        await asyncio.gather(*engine.feed._callbacks)
                        if armed:
                            await asyncio.wait_for(sent.wait(), 3)
                            assert {(i.symbol, i.direction) for i in submissions} == {(SYMBOL, "SELL"), (PROJECTED, "SELL")}
                        else:
                            assert submissions == []
                        async with ClientSession() as http:
                            async with http.get(f"{origin}/api/smc/{PROJECTED}") as r:
                                projection = await r.json()
                            assert projection["plan"] is None and projection["result"]["plannedLevels"]
                            assert projection["result"]["riskRewardBasis"] == "tp1_net"
                            assert projection["result"]["plannedLevels"]["riskReward"] >= 2
                            assert projection["execution"] == ({"status": "submitted", "ticket": 72, "reason": None} if armed else None)
                            async with http.get(f"{origin}/api/monitor") as r:
                                rows = {row["symbol"]: row for row in (await r.json())["rows"]}
                            assert rows[SYMBOL]["smcAlert"]["direction"] == "SELL"
                            assert rows[BUY_SYMBOL]["smcAlert"]["direction"] == "BUY"
                            assert rows[PROJECTED]["smcAlert"] is None

                        sell = page.locator(".wl-smc.sell")
                        buy = page.locator(".wl-smc.buy")
                        await expect(sell).to_contain_text("SELL", timeout=7_000)
                        await expect(buy).to_contain_text("BUY")
                        await expect(page.locator(".wl-smc")).to_have_count(2)
                        await expect(sell).to_have_css("color", "rgb(255, 107, 107)")
                        await expect(buy).to_have_css("color", "rgb(61, 220, 151)")
                        await expect(sell).to_have_css("animation-name", "wl-smc-pulse")
                        await page.emulate_media(reduced_motion="reduce")
                        await expect(sell).to_have_css("animation-name", "none")
                        await expect(sell).to_have_css("color", "rgb(255, 107, 107)")
                        await expect(card.get_by_text("PIPS", exact=False).first).to_be_visible(timeout=14_000)
                        label = "No MT5 order sent" if refuse else "MT5 order submitted" if armed else "No MT5 order recorded"
                        await expect(card.get_by_text(label, exact=False)).to_be_visible()
                        expected_beeps = (1 if refuse else 2) if armed else 0
                        await page.wait_for_function("count => window.smcBeepCount === count", arg=expected_beeps)
                        if refuse:
                            await expect(card.get_by_text("Entry already reached", exact=False)).to_be_visible()
                            gold = engine.store[SYMBOL]
                            gold.ticker.update(bid1Price=submissions[0].entry, ask1Price=submissions[0].entry + .1)
                            gold.last_update = time.time()
                            await expect(card.get_by_text("Entry level reached", exact=True)).to_be_visible(timeout=14_000)
                            await expect(card.get_by_text("No MT5 order sent", exact=True)).to_be_visible()
                            await expect(card.get_by_text("MT5 position open", exact=False)).to_have_count(0)

                        await page.locator(".watch-scroll tr", has_text=PROJECTED).click()
                        if armed:
                            await expect(card.get_by_text("Awaiting retrace", exact=True)).to_be_visible()
                            await expect(card.get_by_text("MT5 order submitted · #72", exact=True)).to_be_visible()
                            await expect(card.get_by_text("Entry level reached", exact=True)).to_have_count(0)
                            pending = next(i for i in submissions if i.symbol == PROJECTED)
                            retrace = engine.store[PROJECTED]
                            retrace.ticker.update(bid1Price=pending.take_profit - .1, ask1Price=pending.take_profit)
                            retrace.last_update = time.time()
                            # The SELL objective was reached without a native fill; cancel only the waiting LIMIT.
                            await expect(card.get_by_text("MT5 order cancelled · #72", exact=True)).to_be_visible(timeout=14_000)
                        else:
                            await expect(card).to_have_count(0)
                        await page.locator(".watch-scroll tr").filter(has=page.get_by_text(SYMBOL, exact=True)).click()
                        assert not writes, writes

                        # A stale quote or a disconnected feed must suppress an otherwise valid alert.
                        async with ClientSession() as http:
                            engine.store[SYMBOL].last_update = time.time() - 31
                            engine.store[BUY_SYMBOL].last_update = time.time()
                            engine.mcp.connected = False
                            async with http.get(f"{origin}/api/monitor") as r:
                                assert all(row["smcAlert"] is None for row in (await r.json())["rows"])
                            engine.mcp.connected = True
                            async with http.get(f"{origin}/api/monitor") as r:
                                rows = {row["symbol"]: row for row in (await r.json())["rows"]}
                            assert rows[SYMBOL]["smcAlert"] is None and rows[BUY_SYMBOL]["smcAlert"]

                        async with page.expect_response(lambda r: r.request.method == "DELETE"
                                                        and r.url == f"{origin}/api/smc/{SYMBOL}") as cleared:
                            await page.get_by_role("button", name="Clear analysis").click()
                        assert (await cleared.value).ok
                        await expect(card).to_have_count(0)
                        async with ClientSession() as http:
                            async with http.get(f"{origin}/api/smc/{SYMBOL}") as r:
                                assert r.status == 404

                        await asyncio.sleep(1)
                        before = await chart.screenshot()
                        engine.store[SYMBOL].last_update = time.time()
                        await button.click()
                        await expect(card.get_by_text("PIPS", exact=False).first).to_be_visible(timeout=6_000)
                        await asyncio.sleep(0.5)
                        after = await chart.screenshot()
                        assert before != after, "chart canvas did not change"

                        async with ClientSession() as http:
                            for _ in range(20):
                                async with http.get(f"{origin}/api/smc/{SYMBOL}") as r:
                                    assert r.status == 200
                                    record = await r.json()
                                if record["narration"] == "done":
                                    break
                                await asyncio.sleep(0.25)
                            assert record["narration"] == "done", record["narration"]
                            assert record["plan"]["direction"] == "SELL"
                            summary = page.locator(".a-chart .smc-summary")
                            await summary.locator("summary").click()
                            await expect(summary).to_contain_text(TEXTS["setupName"], timeout=14_000)
                            await expect(summary).to_contain_text(TEXTS["marketStatus"]["detail"])
                            await expect(summary).to_contain_text(TEXTS["insights"][0])
                            await expect(chart).to_be_visible()

                            await group.get_by_role("button", name="5m", exact=True).click()
                            await expect(card).to_have_count(0)
                            await expect(summary).to_have_count(0)
                            await expect(button).to_be_disabled()
                            assert "Available on 15m, 1H and 4H" in (await button.get_attribute("data-tip"))

                            await page.get_by_role("button", name="Clear analysis").click()
                            await expect(card).to_have_count(0)
                            for _ in range(20):
                                async with http.get(f"{origin}/api/smc/{SYMBOL}") as r:
                                    status = r.status
                                if status == 404:
                                    break
                                await asyncio.sleep(0.1)
                            assert status == 404, status
                        assert await page.evaluate("window.smcBeepCount") == expected_beeps
                        await page.reload()
                        await page.get_by_role("button", name="Activate sound", exact=True).click()
                        await expect(page.get_by_role("button", name="Sound ON", exact=True)).to_be_visible()
                        assert await page.evaluate("window.smcBeepCount") == 0
                        await context.close()
            finally:
                engine.db.conn.close()
        await browser.close()
    assert not (remote or errors), {"remote": remote, "errors": errors}
    assert [(method, url.removeprefix(origin)) for method, url in writes] == [
        ("DELETE", f"/api/smc/{SYMBOL}"), ("POST", "/api/smc/analyze"), ("DELETE", f"/api/smc/{SYMBOL}")]
    assert len(submissions) == 2 * int(armed)
    print(f"PASS browser_smc_analysis Auto-trade={'ON' if armed else 'OFF'} refused={refuse}")


if __name__ == "__main__":
    asyncio.run(main(armed="--armed" in sys.argv or "--refused" in sys.argv, refuse="--refused" in sys.argv))
