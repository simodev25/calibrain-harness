"""Per-leg recheck clock. Predictions are conditional on a previously disclosed native level."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passages import branch,stamp
from .passage_source import read_period
from .passage_twins import archive,RUNS
from .pivot_retries import episode
from .run import save
from .short_margin import SKIP
from .timing import score


def interval(key,level,seed,first_seen,split):
    if key==(1,200,1500):return 300
    if key!=(-1,180,1600):return 900
    smaller=any(first_seen.get((key,level+extra),float('inf'))<=seed for extra in (1,2,3))
    return 900 if split and smaller else 300


def trial(tape,events,seeds,skip):
    times,ticks=tape;keys=defaultdict(lambda:defaultdict(set)); first_seen={}
    for t,k,p,tag in sorted(events):
        keys[k,p][t].add(tag);first_seen.setdefault((k,p),t)
    truth=Counter();sims=defaultdict(Counter);downs=set();errors=[];episodes=0;bykey=defaultdict(Counter);num=Counter()
    for (key,level),st in sorted(seeds.items()):
        le=-1;labels=keys[key,level];s=key[0]
        for seed in sorted(set(st)):
            if seed<=le or 'placed' in labels.get(seed,()):continue
            data=episode(times,ticks,seed,s,level,labels);episodes+=1
            if data:le=data[-1][0]
            for t,gap,observed,preds in data:
                ident=t,key,level;num['ticks']+=1
                if observed:truth[ident]=1
                if (t,s) in skip:downs.add(ident)
                for name,clock in [('M15',900),('M5',300),('leg',interval(key,level,seed,first_seen,False)),('leg_twin',interval(key,level,seed,first_seen,True))]:
                    on=preds['cross'] or (0<gap<=675 and t%clock==0)
                    if on:sims[name][ident]=1
                    if name=='leg_twin' and (on or observed):
                        state='both' if on and observed else 'model_only' if on else 'native_only';bykey[str(key)][state]+=1
                        if state!='both' and len(errors)<8:errors.append(dict(seed=stamp(seed),time=stamp(t),level=level,signature=key,gap=gap,state=state,clock=clock))
    return dict(episodes=episodes,ticks=num['ticks'],scores={n:score(c,truth) for n,c in sims.items()},by_signature=dict(bykey),errors=errors,
                with_same_side_skip=sum(k in downs for k in sims['leg_twin']-truth))


def run():
    ref=archive(*RUNS['long_OHLC']);start,end=(au._ts(d+' 00:00:00') for d in ('2026.11.03','2026.12.06'));bars=[r for r in rate_rows(au.PINNED) if start<=r[0]<end and r[-1]];out={}
    for label,port,a,b in au.PERIODS:
        first,last=(au._ts(d+' 00:00:00') for d in (a,b));tape=au.tape([r for r in bars if first<=r[0]<last],'bull_low_first');seeds=defaultdict(list);events=[v for v in ref['events'][label] if v[1][1:]!=(300,1000)]
        for t,k,p,v in events:
            if v=='refused_volume':seeds[k,p].append(t)
        x=trial(tape,events,seeds,set()); os,_,_,meta=read_period(au.DEFAULT_MT5,port,a,b);margins=set();skips=set();first,last=meta['bounds'];journal=(au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log').read_text(encoding='utf-16').splitlines()[first-1:last]
        for line in journal:
            d,_,e=line.split('\t',4)[-1].partition('   ')
            if m:=au.MARGIN.fullmatch(e.rstrip()):margins.add(int(m[1]))
            elif m:=SKIP.fullmatch(e.rstrip()):skips.add((au._ts(d),au.side(m[1])))
        events=[];seeds=defaultdict(list)
        for o in os:
            k=branch(o);p=o['px']
            if k[1:]==(300,1000):continue
            events.append((o['t'],k,p,'placed'))
            if o['id'] in margins:seeds[k,p].append(o['done'])
        out[label]=dict(volume=x,small_account=trial(tape,events,seeds,skips))
    return dict(periods=out,protocol_sha256=digest(HERE/'PASSAGES_HORLOGE_MODULE.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_pivot_leg_clock.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for k,v in res['periods'].items():
        for case,s in v.items():print(k,case,s['scores'].get('leg_twin'),s['with_same_side_skip'])
