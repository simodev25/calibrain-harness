"""Offline analysis of the registered clock grid, event-level contrasts and bootstrap."""
from bisect import bisect_right
from collections import Counter
from datetime import datetime
import gzip
import json
from math import ceil, isfinite
from random import Random
from statistics import median

from shared import PIN, digest, load, pin, save, sha, HERE


def measure(path):
    seq=path['ticks']; t=path['t'];ts=[x[0] for x in seq]
    bad=path['error'] or (not seq and 'no_quotes') or (any(not isfinite(b) or not isfinite(a) or not 0<b<=a for _,b,a in seq) and 'invalid_bid_ask') or (
        any(a>b for a,b in zip(ts,ts[1:])) and 'backward_clock')
    assert all(t-610_000<=x<t+600_000 for x in ts)
    marks={}
    for name,k in [('B',-600),('A',-300),('P',0),('L',300)]:
        spreads=[]
        if not bad:
            for sec in range(k,k+300):
                now=t+sec*1000; i=bisect_right(ts,now)-1
                if i>=0 and 0<=now-ts[i]<=10_000:
                    # Convert five-decimal prices to exact integer broker points before subtraction.
                    _,b,a=seq[i]; bi,ai=round(b*100000),round(a*100000)
                    assert abs(b*100000-bi)<1e-6 and abs(a*100000-ai)<1e-6
                    spreads.append(ai-bi)
        spreads.sort();n=len(spreads)
        marks[name]=dict(n=n,median=median(spreads)/10 if n>=270 else None,
                         p95=spreads[ceil(95*n/100)-1]/10 if n>=270 else None)
    return dict(t=t, ticks=len(seq), invalid=bad or None, windows=marks)


def effect(pairs):
    n=len(pairs)
    if not n:return dict(n=0,median=None,ci95=None)
    m=median(pairs);rng=Random(7301)
    draws=sorted(median(rng.choices(pairs,k=n)) for _ in range(20_000))
    return dict(n=n,median=m,ci95=[draws[500],draws[19499]],positive=sum(x>0 for x in pairs),
                flat=sum(x==0 for x in pairs),negative=sum(x<0 for x in pairs))


def main():
    pin();cal=load('calendar.json');native=load('native.json')
    assert native['protocol_sha256']==cal['protocol_sha256']==PIN and native['calendar_sha256']==sha('calendar.json')
    assert native['archive_sha256']==sha('quotes.jsonl.gz') and native['before_after_identical']
    assert cal['secondary_sha256']==sha('secondary-calendar.json') and cal['official_index_sha256']==sha('bls-index-extract.md')
    raw=gzip.decompress((HERE/'quotes.jsonl.gz').read_bytes());assert digest(raw)==native['raw_sha256']
    paths={}
    for path in map(json.loads,raw.splitlines()):
        key=(path['event'],path['leg']);assert key not in paths;paths[key]=measure(path)
    assert sum(p['ticks'] for p in paths.values())==native['ticks']
    events=[];expected=set()
    for e in cal['events']:
        d=e['event'];day=paths[d,'event'];expected.add((d,'event'))
        assert day['t']==1000*datetime.fromisoformat(e['utc']).timestamp()
        windows=day['windows'];item=dict(event=d,control=e['control'],event_path=day,control_path=None,
              baseline_change=None,contrasts=None,exclusion=None)
        if all(windows[k]['p95'] is not None for k in ('B','P')):
            item['baseline_change']=round(windows['P']['p95']-windows['B']['p95'],8)
        if e['control']:
            other=paths[d,'control'];expected.add((d,'control'));item['control_path']=other
            assert other['t']==1000*datetime.fromisoformat(e['control_utc']).timestamp()
            cw=other['windows']
            if item['baseline_change'] is None or any(cw[k]['p95'] is None for k in ('B','P')):
                item['exclusion']='quote_coverage'
            else:
                dif=lambda a,b:round(a-b,8)
                item['contrasts']=dict(primary=dif(windows['P']['p95'],cw['P']['p95']),before=item['baseline_change'],
                    did=dif(item['baseline_change'],cw['P']['p95']-cw['B']['p95']),median_spread=dif(windows['P']['median'],cw['P']['median']))
        else:item['exclusion']='unmatched_calendar'
        events.append(item)
    assert len(paths)==native['windows'] and expected==set(paths)
    save('events.json',events)
    paired=[r for r in events if r['contrasts'] is not None]
    comparisons={k:effect([r['contrasts'][k] for r in paired]) for k in ('primary','before','did','median_spread')}
    baseline_all=effect([r['baseline_change'] for r in events if r['baseline_change'] is not None])
    p=comparisons['primary'];criteria=dict(n12=p['n']>=12,half_pip=p['median'] is not None and p['median']>=.5,
        lower_above_zero=bool(p['ci95'] and p['ci95'][0]>0),two_thirds=p['n']>0 and 3*p.get('positive',0)>=2*p['n'],
        positive_baseline=bool(p['n'] and comparisons['before']['median']>0),positive_did=bool(p['n'] and comparisons['did']['median']>0))
    def levels(rows,leg):
        group={}
        for k in ('B','A','P','L'):
            v=[r[leg]['windows'][k] for r in rows if r[leg] and r[leg]['windows'][k]['p95'] is not None]
            group[k]=dict(n=len(v),median_of_p95=median(x['p95'] for x in v) if v else None,
                          median_of_medians=median(x['median'] for x in v) if v else None)
        return group
    by_year={y:effect([r['contrasts']['primary'] for r in paired if r['event'].startswith(y)]) for y in ('2025','2026')}
    out=dict(protocol_sha256=PIN,events_sha256=sha('events.json'),comparisons=comparisons,baseline_all=baseline_all,criteria=criteria,
             material_supported=all(criteria.values()), exclusions=dict(Counter(r['exclusion'] or 'paired' for r in events)),
             by_year=by_year,levels=dict(all_events=levels(events,'event_path'),paired_events=levels(paired,'event_path'),
                                        paired_controls=levels(paired,'control_path')))
    save('scores.json',out)
    print(json.dumps(out,indent=2))


if __name__=='__main__':main()
