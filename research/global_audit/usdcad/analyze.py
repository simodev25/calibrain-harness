"""First freeze full-path eligibility. Then score both arms using identical pinned inputs."""
from bisect import bisect_left
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from math import isclose
from random import Random
from statistics import mean
import sys

from common import CACHE, DAY, HERE, PROTOCOL, START, pin, read, save, sha
from reference import add_slippage, admissible, assess_path, interval, replay, week

TICKS = CACHE / 'ticks.jsonl.gz'
PANEL = HERE / 'panel.json'
COVERAGE = HERE / 'coverage.json'
REF_HASH = '34d3eed85007445f24b892b5b2cabce71153e8dd2c275d5ab84a0897b0788c67'


def inputs():
    pin()
    assert sha(HERE / 'reference.py') == REF_HASH
    lock = read(HERE / 'panel-lock.json')
    capture = read(HERE / 'native-quotes.json')
    assert lock['protocol']==capture['protocol']==PROTOCOL
    assert lock['panel_sha256']==capture['panel_sha256']==sha(PANEL)
    assert capture['ticks_sha256']==sha(TICKS)
    assert read(PANEL)['bars_sha256']==sha(HERE / 'bars.json.gz')
    return lock,capture


def stream():
    with gzip.open(TICKS,'rb') as f:
        for r,line in zip(read(PANEL)['rows'],f,strict=True):
            data = json.loads(line)
            assert (r['t'],r['symbol'])==(data['t'],data['symbol'])
            ticks = list(map(tuple,data['ticks']))
            yield r,data,ticks,hashlib.sha256(line).hexdigest()


def coverage():
    lock, capture = inputs()
    paths = []
    for r,data,ticks,digest in stream():
        reason = 'source_failure' if data['error'] else admissible(r,ticks)
        ts = [x[0] for x in ticks]
        i,j = bisect_left(ts,r['entry']),bisect_left(ts,r['end'])
        paths.append(dict(t=r['t'], reason=reason,error=data['error'], ticks=len(ts), sha256=digest,
                          first=ts[0] if ts else None,last=ts[-1] if ts else None,
                          max_gap_ms=max((b-a for a,b in zip(ts,ts[1:])),default=None),
                          entry_delay_ms=ts[i]-r['entry'] if i<len(ts) else None,
                          end_delay_ms=ts[j]-r['end'] if j<len(ts) else None))
    assert sum(p['ticks'] for p in paths)==capture['ticks']
    save(COVERAGE, dict(protocol=PROTOCOL,panel_sha256=lock['panel_sha256'],ticks_sha256=capture['ticks_sha256'],
                        counts=dict(Counter(p['reason'] or 'eligible' for p in paths)),paths=paths))
    print('Coverage locked:',read(COVERAGE)['counts'],sha(COVERAGE))


