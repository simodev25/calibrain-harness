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
NO_CALENDAR_RUN = {**RUN, "id": "disabled-run", "status": "completed",
                   "manifest": {**RUN["manifest"], "calendar_mode": "disabled"}}
T = RUN["start_ms"]
BAR = 900_000


def replay_fixture(terminal=False):
    rows = [
        {"at_ms": T, "candle": [T-BAR, T, 100, 103, 99, 102],
         "events": [{"kind": "decision", "at_ms": T, "ordinal": 0, "action": "long", "reason": "Fixture signal"}]},
        {"at_ms": T+500, "events": [{"kind": "entry", "at_ms": T+500, "ordinal": 0,
                                    "action": "long", "price": 102, "sl": 100, "tp": 105}]},
        {"at_ms": T+BAR, "candle": [T, T+BAR, 102, 106, 101, 105], "events": []},
        {"at_ms": T+BAR+1200, "events": [{"kind": "exit", "at_ms": T+BAR+1200, "ordinal": 0,
                                         "price": 105, "net_r": 1.5, "reason": "target"}]},
        {"at_ms": T+2*BAR, "candle": [T+BAR, T+2*BAR, 105, 107, 104, 106],
         "events": [{"kind": "decision", "at_ms": T+2*BAR, "ordinal": 1, "action": "flat", "model_status": "ok",
                      "reason": "historical economic calendar unavailable; no market event on this bar; not validated: insufficient"}]},
        {"at_ms": T+3*BAR, "candle": [T+2*BAR, T+3*BAR, 106, 108, 105, 107], "events": []},
    ]
    return {"start_ms": T, "end_ms": T+3*BAR, "available_to_ms": T+(3 if terminal else 2)*BAR,
            "price_available": True, "digits": 2, "next_after_ms": None, "frames": rows if terminal else rows[:-1]}


