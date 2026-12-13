"""Loopback browser acceptance using a completed local evidence file or a labelled synthetic fixture."""
import asyncio
import math
from pathlib import Path
import random
import shutil
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.config import Settings
from ctb.cross_asset.data import DEFAULT_INSTRUMENTS, Bar
from ctb.cross_asset.research import Agent, Journal, Protocol
from ctb.cross_asset.runtime import Runtime, database_path
from ctb.engine import Engine
from ctb.server import make_app


def synthetic_fixture(path: Path):
    journal=Journal(path)
    universe=DEFAULT_INSTRUMENTS[:3]
    end=int(time.time())//300*300-300
    begin=end-1200*300
    rng=random.Random(517)
    series={}
    for inst in universe:
        price=100.
        rows=[]
        for start in range(begin,end,300):
            previous,price=price,price*math.exp(rng.gauss(0,.002))
            rows.append(Bar(start,start+300,start+305,start+307,previous,max(previous,price),min(previous,price),price))
        series[inst.instrument_id]=rows
        journal.store.ingest("fixture-only",inst,5,rows)
    protocol=Protocol("fixture-only",5,begin,end,tuple(series),budget=2)
    job=journal.start("synthetic-browser-only",protocol)
    agent=Agent(journal)
    for _ in range(protocol.budget+2):
        agent.advance(job,series)


async def check(evidence: Path | None):
    with TemporaryDirectory(prefix="xasset-browser-") as directory:
        settings = Settings(db_path=Path(directory) / "fixture.sqlite3", venue="mt5", symbols=["EURUSD.pro"])
        artifact = database_path(settings)
        if evidence is not None:
            shutil.copyfile(evidence, artifact)
        else:
            synthetic_fixture(artifact)
        runtime = Runtime(Journal(artifact), DEFAULT_INSTRUMENTS)
        run = runtime.journal.runs()[0]
        assert run["status"] == "COMPLETED" and run["summary"]["attempted"] > 0
        runtime.market = run["protocol"]["market"]
        engine = Engine(settings)
        engine.start = AsyncMock()
        engine.stop = AsyncMock()
        engine.kairos = SimpleNamespace(provider="fixture", spec=settings.model_spec, model=settings.model_id, configured=False)
        runtime.start = lambda: None  # Browser uses completed evidence, not a live MT5 subprocess.
        with patch.object(Runtime, "open", return_value=runtime):
            async with TestServer(make_app(engine)) as server, async_playwright() as playwright:
                browser = await playwright.chromium.launch()
                try:
                    page = await browser.new_page(viewport={"width": 1510, "height": 900})
                    await page.goto(str(server.make_url("/")))
                    await page.get_by_role("button", name="XASSET", exact=True).click()
                    await expect(page.get_by_text("0 active relationships", exact=False)).to_be_visible()
                    await expect(page.get_by_role("heading", name="Correlation heatmap")).to_be_visible()
                    await expect(page.get_by_role("heading", name="One-bar reaction diagnostic")).to_be_visible()
                    if evidence is None:
                        await expect(page.get_by_role("table").filter(has_text="Simultaneous returns")).to_contain_text("n=")
                    await expect(page.get_by_role("heading", name="Correlation breaks")).to_be_visible()
                    await expect(page.get_by_role("heading", name="Shadow forecasts", exact=False)).to_be_visible()
                    await page.get_by_label("Campaign").select_option(run["id"])
                    await expect(page.get_by_role("heading", name="Experiment history / lead–lag radar")).to_be_visible()
                    await expect(page.get_by_role("cell", name="REJECTED", exact=True).first).to_be_visible()
                    await expect(page.get_by_role("button", name="Start research")).to_have_count(0)
                    await expect(page.get_by_text("No validated predictions.", exact=False)).to_be_visible()
                    await expect(page.get_by_text("No validation vault is configured.")).to_be_visible()
                    async def unavailable(route):
                        await route.fulfill(status=503, body="unavailable")
                    await page.route("**/api/cross-asset/v1/macro", unavailable)
                    await page.reload()
                    await page.get_by_role("button", name="XASSET", exact=True).click()
                    await expect(page.get_by_role("heading", name="Correlation heatmap")).to_be_visible()
                    await expect(page.get_by_text("Refresh unavailable: macro", exact=False)).to_be_visible()
                    await expect(page.get_by_role("heading", name="Model comparison", exact=False)).to_be_visible()
                finally:
                    await browser.close()
    print(f"XASSET browser: existing terminal, {'archived broker' if evidence else 'synthetic-only'} experiments and abstention verified")


if __name__ == "__main__":
    asyncio.run(check(Path(sys.argv[1]) if len(sys.argv)>1 else None))
