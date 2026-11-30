"""One read-side selection for the watchlist, Jev and the position supervisor."""
from __future__ import annotations

from .relevance import candidate_headlines, instrument_profile, relevant_headlines
from .world_intel_news import categories


def crypto(store,symbol):
    return (instrument_profile(symbol,store[symbol].instrument) or {}).get('kind')=='crypto'


def pool(store,now,with_crypto):
    items = list(store.context.get('world_news',()))
    if with_crypto:
        stamps = store.context.get('crypto_feed_ts',{})
        for n in store.context.get('news',()):
            at=stamps.get(n.get('source'))
            if at is not None and 0<=now-at<=900 and str(n.get('link','')).startswith(('http://','https://')):
                items.append({**n,'fresh_until':at+900,'provider':'crypto_rss','categories':['crypto']})
    return items


def selected(store,symbol,*,now,limit=3,since=0,candidate=None):
    instrument=store[symbol].instrument
    if candidate is None:
        candidate=store.context.get('news_mode')=='world_intel'
    if candidate:
        return candidate_headlines(pool(store,now,crypto(store,symbol)),symbol,instrument,now=now,limit=limit,since=since)
    return [n for n in relevant_headlines(store.context.get('news',[]),symbol,instrument,now=now,limit=limit)
            if n['published_ts']>=since]


def health_view(store,now):
    result={}
    for cat in categories(store.symbols):
        row=dict(store.context.get('world_health',{}).get(cat,{'state':'waiting'}))
        if row['state'] in ('healthy','partial') and not 0<=now-row['last_attempt']<=900:
            row['state']='stale'
        result[cat]=row
    return result


def dashboard(store,now):
    mode=store.context.get('news_mode','legacy')
    if mode=='legacy':
        return {'mode':mode,'headlines':store.context.get('news',[])[:60]}
    universe=store.symbols
    all_rows={n['id']:{**n,'symbols':[],'reasons':{}} for n in pool(store,now,any(crypto(store,s) for s in universe))
              if n.get('first_seen_ts',now+1)<=now<=n['fresh_until'] and (n.get('published_ts') or now+1)<=now}
    for sym in universe:
        for n in selected(store,sym,now=now,limit=len(all_rows),candidate=True):
            if row:=all_rows.get(n['id']):
                row['symbols'].append(sym)
                row['reasons'][sym]=n['relevance_reasons']
    return {'mode':mode,'health':health_view(store,now),'watchlist':list(universe),
            'headlines':sorted(all_rows.values(),key=lambda n:(-n['published_ts'],n['id']))}
