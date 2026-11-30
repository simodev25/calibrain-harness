"""One read-side selection for the watchlist, Jev and the position supervisor."""
from __future__ import annotations

from random import Random
from time import monotonic

from .relevance import INDEX_NEWS, candidate_headlines, instrument_profile, relevant_headlines
from .world_intel_news import categories
from .context import RSS_FEEDS


def crypto(store,symbol):
    return (instrument_profile(symbol,store[symbol].instrument) or {}).get('kind')=='crypto'


def pool(store,now,with_crypto):
    permitted=set(categories(store.symbols));stamps=store.context.get('crypto_feed_ts',{})
    items=[]
    for n in store.context.get('world_news',()):
        if 'origins' not in n:  # single already-scoped snapshot (e.g. isolated replay)
            items.append(n);continue
        origins=[o for o in n['origins'] if now<=o['fresh_until'] and (o['category'] in permitted or
                 (o['category']=='crypto' and with_crypto and 0<=now-stamps.get(o['source'],0)<=900))]
        if origins:
            primary=next((o for o in origins if o['category']!='crypto'),origins[0]);item={k:v for k,v in n.items() if k!='origins'}
            items.append({**item,**primary,'provider':'crypto_rss' if primary['category']=='crypto' else 'world_intel',
                          'categories':[o['category'] for o in origins]})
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
    required=categories(store.symbols)
    if any(crypto(store,s) for s in store.symbols): required.append('crypto')
    for cat in required:
        row=dict(store.context.get('world_health',{}).get(cat,{'state':'waiting'}))
        if row['state'] in ('healthy','partial') and not row['last_attempt']<=now<=row.get('fresh_until',row['last_attempt']+900):
            row['state']='stale'
        if cat=='crypto' and row['state'] in ('healthy','partial'):
            live={s for s,t in store.context.get('crypto_feed_ts',{}).items() if 0<=now-t<=900}
            if not live: row['state']='unavailable'
            elif RSS_FEEDS.keys()-live:
                row.update(state='partial',failed=sorted(set(row.get('failed',[]))|(RSS_FEEDS.keys()-live)))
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


def compare_selection(store, symbol, now, *, calendar):
    """Freeze both policies before waiting on Jev. Only persisted locally, never in the prompt."""
    start=monotonic()
    def family(s):
        return ('index' if s.upper().split('.')[0] in INDEX_NEWS else
                (instrument_profile(s,store[s].instrument) or {}).get('kind','unknown'))
    def compact(row):
        return {k:row[k] for k in ('id','title','source','published_ts','first_seen_ts')} | {'summary':row.get('summary','')[:600]}
    legacy=[r for r in store.context.get('news',[]) if r.get('first_seen_ts',now+1)<=now]
    control=relevant_headlines(legacy,symbol,store[symbol].instrument,now=now)
    world=selected(store,symbol,now=now,candidate=True)
    def key(r):return r['title'].casefold(),r['published_ts']
    all_candidate=pool(store,now,any(crypto(store,s) for s in store.symbols))
    common={}
    for r in [*legacy,*all_candidate]:
        if (r.get('published_ts') is not None and 0<=now-r['published_ts']<=21600
                and r.get('first_seen_ts',now+1)<=now<=r.get('fresh_until',now)):
            common[key(r)]=r
    # Sample before routing, including rejected titles; salt by decision/asset, not system or outcome.
    sample=Random(f'{now}:{symbol}').choice(list(common.values())) if common else None
    if sample:
        # Compare *routing* across the entire contemporaneous watchlist, independently
        # of the three-place display budget and of which instrument triggered this capture.
        same=lambda r:r['title'].casefold()==sample['title'].casefold() and abs(r['published_ts']-sample['published_ts'])<=120
        old=[r for r in legacy if r.get('published_ts') is not None and same(r)]
        new=[r for r in all_candidate if same(r)]
        routes={'legacy':[],'world':[]}
        for s in store.symbols:
            inst=store[s].instrument
            if relevant_headlines(old,s,inst,now=now): routes['legacy'].append(s)
            available=[r for r in new if r.get('provider')!='crypto_rss' or crypto(store,s)]
            if candidate_headlines(available,s,inst,now=now):routes['world'].append(s)
        sample=compact(sample)|{'universe':{s:family(s) for s in store.symbols},'routed':routes,
                                'summaries':sorted({r.get('summary','')[:600] for r in old+new})}
    return {'version':2,'as_of':now,'symbol':symbol,'family':family(symbol),'watchlist':list(store.symbols),
            'legacy':[compact(r) for r in control],'world':[compact(r) for r in world],
            'sample':sample,'calendar_blocked':calendar.get('blocked'),
            'health':{k:v['state'] for k,v in health_view(store,now).items()},
            'latency_ms':round((monotonic()-start)*1000,3)}
