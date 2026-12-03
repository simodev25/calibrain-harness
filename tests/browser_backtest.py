"""Verify the built terminal against a loopback-only simulation fixture."""
import asyncio
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.config import Settings
from ctb.engine import Engine
from ctb.server import make_app
import ctb.server as server_module
OUT = Path(os.environ.get("CTB_BACKTEST_TEST_EXPORT", "web-next/out")).resolve()
RUN = dict(id="fixture-run", symbol="EURUSD.pro", timeframe="15", start_ms=1796256000000,
           end_ms=1796342400000, status="running", processed=1, total=3, manifest={"model": "Jev fixture"},
           usage=dict(attempts=1, succeeded=1, errors=0, confirmed_microusd=1, uncertain_microusd=0),
           report=None, last_at_ms=1796292000000)


async def fixture(route):
    p = route.request.url.split("/api/")[1]
    p = "/api/" + p.split("?")[0]
    payload = None
    if p == "/api/backtests/catalog":
        payload = {"symbols": ["EURUSD.pro"]}
    if p == "/api/backtests/runs":
        payload = [RUN]
    if p == "/api/backtests/runs/fixture-run":
        payload = RUN
    if p.endswith("/journal"):
        payload = {"rows": [{"ordinal":0,"at_ms":1796292000000,"action":"flat","model_status":"ok"}], "next_cursor":None}
    await route.fulfill(json=payload, status=200 if payload is not None else 404)


async def check(folder):
    server_module.NEXT_OUT = OUT
    e = Engine(Settings(db_path=folder/"fixture.db", symbols=["EURUSD.pro"], venue="testnet"))
    e.start = e.stop = AsyncMock()
    e.kairos = SimpleNamespace(provider="fixture", spec=e.s.model_spec, model=e.s.model_id, configured=False)
    app = make_app(e)
    async with TestServer(app) as srv, async_playwright() as pw:
        browser = await pw.chromium.launch()
        for width in (1440, 900, 390):
            page = await browser.new_page(viewport={"width":width,"height":920})
            page.set_default_timeout(6000)
            page.on("pageerror", lambda exc: print("Browser exception:", exc))
            await page.route("**/api/backtests/**", fixture)
            await page.goto(str(srv.make_url("/")))
            await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Backtest", exact=True).click()
            main = page.get_by_role("main")
            await expect(main.get_by_text("Simulation", exact=True)).to_be_visible()
            await expect(main.get_by_text("Run #fixture-", exact=True)).to_be_visible()
            await expect(main.get_by_role("button", name="Stop run")).to_be_visible()
            symbol = main.get_by_label("Symbol", exact=True)
            await symbol.focus()
            await page.keyboard.press("F7")
            await expect(symbol).to_be_focused()
            await symbol.fill("EURUSD.pro")
            await expect(main.get_by_role("button", name="Preview")).to_be_enabled()
            overflow = await page.evaluate("""() => {
              if (document.documentElement.scrollWidth <= innerWidth + 1) return [];
              const widths = [...document.querySelectorAll('body > *')].map(el => {
                  const old = el.style.display; el.style.display = 'none';
                  const width = document.documentElement.scrollWidth; el.style.display = old;
                  return [String(el.className), width];
              });
              return [document.documentElement.scrollWidth, widths, ...[...document.querySelectorAll('body *')].filter(el => {
                if (el.getBoundingClientRect().right <= innerWidth + 1) return false;
                for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
                  if (getComputedStyle(p).overflowX !== 'visible') return false;
                }
                return true;
              }).slice(0,30).map(el => [el.tagName,String(el.className),el.getBoundingClientRect().right,getComputedStyle(el).overflowX])];
            }""")
            assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), overflow
            await page.reload()
            await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Backtest", exact=True).click()
            await expect(page.get_by_text("Run #fixture-", exact=True)).to_be_visible()
            await page.close()
            print(f"{width}px: controls, keyboard, layout and active run recovery")
        await browser.close()
    e.db.conn.close()


async def main():
    with TemporaryDirectory() as d:
        await check(Path(d))


if __name__ == "__main__":
    asyncio.run(main())
