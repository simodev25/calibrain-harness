"""Test first approach to the previous broker day's extreme for the 4/51 market branch."""
import argparse
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from itertools import islice
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .market_branches import FAILED, raw_kind
from .passage_source import read_period
from .passage_twins import RUNS, archive
from .passages import Ledger, stamp
from .run import save
from .short_margin import SKIP
from .timing import score


@dataclass(frozen=True)
class BreakoutRule:
    offset: int = 100
    latch: str = 'side'
    friday: str = 'none'
    buy_quote: str = 'bid'
    sell_quote: str = 'ask'
    intraday_record: bool = False
    jump: bool = False


def candidates(ticks, start, end, rule):
    out = Counter(); day = prior = last = None
    for t,bid,ask in ticks:
        if t>=end:break
        d=t//86400
        if last is not None and t<=last[0]:raise ValueError('nonchronological quote')
        if d!=day:
            if day is not None:prior=(hi,lo)
            day=d; hi=lo=bid; used=set()
            dt=datetime.fromtimestamp(d*86400,timezone.utc)
            closed=dt.weekday()==4 and (rule.friday=='all' or (rule.friday=='first' and dt.day<=7))
        before=hi,lo
        if prior is not None and not closed:
            for s,column,ext,record in ((1,2 if rule.buy_quote=='ask' else 1,prior[0],before[0]),
                                         (-1,2 if rule.sell_quote=='ask' else 1,prior[1],before[1])):
                q=ask if column==2 else bid
                slot=s if rule.latch=='side' else 0
                if rule.latch!='none' and slot in used:continue
                if s*(q-ext)<-rule.offset:continue
                if rule.intraday_record and s*(q-record)<=0:continue
                if rule.jump and (last is None or t-last[0]>60 or s*(q-last[column])<150):continue
                if start<=t:out[t,s]+=1
                used.add(slot)
        hi=max(hi,bid);lo=min(lo,bid);last=(t,bid,ask)
    return out


def rules():
    base=BreakoutRule()
    return {'session_side':base,'first_friday':replace(base,friday='first'), 'all_fridays':replace(base,friday='all'),
            'one_per_day':replace(base,latch='day'),'no_latch':replace(base,latch='none'),
            'offset0':replace(base,offset=0),'offset75':replace(base,offset=75),'offset125':replace(base,offset=125),
            'sell_bid':replace(base,sell_quote='bid'),'record':replace(base,intraday_record=True),
            'execution_quotes':replace(base,buy_quote='ask',sell_quote='bid'),
            'execution_quotes_first_friday':replace(base,buy_quote='ask',sell_quote='bid',friday='first'),
            'jump':replace(base,jump=True),'record_and_jump':replace(base,intraday_record=True,jump=True)}


def long_requests(index, first, stop, *, include_no_tp=False):
    r=archive(*RUNS['long_OHLC']); port=RUNS['long_OHLC'][0]; lo,hi=r['bounds']
    src=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261206.log'
    found=[];missing=[];quotes=Counter(); non962=Counter()
    with src.open(encoding='utf-16') as f:
        for line in islice(f,lo-1,hi):
            parts=line.rstrip().split('\t',4)
            if len(parts)!=5:continue
            source,msg=parts[-2:];when,_,event=msg.partition('   ')
            if not first<=when[:10]<stop:continue
            accepted=au.MKT.fullmatch(event) if source=='Trade' else None
            rejected=FAILED.fullmatch(event) if source=='Trades' else None
            if not (accepted or rejected):continue
            t=au._ts(when);m=accepted or rejected;s=au.side(m[1]);sl,tp=accepted.groups()[2:4] if accepted else rejected.groups()[1:3]
            sl,tp=au.cents(sl),au.cents(tp or '0')
            if t not in index:
                missing.append((when,s,sl,tp,'accepted' if accepted else 'refused_volume'));continue
            bid,ask=index[t]
            if accepted:
                quotes['printed_market_requests']+=1
                quotes['matching_quote']+=(bid,ask)==tuple(map(au.cents,accepted.groups()[4:6]))
                # Classify using the printed quotes; a mismatch must be visible, not silently erase a label.
                bid,ask=map(au.cents,accepted.groups()[4:6])
            kind=raw_kind(s,bid,ask,sl,tp)
            if kind!='4/51':
                non962[kind]+=1
                if not (include_no_tp and kind=='no_tp' and sl):continue
            row=dict(t=t,s=s,sl=sl,tp=tp,result='accepted' if accepted else 'refused_volume')
            if include_no_tp:row['kind']=kind
            found.append(row)
    return dict(requests=found,quote_check=quotes,missing_synthetic_tick=missing,other_signatures=non962)


