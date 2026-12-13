"""Causal window/clock ablation for the three 3/10 branches, not a portfolio backtest."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import Bars,HERE,digest,rate_rows
from .passage_source import read_period
from .passages import branch,stamp
from .run import save
from .timing import score

OFFSETS = {987:200,988:100,989:100}
WINDOWS = (12,24,48)
ARMS = {'24-24-24':((24,24,24),False),'24-24-12':((24,24,12),False),
        '12-12-12':((12,12,12),False),'12-12-12_flexible':((12,12,12),True)}


def decision_ticks(ticks, flexible):
    old=None
    for t,*_ in ticks:
        if not t%300 or t%86400==3720 or (flexible and t//60!=old and (t//60%5==0 or t//60%1440==62)):
            yield t
        old=t//60


def apply_level(book, key, price):
    old=book.get(key)
    if old is not None and key[1]*(price-old)>=0:return False
    book[key]=price
    return True


def channels(frame, t, s):
    i=bisect_right(frame.times,t-frame.seconds);raw=frame.high if s==1 else frame.low
    extreme=max if s==1 else min
    return {w:extreme(raw[i-w:i]) for w in WINDOWS if i>=w}


def predict(frame,ticks):
    books={k:{} for k in ARMS};out={k:Counter() for k in ARMS}
    clocks={x:set(decision_ticks(ticks,x)) for x in (False,True)}
    for t,b,a in ticks:
        sides={}
        for k,(windows,flexible) in ARMS.items():
            book=books[k]
            for key,price in list(book.items()):
                s=key[1]
                if s*((a if s==1 else b)-price)>=0:del book[key]
            if t not in clocks[flexible]:continue
            for s,q in [(1,a),(-1,b)]:
                if s not in sides:sides[s]=channels(frame,t,s)
                cs=sides[s]
                for magic,w in zip(OFFSETS,windows):
                    z=cs.get(w)
                    if z is None or s*(z-q)<2000:continue
                    p=z-s*OFFSETS[magic]
                    if apply_level(book,(magic,s),p):out[k][t,s,p]+=1
    return out


def study():
    start,stop=(au._ts(x) for x in ('2026.10.30 00:00:00','2026.12.06 00:00:00'));bars=[r for r in rate_rows(au.PINNED) if start<=r[0]<stop and r[-1]];frame=Bars(3600)
    for t,_,h,l,*_ in bars:frame.add(t,h,l)
    out={}
    for label,port,a,b in au.PERIODS:
        orders,pos,_,_=read_period(au.DEFAULT_MT5,port,a,b);start,end=(au._ts(x+' 00:00:00') for x in (a,b));_,ticks=au.tape([r for r in bars if start<=r[0]<end],'bull_low_first');truth=Counter();bounds=defaultdict(Counter);witness=[]
        for o in orders:
            if branch(o)[1:]!=(300,1000):continue
            t,s,p=o['t'],o['s'],o['px'];truth[t,s,p]+=1
            magic=pos.get(o['id'],{}).get('magic')
            if magic not in OFFSETS:continue
            compatible=tuple(w for w,z in channels(frame,t,s).items() if z-s*OFFSETS[magic]==p);c=bounds[magic];c['n']+=1
            for w in compatible:c[f'h1_{w}']+=1
            c['any']+=bool(compatible);c['patterns:'+','.join(map(str,compatible))]+=1
            if 24 not in compatible:witness.append(dict(t=stamp(t),magic=magic,side=s,price=p,compatible_windows=compatible))
        scores={k:score(v,truth) for k,v in predict(frame,ticks).items()}
        out[label]=dict(conditional_by_magic=dict(bounds),autonomous=scores,non_24h_levels=witness)
    return dict(periods=out,sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'ANCRE_3_10_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');a=p.parse_args();r=study();save(HERE/'results_anchor_310.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),a.verify)
    for label,v in r['periods'].items():print(label,v['conditional_by_magic'],{k:(s['matched'],s['predicted'],s['native']) for k,s in v['autonomous'].items()})
