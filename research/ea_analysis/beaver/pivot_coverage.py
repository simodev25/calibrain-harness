"""Causal pivot-window and touch controls: November evidence, December unchanged."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passage_source import read_period
from .passage_twins import RUNS, archive
from .passages import Market, stamp
from .pivot_coefficients import compatible, load_rules, name, project, reference_rows, review_period
from .run import save
from .timing import score

WINDOWS = (96,128,192)
ARMS = ('recent','intact','first_far_no_touch')


@lru_cache(maxsize=24_576)
def channel(frame,n,side,k,lookback):
    """Newest first. n counts complete bars; the minimum index is inclusive."""
    pivots = frame.pivots[side,k]
    j = bisect_right(pivots,n-1-k)
    prices = frame.high if side==1 else frame.low
    break_price = max if side==1 else min
    result = []
    for i in reversed(pivots[max(0,j-32):j]):
        if i<n-lookback:
            break
        if side*(prices[i]-break_price(prices[i+1:n]))>=0:
            result.append((prices[i],frame.times[i],frame.times[i+k]+frame.seconds))
    return tuple(result)


def untouched(level, side, past_extreme):
    return past_extreme is None or side*(past_extreme-level)<0


def verify_levels(market, refs, rules, ppb):
    by_window = {}; evidence = []
    for w in WINDOWS:
        counters = defaultdict(Counter)
        for tick in sorted(refs[0] | refs[1]):
            t,*raw,p = tick
            key = tuple(raw); s = key[0]
            tf,k,hist_ppb = rules[key]
            frame = market.frames[tf]
            _,b,a = market.ticks[bisect_left(market.times,t)]
            q = a if s==1 else b
            coef = ppb.get(key,hist_ppb)
            n = bisect_right(frame.times,t-frame.seconds)
            candidates = [(z,born) for z,born,_ in channel(frame,n,s,k,w)
                          if s*(z-q)>0 and compatible(z,p,s,hist_ppb)]
            for cohort in ('union','local','priced'):
                count = 1 if cohort=='union' else refs[0 if cohort=='local' else 1][tick]
                if not count:
                    continue
                c = counters[cohort]
                c['observations'] += count
                c['anchor_compatible'] += count*bool(candidates)
                c['exact_given_compatible_anchor'] += count*any(project(z,s,coef)==p for z,_ in candidates)
                at_96 = {(z,born) for z,born,_ in channel(frame,n,s,k,96)}
                if cohort=='union' and w==128 and candidates and at_96.isdisjoint(candidates):
                    # Record only new admissible anchor prices, not a credit in the autonomous score.
                    evidence.append(dict(t=stamp(t),key=name(key),price=p,anchors=[(z,stamp(born)) for z,born in candidates],
                                         exact=any(project(z,s,coef)==p for z,_ in candidates)))
        by_window[w] = dict(counters)
    return by_window,evidence


def predictions(market, rules, ppb, start, end):
    out = {(w,arm):Counter() for w in WINDOWS for arm in ARMS}
    states = {}
    for i in range(bisect_left(market.times,start),bisect_left(market.times,end)):
        t,bid,ask = market.ticks[i]
        for key,(tf,k,prior) in rules.items():
            s = key[0]; q = ask if s==1 else bid; frame = market.frames[tf]
            n = bisect_right(frame.times,t-frame.seconds)
            coef = ppb.get(key,prior)
            before = market.ticks[i-1][2 if s==1 else 1] if i else q
            current = market.extreme('high' if s==1 else 'low',t//frame.seconds*frame.seconds,i)
            for w in WINDOWS:
                ahead = tuple(p for p in channel(frame,n,s,k,w) if s*(p[0]-q)>0)
                newest = ahead[0] if ahead else None
                intact = next((p for p in ahead if current is None or s*(current-p[0])<=0),None)
                for arm,candidate in [('recent',newest),('intact',intact),('first_far_no_touch',intact)]:
                    tag = w,arm,key
                    p = project(candidate[0],s,coef) if candidate else None
                    live = p if p is not None and 0<s*(p-q)<=675 else None
                    if live is not None:
                        cross = live!=states.get(tag)
                        if arm=='first_far_no_touch':
                            cross = cross and s*(p-before)>675 and untouched(p,s,market.extreme('ask_high' if s==1 else 'low',candidate[2],i))
                            # First approach only: no timed retry in this diagnostic arm.
                            emit = cross
                        else:
                            emit = cross or t%review_period(key)==0
                        if emit:
                            out[w,arm][t,*key,p] += 1
                    states[tag] = live
    return out


def study():
    coefpath = HERE/'results_pivot_coefficients_rounded.json'
    source = json.loads(coefpath.read_text())
    rules = load_rules()
    ppb = {k:source['coefficients'][name(k)]['ppb'] for k in rules}
    warm,end = (au._ts(x) for x in ('2026.10.01 00:00:00','2026.12.06 00:00:00'))
    market = Market([r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]])
    long = archive(*RUNS['long_OHLC'])
    out = {}
    for label,port,a,b in au.PERIODS:
        orders,pos,_,_ = read_period(au.DEFAULT_MT5,port,a,b)
        refs = reference_rows(orders,pos,long['events'][label],rules)
        levels,evidence = verify_levels(market,refs,rules,ppb)
        start,end = (au._ts(x+' 00:00:00') for x in (a,b))
        sims = predictions(market,rules,ppb,start,end)
        metrics = {f'{w}/{arm}':{name:score(pred,ref) for name,ref in zip(('local','priced'),refs[:2])}
                   for (w,arm),pred in sims.items()}
        assert metrics['96/recent']['local']==source['periods'][label]['autonomous']['recent']['cross_or_review']['local']['second']
        out[label] = dict(conditional=levels,autonomous=metrics,additional_evidence_128=evidence)
    return dict(periods=out,sources=dict(coefficients=digest(coefpath),history=digest(au.PINNED),code=digest(Path(__file__)),protocol=digest(HERE/'COUVERTURE_PIVOTS_PROTOCOLE.md')))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',action='store_true')
    a = p.parse_args(); r = study()
    save(HERE/'results_pivot_coverage_rounded.json',(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n').encode(),a.verify)
    for label,v in r['periods'].items():
        print(label, {w:dict(d['local']) for w,d in v['conditional'].items()})
        print({n:[(sv['matched'],sv['predicted'],sv['native']) for sv in s.values()] for n,s in v['autonomous'].items()})
