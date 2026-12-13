"""Does an accepted request consume a bar slot? Conditional discrimination on real withdrawals."""
import argparse
from bisect import bisect_left
from collections import Counter,defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE,digest,rate_rows
from .passages import Ledger,branch,stamp
from .passage_source import read_period
from .pivot_leg_clock import interval
from .pivot_retries import episode
from .short_margin import SKIP
from .run import save
from .timing import score


def latched(previous,t,mode,seconds=300):
    if previous is None:return False
    if previous>=t:raise ValueError('admissions must be strictly prior to the decision')
    return t-previous<seconds if mode=='delay' else previous//seconds==t//seconds


def run():
    start,end=(au._ts(d+' 00:00:00') for d in ('2026.11.03','2026.12.06'));bars=[r for r in rate_rows(au.PINNED) if start<=r[0]<end and r[-1]];out={}
    for label,port,a,b in au.PERIODS:
        lo,hi=(au._ts(d+' 00:00:00') for d in (a,b));times,ticks=au.tape([r for r in bars if lo<=r[0]<hi],'bull_low_first');orders,pos,_,meta=read_period(au.DEFAULT_MT5,port,a,b)
        le=Ledger(orders,pos);seeds=defaultdict(list);keys=defaultdict(lambda:defaultdict(set));ts_by=defaultdict(list);first={};skip=Counter();margins=set();l,h=meta['bounds'];journal=(au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log').read_text(encoding='utf-16').splitlines()[l-1:h]
        for line in journal:
            d,_,e=line.split('\t',4)[-1].partition('   ')
            if m:=au.MARGIN.fullmatch(e):margins.add(int(m[1]))
            elif m:=SKIP.fullmatch(e):skip[au._ts(d),au.side(m[1])]+=1
        for o in orders:
            key=branch(o);p=o['px'];t=o['t']
            if key[1:]==(300,1000):continue
            keys[key,p][t].add('placed');ts_by[key,p].append(t);first.setdefault((key,p),t)
            if o['id'] in margins:seeds[key,p].append(o['done'])
        rows=[];target=Counter();pred=defaultdict(Counter);examples=[];cohort=Counter();summary=Counter();leg_errors=[]
        for (key,p),labels in keys.items():
            tlist=sorted(labels)
            for prev,t in zip(tlist,tlist[1:]):
                cohort['repeat']+=1;cohort['same_M5']+=latched(prev,t,'bar');cohort['under_300s']+=latched(prev,t,'delay')
        for (key,p),st in seeds.items():
            last=-1;labels=keys[key,p]
            for seed in sorted(set(st)):
                if seed<=last or 'placed' in labels.get(seed,()):continue
                data=episode(times,ticks,seed,key[0],p,labels);clock=interval(key,p,seed,first,True)
                if data:last=data[-1][0]
                for t,gap,actual,base in data:
                    ident=(t,key,p)
                    if actual:target[ident]=1
                    if base['cross'] or (0<gap<=675 and t%clock==0): rows.append((t,key,p,clock,actual,ident))
        for t,key,p,clock,actual,ident in sorted(rows):
            le.advance(t); _,b_,a_=ticks[bisect_left(times,t)];state=le.snapshot(t,b_,a_,key);idx=bisect_left(ts_by[key,p],t)-1
            prev=ts_by[key,p][idx] if idx>=0 else None
            modes={'none':False,'elapsed':latched(prev,t,'delay'),'bar5':latched(prev,t,'bar'),'legbar':latched(prev,t,'bar',clock)}
            for m,block in modes.items():
                if not block:pred[m][ident]=1
                if not block and state['clear']:pred[m+'_with_book'][ident]=1
            if actual==modes['legbar']:
                leg_errors.append(dict(t=stamp(t),key=key,level=p,previous=stamp(prev) if prev is not None else None,
                                       observed=actual,predicted=not modes['legbar'],same_side_skip=skip[t,key[0]]))
            if not modes['bar5'] and state['clear'] and not actual:
                tag='unpriced_skip' if skip[t,key[0]] else 'other_same_side' if le.attempts.get(t,{}).get(key[0]) else 'silent'
                summary[tag]+=1
                if len(examples)<16:examples.append((stamp(t),key,p,tag))
        out[label]=dict(repeats=cohort,scores={m:score(c,target) for m,c in pred.items()},remaining=summary,examples=examples,legbar_disagreements=leg_errors)
    return dict(periods=out,protocol_sha256=digest(HERE/'PASSAGES_MEMOIRE_POSE.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_placement_latch_cases.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for k,s in res['periods'].items():print(k,s['repeats'],{n:(m['matched'],m['predicted']) for n,m in s['scores'].items()},s['remaining'])
