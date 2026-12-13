"""Verify Markets → Edit list against a real test API, without connecting to MT5."""
import asyncio
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from ctb import config, engine as engine_module, runs, server


class FixtureMcp:
    connected = True
    error = None
    tools = {"account", "symbols", "pending_orders"}

    async def call(self, tool, args=None):
        if tool == "account":
            return {"account_id": "ui-fixture", "mode": "demo"}
        if tool == "pending_orders":
            return []
        if tool == "symbols":
            return [{"symbol": symbol, "trade_mode": 4} for symbol in ("EURUSD.pro", "GOLD.pro")]
        raise AssertionError(f"Unexpected broker tool: {tool}")


async def check(folder):
    settings = config.Settings(db_path=folder / "test.db", symbols=["GOLD.pro", "EURUSD.pro"],
                               model_id="typesafe/jev-1.14", symbol_models={}, venue="mt5",
                               market_id="mt5:" + hashlib.sha256(b"ui-fixture").hexdigest()[:20])
    settings.trading_enabled = True
    engine = engine_module.Engine(settings)
    engine.start = engine.stop = AsyncMock()
    engine.mcp = FixtureMcp()
    engine.kairos = SimpleNamespace(provider="openrouter", spec=settings.model_spec, model=settings.model_id,
                                    configured=True)
    engine.run = runs.ensure(engine.db, settings)
    mutations = []
    with patch.object(engine_module, "save_env", lambda change: config.save_env(change, folder / ".env")):
        try:
            async with TestServer(server.make_app(engine)) as srv, async_playwright() as pw:
                browser = await pw.chromium.launch()
                try:
                    page = await browser.new_page(viewport={"width": 1280, "height": 900})
                    page.on("request", lambda r: mutations.append(r.url.split("/api/")[-1])
                            if r.method == "POST" else None)
                    await page.goto(str(srv.make_url("/")))
                    await page.get_by_role("button", name="Edit list", exact=True).click()
                    gold = page.get_by_label("Model for GOLD.pro", exact=True)
                    eur = page.get_by_label("Model for EURUSD.pro", exact=True)
                    await expect(gold).to_have_value("")
                    await expect(gold.locator("option").first).to_have_text("Default (Jev 1.14)")
                    await expect(eur.get_by_role("option", name="Scraper Gold")).to_have_count(0)
                    await gold.select_option("scraper-gold")
                    await expect(page.get_by_text("no Jev analysis for this symbol", exact=False)).to_be_visible()
                    await page.get_by_role("button", name="Apply model changes").click()
                    await expect(page.get_by_role("status").filter(has_text="Models saved")).to_be_visible()
                    assert settings.model_for("GOLD.pro") == "scraper-gold"
                    assert settings.model_for("EURUSD.pro") == "typesafe/jev-1.14"
                    assert settings.trading_enabled
                    await page.get_by_role("button", name="Cancel", exact=True).click()
                    await expect(page.locator(".a-kai").get_by_text("Scraper Gold · M15", exact=True)).to_be_visible()
                    await expect(page.locator(".a-kai").get_by_text("is asked via OpenRouter", exact=False)).to_have_count(0)
                    await page.get_by_role("button", name="Edit list", exact=True).click()
                    await expect(gold).to_have_value("scraper-gold")
                    await gold.select_option("")
                    await page.get_by_role("button", name="Apply model changes").click()
                    await expect(page.get_by_role("status").filter(has_text="Models saved")).to_be_visible()
                    assert settings.model_for("GOLD.pro") == "typesafe/jev-1.14"
                    assert mutations == ["symbol-models", "symbol-models"]
                    assert settings.trading_enabled
                finally:
                    await browser.close()
        finally:
            engine.db.conn.close()
    print("Edit list: inherited model, Gold scoping, persistence, reset and unchanged Auto-trade verified.")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="symbol-models-ui-", dir=os.environ.get("TMPDIR")) as path:
        asyncio.run(check(Path(path)))
