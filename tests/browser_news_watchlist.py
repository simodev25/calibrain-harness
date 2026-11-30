"""Chromium against the real News route on loopback; no broker, external HTTP or model."""
import asyncio
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ctb.config import Settings
from ctb.engine import Engine
from ctb.server import make_app


async def check(browser,width,folder):
    e=Engine(Settings(db_path=folder/'store.db',symbols=['US100.pro'],news_mode='shadow'))
    e.start=e.stop=AsyncMock();e.run=None
    e.kairos=SimpleNamespace(provider='fixture',spec=e.s.model_spec,model=e.s.model_id,configured=False)
    now=time.time()
    items=[dict(id=str(n),source='Fixture',title=t,summary='',link='https://example.org/a',published_ts=now-20,
                first_seen_ts=now,fresh_until=now+900) for n,t in enumerate(('Nasdaq futures rise','Unrelated company news'))]
    e.store.context.update(world_news=items,world_health={'finance':{'state':'healthy','last_attempt':now}})
    try:
        async with TestServer(make_app(e)) as server:
            origin=str(server.make_url('/')).rstrip('/');ctx=await browser.new_context(viewport={'width':width,'height':900})
            page=await ctx.new_page();writes=[];errors=[]
            page.on('pageerror',lambda err:errors.append(str(err)))
            async def route(r):
                if r.request.method!='GET' or not r.request.url.startswith(origin+'/'):
                    writes.append(r.request.method);await r.abort()
                elif '/api/order-book/' in r.request.url: await r.fulfill(status=404,json={})
                else: await r.continue_()
            await page.route('**/*',route);await page.goto(origin)
            await expect(page.locator('.statusline')).to_contain_text('Stream live')
            mini=page.locator('.a-news')
            await expect(mini.get_by_text('Nasdaq futures rise',exact=False)).to_be_visible(timeout=3000)
            await expect(mini.get_by_text('Comparaison – non transmis à Jev')).to_be_visible()
            await expect(mini.get_by_text('Unrelated company news')).to_have_count(0)
            await page.get_by_role('navigation',name='Screens').get_by_role('button',name='News',exact=True).click()
            select=page.get_by_label('Afficher les titres');await expect(select).to_have_value('watchlist')
            news=page.get_by_role('main')
            await expect(news.get_by_text('Comparaison – non transmis à Jev')).to_be_visible()
            await expect(news.get_by_text('Nasdaq futures rise')).to_be_visible();await expect(news.get_by_text('Unrelated company news')).to_have_count(0)
            await select.select_option('all');await expect(news.get_by_text('Unrelated company news')).to_be_visible()
            e.store.context.update(world_news=[],world_health={'finance':{'state':'unavailable'}});e.emit('news',{})
            await expect(news.get_by_text('Couverture incomplète',exact=False)).to_be_visible()
            await page.get_by_role('navigation',name='Screens').get_by_role('button',name='Monitor',exact=True).click()
            await expect(mini.get_by_text('Couverture incomplète',exact=False)).to_be_visible()
            assert not writes and not errors,(writes,errors)
            await ctx.close();print(f'{width}px: watchlist, all articles, comparison label and live outage verified')
    finally: e.db.conn.close()


async def main():
    async with async_playwright() as pw:
        browser=await pw.chromium.launch()
        for width in (1600,390):
            with TemporaryDirectory() as d: await check(browser,width,Path(d))
        await browser.close()


if __name__=='__main__': asyncio.run(main())
