"""Autonomous ablation of the shared margin withdrawal, no broker interaction."""
import argparse
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import islice
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passage_source import read_period
from .passages import branch
from .run import save
from .short_clone import market_candidates, update
from .timing import score


def replay(market,params,*,sweep=True):
    pending={};positions={};cash=D(10000); placed=Counter();filled=Counter();drops=Counter();net=Counter();stats=Counter()
    gain=loss=D(0);seq=0;previous=None

    def close(key,px):
        nonlocal cash,gain,loss
        p=positions.pop(key);v=(D(p['s']*(px-p['px']))*p['vol']).quantize(D('.01'),rounding=ROUND_HALF_UP)
        cash+=v;net[key[0]]+=v;gain+=max(0,v);loss+=min(0,v)

    def available(bid,ask):
        return cash+sum((D(p['s']*((bid if p['s']==1 else ask)-p['px']))-D(p['px'])/20)*p['vol'] for p in positions.values())

    def withdraw(t,bid,ask):
        budget=available(bid,ask)*D('.95')
        for s in (1,-1):
            queue=sorted((k for k,p in pending.items() if p['s']==s),key=lambda k:(pending[k]['px'],pending[k]['sequence']),reverse=True)
            total=sum(pending[k]['reserve'] for k in queue)
            for k in queue:
                if total<=budget:break
                p=pending.pop(k);total-=p['reserve'];px=p['px'];drops[t,s,s*(px-p['sl']),s*(p['tp']-px),px]+=1

    for t,bid,ask,proposals in market:
        if previous is not None and t<=previous[0]:raise ValueError('Not a strictly increasing tape')
        if sweep and previous is not None and pending:
            before, pb,pa=previous
            # Preserve the quoted dates on BOTH sides of a gap, but skip missing dates.
            begin=(before//15+1)*15
            midnight=t//86400*86400
            intervals=(range(begin,t+1,15),) if before//86400==t//86400 else (
                range(begin,(before//86400+1)*86400,15),range(midnight,t+1,15))
            for chunk in intervals:
                for dt in chunk:
                    if not pending:break
                    withdraw(dt,pb,pa)
        for k,p in list(positions.items()):
            if x:=update(p,t,bid,ask,params):close(k,x[0])
        for k,p in list(pending.items()):
            s=p['s'];px=p['px']
            if s*((ask if s==1 else bid)-px)<0:continue
            del pending[k]
            assert k not in positions
            p.update(fill=t,peak=s*px);positions[k]=p;filled[t,s,px]+=1
            update(p,t,bid,ask,params)
        for m,s,px,sl,tp in proposals:
            k=m,s
            if k in positions or (k in pending and s*(px-pending[k]['px'])>=0):continue
            vol=(cash*D('.0000116')).quantize(D('.01'),rounding=ROUND_HALF_UP)
            if vol<=0:continue
            reserve=Counter()
            for j,p in pending.items():
                if j!=k:reserve[p['s']]+=p['reserve']
            post=max(reserve[s]+D(ask if s==1 else bid)*vol/20,reserve[-s])
            if post>available(bid,ask):stats['margin_block']+=1;continue
            if k in pending:stats['replaced']+=1
            seq+=1
            pending[k]=dict(magic=m,s=s,px=px,sl=px-s*sl,tp=px+s*tp,vol=vol,sequence=seq,reserve=D(px)*vol/20)
            placed[t//60,s,sl,tp,px]+=1
        previous=t,bid,ask
    if previous is None:raise ValueError('No simulation quotes')
    stats['pending_at_end']=len(pending);stats['liquidated_at_end']=len(positions)
    _,bid,ask=previous
    for k,p in list(positions.items()):close(k,bid if p['s']==1 else ask)
    assert placed.total()==filled.total()+len(pending)+stats['replaced']+drops.total()
    assert cash-10000==sum(net.values())
    totals=dict(stats,pnl=cash-10000,pf=float(gain/-loss) if loss else None,by_magic=dict(net))
    return placed,filled,drops,totals


def study():
    control_path=HERE/'results_short_clone.json';control=json.loads(control_path.read_text());audit=json.loads((HERE/'results_short_audit.json').read_text());params_doc=json.loads((HERE/'results_short_phases.json').read_text());params=tuple({int(k):v for k,v in params_doc[n].items()} for n in ('learned_gaps','learned_ppm'))
    warm,end=(au._ts(x) for x in ('2026.10.01 00:00:00','2026.12.06 00:00:00'));bars=[r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]];out={}
    for label,port,first,last in au.PERIODS:
        a,b=(au._ts(x+' 00:00:00') for x in (first,last));tape=list(market_candidates(bars,a,b,control['rules'],audit['periods']['nov']['path']))
        before=replay(tape,params,sweep=False);after=replay(tape,params,sweep=True)
        orders,pos,_,meta=read_period(au.DEFAULT_MT5,port,first,last)
        path=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log'
        ids=set()
        with path.open(encoding='utf-16') as stream:
            l,r=meta['bounds']
            for line in islice(stream,l-1,r):
                msg=line.rstrip().split('\t',4)[-1].partition('   ')[2]
                if m:=au.MARGIN.fullmatch(msg):ids.add(int(m[1]))
        assert len(ids)==meta['margin_removals']
        truth=Counter((o['t']//60,*branch(o),o['px']) for o in orders)
        fills=Counter((q['t'],q['s'],q['px']) for q in pos.values() if q['family']=='stop')
        drops=Counter((o['done'],*branch(o),o['px']) for o in orders if o['id'] in ids)
        out[label]={}
        for n,(pl,fl,dr,metrics) in [('without_sweep',before),('with_sweep',after)]:
            out[label][n]=dict(metrics,placement=score(pl,truth),fills=score(fl,fills),margin_withdrawals=score(dr,drops))
        expected=control['periods'][label]['arms']['margin']; actual=out[label]['without_sweep']
        assert (expected['placement'],expected['fills'],D(expected['pnl']),expected['margin_block'])==(actual['placement'],actual['fills'],actual['pnl'],actual['margin_block'])
    return dict(periods=out,sources=dict(baseline=digest(control_path),protocol=digest(HERE/'ASSEMBLAGE_MARGE_PROTOCOLE.md'),history=digest(au.PINNED),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');a=p.parse_args();r=study()
    save(HERE/'results_sweep_assembly_final.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False,default=str)+'\n').encode(),a.verify)
    for label,v in r['periods'].items():
        print(label,{n:{q:(arm[q]['matched'],arm[q]['predicted'],arm[q]['native']) for q in ('placement','fills','margin_withdrawals')} for n,arm in v.items()})
