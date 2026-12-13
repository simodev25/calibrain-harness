"""Separate 962's priced intentions from conditional native admission on the same tick."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal as D, ROUND_HALF_UP
import json
from pathlib import Path

from . import short_audit as au
from .day_breakout import BreakoutRule, candidates, long_requests
from .levels import HERE, digest, rate_rows
from .margin_sweep_clock import State, journal
from .margin_sweep_tape import marked_free
from .market_transfer import FOMC, NFP, calendar_filter
from .passage_source import read_period
from .passages import stamp
from .run import save


def room(state,tick,side,volume=None):
    _,bid,ask=tick
    lot=(state.balance*D('.0000116')).quantize(D('.01'),rounding=ROUND_HALF_UP) if volume is None else volume
    needed=D(ask if side==1 else bid)*lot/20
    reserve=Counter()
    for o in state.book.values(): reserve[o.side]+=o.reserve
    side_name='buy' if side==1 else 'sell';opp='sell' if side==1 else 'buy'
    return marked_free(state,tick)-max(reserve[side_name]+needed,reserve[opp])


def server_prefix(state, events, stop_fills, bracket_closes):
    count=0
    for event in events:
        k=event.args[0] if event.args else None
        if ((event.kind in ('end','open','bracket') and k in stop_fills)
                or (event.kind=='close' and k in bracket_closes)):
            state.apply(event);count+=1
        else:break
    return count


def intervals(ticks, observed, basis):
    rows=[];day=None;prev=None;seen=None;hi=lo=None
    for t,bid,ask in ticks:
        if t//86400!=day:
            if day is not None:prev=(hi,lo)
            day=t//86400;hi=lo=bid;seen={1:None,-1:None}
        if prev is not None:
            for s,q,anchor in ((1,ask if basis=='execution' else bid,prev[0]),
                               (-1,bid if basis=='execution' else ask,prev[1])):
                gap=s*(anchor-q);past=seen[s]
                if (t,s) in observed:rows.append((t,s,gap,None if past is None else past-1))
                seen[s]=gap if past is None else min(gap,past)
        hi=max(hi,bid);lo=min(lo,bid)
    return rows


def analyze(context,tape,quote_index,archive,earliest):
    label,port,first,last=context;start,end=[au._ts(d+' 00:00:00') for d in (first,last)]
    orders,pos,_,_=read_period(au.DEFAULT_MT5,port,first,last)
    observed={(q['t'],q['s']) for q in pos.values() if q['magic']==962}
    union=observed|{(x['t'],x['s']) for x in archive if start<=x['t']<end}
    groups,_,_,initial,final,_,_,_=journal(label,port,first,last,au.DEFAULT_MT5)
    choices=calendar_filter(candidates(tape,start,end,BreakoutRule(buy_quote='ask',sell_quote='bid')),(*FOMC,*NFP))
    # Do not give the gate an intention missing from the frozen model. Assert coverage.
    assert union<=choices
    extra_candidates=choices-union;stage=State(initial);states=[];tot=Counter()
    filled={}
    for o in orders:
        if o['state']=='filled':filled.setdefault(o['done'],set()).add(o['id'])
    server_exits={}
    for k,q in pos.items():
        if q['why'] in ('sl','tp'):server_exits.setdefault(q['xt'],set()).add(k)
    by_time=defaultdict(set)
    for t,s in choices:by_time[t].add(s)
    for t in sorted(set(by_time)|set(groups)):
        events=groups.get(t,()); used=0
        if t in by_time:
            tick=quote_index[t]
            before={s:room(stage,tick,s) for s in by_time[t]}
            used=server_prefix(stage,events,filled.get(t,set()),server_exits.get(t,set()))
            for s,cash in sorted(before.items()):
                kind='filled' if (t,s) in observed else 'archive_only' if (t,s) in union else 'silent_model_only'
                after=room(stage,tick,s)
                tot[kind]+=1
                tot[kind+'_before_granted']+=cash>=0;tot[kind+'_after_granted']+=after>=0
                has_unnamed_skip=any(e.kind=='skip_check' and earliest.get((label,e.line))==s for e in events)
                tot[kind+'_unnamed_same_side_skip']+=has_unnamed_skip
                states.append(dict(t=stamp(t),side=s,local=kind,before=str(cash),after=str(after),
                                   simultaneous_server_actions=used,unlabelled_skip_same_side=has_unnamed_skip))
        for event in events[used:]:stage.apply(event)
    assert stage.balance==final and not stage.book and not stage.positions
    return dict(counts=tot,rows=states,silent=len(extra_candidates))


def sides_of_skips():
    from itertools import islice
    from .margin_sweep_clock import SEALED
    from .short_margin import SKIP
    out={}
    for label,port,_,_ in au.PERIODS:
        a,b,_=SEALED[label];f=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log'
        with f.open(encoding='utf-16') as s:
            for i,line in enumerate(islice(s,a-1,b),a):
                fields=line.rstrip().split('\t',4)
                if len(fields)!=5:continue
                _,_,_,_,msg=fields
                if m:=SKIP.fullmatch(msg.partition('   ')[2]):out[label,i]=au.side(m[1])
    return out


def study():
    a,b=map(au._ts,('2026.08.28 00:00:00','2026.12.05 00:00:00'));bars=[r for r in rate_rows(au.PINNED) if a<=r[0]<b and r[-1]]
    tape=au.tape(bars,'bull_low_first')[1];index={t:(t,b,a) for t,b,a in tape}
    raw=long_requests({t:(b,a) for t,b,a in tape},'2026.09.07','2026.12.05')['requests']
    ordinals=sides_of_skips()
    out={};true={(q['t'],q['s']) for q in raw}
    for p in au.PERIODS:
        out[p[0]]=analyze(p,tape,index,raw,ordinals)
        _,pos,_,_=read_period(au.DEFAULT_MT5,*p[1:]);true|={(q['t'],q['s']) for q in pos.values() if q['magic']==962}
    bounds={}
    for basis in ('execution','liquidation'):
        rows=intervals(tape,true,basis);assert len(rows)==len(true)
        value=[]
        for s in (1,-1):
            here=[r for r in rows if r[1]==s];lo=max(here,key=lambda r:r[2]);hi=min((r for r in here if r[3] is not None),key=lambda r:r[3]);value.append(dict(
               side=s,lower=lo[2],upper=hi[3],lower_witness=stamp(lo[0]),upper_witness=stamp(hi[0]),n=len(here)))
        bounds[basis]=value
    return dict(periods=out,compatible_thresholds=bounds, sources=dict(code=digest(Path(__file__)),
        protocol=digest(HERE/'ADMISSION_962_PROTOCOLE.md'),history=digest(au.PINNED)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');a=p.parse_args();r=study()
    save(HERE/'results_market_gate.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),a.verify)
    print({k:v['counts'] for k,v in r['periods'].items()});print(r['compatible_thresholds'])