def local_context(index,meta,orders,positions,target,proposal,port):
    book=Ledger(orders,positions); tagged=Counter(); traces=[]
    f=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log';a,b=meta['bounds']
    with f.open(encoding='utf-16') as stream:
        for line in islice(stream,a-1,b):
            dt,_,e=line.rstrip().split('\t',4)[-1].partition('   ')
            if m:=SKIP.fullmatch(e):tagged[au._ts(dt),au.side(m[1])]+=1
    for t,s in sorted(proposal.keys()-target.keys()):
        book.advance(t);bid,ask=index[t];state=book.snapshot(t,bid,ask,(s,400,5100))
        checks=[dict(t=t,s=s,magic=q['magic'],price=q['px']) for q in positions.values() if q['t']==t]
        traces.append(dict(time=stamp(t),side=s,state_before=state,other_entries_same_second=checks,unpriced_skips=tagged[t,s]))
    return traces


def audit(ticks, start, end, truth):
    return {k:dict(score=score(pred,truth),extra=sorted([stamp(t),s] for t,s in pred-truth),
                   missed=sorted([stamp(t),s] for t,s in truth-pred))
            for k,r in rules().items() for pred in (candidates(ticks,start,end,r),)}


def study():
    warm,end=map(au._ts,('2026.08.28 00:00:00','2026.12.05 00:00:00'))
    bars=[row for row in rate_rows(au.PINNED) if warm<=row[0]<end and row[-1]]
    ticks=au.tape(bars,'bull_low_first')[1];index={t:(b,a) for t,b,a in ticks}
    raw=long_requests(index,'2026.09.07','2026.12.05');r={}
    for label,port,first,last in [*au.PERIODS, ('control',None,'2026.09.07','2026.11.01')]:
        a,b=[au._ts(x+' 00:00:00') for x in (first,last)]
        explicit=Counter({(v['t'],v['s']):1 for v in raw['requests'] if a<=v['t']<b})
        if port is None:
            r[label]=dict(long_priced=audit(ticks,a,b,explicit));continue
        orders,positions,_,meta=read_period(au.DEFAULT_MT5,port,first,last)
        local=Counter((q['t'],q['s']) for q in positions.values() if q['magic']==962)
        truth=local|explicit;base=candidates(ticks,a,b,BreakoutRule())
        r[label]=dict(long_priced=audit(ticks,a,b,explicit),union=audit(ticks,a,b,truth),local_executed=audit(ticks,a,b,local),
                      local_context_for_unfilled=local_context(index,meta,orders,positions,local,base,port),
                      context_for_unobserved_both=local_context(index,meta,orders,positions,truth,base,port))
    return dict(periods=r,archive=raw,sources=dict(protocol=digest(HERE/'SEUIL_962_PROTOCOLE.md'),
                quote_protocol=digest(HERE/'SEUIL_962_COTES.md'),history=digest(au.PINNED),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study()
    save(HERE/'results_day_breakout_quotes.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    print('quotes',r['archive']['quote_check'],'missing',r['archive']['missing_synthetic_tick'])
    for label,v in r['periods'].items():
        x=v.get('union',v['long_priced']); print(label,{n:(k['score']['matched'],k['score']['predicted'],k['score']['native']) for n,k in x.items()})
        print('base extra',x['session_side']['extra'],'base misses',x['session_side']['missed'])
