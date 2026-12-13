"""Frozen two-clock falsification after a priced rejection, and transfer to real withdrawals."""
import argparse
from bisect import bisect_left
from collections import Counter,defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE,digest,rate_rows
from .passage_source import read_period
from .passage_twins import archive,RUNS
from .passages import branch,stamp
from .pivot_retries import episode
from .run import save
from .short_margin import SKIP
from .timing import score


def clocks(t,gap,cross):
    valid=0<gap<=675
    return {'cross':cross,'M5_only':valid and t%300==0,'cross_or_M5':cross or (valid and t%300==0),
            'cross_or_lagged':cross or (valid and t%300==60),'cross_or_M1':cross or (valid and t%60==0),
            'cross_or_M15':cross or (valid and t%900==0)}


def evaluate(tape,keys,seeds,skip):
    times,ticks=tape;pred=defaultdict(Counter);target=Counter();examples=[];n=with_window=0;skips=set();calendar_days=set();fp_keys=Counter();positive_keys=set()
    for (key,level),starts in seeds.items():
        labels=keys[key,level];s=key[0];le=-1
        for seed in sorted(set(starts)):
            if seed<=le or 'placed' in labels.get(seed,()):continue
            data=episode(times,ticks,seed,s,level,labels);n+=1
            if not data:continue
            with_window+=1;le=data[-1][0]
            for t,gap,actual,base in data:
                ident=(key,level,t);outputs=clocks(t,gap,base['cross'])
                if actual:target[ident]=1;positive_keys.add((key,level));calendar_days.add(stamp(t)[:10])
                for name,val in outputs.items():
                    if val:pred[name][ident]=1
                if (t,s) in skip:skips.add(ident)
                if outputs['cross_or_M5']!=actual:
                    etype='unmatched_proposal' if not actual else 'missed_priced_attempt';fp_keys[etype]+=1
                    if len(examples)<10:examples.append([etype,stamp(seed),stamp(t),key,level,gap,(t,s) in skip])
    return dict(seeds=n,episodes_with_ticks=with_window,days_with_positive=len(calendar_days),positive_levels=len(positive_keys),
                scores={m:score(c,target) for m,c in pred.items()},unmatched_new_with_same_side_skip=sum(k in skips for k in pred['cross_or_M5']-target),error_examples=examples)


def local(label,port,a,b,tape):
    orders,_,_,meta=read_period(au.DEFAULT_MT5,port,a,b);margins=set();skips=set();first,last=meta['bounds'];journal=(au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log').read_text(encoding='utf-16').splitlines()[first-1:last]
    for line in journal:
        msg=line.split('\t',4)[-1];dt,_,e=msg.partition('   ')
        if m:=au.MARGIN.fullmatch(e):margins.add(int(m[1]))
        elif m:=SKIP.fullmatch(e):skips.add((au._ts(dt),au.side(m[1])))
    keys=defaultdict(lambda:defaultdict(set));seeds=defaultdict(list)
    for o in orders:
        k=branch(o);p=o['px']
        if k[1:]==(300,1000):continue
        keys[k,p][o['t']].add('placed')
        if o['id'] in margins:seeds[k,p].append(o['done'])
    return evaluate(tape,keys,seeds,skips)


def run():
    r=archive(*RUNS['long_OHLC']);start,end=(au._ts(d+' 00:00:00') for d in ('2026.11.03','2026.12.06'));bars=[b for b in rate_rows(au.PINNED) if start<=b[0]<end and b[-1]];out={}
    for label,port,a,b in au.PERIODS:
        first,last=(au._ts(d+' 00:00:00') for d in (a,b));tape=au.tape([row for row in bars if first<=row[0]<last],'bull_low_first');keys=defaultdict(lambda:defaultdict(set));seeds=defaultdict(list)
        for t,k,p,tag in r['events'][label]:
            if k[1:]==(300,1000):continue
            keys[k,p][t].add(tag)
            if tag=='refused_volume':seeds[k,p].append(t)
        out[label]=dict(volume=evaluate(tape,keys,seeds,set()),after_local_withdrawal=local(label,port,a,b,tape))
    return dict(periods=out,protocol_sha256=digest(HERE/'PASSAGES_DOUBLE_HORLOGE.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_pivot_clock_test.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for k,v in res['periods'].items():
        for case,s in v.items():print(k,case,s['scores'].get('cross_or_M5'),s['unmatched_new_with_same_side_skip'])