async def fixture(route, advanced=False):
    p = route.request.url.split("/api/")[1]
    p = "/api/" + p.split("?")[0]
    payload = None
    if p == "/api/backtests/catalog":
        payload = {"symbols": ["EURUSD.pro"], "timeframes": ["1","5","15","60"],
                   "max_days_by_timeframe": {"1": 7, "5": 366, "15": 366, "60": 366},
                   "horizon_minutes_by_timeframe": {"1": 30, "5": 120, "15": 240, "60": 720}}
    if p == "/api/backtests/runs":
        payload = [RUN, NO_CALENDAR_RUN]
    if p == "/api/backtests/runs/fixture-run":
        payload = {**RUN, "processed": 2, "last_at_ms": T+3*BAR} if advanced else RUN
    if p == "/api/backtests/runs/disabled-run":
        payload = NO_CALENDAR_RUN
    if p.endswith("/journal"):
        payload = {"rows": [{"ordinal":0,"at_ms":1796292000000,"action":"flat","model_status":"ok"}], "next_cursor":None}
    if '/forecast/' in p:
        candidate = ('model=laya-classic' in route.request.url or
                     (route.request.method == 'POST' and route.request.post_data_json == {'model':'laya-classic'}))
        ordinal = int(p.rsplit('/',1)[1])
        target = (.6 if ordinal == 1 else .4) if candidate else .2
        prob = {'target_first':target, 'stop_first':.2, 'neither':round(.8-target,2)}
        payload = {'status':'ready', 'model':'convaiinnovations/laya' if candidate else 'Jev fixture',
                   'brackets':{'long_bracket':prob,'short_bracket':prob}, 'truncated':candidate}
        if candidate and 'disabled-run' in p and route.request.method == 'GET':
            payload = {'status':'not_computed'}
    if p == "/api/backtests/runs/fixture-run/replay":
        payload = replay_fixture(terminal=advanced)
        if advanced:
            payload["frames"][-1]["events"] = [{"kind": "decision", "at_ms": T+3*BAR, "ordinal": 2,
                                               "action": "flat", "model_status": "ok", "reason": "New saved decision"}]
        after = route.request.url.partition("after_ms=")[2]
        if after:
            payload["frames"] = [f for f in payload["frames"] if f["at_ms"] > int(after)]
    if p == "/api/backtests/runs/disabled-run/replay":
        payload = replay_fixture(terminal=True)
        payload["frames"][4]["events"][0]["reason"] = "no market event on this bar; not validated: insufficient"
        at = T+3*BAR
        payload["frames"][-1]["events"] = [{"kind": "decision", "at_ms": at, "ordinal": 2,
                                             "action": "short", "model_status": "ok", "reason": "Fixture signal"}]
        payload["frames"].append({"at_ms": at+30_000, "events": [{"kind": "execution_status", "at_ms": at+30_000,
                                     "ordinal": 2, "status": "indeterminate", "reason": "missing_entry_ticks"}]})
        payload["available_to_ms"] = at+30_000
    if p == "/api/backtests/preview":
        mode = route.request.post_data_json.get("calendar_mode", "strict")
        payload = {"id": "fixture-preview", "calls": 3, "launchable": True, "blockers": [],
                   "expires_at": 4_000_000_000, "start_ms": T, "end_ms": T+3*BAR,
                   "coverage_from_ms": T, "coverage_to_ms": T+2*BAR, "warmup_start_ms": T-BAR, "tail_end_ms": T+3*BAR,
                   "unknown_ranges": [[T+BAR, T+2*BAR]], "warnings": ["No historical calendar"],
                   "calendar_coverage": {"clear": 1, "blocked": 1, "unknown": 1},
                   "max_calls": 100, "max_cost_microusd": 1000000, "estimate_max_microusd": 30}
        payload["calendar_mode"] = mode
        payload['model'] = 'convaiinnovations/laya' if route.request.post_data_json.get('model') == 'laya-classic' else 'typesafe/jev-1.14'
        if payload['model']=='convaiinnovations/laya':
            payload.update(estimate_max_microusd=0)
        if mode == "disabled":
            payload.update(calendar_coverage=None, warnings=[], calendar_sources=[])
    if p == "/api/backtests/previews/fixture-preview/replay":
        payload = replay_fixture(terminal=True)
        payload["frames"] = [{**frame, "events": []} for frame in payload["frames"] if frame.get("candle")]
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
            posted = []
            page.on("request", lambda req: posted.append(req.url) if req.method == "POST" and "/api/backtests" in req.url else None)
            advanced = False

            async def routes(route):
                await fixture(route, advanced)

            await page.route("**/api/backtests/**", routes)
            await page.goto(str(srv.make_url("/")))
            await page.get_by_role("navigation", name="Screens").get_by_role("button", name="Backtest", exact=True).click()
            main = page.get_by_role("main")
            await expect(main.get_by_text("Simulation", exact=True)).to_be_visible()
            run_model = main.get_by_role('combobox', name='Backtest model', exact=True)
            await expect(run_model).to_have_value('jev')
            await expect(main.get_by_text("Run #fixture-", exact=True)).to_be_visible()
            await expect(main.get_by_role("button", name="Stop run")).to_be_visible()
            replay = main.get_by_role("region", name="Price replay")
            pnl = replay.get_by_role("region", name="P&L at replay time")
            execution = replay.locator("aside")
            await expect(replay.locator("canvas").first).to_be_visible()
            await expect(pnl.get_by_text("+1.50 R", exact=True)).to_be_visible()
            forecast = replay.get_by_role('region',name='Bracket forecast')
            await expect(forecast.get_by_role('row',name='Long 20.0% 20.0% 60.0%')).to_be_visible()
            await expect(pnl.get_by_text('+1.50 R',exact=True)).to_be_visible()
            await expect(replay.get_by_text("Historical calendar unavailable", exact=False).first).to_be_visible()
            await expect(replay.get_by_text("no market event on this bar", exact=True)).to_be_hidden()
            await replay.get_by_text("Details", exact=True).click()
            await expect(replay.get_by_text("no market event on this bar", exact=True)).to_be_visible()
            if width == 1440:
                await replay.get_by_role("button", name="Pause follow").click()
                advanced = True
                await expect(main.get_by_text("2/3 instants", exact=False)).to_be_visible(timeout=6500)
                await expect(replay.get_by_text("Historical calendar unavailable", exact=False).first).to_be_visible()
                await expect(replay.get_by_text("New saved decision")).to_have_count(0)
                await replay.get_by_role("button", name="Follow run").click()
                await expect(replay.get_by_text("New saved decision")).to_be_visible()
            await replay.get_by_role("button", name="Replay start").click()
            await expect(replay.get_by_text("Fixture signal")).to_be_visible()
            await expect(forecast.get_by_role('row',name='Long 20.0% 20.0% 60.0%')).to_be_visible()
            await expect(execution.get_by_text("+1.50 R")).to_have_count(0)
            await expect(pnl.get_by_text("No measured closes yet")).to_be_visible()
            for _ in range(3):
                await replay.get_by_role("button", name="Next replay step").click()
            await expect(execution.get_by_text("+1.50 R")).to_be_visible()
            await expect(pnl.get_by_text("+1.50 R", exact=True)).to_be_visible()
            await expect(pnl.get_by_text("100%", exact=True)).to_be_visible()
            await expect(pnl.get_by_role("img", name="Cumulative net P&L in R")).to_be_visible()
            await replay.get_by_role("button", name="Previous replay step").click()
            await expect(execution.get_by_text("+1.50 R")).to_have_count(0)
            await expect(pnl.get_by_text("+1.50 R")).to_have_count(0)
            await expect(pnl.get_by_text("No measured closes yet")).to_be_visible()
            if width == 1440:
                await replay.get_by_role("button", name="Replay start").click()
                await replay.get_by_label("Speed").select_option("2")
                await replay.get_by_role("button", name="Play", exact=True).click()
                await expect(replay.get_by_text("Simulated position", exact=False)).to_be_visible()
                await replay.get_by_role("button", name="Pause", exact=True).click()
                await expect(replay.get_by_text("+1.50 R")).to_have_count(0)
            symbol = main.get_by_label("Symbol", exact=True)
            await symbol.focus()
            await page.keyboard.press("F7")
            await expect(symbol).to_be_focused()
            assert await symbol.evaluate("(el) => el.tagName") == "SELECT"
            await symbol.select_option("EURUSD.pro")
            assert await main.evaluate("""() => {
              const elements = [...document.querySelectorAll('.backtest form label :is(select,input[type=date])')];
               return elements.length === 8 && elements.every(el => el.getBoundingClientRect().height === 32);
            }""")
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
            await expect(replay.get_by_text("+1.50 R")).to_have_count(0)
            await replay.get_by_role("button", name="Follow run").click()
            await expect(replay.get_by_text("New saved decision" if advanced else "Historical calendar unavailable", exact=False).first).to_be_visible()
            await symbol.select_option("EURUSD.pro")
            cadence = main.get_by_label("Timeframe", exact=True)
            monitor = page.get_by_role("group", name="Trading timeframe")
            live_tf = await monitor.locator("[aria-pressed=true]").inner_text()
            await cadence.select_option("60")
            await expect(main.get_by_text("Default hold: 12 h")).to_be_visible()
            await main.get_by_label("From (UTC)", exact=True).fill("2026-11-25")
            await main.get_by_label("To (UTC, inclusive)", exact=True).fill("2026-12-03")
            calendar = main.get_by_label("Calendar filter", exact=True)
            await expect(calendar).to_have_value("strict")
            async with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/preview")) as strict:
                await main.get_by_role("button", name="Preview").click()
            assert (await strict.value).post_data_json["calendar_mode"] == "strict"
            await expect(replay.get_by_text("Price preview only")).to_be_visible()
            await expect(forecast).to_have_count(0)
            await expect(pnl).to_have_count(0)
            await expect(main.get_by_text("1 clear · 1 blocked · 1 uncovered", exact=False)).to_be_visible()
            await expect(replay.get_by_text("H1", exact=True)).to_be_visible()
            await calendar.select_option("disabled")
            await expect(main.get_by_role("button", name="Run backtest")).to_have_count(0)
            async with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/preview")) as disabled:
                await main.get_by_role("button", name="Preview").click()
            assert (await disabled.value).post_data_json["calendar_mode"] == "disabled"
            await expect(main.get_by_text("Calendar filter disabled — simulation only", exact=True)).to_be_visible()
            await expect(main.get_by_text("1 clear · 1 blocked · 1 uncovered", exact=False)).to_have_count(0)
            await expect(main.get_by_text("1 price history gap", exact=False)).to_be_visible()
            await cadence.select_option("1")
            await expect(main.get_by_text("Default hold: 30 min")).to_be_visible()
            await expect(main.get_by_text("Choose at most 7 UTC days")).to_be_visible()
            await expect(main.get_by_role("button", name="Preview")).to_be_disabled()
            await expect(main.get_by_role("button", name="Run backtest")).to_have_count(0)
            await expect(main.get_by_label("From (UTC)", exact=True)).to_have_value("2026-11-25")
            await main.get_by_label("From (UTC)", exact=True).fill("2026-11-27")
            await expect(main.get_by_role("button", name="Preview")).to_be_enabled()
            assert await monitor.locator("[aria-pressed=true]").inner_text() == live_tf
            assert len(posted) == 2 and all(u.endswith("/api/backtests/preview") for u in posted), posted
            await main.get_by_role("button", name="#disabled", exact=True).click()
            await expect(main.get_by_text("Calendar filter disabled — simulation only", exact=True)).to_be_visible()
            await replay.get_by_role("button", name="Replay start").click()
            for _ in range(4):
                await replay.get_by_role("button", name="Next replay step").click()
            await expect(replay.get_by_text("no market event on this bar; not validated: insufficient")).to_be_visible()
            await expect(replay.get_by_text("Historical calendar unavailable", exact=False)).to_have_count(0)
            for _ in range(2):
                await replay.get_by_role("button", name="Next replay step").click()
            await expect(pnl.get_by_text("1 indeterminate outcome excluded from P&L.")).to_be_visible()
            await expect(pnl.get_by_text("+1.50 R", exact=True)).to_be_visible()
            await run_model.select_option('laya-classic')
            await expect(main.get_by_role('button',name='Preview')).to_be_disabled()
            await cadence.select_option('15')
            async with page.expect_request(lambda r:r.method=='POST' and r.url.endswith('/preview')) as local:
                await main.get_by_role('button',name='Preview').click()
            assert (await local.value).post_data_json['model']=='laya-classic'
            await expect(main.get_by_text('Laya classic · local inference · $0 API cost')).to_be_visible()
            await expect(main.get_by_label('Max API cost (USD)')).to_have_count(0)
            await run_model.select_option('jev')
            await expect(main.get_by_role('button',name='Run backtest')).to_have_count(0)
            assert len(posted)==3 and all(u.endswith('/api/backtests/preview') for u in posted)
            await page.close()
            print(f"{width}px: controls, keyboard, layout and active run recovery")
        await browser.close()
    e.db.conn.close()


async def main():
    with TemporaryDirectory() as d:
        await check(Path(d))


if __name__ == "__main__":
    asyncio.run(main())
