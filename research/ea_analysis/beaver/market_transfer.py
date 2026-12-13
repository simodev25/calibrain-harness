"""Discriminate calendar vetoes and market-leg retries on the short sealed dataset."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as au
from .day_breakout import BreakoutRule, candidates, long_requests
from .levels import HERE, digest, rate_rows
from .market_pivot import Signal
from .passage_source import read_period
from .passages import Market, stamp
from .pivot_coefficients import project
from .run import save
from .timing import score

FOMC=('2026.09.16','2026.10.28')  # decision days in the scored window, Federal Reserve
NFP=('2026.10.02','2026.11.06','2026.12.04')  # BLS Employment Situation, scored window


def first_by_stop(keys):
    out={}
    for t,s,p in sorted(keys):out.setdefault((s,p),t)
    return {(t,s,p) for (s,p),t in out.items()}


def calendar_filter(keys, dates):
    return {x for x in keys if stamp(x[0])[:10] not in dates}


def retry_times(ticks, start, stop, side, level, mode='both'):
    previous=None;pending=False;out=[]
    for t,bid,ask in ticks:
        if t<start:continue
        if t>=stop:break
        zone=side*((ask if side==1 else bid)-level)>=0
        if pending:out.append(t)
        pending=previous is not None and zone!=previous and (mode=='both' or zone)
        previous=zone
    return out


@lru_cache(maxsize=8)
def potential(frame, side, lhs, rhs):
    a=frame.high if side==1 else frame.low
    extreme=max if side==1 else min
    return tuple(i for i in range(lhs,len(a)-rhs)
                 if side*(a[i]-extreme(a[i-lhs:i]))>0 and side*(a[i]-extreme(a[i+1:i+rhs+1]))>0)


@lru_cache(maxsize=24_576)
def confirmed(frame,n,side,lhs,rhs,depth):
    a=frame.high if side==1 else frame.low
    piv=potential(frame,side,lhs,rhs)
    j=bisect_right(piv,n-1-rhs)
    extreme=max if side==1 else min
    return tuple((a[i],frame.times[i],frame.times[i+rhs]+frame.seconds)
                 for i in reversed(piv[max(0,j-32):j]) if i>=n-depth and side*(a[i]-extreme(a[i+1:n]))>=0)


def causal_signals(market,start,end):
    variants=[(rhs,kind) for rhs in (5,6,8) for kind in ('raw','projected')]
    out={v:{} for v in variants}
    times=market.times;tk=market.ticks;frame=market.frames[240]
    for i in range(max(4,bisect_left(times,start)),bisect_left(times,end)):
        t,bid,ask=tk[i]
        if t%60 or times[i-4:i]!=[t-60,t-40,t-20,t-1]:continue
        n=bisect_right(frame.times,t-60-frame.seconds)
        for side,col,field,fill in ((1,2,'ask_high',ask),(-1,1,'low',bid)):
            quote=tk[i-3][col];cross=tk[i-2][col];ppm=475000 if side==1 else 610000
            for rhs in (5,6,8):
                p=next(((z,born,confirm,level) for z,born,confirm in confirmed(frame,n,side,8,rhs,48)
                         if side*((level:=project(z,side,ppm))-quote)>0),None)
                if p is None:continue
                z,born,confirm,level=p;prev=market.extreme(field,confirm,i-2)
                for kind,edge in (('raw',z),('projected',level)):
                    if side*(cross-edge)>=0 and (prev is None or side*(prev-edge)<0):
                        s=Signal(t,side,fill,level-side*1500,level,z,born)
                        out[rhs,kind][t,side,s.stop]=s
    return out


def calendar_score(tape,local,archive,start,end):
    base=candidates(tape,start,end,BreakoutRule(buy_quote='ask',sell_quote='bid'))
    truth=Counter({x:1 for x in local|archive})
    fam={
        'none':(), 'NFP':NFP, 'FOMC':FOMC, 'both':(*FOMC,*NFP),
        'FOMC_open':('2026.09.15','2026.10.27'),
        'shifted_both':('2026.09.15','2026.10.01','2026.10.27','2026.11.05','2026.12.03'),
    }
    def measure(pred):
        return dict(score=score(pred,truth),extra=[(stamp(t),s) for t,s in sorted(pred-truth)],
                    missed=[(stamp(t),s) for t,s in sorted(truth-pred)])
    out={k:measure(Counter({x:n for x,n in base.items() if stamp(x[0])[:10] not in dates})) for k,dates in fam.items()}
    for k,x in [('Friday','all'),('first_Friday','first')]:
        out[k]=measure(candidates(tape,start,end,BreakoutRule(buy_quote='ask',sell_quote='bid',friday=x)))
    by_day={}
    for t,s in sorted(base):
        day=stamp(t)[:10]; flags=by_day.setdefault(day,[])
        if day in fam['both']:
            flags.append(dict(time=stamp(t),side=s,in_archive=(t,s) in archive,in_local=(t,s) in local,calendar='NFP' if day in NFP else 'FOMC'))
    return out,{k:v for k,v in by_day.items() if v}


def retries(market,rows):
    grouped={}
    for r in rows:
        grouped.setdefault((r['s'],r['sl']),[]).append(r)
    out=[]
    for (s,sl),seq in grouped.items():
        seq.sort(key=lambda x:x['t'])
        first=seq[0]
        if first['result']!='refused_volume' or len(seq)<2:continue
        start=first['t'];end=start+900
        accepted=next((x['t'] for x in seq if x['t']>start and x['result']=='accepted'),None)
        last=min(end,accepted+1 if accepted is not None else end)
        truth={r['t'] for r in seq if start<r['t']<last}
        if not truth:continue
        z=sl+s*1500
        ppb=475000 if s==1 else 610000
        mid=(z*1_000_000_000)//(1_000_000_000-s*ppb)
        raw=sorted(p for p in range(mid-1,mid+3) if project(p,s,ppb)==z)
        tape=market.ticks[bisect_left(market.times,start):bisect_left(market.times,last)]
        arms={}
        for name,v in [('projected',z),*(('raw_'+str(p),p) for p in raw)]:
            for mode in ('both','towards_break'):
                found=set(retry_times(tape,start,last,s,v,mode))
                arms[f'{name}_{mode}']=dict(score=score(Counter(found),Counter(truth)),
                    extra=[stamp(t) for t in sorted(found-truth)],missed=[stamp(t) for t in sorted(truth-found)])
        out.append(dict(seed=stamp(start),end_exclusive=stamp(last),side=s,stop=sl,projected=z,
                        requests=[stamp(t) for t in sorted(truth)],arms=arms))
    return sorted(out,key=lambda x:x['seed'])


def study():
    warm,end=map(au._ts,('2026.08.01 00:00:00','2026.12.05 00:00:00'))
    market=Market([r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]])
    native=long_requests({t:(b,a) for t,b,a in market.ticks},'2026.09.07','2026.12.05',include_no_tp=True)
    out={}
    for label,port,first,last in [*au.PERIODS,('control',None,'2026.09.07','2026.11.01'),('bridge',None,'2026.11.02','2026.11.03')]:
        a,b=[au._ts(d+' 00:00:00') for d in (first,last)];b=min(b,end)
        local=read_period(au.DEFAULT_MT5,port,first,last)[1] if port is not None else {}
        ext=[r for r in native['requests'] if a<=r['t']<b]
        market962,fomc_candidates=calendar_score(market.ticks,{(q['t'],q['s']) for q in local.values() if q['magic']==962},
                               {(r['t'],r['s']) for r in ext if r['kind']=='4/51'},a,b)
        non=[r for r in ext if r['kind']=='no_tp'];keys={(r['t'],r['s'],r['sl']) for r in non}
        keys|={(q['t'],q['s'],q['sl']) for q in local.values() if q['magic']==963}
        truth=first_by_stop(keys); first963={}
        for (rhs,kind),found in causal_signals(market,a,b).items():
            for suffix,keys_ in (('',found),('_calendar',calendar_filter(found,(*FOMC,*NFP)))):
                v=first_by_stop(keys_)
                first963[f'8_{rhs}_{kind}{suffix}']=dict(score=score(Counter(v),Counter(truth)),
                      extra=[(stamp(t),s,sl) for t,s,sl in sorted(v-truth)],missing=[(stamp(t),s,sl) for t,s,sl in sorted(truth-v)])
        out[label]=dict(leg962=market962,calendar_candidates=fomc_candidates,leg963_first=first963,leg963_retry=retries(market,non))
    return dict(periods=out,sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'MARCHE_TRANSFER_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study()
    save(HERE/'results_market_transfer_calendar.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    for label,v in r['periods'].items():
        for family in ('leg962','leg963_first'):
            print(label,family,{k:(s['score']['matched'],s['score']['predicted'],s['score']['native']) for k,s in v[family].items()})
        for seq in v['leg963_retry']:
            print(seq['seed'],{k:(s['score']['matched'],s['score']['predicted'],s['score']['native']) for k,s in seq['arms'].items()})
