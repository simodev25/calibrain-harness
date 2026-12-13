"""Run from repository root with .venv/bin/python. Logs only aggregate data."""
import asyncio
from collections import Counter
from contextlib import closing
from datetime import datetime, UTC
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

import aiohttp

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from ctb.config import load_settings
from ctb.cross_asset.data import MarketData, DEFAULT_INSTRUMENTS, collect
from ctb.cross_asset.demo_pilot import PinnedSource, verified_market
from ctb.cross_asset.runtime import broker_source
from ctb.cross_asset.treasury import fetch_curve


def profile(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute("BEGIN")
        db.row_factory = sqlite3.Row
        legacy = not db.execute("SELECT 1 FROM sqlite_master WHERE name='research_embargo'").fetchone()
        if legacy:
            assert path.name in ('xasset-poc-2026-12-12.xasset.sqlite3','xasset-llm-2026-12-12.xasset.sqlite3')
        elif db.execute("SELECT 1 FROM research_embargo").fetchone():
            raise ValueError("Use a public-only archive")
        keys = db.execute("SELECT DISTINCT market, instrument, minutes FROM bars ORDER BY 1,2,3")
        streams, hashes, overlap = [], {}, {}
        for market, symbol, m in keys.fetchall():
            meta, = db.execute("SELECT metadata FROM instruments WHERE market=? AND instrument=?", (market,symbol)).fetchone()
            rows = db.execute("SELECT * FROM bars WHERE market=? AND instrument=? AND minutes=? ORDER BY start",
                              (market,symbol,m)).fetchall()
            step = 60*m
            digest = sha256(json.dumps([tuple(r[k] for k in ('start','open','high','low','close')) for r in rows]).encode()).hexdigest()
            hashes.setdefault(digest, []).append(symbol)
            overlap.setdefault(m, []).append({r['end'] for r in rows})
            jumps = [b['start'] - a['end'] for a,b in zip(rows, rows[1:]) if b['start'] != a['end']]
            streams.append(dict(id=symbol, symbol=json.loads(meta)['provider_symbol'], minutes=m,
                                n=len(rows), first=rows[0]['start'], last=rows[-1]['end'],
                                distinct_keys=len({r['start'] for r in rows}), gaps=len(jumps),
                                gap_seconds=sum(jumps), max_gap=max(jumps,default=0),
                                unexpected_phase=sum(j % step != 0 or j<0 for j in jumps),
                                nulls={k:sum(r[k] is None for r in rows) for k in rows[0].keys()},
                                invalid=sum(not (0<r['low']<=min(r['open'],r['close'])<=max(r['open'],r['close'])<=r['high']
                                            and r['end']-r['start']==step and r['end']+5==r['available']<=r['ingested']) for r in rows),
                                timely=sum(r['ingested']<=r['end']+45 for r in rows),
                                zero_real_volume=sum(r['real_volume']==0 for r in rows),
                                flat=sum(r['high']==r['low'] for r in rows), ohlc_hash=digest))
        return dict(legacy=legacy, streams=streams, common_closes={m:len(set.intersection(*sets)) for m,sets in overlap.items()},
                    duplicate_streams=[v for v in hashes.values() if len(v)>1],
                    foreign_key_errors=len(db.execute("PRAGMA foreign_key_check").fetchall()))


async def remote(out):
    settings=load_settings()
    assert settings.venue=="mt5"
    with tempfile.TemporaryDirectory() as tmp:
        store=MarketData(Path(tmp)/'audit.db')
        async with broker_source(settings) as initial:
            market=verified_market(await initial.account())
            source=PinnedSource(initial._client,market)
            out['verified_demo_read_only']=True
            counts=Counter()
            original=source._client.call

            async def measured(tool,*args,**kwargs):
                counts[tool]+=1
                return await original(tool,*args,**kwargs)

            source._client.call=measured
            names={i.provider_symbol for i in DEFAULT_INSTRUMENTS}
            out['catalogue']=[{k:x.get(k) for k in ('symbol','description')} for x in await source.symbols() if x['symbol'] in names]
            out['contracts']={}
            for name in sorted(names):
                info=await source.instrument(name)
                out['contracts'][name]={k:info.get(k) for k in ('name','symbol','currency_profit','trade_calc_mode','digits','trade_contract_size','expiration_time')}
            out['passes']=[]
            for incremental in (False,True):
                start=time.monotonic()
                t=int(datetime(2026,12,11,22,0,tzinfo=UTC).timestamp())
                result=await collect(source,store,DEFAULT_INSTRUMENTS,5,t-86400,t,incremental=incremental)
                assert result.pop('market')==market
                out['passes'].append(dict(result,seconds=time.monotonic()-start,incremental=incremental))
            await source.account()
            out['rpc_after_identity_check']=dict(counts)
        out['sample']=profile(store.path)


async def main():
    out={'started_utc':datetime.now(UTC).isoformat()}
    for db in sorted((ROOT/'data/xasset-evidence/2026-12-12').glob('*.xasset.sqlite3')):
        out[db.name]=profile(db)
    if '--remote' in sys.argv:
        try:
            await asyncio.wait_for(remote(out),120)
        except Exception as exc:
            out['mt5_error']=type(exc).__name__
        try:
            async with aiohttp.ClientSession() as session:
                out['treasury']=await fetch_curve(session)
        except Exception as exc:
            out['treasury_error']=type(exc).__name__
    print(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    asyncio.run(main())
