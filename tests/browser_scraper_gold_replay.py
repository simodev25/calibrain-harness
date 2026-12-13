"""Verify the Scraper Gold replay in the built UI without starting MT5."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from browser_backtest import OUT
from ctb.config import Settings
from ctb.engine import Engine
from ctb import server


async def check(folder):
    start = int(datetime(2025, 1, 14, tzinfo=timezone.utc).timestamp()) * 1000
    end = start + 172_800_000
    model = 'scraper-gold'
    run = dict(id='gold-fixture', symbol='GOLD.pro', timeframe='15', start_ms=start, end_ms=end,
               status='completed', processed=3, total=3, last_at_ms=start + 3000, report=None,
               manifest={'model': model, 'replay_mode': 'events'},
               usage=dict(attempts=0, succeeded=0, errors=0, confirmed_microusd=0, uncertain_microusd=0))
    frames = [{'at_ms': start, 'candle': [start - 900_000, start, 1995, 2005, 1990, 1998], 'events': []}]
    for i, event in enumerate([
        {'kind': 'entry', 'action': 'long', 'price': 2000, 'sl': 1990, 'tp': 2020},
        {'kind': 'stop_update', 'sl': 2005},
        {'kind': 'exit', 'price': 2005, 'pnl_cents': 4900, 'net_r': .49, 'reason': 'sl_trigger'},
    ]):
        at = start + (1000, 2000, 901_000)[i]
        frames.append({'at_ms': at, 'events': [{**event, 'at_ms': at, 'ordinal': i, 'position_id': 7}]})
    for i, close in enumerate((2005, 2009), start=1):
        at = start + i * 900_000
        frames.append({'at_ms': at, 'candle': [at - 900_000, at, 1998, 2010, 1997, close], 'events': []})
    frames = sorted(frames, key=lambda f: f['at_ms'])
    frames.append({'at_ms': end, 'events': []})
    replay = {'start_ms': start, 'end_ms': end, 'available_to_ms': end, 'price_available': True,
              'digits': 2, 'next_after_ms': None}
    launched = completed = False

    async def fixture(route):
        nonlocal launched
        p = route.request.url.split('/api/backtests')[1].split('?')[0]
        body = None
        if p == '/catalog':
            body = {'symbols': ['EURUSD.pro'], 'timeframes': ['5', '15']}
        elif p == '/preview':
            r = route.request.post_data_json
            assert (r['model'], r['symbol'], r['timeframe'], r['start'], r['end']) == (
                model, 'GOLD.pro', '15', '2025-01-14', '2025-01-15')
            body = {**replay, 'id': 'gold-preview', 'launchable': True, 'blockers': [], 'calls': 2,
                    'expires_at': 4_000_000_000, 'model': model, 'warnings': [], 'unknown_ranges': [],
                    'calendar_mode': 'disabled', 'warmup_start_ms': start, 'tail_end_ms': end,
                    'coverage_from_ms': start, 'coverage_to_ms': end, 'estimate_max_microusd': 0,
                    'max_calls': 100, 'max_cost_microusd': 0}
        elif p == '/runs' and route.request.method == 'POST':
            assert route.request.post_data_json['max_cost_microusd'] == 0
            launched, body = True, {**run, 'status': 'running', 'processed': 0}
        elif p == '/runs':
            body = [run if completed else {**run, 'status': 'running', 'processed': 0}] if launched else []
        elif p == '/runs/gold-fixture':
            body = run if completed else {**run, 'status': 'running', 'processed': 0}
        elif p.endswith('/journal'):
            body = {'rows': [], 'next_cursor': None}
        elif p == '/previews/gold-preview/replay':
            body = {**replay, 'frames': [f for f in frames if 'candle' in f]}
        elif p == '/runs/gold-fixture/replay':
            body = {**replay, 'frames': frames} if completed else {**replay, 'available_to_ms': start, 'frames': frames[:1]}
        await route.fulfill(json=body, status=200 if body is not None else 404)

    server.NEXT_OUT = OUT
    engine = Engine(Settings(db_path=folder / 'ui.db', symbols=['EURUSD.pro'], venue='testnet'))
    engine.start = engine.stop = AsyncMock()
    engine.kairos = SimpleNamespace(provider='fixture', spec=engine.s.model_spec,
                                    model=engine.s.model_id, configured=False)
    app = server.make_app(engine)
    try:
        async with TestServer(app) as srv, async_playwright() as pw:
            browser = await pw.chromium.launch()
            try:
                page = await browser.new_page(viewport={'width': 1280, 'height': 900})
                await page.clock.install()
                await page.route('**/api/backtests/**', fixture)
                await page.goto(str(srv.make_url('/')))
                await page.get_by_role('navigation', name='Screens').get_by_role('button', name='Backtest', exact=True).click()
                await page.get_by_label('Backtest model').select_option(model)
                await expect(page.get_by_label('Symbol', exact=True)).to_have_value('GOLD.pro')
                await expect(page.get_by_label('Timeframe', exact=True)).to_have_value('15')
                await page.get_by_label('From (UTC)', exact=True).fill('2025-01-14')
                await page.get_by_label('To (UTC, inclusive)', exact=True).fill('2025-01-15')
                await page.get_by_role('button', name='Preview', exact=True).click()
                await expect(page.get_by_label('Max calls')).to_have_count(0)
                await page.get_by_role('button', name='Run backtest').click()
                replay_view = page.get_by_role('region', name='Price replay')
                positions = replay_view.locator('aside')
                pnl = replay_view.get_by_role('region', name='P&L at replay time')
                step = replay_view.get_by_role('button', name='Next replay step')
                await expect(replay_view.locator('canvas').first).to_be_visible()
                await expect(pnl.get_by_text('No measured closes yet')).to_be_visible()
                await expect(replay_view.get_by_text('C 1998.00', exact=False)).to_be_visible()
                completed = True
                await page.clock.run_for(3100)
                await expect(page.get_by_text('3 replay events', exact=False)).to_be_visible()
                await expect(replay_view.get_by_text('C 1998.00', exact=False)).to_be_visible()

                await replay_view.get_by_role('button', name='Play', exact=True).click()
                await page.clock.run_for(900)
                await expect(replay_view.get_by_text('C 2005.00', exact=False)).to_be_visible()
                await expect(positions.get_by_text('SL 2005.00', exact=False)).to_be_visible()
                await expect(pnl.get_by_text('No measured closes yet')).to_be_visible()
                await replay_view.get_by_role('button', name='Pause', exact=True).click()
                await page.clock.run_for(1700)
                await expect(replay_view.get_by_text('C 2005.00', exact=False)).to_be_visible()
                await replay_view.get_by_role('button', name='Play', exact=True).click()
                await page.clock.run_for(900)
                await expect(replay_view.get_by_text('C 2009.00', exact=False)).to_be_visible()
                await expect(pnl.get_by_text('+$49.00', exact=True)).to_be_visible()
                await page.clock.run_for(1800)
                await replay_view.get_by_role('button', name='Play', exact=True).click()
                await expect(replay_view.get_by_text('C 1998.00', exact=False)).to_be_visible()
                await expect(pnl.get_by_text('No measured closes yet')).to_be_visible()
                await replay_view.get_by_role('button', name='Pause', exact=True).click()

                await step.click()
                await expect(positions.get_by_text('Entry 2000.00 · SL 1990.00 · TP 2020.00', exact=False)).to_be_visible()
                await step.click()
                await expect(positions.get_by_text('SL 2005.00', exact=False)).to_be_visible()
                await expect(pnl.get_by_text('No measured closes yet')).to_be_visible()
                await step.click()
                await expect(pnl.get_by_text('No measured closes yet')).to_be_visible()
                await step.click()
                await expect(positions.get_by_text('+$49.00', exact=True)).to_be_visible()
                await expect(pnl.get_by_text('+$49.00', exact=True)).to_be_visible()
                await expect(pnl.get_by_role('img', name='Cumulative net P&L in USD')).to_be_visible()
                await replay_view.get_by_role('button', name='Previous replay step').click()
                await expect(pnl.get_by_text('+$49.00', exact=True)).to_have_count(0)
                await expect(positions.get_by_text('SL 2005.00', exact=False)).to_be_visible()
            finally:
                await browser.close()
    finally:
        engine.db.conn.close()
    print('Scraper Gold: custom dates, candle-by-candle Play, pause, restart, manual levels, P&L and rewind verified.')


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        asyncio.run(check(Path(directory)))
