"""An independent, bounded MCP reader. Its only remote arguments are category and limit."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .news_cache import NewsCache
from .context import RSS_FEEDS
from .relevance import instrument_profile

log = logging.getLogger(__name__)


def categories(symbols):
    bases = {s.upper().split('.')[0] for s in symbols}
    out = ['finance']
    if bases & {'OILWTI','OILBRNT','NATGAS'}: out.append('energy')
    if bases & {'DE30','EU50','FR40','GB100','CH20','ES35','PL20'} or any(s.startswith(('EUR','GBP','CHF')) for s in bases):
        out.append('europe')
    if bases & {'JP225','AU200'} or any('JPY' in s or 'AUD' in s for s in bases): out.append('asia_pacific')
    return out


@asynccontextmanager
async def news_session(command):
    if not Path(command).is_file(): raise FileNotFoundError(command)
    env = {k:v for k,v in os.environ.items() if k in ('PATH','HOME','USER','LANG','TMPDIR','SYSTEMROOT')}
    params = StdioServerParameters(command=str(command),args=[],env=env,cwd=str(Path(command).parent))
    async with stdio_client(params) as (reader,writer), ClientSession(reader,writer) as s:
        async with asyncio.timeout(20):
            await s.initialize()
            await s.read_resource('intel://guide')
            if not any(t.name=='intel_news_feed' for t in (await s.list_tools()).tools): raise LookupError('missing_tool')
        async def fetch(cat,limit):
            r=await s.call_tool('intel_news_feed',{'category':cat,'limit':limit})
            if r.isError: raise RuntimeError('news request failed')
            data=r.structuredContent
            if data is None: data=json.loads(''.join(v.text for v in r.content if v.type=='text'))
            return data.get('result',data) if isinstance(data,dict) else {}
        yield fetch


class WorldNews:
    def __init__(self,store,path,command,notify):
        self.store,self.cache,self.command,self.notify = store,NewsCache(path),command,notify

    async def publish(self,batches,now):
        if any((instrument_profile(s,self.store[s].instrument) or {}).get('kind')=='crypto' for s in self.store.symbols):
            stamps=self.store.context.get('crypto_feed_ts',{})
            live={s:t for s,t in stamps.items() if s in RSS_FEEDS and 0<=now-t<=900}
            iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
            rows=[dict(link=n.get('link'),title=n.get('title'),summary=n.get('summary'),feed_name=n['source'],
                       published=iso(n['published_ts'])) for n in self.store.context.get('news',[])
                  if n.get('source') in live and n.get('published_ts') and 0<=now-n['published_ts']<=7*86400]
            batches={**batches,'crypto':dict(timestamp=iso(min(live.values(),default=now)),items=rows,
                        feeds_failed=sorted(RSS_FEEDS.keys()-live.keys()),feeds_stale=[],feeds_ok=len(live),feeds_attempted=len(RSS_FEEDS))}
        def persist():
            self.cache.update(batches,now)
            return self.cache.snapshot(now)
        rows,health=await asyncio.to_thread(persist)
        self.store.context.update(world_news=rows,world_health=health)
        self.notify()

    async def cycle(self,fetch,clock=time.time):
        sem=asyncio.Semaphore(2)
        async def one(cat):
            try:
                async with sem, asyncio.timeout(20): return cat, await fetch(cat,60)
            except TimeoutError: return cat,{'reason':'timeout'}
            except Exception: return cat,{'reason':'connection_error'}
        batches=await asyncio.gather(*(one(c) for c in categories(self.store.symbols)))
        await self.publish(dict(batches),clock())

    async def run(self):
        while True:
            try:
                async with news_session(self.command) as fetch:
                    await self.cycle(fetch)
            except Exception as exc:
                reason='not_installed' if isinstance(exc,FileNotFoundError) else 'missing_tool' if isinstance(exc,LookupError) else 'connection_error'
                try:
                    await self.publish({c:{'reason':reason} for c in categories(self.store.symbols)},time.time())
                except Exception:
                    self.store.context.update(world_news=[],world_health={c:{'state':'unavailable','reason':'cache_error'} for c in categories(self.store.symbols)})
                    self.notify()
                log.warning('World-Intel news unavailable: %s',type(exc).__name__)
            await asyncio.sleep(300)
