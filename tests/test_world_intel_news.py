from datetime import datetime, timezone
import asyncio

from ctb.market.store import MarketStore

NOW = 1_800_000_000


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def item(title='Nasdaq futures rise', publisher='Example', url='https://example.org/a?utm_source=x'):
    return dict(title=title, feed_name=publisher, summary='Market update', link=url, published=iso(NOW-60))


def batch(*rows, **changes):
    return dict(items=list(rows), count=len(rows), feeds_ok=2, feeds_attempted=2, feeds_failed=[], feeds_stale=[],
                timestamp=iso(NOW)) | changes


def test_cache_first_seen_dedup_limits_and_expiry(tmp_path):
    from ctb.market.news_cache import NewsCache
    path = tmp_path/'news.db'
    cache = NewsCache(path)
    cache.update({'finance':batch(item()),'europe':batch(item(url='https://example.org/a'))}, NOW)
    rows, health = cache.snapshot(NOW)
    assert len(rows)==1 and rows[0]['categories']==['europe','finance'] and rows[0]['first_seen_ts']==NOW
    assert rows[0]['source']=='Example' and rows[0]['link']=='https://example.org/a'
    other = NewsCache(path)
    other.update({'finance':batch(item(),item('Nasdaq futures slip',url='https://example.org/a'))},NOW+30)
    rows,_=other.snapshot(NOW+30)
    assert sorted(r['first_seen_ts'] for r in rows)==[NOW,NOW+30]
    assert other.snapshot(NOW+931)[0]==[]
    assert other.snapshot(NOW+931)[1]['finance']['state']=='stale'
    other.update({'finance':batch(timestamp=iso(NOW+8*86400))}, NOW+8*86400)
    import sqlite3
    with sqlite3.connect(path) as db: assert db.execute('select count(*) from articles').fetchone()[0]==0


def test_partial_empty_and_outage_are_distinct(tmp_path):
    from ctb.market.news_cache import NewsCache
    cache=NewsCache(tmp_path/'news.db')
    cache.update({'energy':batch(item(publisher='Stale'),item('WTI prices fall'),feeds_ok=1,feeds_stale=['Stale']),
                  'finance':batch(),'europe':{'error':'timeout'}, 'asia_pacific':batch(feeds_ok=0)},NOW)
    rows, health=cache.snapshot(NOW)
    assert [r['title'] for r in rows]==['WTI prices fall']
    assert {k:v['state'] for k,v in health.items()}=={'energy':'partial','finance':'healthy','europe':'unavailable','asia_pacific':'unavailable'}
    cache.update({'energy':batch(item(),_stale=True)},NOW+10)
    rows,h=cache.snapshot(NOW+10)
    assert not rows and h['energy']['state']=='stale' and h['energy']['last_success'] is None


def test_untrusted_or_unattributable_feed_not_selected(tmp_path):
    from ctb.market.news_cache import NewsCache
    cache=NewsCache(tmp_path/'news.db')
    cache.update({'finance':batch(item(url='javascript:alert(1)'),item()|{'published':iso(NOW+1)},
                                  item()|{'published':None},item(publisher=''))},NOW)
    assert cache.snapshot(NOW)[0]==[]
    cache.update({'finance':batch(item(),feeds_ok=1)},NOW+10)  # partial with no named failing feed
    assert cache.snapshot(NOW+10)[0]==[]


def test_cycle_uses_only_watchlist_categories_and_recovers_partial_failure(tmp_path):
    from ctb.market.world_intel_news import WorldNews
    async def run():
        store=MarketStore(['OILWTI.pro','DE30.pro','JP225.pro','BTCUSD'])
        emitted=[]; w=WorldNews(store,tmp_path/'cache.db','/not/used',lambda:emitted.append(1))
        calls=[]; active=peak=0
        async def fetch(cat, limit):
            nonlocal active,peak
            assert limit==60
            calls.append(cat); active+=1;peak=max(active,peak)
            try:
                await asyncio.sleep(0)
                if cat=='europe': raise TimeoutError()
                return batch(item())
            finally: active-=1
        await w.cycle(fetch,clock=lambda:NOW)
        assert sorted(calls)==['asia_pacific','energy','europe','finance'] and peak<=2
        assert emitted==[1] and store.context['world_health']['europe']['state']=='unavailable'
        assert len(store.context['world_news'])==1 and not store.context['news']
    asyncio.run(run())
