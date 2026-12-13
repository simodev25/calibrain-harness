"""Counterfactual admission of observed requests with a causal, native-history book."""
import argparse
from bisect import bisect_right
from collections import Counter,defaultdict
from decimal import Decimal as D
import json
from pathlib import Path
import re

from . import short_audit as au
from .levels import HERE,digest
from .run import save

SKIP=re.compile(r'Skip ORDER_TYPE_(BUY|SELL) ([\d.]+) GOLD.pro - not enough free margin \(need ([\d.]+), own pending buy ([\d.]+), sell ([\d.]+), free margin ([-\d.]+)\)')


def study():
    audit=json.loads((HERE/'results_short_audit.json').read_text());last=au._ts('2026.12.06 00:00:00');start=au._ts('2026.11.03 00:00:00');bars=[b for b in au.rate_rows(au.PINNED) if start<=b[0]<last and b[-1]]
    times,ticks=au.tape(bars,audit['periods']['nov']['path']);out={}
    for label,port,first,end in au.PERIODS:
        orders,pos,_,meta=au.read_period(au.DEFAULT_MT5,port,first,end);it=iter(orders); book={}; active={};bal=D(10000);pending_close=None;counts=defaultdict(Counter);checks=Counter();examples=[]
        a,b=meta['bounds'];journal=(au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log').read_text(encoding='utf-16').splitlines()[a-1:b]
        for line in journal:
            src,msg=line.split('\t',4)[-2:]; time,sep,e=msg.partition('   ')
            if not sep or not time.startswith('2026.'):continue
            t=au._ts(time); add=au.PLACEMENT.fullmatch(e);skip=SKIP.fullmatch(e)
            if add or skip:
                _,bid,ask=ticks[bisect_right(times,t)-1];s=au.side((add or skip)[1]);v=D((add or skip)[2]); q=ask if s==1 else bid
                # cents of underlying * ounces/lot / 100 => value in USD per lot
                reserve={d:sum(D(o['px'])*o['vol']/20 for o in book.values() if o['s']==d) for d in (-1,1)}
                required=D(q)*v/20;oldmargin=sum(D(x['px'])*x['vol']/20 for x in active.values());floating=sum(D(x['s']*((bid if x['s']==1 else ask)-x['px']))*x['vol'] for x in active.values());free=bal+floating-oldmargin
                if skip:
                    checks['n']+=1
                    for name,est,actual in [('required',required,skip[3]),('buy',reserve[1],skip[4]),('sell',reserve[-1],skip[5]),('free',free,skip[6])]:
                        checks[name+'_within_10c']+=abs(est-D(actual))<=D('.10')
                for name,r in [('same',reserve[s]+required),('max',max(reserve[s]+required,reserve[-s])),('sum',sum(reserve.values())+required)]:
                    for pct in (95,100):
                        allow=r<=free*pct/100; counts[f'{name}_{pct}'][('accept_' if add else 'skip_')+('allow' if allow else 'veto')]+=1
                        if name=='max' and pct==100 and bool(add)!=allow and len(examples)<5: examples.append(dict(t=time,observed='accept' if add else 'skip',budget=str(free),required=str(r)))
                if add:
                    o=next(it);assert o['t']==t and o['s']==s and o['px']==au.cents(add[3]);book[o['id']]=o
            elif m:=au.REMOVAL.fullmatch(e): del book[int(m[2])]
            elif m:=au.STOP.fullmatch(e): del book[int(m[1])]
            elif m:=au.TRIGGER.fullmatch(e):pending_close=int(m[2])
            elif m:=au.CLOSE.fullmatch(e):pending_close=int(m[3])
            elif m:=au.FILL.fullmatch(e):
                if pending_close is None:
                    k=int(m[5]);active[k]=pos[k]
                else:
                    x=active.pop(pending_close);bal+=x['profit']+x['swap'];pending_close=None
        assert not book and not active and next(it,None) is None and bal==D(10000)+D(meta['tester']['net'])
        out[label]=dict(matrices=dict(counts),cross_checks=checks,examples=examples)
    return dict(periods=out,protocol_sha256=digest(HERE/'MICRO_MARGIN.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study();save(HERE/'results_short_margin.json',(json.dumps(r,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for name,v in r['periods'].items():print(name,v['matrices'],v['cross_checks'])
