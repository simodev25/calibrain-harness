"""Read-only paired coverage report. Never infer earlier selection from today's RSS feed."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from statistics import median
import time


def load_pairs(path,market,start,end):
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        if 'news_comparison_json' not in {r[1] for r in db.execute('pragma table_info(decisions)')}: return []
        rows=db.execute('SELECT news_comparison_json FROM decisions WHERE market_id=? AND probe IS NULL '
                        'AND news_comparison_json IS NOT NULL ORDER BY id',(market,))
        return [v for (raw,) in rows if (v:=json.loads(raw)) and not v['manual'] and start<=v['as_of']<end]


def _key(sym,r):
    return hashlib.sha256(f"{sym}|{r['published_ts']}|{r['title'].casefold()}".encode()).hexdigest()


def _samples(pairs):
    proposed=defaultdict(dict); corpus={}
    for p in pairs:
        fam,sym=p['family'],p['symbol']
        if fam not in ('index','commodity'): continue
        def display(r):
            return dict(key=_key(sym,r),family=fam,symbol=sym,title=r['title'],source=r['source'],published_ts=r['published_ts'])
        for r in p['world']:
            v=display(r);proposed[fam][v['key']]=v
        if (r:=p.get('sample')):
            v=display(r);k=v['key']; article=(r['title'].casefold(),r['published_ts'])
            rec=(v,k in {_key(sym,a) for a in p['legacy']},k in {_key(sym,a) for a in p['world']})
            # One instrument opportunity per distinct sampled article, selected without labels.
            if article not in corpus or k<corpus[article][0]['key']: corpus[article]=rec
    groups=[sorted(g.values(),key=lambda x:x['key']) for g in proposed.values()]
    first=[x for g in groups for x in g[:20]]
    rest=sorted((x for g in groups for x in g[20:]),key=lambda x:x['key'])
    return (first+rest)[:100],sorted(corpus.values(),key=lambda r:r[0]['key'])[:50]


def review_set(pairs):
    relevant,corpus=_samples(pairs)
    unique={v['key']:{**v,'relevant':None} for v in relevant+[x[0] for x in corpus]}
    return [unique[k] for k in sorted(unique)]


def report(pairs,labels=None):
    def counts(): return {'decisions':0,'with_world':0,'with_legacy':0}
    families=defaultdict(counts);symbols=defaultdict(counts);universe=set();health=Counter();dates=set();lags=[]
    for p in pairs:
        universe.update(p.get('watchlist',[p['symbol']]))
        for f in (families[p['family']],symbols[p['symbol']]):
            f['decisions']+=1
            for source in ('world','legacy'): f['with_'+source]+=bool(p[source])
        dates.add(datetime.fromtimestamp(p['as_of'],timezone.utc).date().isoformat());health.update(p['health'].values());lags.append(p['latency_ms'])
    proposed,corpus=_samples(pairs);labels=labels or {}; stats={}; sufficient=len(proposed)==100 and len(corpus)==50 and len(dates)>=5
    passed=True
    for fam in ('index','commodity'):
        truth=[labels.get(v['key']) for v in proposed if v['family']==fam]
        loss=[(labels.get(v['key']),old,new) for v,old,new in corpus if v['family']==fam]
        n=sum(t is not None for t in truth); correct=sum(t is True for t in truth)
        missed_old=sum(t is True and not old for t,old,_ in loss)
        missed_new=sum(t is True and not new for t,_,new in loss)
        stats[fam]={'labels':n,'precision':correct/n if n else None,'omissions_legacy':missed_old,'omissions_world':missed_new}
        f=families.get(fam,{})
        sufficient &= n==len(truth) and n>=20 and f.get('decisions',0)>=30 and all(t is not None for t,_,_ in loss) and any(t is True for t,_,_ in loss)
        passed &= correct>=.9*n and missed_new<=missed_old and f.get('with_world',0)>f.get('with_legacy',0)
    return {'families':dict(families),'symbols':dict(symbols),'symbols_without_decisions':sorted(universe-symbols.keys()),
            'symbols_without_world_titles':sorted(s for s,v in symbols.items() if not v['with_world']),
            'calendar_blocked':sum(p['calendar_blocked'] is True for p in pairs),
            'utc_dates_with_decisions':sorted(dates),'category_health_observations':dict(health),
            'median_selection_ms':median(lags) if lags else None,'human_review':stats,
            'outcome':('insufficient_evidence' if not sufficient else 'eligible_for_manual_review' if passed else 'hold'),
            'limits':'Confirm five actual market sessions, omissions and outage exposure before switching; no decision is not evidence of a closed market.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,required=True);parser.add_argument('--market-id',required=True)
    parser.add_argument('--start',type=float,required=True,help='inclusive UTC epoch seconds');parser.add_argument('--end',type=float,default=None)
    parser.add_argument('--blind',action='store_true');parser.add_argument('--labels',type=Path)
    args=parser.parse_args();pairs=load_pairs(args.db,args.market_id,args.start,args.end or time.time())
    labels={}
    if args.labels:
        for row in json.loads(args.labels.read_text()):
            if type(row.get('relevant')) is not bool or row['key'] in labels:parser.error('expected one boolean judgement per key')
            labels[row['key']]=row['relevant']
    print(json.dumps(review_set(pairs) if args.blind else report(pairs,labels),indent=2,ensure_ascii=False))


if __name__=='__main__':main()
