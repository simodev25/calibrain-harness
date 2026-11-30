import json
from pathlib import Path
import sqlite3

from ctb.market.store import MarketStore


def test_paired_decision_captured_without_future_or_expired_articles():
    from ctb.market.news_selection import compare_selection
    st=MarketStore(['US100.pro']); now=1800000000
    def row(id,delta):
        return dict(id=id,title='Nasdaq futures rise',published_ts=now-20,first_seen_ts=now+delta,
                    source='Fixture',fresh_until=now+600)
    st.context.update(news_mode='shadow',news=[row('old',-1)|{'title':'Fed monetary policy outlook'}],
                      world_news=[row('world',-5),row('future',1),row('stale',-1)|{'fresh_until':now-1}])
    v=compare_selection(st,'US100.pro',now,calendar={'blocked':True})
    assert [r['id'] for r in v['world']]==['world'] and [r['id'] for r in v['legacy']]==['old']
    assert v['as_of']==now and v['family']=='index' and v['calendar_blocked']
    assert v['sample']['id'] in ('old','world')


def test_report_counts_only_paired_automatic_decisions_and_blinds_labels(tmp_path):
    from scripts.news_coverage import load_pairs, report, review_set
    p=tmp_path/'demo.sqlite'
    with sqlite3.connect(p) as db:
        db.execute('create table decisions(id integer primary key,market_id,probe,ts,news_comparison_json)')
        r=dict(id='x',title='Nasdaq futures up',published_ts=100,source='Fixture')
        v=dict(as_of=101,symbol='US100.pro',family='index',watchlist=['US100.pro','PL20.pro'],manual=False,world=[r],legacy=[],sample=r,
               calendar_blocked=False,health={'finance':'healthy'},latency_ms=1.)
        for market,probe,row in [('demo',None,v),('demo','mirror',v),('other',None,v),('demo',None,v|{'manual':True}),('demo',None,None)]:
            db.execute('insert into decisions(market_id,probe,ts,news_comparison_json) values (?,?,101,?)',(market,probe,json.dumps(row) if row else None))
    before=p.read_bytes(); pairs=load_pairs(p,'demo',0,200); out=report(pairs)
    assert out['families']['index']=={'decisions':1,'with_world':1,'with_legacy':0}
    assert out['outcome']=='insufficient_evidence' and out['calendar_blocked']==0
    assert out['symbols_without_decisions']==['PL20.pro'] and out['symbols_without_world_titles']==[]
    assert out['symbols']['US100.pro']['with_world']==1
    blind=review_set(pairs); assert blind and all('world' not in x and 'legacy' not in x for x in blind)
    assert p.read_bytes()==before
