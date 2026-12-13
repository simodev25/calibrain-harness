"""Offline autonomous signal and lifecycle probe for the 963-style H4 market leg."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path

from . import short_audit as au
from .day_breakout import long_requests
from .levels import HERE, digest, rate_rows
from .passage_source import read_period
from .passages import Market, stamp
from .pivot_coefficients import project
from .pivot_coverage import channel
from .run import save
from .timing import score


@dataclass(frozen=True)
class Signal:
    time: int
    side: int
    fill: int
    stop: int
    projected: int
    anchor: int
    born: int


def pick_pivot(frame, n, side, quote, depth):
    coefficient=475000 if side==1 else 610000
    for level,born,confirmation in channel(frame,n,side,8,depth):
        p=project(level,side,coefficient)
        if side*(p-quote)>0:
            return level,p,born,confirmation
    return None


def signals(market,start,end,depth,*,memory=True):
    ticks=market.ticks; times=market.times; f=market.frames[240]
    for i in range(max(4,bisect_left(times,start)),bisect_left(times,end)):
        t,bid,ask=ticks[i]
        # Four samples in the preceding M1: :00, :20, :40, :59.
        if t%60 or times[i-4:i]!=[t-60,t-40,t-20,t-1]:continue
        choice=i-3;crossing=i-2
        n=bisect_right(f.times,t-60-f.seconds)
        for s,col,price,field in [(1,2,ask,'ask_high'),(-1,1,bid,'low')]:
            p=pick_pivot(f,n,s,ticks[choice][col],depth)
            if p is None:continue
            anchor,z,born,confirm=p
            if s*(ticks[crossing][col]-anchor)<0:continue
            if memory:
                prior=market.extreme(field,confirm,crossing)
                if prior is not None and s*(prior-anchor)>=0:continue
            yield Signal(t,s,price,z-s*1500,z,anchor,born)


def simulate(signal,ticks,*,exploratory_lock=False):
    t,s,fill,sl=signal.time,signal.side,signal.fill,signal.stop
    edits=[]
    for at,bid,ask in ticks:
        if at<t:continue
        if at>=t+3600:break
        quote=bid if s==1 else ask
        gain=s*(quote-fill)
        if at>t and s*(quote-sl)<=0:return (at,sl,'sl'),edits
        new=[]
        if at==t+60:new.append(fill-s*1505)
        if exploratory_lock and at>t and at%60==0 and gain>=500:new.append(fill+s*135)
        for cand in new:
            if s*(cand-sl)>0 and s*(quote-cand)>0:
                sl=cand;edits.append((at,sl))
        if s*(quote-signal.projected)>=1360 or (at==t+60 and gain<0):
            return (at,quote,'market'),edits
    return None,edits


def archive_nontp(market):
    # Other market requests and priced refusals from the very same sealed run.
    return long_requests({t:(b,a) for t,b,a in market.ticks},'2026.09.07','2026.12.05',include_no_tp=True)


def study():
    warm,end=map(au._ts,('2026.08.01 00:00:00','2026.12.05 00:00:00'))
    market=Market([r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]])
    remote=archive_nontp(market);out={}
    for label,port,first,last in [*au.PERIODS, ('control',None,'2026.09.07','2026.11.01')]:
        a,b=[au._ts(d+' 00:00:00') for d in (first,last)]
        refs=Counter({(r['t'],r['s'],r['sl']):1 for r in remote['requests'] if a<=r['t']<b and r['kind']=='no_tp'})
        local={}
        if port is not None:
            _,pos,_,_=read_period(au.DEFAULT_MT5,port,first,last)
            local={(q['t'],q['s'],q['sl']):(i,q) for i,q in pos.items() if q['magic']==963}
        arms={}
        for depth,memory in [(48,True),(96,True),(96,False)]:
            arm=f'{depth}_'+('memory' if memory else 'no_memory')
            preds={(x.time,x.side,x.stop):x for x in signals(market,a,b,depth,memory=memory)}
            count=Counter({k:1 for k in preds});truth=refs|Counter({k:1 for k in local});stats=dict(union=score(count,truth),local=score(count,Counter({k:1 for k in local})),
                 same_time_side_union=score(Counter((t,s) for t,s,sl in count),Counter((t,s) for t,s,sl in truth)),
                 extra=[(stamp(t),s,sl,stamp(preds[t,s,sl].born)) for t,s,sl in sorted(count-truth)],
                 missing=[(stamp(t),s,sl) for t,s,sl in sorted(truth-count)])
            lifecycle={}
            for lock in (False,True):
                c=Counter();diff=[]
                for k,x in preds.items():
                    if k not in local:continue
                    i,q=local[k];actual=(q['xt'],q['xp'],q['why'])
                    start=bisect_left(market.times,x.time);end=bisect_left(market.times,min(b,x.time+3600))
                    exit_,ed=simulate(x,market.ticks[start:end],exploratory_lock=lock)
                    c['scored_local_trades']+=1;c['fill_exact']+=q['px']==x.fill;c['exit_exact']+=exit_==actual
                    c['edits_matched']+=(Counter(ed)&Counter(q['edits'])).total();c['edits_proposed']+=len(ed);c['edits_native']+=len(q['edits'])
                    if exit_!=actual or ed!=q['edits']:diff.append(dict(id=i,exit_pred=exit_,exit_native=actual,edits=ed,native_edits=q['edits']))
                lifecycle['exploratory_lock' if lock else 'basic']=dict(counts=c,disagreements=diff)
            arms[arm]=dict(stats,lifecycle=lifecycle)
        out[label]=arms
    return dict(periods=out,quote_check=remote['quote_check'],missing_synthetic_ticks=remote['missing_synthetic_tick'],
                sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'PIVOT_963_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study()
    save(HERE/'results_market_pivot.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    for label,arms in r['periods'].items():
        print(label,{n:(v['union']['matched'],v['union']['predicted'],v['union']['native']) for n,v in arms.items()})
        v=arms['48_memory'];print('48 memory',v['lifecycle'],'extra',v['extra'],'missing',v['missing'])
