"""Hold the actual 963-compatible entry fixed and falsify its stop/exit rules on archived deals."""
import argparse
from bisect import bisect_left
from collections import Counter
from itertools import islice
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .market_pivot import Signal, simulate
from .passage_twins import RUNS, archive
from .passages import stamp
from .pivot_coefficients import project, UNIT
from .run import save


def loss_time(t, mode):
    if mode=='elapsed':return t+60
    if mode=='next_open':return (t//60+1)*60
    if mode=='second_open':return (t//60+2)*60
    raise ValueError(f'bad clock {mode}')


def extract(rows,first,last):
    positions={};pending=None
    for src,msg in rows:
        when,_,e=msg.partition('   ')
        if not first<=when[:10]<last:continue
        if src=='Trade' and (m:=au.MKT.fullmatch(e)):
            # Only original submissions, no close requests and no volume refusals.
            sl,tp=m.groups()[2:4]
            pending=('entry',au.side(m[1]),au.cents(sl),bool(tp))
        elif src=='Trade' and (m:=au.STOP.fullmatch(e)):
            pending=('stop_entry',int(m[1]))
        elif src=='Trade' and (m:=au.TRIGGER.fullmatch(e)):
            pending=('exit',int(m[2]),'sl' if m[1]=='stop loss' else 'tp')
        elif src=='Trade' and (m:=au.CLOSE.fullmatch(e)):
            pending=('exit',int(m[3]),'market')
        elif src=='Trade' and (m:=au.MOD.fullmatch(e)) and (k:=int(m[1])) in positions:
            positions[k]['edits'].append((au._ts(when),au.cents(m[5])))
        elif src=='Trades' and (m:=au.FILL.fullmatch(e)):
            if pending is None:raise ValueError(f'unpaired deal {when}')
            if pending[0]=='entry' and not pending[3] and pending[2]:
                k=int(m[5]);s=au.side(m[2]);assert s==pending[1] and k not in positions
                positions[k]=dict(t=au._ts(when),side=s,fill=au.cents(m[4]),sl=pending[2],edits=[],exit=None)
            elif pending[0]=='exit' and pending[1] in positions:
                q=positions[pending[1]];assert q['exit'] is None and au.side(m[2])==-q['side']
                q['exit']=(au._ts(when),au.cents(m[4]),pending[2])
            pending=None
    if pending is not None:raise ValueError('unpaired request at audit cutoff')
    return positions


def target_distance(p,s,mode):
    if mode=='cash':return 1360
    off=475000 if s==1 else 610000
    mid=(p*UNIT)//(UNIT-s*off)
    alternatives=[z for z in range(mid-1,mid+3) if project(z,s,off)==p]
    if len(alternatives)!=1:return None
    return (alternatives[0]*2845+500000)//1000000


def model(signal,ticks,distance,clock,lock,*,profit_lock=None):
    edits=[];t,s,fill,sl=signal.time,signal.side,signal.fill,signal.stop
    gate=loss_time(t,clock)
    rel_gain={'relative':(fill*1250+999999)//1000000,'cash_500':500,'cash_530':530}.get(profit_lock)
    for at,bid,ask in ticks:
        q=bid if s==1 else ask;gain=s*(q-fill)
        if at>t and s*(q-sl)<=0:return (at,sl,'sl'),edits
        if at==gate and s*((cand:=fill-s*1505)-sl)>0 and s*(q-cand)>0:
            sl=cand;edits.append((at,sl))
        if at>t and at%60==0:
            lock_gap=(fill*335+500000)//1000000 if rel_gain is not None and gain>=rel_gain else 135 if lock and gain>=500 else None
            if lock_gap is not None and s*((cand:=fill+s*lock_gap)-sl)>0 and s*(q-cand)>0:
                sl=cand;edits.append((at,sl))
        if s*(q-signal.projected)>=distance or (at==gate and gain<0):return (at,q,'market'),edits
    return None,edits


def run_models(positions,times,ticks,models):
    out={}
    for name,clock,target,lock,profit_lock in models:
        q=Counter();diff=[]
        for i,p in sorted(positions.items()):
            if p['exit'] is None:q['censored_native_exit']+=1;continue
            t,s,fill,sl=(p[k] for k in ('t','side','fill','sl')); n=bisect_left(times,t)
            assert times[n]==t and ticks[n][2 if s==1 else 1]==fill
            x=Signal(t,s,fill,sl,sl+s*1500,0,0)
            distance=target_distance(x.projected,s,target)
            if distance is None:q['ambiguous_target']+=1;continue
            tape=ticks[n:bisect_left(times,t+3600)];pred,ed=model(x,tape,distance,clock,lock,profit_lock=profit_lock)
            if target=='cash' and clock=='elapsed' and not lock and profit_lock is None:assert (pred,ed)==simulate(x,tape)
            q['positions']+=1;q['exit_exact']+=pred==p['exit'];q['edits_match']+=(Counter(ed)&Counter(p['edits'])).total();q['edits_proposed']+=len(ed);q['edits_native']+=len(p['edits'])
            if pred!=p['exit'] or ed!=p['edits']:diff.append(dict(id=i,fill=stamp(t),prediction=pred,observed=p['exit'],proposed_edits=ed,native_edits=p['edits'],distance=distance))
        out[name]=dict(counts=q,differences=diff)
    return out


def study():
    raw=archive(*RUNS['long_OHLC']); lo,hi=raw['bounds'];p=au.DEFAULT_MT5/'Tester/Agent-127.0.0.1-3001/logs/20261206.log'
    with p.open(encoding='utf-16') as f:positions=extract((tuple(line.rstrip().split('\t',4)[-2:]) for line in islice(f,lo-1,hi)),'2026.09.07','2026.11.01')
    a,b=[au._ts(d+' 00:00:00') for d in ('2026.09.07','2026.12.05')]
    bars=[r for r in rate_rows(au.PINNED) if a<=r[0]<b and r[-1]];times,ticks=au.tape(bars,'bull_low_first')
    old=[(f'{c}/{d}/{"lock" if l else "without_lock"}',c,d,l,None) for c in ('elapsed','next_open','second_open') for d in ('cash','pct') for l in (False,True)]
    new=[(f'next_open/cash/{m}','next_open','cash',False,m) for m in ('relative','cash_500','cash_530')]
    out=run_models(positions,times,ticks,old+new)
    from .passage_source import read_period
    sizes={};local={}
    for label,port,first,last in au.PERIODS:
        _,pos,_,_=read_period(au.DEFAULT_MT5,port,first,last)
        from decimal import Decimal as D, ROUND_HALF_UP
        sizes[label]=Counter()
        for q in pos.values():
            magic=q['magic']
            if magic not in (962,963):continue
            bal=D('10000')+sum(x['profit']+x['swap'] for x in pos.values() if x['xt']<q['t'])
            guess=(bal*D('.0000116' if magic==962 else '.0000058')).quantize(D('.01'),rounding=ROUND_HALF_UP)
            sizes[label][f'n{magic}']+=1;sizes[label][f'match{magic}']+=guess==q['vol']
        ps={i:dict(t=r['t'],side=r['s'],fill=r['px'],sl=r['sl'],edits=r['edits'],exit=(r['xt'],r['xp'],r['why'])) for i,r in pos.items() if r['magic']==963}
        local[label]=run_models(ps,times,ticks,new)
    return dict(positions=positions,models=out,local_models=local,lot_size_using_native_balance=sizes,
                sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'SORTIES_963_TRANSFER_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study();save(HERE/'results_market_pivot_profit_lock.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    print('positions:',[(k,stamp(x['t']),stamp(x['exit'][0]) if x['exit'] else None) for k,x in r['positions'].items()]);print({k:v['counts'] for k,v in r['models'].items()});print('local',r['local_models'],r['lot_size_using_native_balance'])
