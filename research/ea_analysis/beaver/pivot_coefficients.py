"""Fit price-rounding intervals, then test causal pivot selectors on the same short window."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passage_source import read_period
from .passage_twins import RUNS, archive
from .passages import Market, branch, stamp
from .run import save
from .timing import score

UNIT = 1_000_000_000  # parts per billion; prices are integer cents
REPLAY = ('historic', 'recent', 'nearest', 'farthest_band', 'review_cache')


def project(anchor, side, ppb):
    return (anchor * (UNIT - side * ppb) + UNIT // 2) // UNIT


def coefficient_bounds(anchor, price, side):
    """Inclusive integer grid that rounds to price, under half-up final-price rounding."""
    if anchor <= 0 or side not in (-1, 1):
        raise ValueError('Invalid pivot or side')
    d = side * (anchor - price)
    lower, upper = (2*d-1)*UNIT, (2*d+1)*UNIT
    divisor = 2*anchor
    if side == 1:
        return lower//divisor + 1, upper//divisor
    return -(-lower//divisor), -(-upper//divisor) - 1


def compatible(anchor, price, side, prior):
    lo,hi = coefficient_bounds(anchor,price,side)
    return max(lo,prior-15_000)<=min(hi,prior+15_000)


def fit_ppb(pairs, side, reference):
    edges = Counter()
    for anchor, price in sorted(set(pairs)):
        lo, hi = coefficient_bounds(anchor, price, side)
        if lo <= hi:
            edges[lo] += 1
            edges[hi+1] -= 1
    cuts = sorted(k for k in edges if edges[k])
    best, n, windows = 0, 0, []
    for lo, end in zip(cuts, cuts[1:]):
        n += edges[lo]
        if n > best:
            best, windows = n, []
        if n == best:
            windows.append((lo, end-1))
    if not windows:
        return reference, 0, []
    v = min((min(hi,max(lo,reference)) for lo,hi in windows), key=lambda x:(abs(x-reference),x))
    return v,best,windows


def select(anchors, quote, side, ppb, mode):
    ahead = [project(v[0],side,ppb) for v in anchors if side*(v[0]-quote)>0]
    if not ahead:
        return None
    if mode == 'recent':
        return ahead[0]
    admissible = [p for p in ahead if side*(p-quote)>0]
    if not admissible:
        return None
    if mode == 'nearest':
        return min(admissible,key=lambda p:side*(p-quote))
    if mode == 'farthest_band':
        return max((p for p in admissible if side*(p-quote)<=675), key=lambda p:side*(p-quote),default=None)
    raise ValueError(f'Unknown selector: {mode}')


def load_rules():
    rules = {}
    for name,v in json.loads((HERE/'results_scales.json').read_text()).get('rules',{}).items():
        if v['basis']!='anchor':
            continue
        side,sl,tp = name.split('/')
        tf,k = v['name'].split('/unbroken')
        rules[(1 if side=='B' else -1,int(sl),int(tp))] = (int(tf[1:]),int(k),-1000*v['ppm'])
    return rules


def reference_rows(orders, trades, attempted, rules):
    local = Counter((o['t'],*branch(o),o['px']) for o in orders if branch(o) in rules)
    explicit = Counter({(t,*key,px):1 for t,key,px,_ in attempted if key in rules})
    identities = defaultdict(set)
    for o in orders:
        if o['id'] in trades and branch(o) in rules:
            identities[(o['t'],*branch(o),o['px'])].add(trades[o['id']]['magic'])
    return local,explicit,identities


def pivots_at(market, t, key, rule):
    tf,k,_ = rule
    f = market.frames[tf]
    return market.pivots(tf,bisect_right(f.times,t-f.seconds),key[0],k)


def observations(market, refs, rules):
    local, explicit, identities = refs
    out = []
    for tick in sorted(local | explicit):
        t,s,sl,tp,p = tick
        key = s,sl,tp
        r = rules[key]
        i = bisect_left(market.times,t)
        if i==len(market.times) or market.times[i]!=t:
            raise ValueError(f'Native observation has no synthetic tick: {stamp(t)}')
        quote = market.ticks[i][2 if s==1 else 1]
        eligible = dict.fromkeys(z for z,_,_ in pivots_at(market,t,key,r) if s*(z-quote)>0 and compatible(z,p,s,r[2]))
        anchor, = eligible if len(eligible)==1 else (None,)
        out.append(dict(key=key,t=t,quote=quote,px=p,anchor=anchor,possible_anchors=len(eligible),
                        accepted=local[tick],priced_attempt=bool(explicit[tick]),magics=sorted(identities[tick])))
    return out


def fit(rows, rules):
    pairs = defaultdict(set)
    for r in rows:
        if r['anchor'] is not None:
            key = r['key']
            pairs[key,None].add((r['anchor'],r['px']))
            if key==(-1,180,1600):
                for magic in r['magics']:
                    pairs[key,magic].add((r['anchor'],r['px']))
    estimates = {}
    for (key, magic), group in pairs.items():
        coef,count,windows = fit_ppb(group,key[0],rules[key][2])
        estimates[key,magic] = dict(ppb=coef,training_pairs=len(group),exact_pairs=count,optimal_intervals_ppb=windows)
    return estimates


def conditional(rows, estimates, rules):
    by_branch = defaultdict(Counter)
    distinct = defaultdict(set)
    exceptions = []
    for r in rows:
        for cohort in ['all',*(['local'] if r['accepted'] else []),*(['priced'] if r['priced_attempt'] else [])]:
            key = r['key']
            s = key[0]
            c = by_branch[cohort,key]
            distinct[cohort,key].add((r['anchor'],r['px']))
            c['observations'] += 1
            if (z:=r['anchor']) is None:
                c['unknown_anchor'] += 1
                if cohort=='all':exceptions.append({**r,'reason':'no_unique_anchor'})
                continue
            p = r['px']
            est = estimates.get((key,None),{}).get('ppb',rules[key][2])
            old, new = project(z,s,rules[key][2]), project(z,s,est)
            c['historic_exact'] += old==p
            c['refined_exact'] += new==p
            c['refined_within_5'] += abs(new-p)<=5
            for magic in r['magics']:
                if (key,magic) in estimates:
                    c[f'magic_{magic}_n'] += 1
                    c[f'magic_{magic}_exact'] += project(z,s,estimates[key,magic]['ppb'])==p
            if cohort=='all' and new!=p:
                exceptions.append({**r,'reason':'price','prediction':new})
    for (cohort,key), pairs in distinct.items():
        c = by_branch[cohort,key]
        c['distinct_level_pairs'] = len(pairs)
        est = estimates.get((key,None),{}).get('ppb',rules[key][2])
        c['distinct_refined_exact'] = sum(z is not None and project(z,key[0],est)==p for z,p in pairs)
        c['distinct_historic_exact'] = sum(z is not None and project(z,key[0],rules[key][2])==p for z,p in pairs)
    return group_nested(by_branch), exceptions


def name(key):
    s,sl,tp = key
    return f'{"B" if s==1 else "S"}/{sl}/{tp}'


def group_nested(groups):
    out = defaultdict(dict)
    for (cohort,key),c in groups.items():
        out[cohort][name(key)] = c
    return dict(out)


def review_period(key):
    return 300 if key in ((1,200,1500),(-1,180,1600)) else 900


def proposals(market, rules, estimates, start, end):
    counts = {model:{'cross':Counter(),'cross_or_review':Counter()} for model in REPLAY}
    state = {}; cached = {}; reviews = {}
    a,b = bisect_left(market.times,start),bisect_left(market.times,end)
    for t,bid,ask in market.ticks[a:b]:
        for key,r in rules.items():
            s = key[0]
            q = ask if s==1 else bid
            piv = pivots_at(market,t,key,r)
            ppb = estimates.get((key,None),{}).get('ppb',r[2])
            clock = review_period(key)
            if reviews.get(key)!=t//clock:
                reviews[key] = t//clock
                cached[key] = select(piv,q,s,ppb,'recent')
            variants = {'historic':select(piv,q,s,r[2],'recent'),'recent':select(piv,q,s,ppb,'recent'),
                        'nearest':select(piv,q,s,ppb,'nearest'),'farthest_band':select(piv,q,s,ppb,'farthest_band'),
                        'review_cache':cached[key]}
            for model,p in variants.items():
                live = p if p is not None and 0<s*(p-q)<=675 else None
                if live is not None:
                    edge = state.get((model,key)) != live
                    if edge:
                        counts[model]['cross'][t,*key,p] += 1
                    if edge or t%clock==0:
                        counts[model]['cross_or_review'][t,*key,p] += 1
                state[model,key] = live
    return counts


def minute(counter):
    out = Counter()
    for (t,*key), n in counter.items():
        out[t//60,*key] += n
    return out


def study():
    warm,end = (au._ts(x) for x in ('2026.10.01 00:00:00','2026.12.06 00:00:00'))
    market = Market([r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]])
    the_rules = load_rules()
    long = archive(*RUNS['long_OHLC'])
    periods = {}; estimates = None
    for label,port,a,b in au.PERIODS:
        orders,pos,_,_ = read_period(au.DEFAULT_MT5,port,a,b)
        refs = reference_rows(orders,pos,long['events'][label],the_rules)
        rows = observations(market,refs,the_rules)
        if estimates is None:
            estimates = fit(rows,the_rules)
        price, exceptions = conditional(rows,estimates,the_rules)
        start,stop = (au._ts(x+' 00:00:00') for x in (a,b))
        simulated = proposals(market,the_rules,estimates,start,stop)
        results = {}
        for m,preds in simulated.items():
            results[m] = {}
            for arm,pred in preds.items():
                results[m][arm] = {n:dict(second=score(pred,truth),minute=score(minute(pred),minute(truth)))
                                   for n,truth in zip(('local','priced'),refs[:2])}
        # Existing cross baseline: frozen historical coefficients and 74/9 local tickets.
        control = json.loads((HERE/'results_short_pivots_memory.json').read_text())['periods'][label]['arms']['cross']['exact']
        assert results['historic']['cross']['local']['minute']==control
        periods[label] = dict(conditional_by_signature=price, unresolved=exceptions, autonomous=results)
    return dict(periods=periods,coefficients={name(key)+(f'#{m}' if m is not None else ''):v for (key,m),v in estimates.items()},
                sources=dict(history=digest(au.PINNED),rules=digest(HERE/'results_scales.json'),protocol=digest(HERE/'COEFFICIENTS_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--out',type=Path,default=HERE/'results_pivot_coefficients_rounded.json')
    args = cli.parse_args()
    result = study()
    save(args.out,(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    for label,p in result['periods'].items():
        sums = sum((c for c in map(Counter,p['conditional_by_signature']['local'].values())),Counter())
        print(label,sums,{k:(r['cross']['local']['second']['matched'],r['cross']['local']['second']['predicted']) for k,r in p['autonomous'].items()})
