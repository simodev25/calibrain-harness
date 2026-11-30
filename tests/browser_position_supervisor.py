"""Explicit browser check against a temporary DB and a loopback-only app."""
import asyncio
import json
from pathlib import Path
import sys
import time
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.server import make_app
from ctb.supervisor.worker import ModelReply
from test_supervisor_contract import raw
from test_supervisor_routes import app_fixture, FixtureClient


async def check(browser, width, height, base):
    engine, trade_id = app_fixture(base)
    now = time.time()
    engine.executor.last_sync = engine.store["TEST"].last_update = now
    engine.db.update("trades", trade_id, {"opened_ts": now-100, "deadline_ts": now+600})
    calls, writes, errors, remote, broker = [], [], [], [], []
    releases = []
    finish_stop = asyncio.Event()

    async def never_call(*args, **kwargs):
        broker.append(args)
        raise AssertionError("The fixture never uses a broker")

    class Model(FixtureClient):
        async def analyze(self, model, dossier):
            calls.append((model, dossier))
            future = asyncio.get_running_loop().create_future()
            releases.append(future)
            return await future

    worker = engine.supervisor
    worker.clock = lambda: now
    worker.client = Model()
    engine.kairos = SimpleNamespace(provider="openrouter", spec=engine.s.model_spec, model=engine.s.model_id, configured=True)
    engine.executor.account_view = lambda: None
    engine.executor.execution_blocker = lambda: None
    engine.executor.daily_pnl = lambda: 0
    engine.mcp.error, engine.mcp.tools, engine.mcp.call = None, set(), never_call
    async def fixture_halt(reason):
        engine.executor.halted_reason = reason
        await finish_stop.wait()
        return {"ok":True, "unresolved":[]}
    engine.executor.kill = fixture_halt
    saved = []
    prior = engine.s.model_id, engine.s.trading_enabled

    try:
        async with TestServer(make_app(engine)) as server:
            origin = str(server.make_url("/")).rstrip("/")
            context = await browser.new_context(viewport={"width":width, "height":height})

            async def route_http(route):
                request = route.request
                url = request.url
                if not url.startswith(origin+"/"):
                    remote.append(url)
                    await route.abort()
                elif request.method not in ("GET", "HEAD", "OPTIONS"):
                    writes.append((request.method, url[len(origin):], request.post_data_json))
                    if url in (origin+"/api/supervisor/settings", origin+"/api/kill"):
                        await route.continue_()
                    else:
                        await route.abort()
                elif "/api/order-book/" in url:
                    await route.fulfill(status=404, json={"error":"Not available in this fixture"})
                else:
                    await route.continue_()

            await context.route("**/*", route_http)
            page = await context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            with patch("ctb.server.save_env", side_effect=lambda env:saved.append(env)):
                await page.goto(origin)
                await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Trades", exact=True).click()
                panel = page.locator(".supervisor-panel")
                await expect(panel.get_by_text("Observation — not executed.", exact=False)).to_be_visible()
                picker = panel.get_by_label("Supervisor model")
                await expect(picker).to_be_enabled()
                await picker.select_option("fixture/a")
                assert not writes and not calls
                await panel.get_by_label("Enable observation").check()
                await panel.get_by_role("button", name="Save supervisor settings").click()
                await expect(panel.get_by_text("On · 0/6 analyses in the last hour")).to_be_visible()
                await worker.step()
                await asyncio.sleep(0)
                assert len(calls) == 1
                await picker.select_option("fixture/b")
                async with page.expect_response(lambda r: r.url.endswith("/api/supervisor/settings")) as change:
                    await panel.get_by_role("button", name="Save supervisor settings").click()
                assert (await change.value).ok
                releases[0].set_result(ModelReply(raw(reason="Old model result must be stale"), 1, 50, None))
                await asyncio.sleep(0)
                assert worker.journal.history(engine.s.market_id, trade_id)[0]["status"] == "stale"
                assert not worker.view()["positions"][0]["latest"]["current"]
                now += 301
                engine.executor.last_sync = engine.store["TEST"].last_update = now
                await worker.step()
                await asyncio.sleep(0)
                releases[1].set_result(ModelReply(raw(reason="Protect synthetic gains"), 1, 60, None))
                await asyncio.sleep(0)
                await expect(panel.get_by_text("Protect synthetic gains", exact=True)).to_be_visible(timeout=12_000)
                await expect(panel.get_by_text("SL 104 → 105.", exact=False)).to_be_visible()
                await panel.get_by_role("button", name="History", exact=True).click()
                history = panel.get_by_role("region", name="Supervisor history")
                await expect(history.get_by_text("No longer current", exact=True)).to_be_visible()
                await expect(history.get_by_text("Protect synthetic gains", exact=True)).to_be_visible()
                assert await panel.evaluate("(e) => e.getBoundingClientRect().width <= innerWidth")
                assert not await panel.get_by_role("button", name="Apply recommendation").count()
                assert (engine.s.model_id, engine.s.trading_enabled) == prior
                await panel.get_by_role("button", name="Hide history").click()
                expires_sent = asyncio.Event()

                async def short_expiry(route):
                    response = await route.fetch()
                    data = await response.json()
                    data["positions"][0]["latest"].update(expires_at=time.time()+1.5, reason="Short-lived review")
                    await route.fulfill(response=response, json=data)
                    expires_sent.set()

                await page.route("**/api/supervisor", short_expiry)
                await asyncio.wait_for(expires_sent.wait(), timeout=8)
                await expect(panel.get_by_text("Short-lived review", exact=True)).to_be_visible(timeout=1_000)
                await expect(panel.get_by_text("No longer current", exact=True)).to_be_visible(timeout=2_500)
                await expect(panel.get_by_text("Short-lived review", exact=True)).not_to_be_visible()
                await page.unroute("**/api/supervisor", short_expiry)

                captured, deliver = asyncio.Event(), asyncio.Event()
                other_ready = asyncio.Event()

                async def hold_live_get(route):
                    if captured.is_set():
                        await route.fallback()
                        return
                    response = await route.fetch()
                    assert (await response.json())["positions"][0]["latest"]["current"]
                    captured.set()
                    await deliver.wait()
                    await route.fulfill(response=response, headers={**response.headers, "x-test-delayed":"yes"})

                await page.route("**/api/supervisor", hold_live_get)
                await asyncio.wait_for(captured.wait(), timeout=8)
                other = await context.new_page()
                other.on("pageerror", lambda e: errors.append(str(e)))

                async def hold_other_get(route):
                    if other_ready.is_set():
                        await route.fallback()
                        return
                    response = await route.fetch()
                    assert (await response.json())["positions"][0]["latest"]["current"]
                    other_ready.set()
                    await deliver.wait()
                    await route.fulfill(response=response, headers={**response.headers, "x-test-delayed-other":"yes"})

                await other.route("**/api/supervisor", hold_other_get)
                await other.goto(origin)
                await expect(other.locator(".statusline")).to_contain_text("Stream live")
                await other.get_by_role("navigation", name="Screens").get_by_role("button", name="Trades", exact=True).click()
                await asyncio.wait_for(other_ready.wait(), timeout=8)
                page.once("dialog", lambda dialog: dialog.accept())
                other_panel = other.locator(".supervisor-panel")
                async with page.expect_response(lambda r: r.url.endswith("/api/kill")) as stop:
                    await page.get_by_role("button", name="Stop all", exact=True).click()
                    await expect(other_panel.get_by_text("Stop all in progress. Reviews cleared.")).to_be_visible(timeout=2_000)
                    assert engine.executor.halted_reason
                    finish_stop.set()
                assert (await stop.value).ok and engine.executor.halted_reason
                async with (page.expect_response(lambda r: r.headers.get("x-test-delayed") == "yes"),
                            other.expect_response(lambda r: r.headers.get("x-test-delayed-other") == "yes")):
                    deliver.set()
                await expect(panel.get_by_text("Protect synthetic gains", exact=True)).not_to_be_visible(timeout=2_000)
                await expect(other_panel.get_by_text("No eligible open bot positions.")).to_be_visible(timeout=3_000)
                await expect(other_panel.get_by_text("Protect synthetic gains", exact=True)).not_to_be_visible()
            await context.close()
        assert not (broker or remote or errors), {"broker":broker, "remote":remote, "errors":errors}
        assert writes == [
            ("POST", "/api/supervisor/settings", {"enabled":True,"model_id":"fixture/a"}),
            ("POST", "/api/supervisor/settings", {"enabled":True,"model_id":"fixture/b"}),
            ("POST", "/api/kill", {}),
        ]
        assert len(saved) == 2 and [v[0] for v in calls] == ["fixture/a", "fixture/b"]
        assert engine.s.model_id == prior[0] and engine.s.trading_enabled is False
        return {"viewport":[width,height], "model_calls_simulated":len(calls), "broker_calls":len(broker),
                "remote_requests":len(remote), "js_errors":len(errors), "settings_writes":len(saved),
                "fake_stop_all":True}
    finally:
        finish_stop.set()
        await worker.stop()
        engine.db.conn.close()


async def main():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        with TemporaryDirectory(prefix="position-supervisor-") as directory:
            base = Path(directory)
            reports = [
                await check(browser, w, h, base / str(w))
                for w, h in ((1600,1000), (390,844))
            ]
        await browser.close()
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