def score():
    lock,capture = inputs()
    cov = read(COVERAGE)
    assert cov['panel_sha256']==lock['panel_sha256'] and cov['ticks_sha256']==capture['ticks_sha256']
    out = []
    for (r,data,ticks,digest),p in zip(stream(),cov['paths'],strict=True):
        assert (r['t'],digest,len(ticks))==(p['t'],p['sha256'],p['ticks'])
        independent = assess_path(r,data)
        if p['reason']:
            assert independent is None
            continue
        a = replay(r,ticks,lambda v:False)
        b = replay(r,ticks,lambda v:v>=50)
        assert (a['entry_at'],a['entry_price'])==(b['entry_at'],b['entry_price'])
        stress = add_slippage(r,b)
        for fill,(tt,why,net) in zip((a,b),independent[:2],strict=True):
            assert (fill['at'],fill['reason'])==(tt,why) and isclose(net,fill['net_r'],abs_tol=1e-10)
        assert isclose(stress,independent[2],abs_tol=1e-10)
        s = 1 if r['side']=='long' else -1
        px = a['entry_price']
        risk = px*r['sl']/10000
        # Gross notional is 100k USD; CAD is the quote currency. No reinvestment or leverage claim.
        for fill in (a,b):
            fill['net_cad'] = 100000*s*(fill['price']-px)
            assert isclose(fill['net_cad'],100000*risk*fill['net_r'],abs_tol=1e-8)
        stress_px = b['price'] if b['reason']!='reflex' else b['price']*(1-s*.0003)/(1-s*.0002)
        stress_cad = s*100000*(stress_px-px)
        assert isclose(stress_cad,100000*risk*stress,abs_tol=1e-8)
        out.append(dict(t=r['t'],week=week(r['t']),side=r['side'],sl_bp=r['sl'],baseline=a,direct=b,
                        stress=dict(net_r=stress,net_cad=stress_cad),paired_r=b['net_r']-a['net_r'],
                        stress_paired_r=stress-a['net_r']))
    save(HERE / 'scored.json',out)
    by_week=defaultdict(list)
    for z in out:by_week[z['week']].append(z)
    def summary(rows):
        return dict(n=len(rows),baseline_r=sum(r['baseline']['net_r'] for r in rows),
                    direct_r=sum(r['direct']['net_r'] for r in rows),stress_r=sum(r['stress']['net_r'] for r in rows),
                    gain_r=sum(r['paired_r'] for r in rows),stress_gain_r=sum(r['stress_paired_r'] for r in rows))
    def infer(key):
        groups={w:[r[key] for r in xs] for w,xs in by_week.items()}
        ci=interval(groups)
        if ci:
            weeks=sorted(groups)
            rng=Random(23)
            sizes={w:len(xs) for w,xs in groups.items()}
            sums={w:sum(xs) for w,xs in groups.items()}
            draws=[]
            for _ in range(10_000):
                counts=Counter(rng.choices(weeks,k=len(weeks)))
                draws.append(sum(n*sums[w] for w,n in counts.items())/sum(n*sizes[w] for w,n in counts.items()))
            draws.sort()
            assert all(isclose(u,v,abs_tol=1e-12) for u,v in zip(ci,[draws[250],draws[9749]],strict=True))
        return dict(mean_r=mean(r[key] for r in out) if out else None,interval95=ci)
    paired=infer('paired_r')
    stressed=infer('stress_paired_r')
    floor=len(out)>=40 and len(by_week)>=8
    strict=len(out)>40 and len(by_week)>=8
    economic=bool(paired['interval95'] and paired['interval95'][0]>0 and stressed['mean_r']>0)
    scores=dict(protocol=PROTOCOL,panel_sha256=lock['panel_sha256'],coverage_sha256=sha(COVERAGE),
                scored_sha256=sha(HERE/'scored.json'),ticks_sha256=capture['ticks_sha256'],planned=lock['rows'],
                no_entry=len(lock['no_entry']),exclusions=cov['counts'],pairs=len(out),weeks=len(by_week),
                sides=dict(Counter(r['side'] for r in out)),paired=paired,stressed=stressed,
                official_minimum_met=floor,strict_minimum_met=strict,official_gate=floor and economic,
                strict_gate=strict and economic,totals=summary(out) if out else None,
                total_cad={arm:sum(r[arm]['net_cad'] for r in out) for arm in ('baseline','direct','stress')} if out else None,
                exits={a:dict(Counter(r[a]['reason'] for r in out)) for a in ('baseline','direct')},
                improved=sum(r['paired_r']>1e-12 for r in out),degraded=sum(r['paired_r']< -1e-12 for r in out),
                weeks_won=sum(sum(r['paired_r'] for r in xs)>1e-12 for xs in by_week.values()),
                weeks_lost=sum(sum(r['paired_r'] for r in xs)<-1e-12 for xs in by_week.values()),
                weekly={w:summary(xs) for w,xs in by_week.items()},
                halves=[summary([r for r in out if (r['t']>=START+8*7*DAY)==h]) for h in (False,True)] if out else None)
    assert len(out)==cov['counts'].get('eligible',0)
    save(HERE/'scores.json',scores)
    print(json.dumps({k:v for k,v in scores.items() if k!='weekly'},indent=2))


if __name__ == '__main__':
    {'coverage':coverage,'score':score}[sys.argv[1]]()
