"""Explicit browser check of the SMC "New analysis" button: loopback app, temporary DB, no MT5, no network.

The engine reaches a `ready` SELL plan only through the synthetic scenario of test_smc_plan, so `ctb.smc.engine.stage`
is patched to return it. The fixture engine is switched to the mt5 venue so make_app wires SmcService itself;
only the narrator class is replaced by a stub.
"""
import asyncio
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp import ClientSession
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from ctb.market.store import Bar
from ctb.server import make_app
from test_smc_engine import _bars
from test_smc_plan import sell_scenario
from test_supervisor_routes import app_fixture

SYMBOL = "TEST"
TEXTS = {"setupName": "Stub setup", "headline": "Stub headline", "insights": ["one", "two"],
         "recommendationDetail": "Stub detail",
         "marketStatus": {"title": "Watching the zone", "headline": "Retest",
                          "detail": "The key confirmation level is 101.00.", "waitingFor": "A reaction"}}


class StubNarrator:
    def __init__(self, *_):
        pass

    async def narrate(self, _snapshot):
        return dict(TEXTS)


async def main():
    from ctb.smc import engine as smc_engine
    real_stage = smc_engine.stage
    remote, errors = [], []
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        with TemporaryDirectory(prefix="smc-analysis-") as directory:
            engine, _ = app_fixture(Path(directory))
            engine.s.venue = "mt5"
            engine.kairos = SimpleNamespace(provider="openrouter", spec=engine.s.model_spec, model=engine.s.model_id, configured=True)
            engine.executor.account_view = lambda: None
            engine.executor.execution_blocker = lambda: None
            engine.executor.daily_pnl = lambda: 0
            engine.mcp.error, engine.mcp.tools = None, set()
            st = engine.store[SYMBOL]
            st.bars["15"] = [Bar(b.t, b.o, b.h, b.l, b.c, b.v, None, True) for b in _bars(260, 900)]
            st.bars["240"] = [Bar(b.t, b.o, b.h, b.l, b.c, b.v, None, True) for b in _bars(700, 14400)]
            st.ticker = {**st.ticker, "lastPrice": 96.5, "bid1Price": 96.4, "ask1Price": 96.6}
            try:
                with patch("ctb.cross_asset.runtime.Runtime.open", return_value=None), \
                        patch.object(smc_engine, "stage", lambda ctx: real_stage(sell_scenario("ready"))), \
                        patch("ctb.smc.narrate.SmcNarrator", StubNarrator):
                    async with TestServer(make_app(engine)) as server:
                        origin = str(server.make_url("/")).rstrip("/")
                        context = await browser.new_context(viewport={"width": 1600, "height": 1000})

                        async def route_http(route):
                            if route.request.url.startswith(origin + "/api/order-book/"):
                                await route.fulfill(status=404, json={"error":"No depth in fixture"})
                            elif route.request.url.startswith(origin + "/"):
                                await route.continue_()
                            else:
                                remote.append(route.request.url)
                                await route.abort()

                        await context.route("**/*", route_http)
                        page = await context.new_page()
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        await page.goto(origin)
                        await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Monitor", exact=True).click()
                        group = page.get_by_role("group", name="Chart timeframe")
                        await group.get_by_role("button", name="15m", exact=True).click()
                        button = page.get_by_role("button", name="New analysis")
                        await expect(button).to_be_enabled()
                        chart = page.locator(".chart-host").first
                        await expect(chart.locator("canvas").first).to_be_visible()
                        await asyncio.sleep(1)
                        before = await chart.screenshot()
                        await button.click()
                        card = page.locator(".smc-track")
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
                        await context.close()
            finally:
                engine.db.conn.close()
        await browser.close()
    assert not (remote or errors), {"remote": remote, "errors": errors}
    print("PASS browser_smc_analysis")


if __name__ == "__main__":
    asyncio.run(main())
