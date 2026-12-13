"""Probe intention at a known level after native volume rejection; never infer intent from a fill alone."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from itertools import groupby
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passage_twins import archive, RUNS
from .passages import stamp
from .run import save
from .timing import score


def episode(times,ticks,seed,s,level,labels,horizon=900):
    last=seed;minute=seed//60;bucket=seed//300;eligible=True;out=[]
    for i in range(bisect_right(times,seed),len(times)):
        t,b,a=ticks[i];gap=s*(level-(a if s==1 else b))
        if t>seed+horizon or t-last>60 or gap<=0:break
        valid=gap<=675;order=labels.get(t,set())
        preds={'every_tick':valid,'first_M1':valid and minute!=t//60,'first_M5':valid and bucket!=t//300,'cross':valid and not eligible}
        out.append((t,gap,bool(order),preds))
        if valid:minute=t//60;bucket=t//300
        last=t;eligible=valid
        if 'placed' in order:break
    return out


def investigate(ticks,events):
    times=[q[0] for q in ticks];keys=defaultdict(lambda:defaultdict(set)); all_times=defaultdict(set)
    for t,k,level,tag in events:
        if k[1:]==(300,1000):continue
        keys[k,level][t].add(tag);all_times[k,level,t//60].add(t)
    forecasts=defaultdict(Counter);target=Counter();examples=[];episodes=0;groups=Counter();protected=Counter()
    for (key,level),labels in keys.items():
        s=key[0]; last_end=-1
        for seed,tag in sorted(labels.items()):
            if seed<=last_end or 'refused_volume' not in tag or 'placed' in tag:continue
            data=episode(times,ticks,seed,s,level,labels);episodes+=1
            if not data:continue
            last_end=data[-1][0]
            for t,gap,placed,preds in data:
                ident=(key,level,t);groups['ticks']+=1
                if placed:target[ident]=1
                for name,on in preds.items():
                    if on:forecasts[name][ident]=1
                if placed and not preds['first_M1'] and len(examples)<8:examples.append([stamp(seed),stamp(t),key,level,gap])
    return dict(episodes=episodes,scored_ticks=groups['ticks'],distinct_keys=len(keys),
                all_active_minutes=len(all_times),all_multisecond_minutes=sum(len(v)>1 for v in all_times.values()),
                scores={name:score(arm,target) for name,arm in forecasts.items()},first_m1_counterexamples=examples)


def run():
    ref=archive(*RUNS['long_OHLC']);start,end=(au._ts(d+' 00:00:00') for d in ('2026.11.03','2026.12.06'));bars=[b for b in rate_rows(au.PINNED) if start<=b[0]<end and b[-1]];out={}
    for label,_,a,b in au.PERIODS:
        lo,hi=(au._ts(d+' 00:00:00') for d in (a,b));_,ticks=au.tape([row for row in bars if lo<=row[0]<hi],'bull_low_first');out[label]=investigate(ticks,ref['events'][label])
    return dict(periods=out,protocol_sha256=digest(HERE/'PASSAGES_REESSAI.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_pivot_retries.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for k,v in res['periods'].items():print(k,v['all_active_minutes'],v['all_multisecond_minutes'],v['scores'])
