"""Run the exported UI and official Qlib end to end without starting MT5."""
import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from ctb.config import Settings
from ctb.engine import Engine
from ctb.server import make_app

ROOT = Path(__file__).resolve().parents[1]


async def check(folder):
    fixture = folder / 'qlib'
    fixture.mkdir()
    for name in ('venv', 'upstream', 'candles.json'):
        source = ROOT / 'data/qlib' / name
        assert source.exists(), source
        (fixture / name).symlink_to(source)
    engine = Engine(Settings(db_path=folder / 'ui.db', symbols=['EURUSD.pro'], venue='testnet'))
    engine.start = engine.stop = AsyncMock()
    engine.kairos = SimpleNamespace(provider='fixture', spec=engine.s.model_spec, model=engine.s.model_id, configured=False)
    posts, errors = [], []
    try:
        async with TestServer(make_app(engine)) as server, async_playwright() as pw:
            browser = await pw.chromium.launch()
            page = await browser.new_page(viewport={'width': 1360, 'height': 1000}, accept_downloads=True)
            page.on('request', lambda req: posts.append(req.url.split('/api/')[-1]) if req.method == 'POST' else None)
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            await page.goto(str(server.make_url('/')))
            await page.get_by_role('navigation', name='Screens').get_by_role('button', name='Backtest', exact=True).click()
            await expect(page.get_by_role('heading', name='Backtest Qlib')).to_be_visible()
            await page.get_by_role('button', name='Vérifier les données').click()
            await expect(page.get_by_text('Début du test', exact=False)).to_be_visible()
            await page.get_by_role('button', name='Lancer le backtest').click()
            await expect(page.get_by_role('heading', name='Courbe de portefeuille')).to_be_visible(timeout=90_000)
            await expect(page.get_by_role('img', name='Indice du portefeuille en UTC', exact=False)).to_be_visible()
            await expect(page.get_by_role('heading', name='Journal des transactions')).to_be_visible()
            async with page.expect_download() as event:
                await page.get_by_role('link', name='CSV', exact=True).click()
            download = await event.value
            assert Path(await download.path()).read_text().startswith('at,side,price,amount,fee')
            if image := os.environ.get('CTB_QLIB_SCREENSHOT'):
                await page.evaluate('window.scrollTo(0, 0)')
                await page.screenshot(path=image)
            await page.set_viewport_size({'width': 390, 'height': 850})
            await expect(page.get_by_role('heading', name='Backtest Qlib')).to_be_visible()
            assert await page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'mobile horizontal overflow'
            assert not errors, errors
            assert posts == ['qlib-backtests/preview', 'qlib-backtests/runs'], posts
            await browser.close()
    finally:
        engine.db.conn.close()
    print('Dashboard Qlib: vérification, vrai run OANDA, courbe, téléchargement CSV, largeur mobile et absence de POST trading.')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='qlib-browser-') as tmp:
        asyncio.run(check(Path(tmp)))
