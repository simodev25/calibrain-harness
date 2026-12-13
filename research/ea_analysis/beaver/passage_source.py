"""Recover the originally scored passes from their sealed journal, even if a new tester run reuses the CSV name."""
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import islice
import json

from . import short_audit as au
from ..beaver_reference import _rows, _number


def read_period(mt5,port,start,end):
    label,= [name for name,p,s,e in au.PERIODS if (p,s,e)==(port,start,end)]
    ref=json.loads((au.HERE/'results_short_audit.json').read_text())['periods'][label]
    meta=ref['meta'];lo,hi=meta['bounds'];pos={};places=[];ends={};quotes=set();margin=set();pending=None;stats=None
    oracle={r['id']:r for r in json.loads((au.HERE/'results_short_phases.json').read_text())['results'][label]['staged']['tickets']}
    with (mt5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log').open(encoding='utf-16') as f:lines=list(islice(f,lo-1,hi))
    assert f'from {start} 00:00 to {end} 00:00 started with inputs:' in lines[0] and 'thread finished' in lines[-1]
    for line in lines:
        src,msg=line.rstrip().split('\t',4)[-2:]; time,sep,e=msg.partition('   ')
        if not sep or not time.startswith('2026.'):continue
        t=au._ts(time)
        if m:=au.PLACEMENT.fullmatch(e):
            s,v,p,sl,tp,b,a=m.groups();places.append(dict(t=t,s=au.side(s),px=au.cents(p),sl=au.cents(sl),tp=au.cents(tp),vol=D(v)));quotes.add((t,au.cents(b),au.cents(a)))
        elif m:=au.STOP.fullmatch(e):
            k,s,v,p=m.groups();k=int(k);assert k not in ends;ends[k]=('filled',t,au.side(s),D(v),au.cents(p));pending=('stop',k)
        elif m:=au.REMOVAL.fullmatch(e):
            state,k,s,v,p=m.groups();k=int(k);assert k not in ends;ends[k]=(state,t,au.side(s),D(v),au.cents(p))
        elif m:=au.MKT.fullmatch(e):
            s,v,sl,tp,b,a=m.groups();pending=('market',au.cents(sl),au.cents(tp or '0'));quotes.add((t,au.cents(b),au.cents(a)))
        elif m:=au.MOD.fullmatch(e):pos[int(m[1])]['edits'].append((t,au.cents(m[5])))
        elif m:=au.TRIGGER.fullmatch(e):pending=('exit',int(m[2]),'sl' if m[1]=='stop loss' else 'tp')
        elif m:=au.CLOSE.fullmatch(e):pending=('exit',int(m[3]),'market');quotes.add((t,au.cents(m[4]),au.cents(m[5])))
        elif m:=au.FILL.fullmatch(e):
            _,s,v,p,k=m.groups();k=int(k);s=au.side(s);p=au.cents(p);v=D(v);kind,*args=pending;pending=None
            if kind=='exit':
                pid,why=args;q=pos[pid];assert s==-q['s'] and q['vol']==v and 'xt' not in q
                q.update(xt=t,xp=p,why=why,out_order=k,profit=(v*q['s']*(p-q['px'])).quantize(D('.01'),rounding=ROUND_HALF_UP))
            else:
                assert k not in pos;pos[k]=dict(t=t,s=s,px=p,vol=v,family=kind,edits=[],magic=oracle[k]['magic'])
                if kind=='stop':assert args==[k]
                else:pos[k]['sl'],pos[k]['tp']=args
        elif m:=au.MARGIN.fullmatch(e):margin.add(int(m[1]))
        elif e.startswith('GBSTATS '):stats=dict(x.split('=') for x in e[8:].split())
    assert pending is None and stats==meta['tester'] and len(margin)==meta['margin_removals'] and len(pos)==len(oracle)==ref['positions']
    for k,o in zip(sorted(ends),places,strict=True):
        state,t,s,v,p=ends[k];assert (s,v,p)==(o['s'],o['vol'],o['px']) and o['t']<=t
        o.update(id=k,state=state,done=t)
        if state=='filled':pos[k].update(sl=o['sl'],tp=o['tp'])
    assert len(places)==ref['placements'] and Counter(o['state'] for o in places)==meta['states']
    if label=='nov':
        deals={int(r[7]):r for r in _rows(mt5/'gb_month_2026_11.htm') if len(r)==13 and r[4] in ('in','out')}
        for k,q in pos.items():
            r=deals[k];x=deals[q['out_order']];assert au._ts(r[0])==q['t'] and au.cents(r[6])==q['px'] and au._ts(x[0])==q['xt'] and _number(x[10])==q['profit']
            q['swap']=_number(r[9])+_number(x[9]);q['fee']=_number(r[8])+_number(x[8]);q['net']=q['profit']+q['swap']+q['fee']
    else:
        # December evidence: independently saved aggregate and individual gross. No
        # swaps in the December CSV (fee != swap); use CSV only under its original hash.
        import csv
        path=mt5/f'Tester/Agent-127.0.0.1-{port}/MQL5/Files/Bober_GOLD.pro_Mode38_r01_Trades.csv'
        if au.digest(path)!=meta['csv_sha256']:raise ValueError('December CSV changed; supply an archived original')
        with path.open() as f:
            for r in csv.DictReader(f,delimiter=';'):
                q=pos[int(r['PosID'])];q.update(swap=D(r['Swap']),fee=D(r['Commission']),net=D(r['NetProfit']));assert q['net']==q['profit']+q['fee']+q['swap']
    assert all([q['xt'],q['xp'],q['why']]==oracle[k]['actual'] and q['profit']==D(oracle[k]['actual_price_pnl']) for k,q in pos.items())
    assert sum(q['profit']+q['swap'] for q in pos.values())==D(stats['net'])
    return places,pos,quotes,meta
