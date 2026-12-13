"""Stop-entry-only autonomous assembly. Oracle labels enter only after the replay."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict, deque
from decimal import Decimal as D, ROUND_HALF_UP
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as au
from .levels import Bars,HERE,digest,rate_rows
from .run import save
from .scales import scaled_price
from .timing import score


def update(p,t,bid,ask,params):
    s=p['s'];q=s*(bid if s==1 else ask);entry=p['px'];magic=p['magic'];p['peak']=max(q,p['peak']);gain=p['peak']-s*entry
    if t!=p['fill']:
        if q<=s*p['sl']:return p['sl'],'sl'
        if q>=s*p['tp']:return p['tp'],'tp'
    if magic in (987,988,989) and t==p['fill']:cand=q-300
    elif magic in (987,988,989) and gain>=100:cand=p['peak']-params[0].get(magic,80)
    elif 945<=magic<=953 and gain*1_000_000>=entry*225:
        cand=max(p['peak']-(params[1].get(magic,300)*entry+500_000)//1_000_000,s*entry+(gain+1)//2)
    else:return None
    if cand<q and cand-s*p['sl']>=30:p['sl']=s*cand


def market_candidates(bars,start,end,rules,path):
    frames={tf:Bars(tf*60) for tf in (60,240)}
    for t,_,h,l,*_ in bars:
        for b in frames.values(): b.add(t,h,l)
    for b in frames.values():b.seal()
    @lru_cache(maxsize=16384)
    def pivots(tf,n,s,k):
        f=frames[tf];arr=f.high if s==1 else f.low;ixs=f.pivots[s,k];j=bisect_right(ixs,n-1-k);out=[]
        for ix in reversed(ixs[max(0,j-32):j]):
            if ix<n-96:break
            if s*(arr[ix]-(max if s==1 else min)(arr[ix+1:n]))>=0:out.append(arr[ix])
        return out
    triples=[(987,60,200),(988,60,100),(989,30,100)]; queues={30:deque(maxlen=48),60:deque(maxlen=24)};cur={};prev={};used=set()
    for row in bars:
        t,op,h,l,*_=row
        if t>=end:break
        for tf,d in queues.items():
            k=t//(tf*60)
            if tf not in cur or cur[tf][0]!=k:
                if tf in cur:d.append(cur[tf][1:])
                cur[tf]=(k,h,l)
            else:cur[tf]=(k,max(cur[tf][1],h),min(cur[tf][2],l))
        if t<start:continue
        for tick,bid,ask in au.nodes(row,path):
            proposals=[]
            if tick==t and t%300==0:
                for magic,tf,off in triples:
                    d=queues[tf]
                    if len(d)!=d.maxlen:continue
                    for s in (1,-1):
                        anchor=max(v[0] for v in d) if s==1 else min(v[1] for v in d)
                        if s*(anchor-(ask if s==1 else bid))>=2000:proposals.append((magic,s,anchor-s*off,300,1000))
            n_by_tf={tf:bisect_right(f.times,tick-f.seconds) for tf,f in frames.items()}
            for m,s,sl,tp,tf,k,ppm in rules:
                q=ask if s==1 else bid;z=next((v for v in pivots(tf,n_by_tf[tf],s,k) if s*(v-q)>0),None)
                level=None if z is None else scaled_price(z,q,s,'anchor',ppm);key=(m,s)
                live=level if level is not None and 0<s*(level-q)<=675 else None
                if live is not None and live!=prev.get(key):
                    daykey=(t//86400,key,live)
                    if daykey not in used:proposals.append((m,s,live,sl,tp));used.add(daykey)
                prev[key]=live
            yield tick,bid,ask,sorted(proposals)


def replay(market,params,guard):
    pending={};positions={};cash=D(10000); placements=Counter();trades=Counter();tot=Counter();net_by=Counter();gains=losses=D(0)
    def close(key,px):
        nonlocal cash,gains,losses
        p=positions.pop(key);v=(D(p['s']*(px-p['px']))*p['vol']).quantize(D('.01'),rounding=ROUND_HALF_UP);cash+=v;net_by[key[0]]+=v;gains+=max(0,v);losses+=min(0,v)
    for t,bid,ask,proposals in market:
        for key,p in list(positions.items()):
            if x:=update(p,t,bid,ask,params):close(key,x[0])
        for key,p in list(pending.items()):
            s=p['s'];px=p['px']
            if s*((ask if s==1 else bid)-px)<0:continue
            del pending[key]; assert key not in positions
            p.update(fill=t,peak=s*px);positions[key]=p;trades[t,s,px]+=1;update(p,t,bid,ask,params)
        for m,s,px,sl,tp in proposals:
            key=m,s
            if key in positions or (key in pending and s*(px-pending[key]['px'])>=0):continue
            vol=(cash*D('.0000116')).quantize(D('.01'),rounding=ROUND_HALF_UP)
            if vol<=0:continue
            # Atomic replacement assumption: preserve the old order if the new one cannot be admitted.
            reserve=Counter()
            for k,p in pending.items():
                if k!=key:reserve[p['s']]+=D(p['px'])*p['vol']/20
            free=cash+sum((D(p['s']*((bid if p['s']==1 else ask)-p['px']))-D(p['px'])/20)*p['vol'] for p in positions.values());need=D(ask if s==1 else bid)*vol/20
            if guard and max(reserve[s]+need,reserve[-s])>free:tot['margin_block']+=1;continue
            if key in pending:tot['replaced']+=1
            pending[key]=dict(magic=m,s=s,px=px,sl=px-s*sl,tp=px+s*tp,vol=vol);placements[t//60,s,sl,tp,px]+=1
    tot['pending_at_end']=len(pending);tot['liquidated_at_end']=len(positions)
    for key,p in list(positions.items()):close(key,bid if p['s']==1 else ask)
    assert placements.total()==trades.total()+len(pending)+tot['replaced'] and cash-10000==sum(net_by.values())
    return placements,trades,dict(tot,pnl=cash-10000,pf=float(gains/-losses) if losses else None,by_magic=dict(net_by))


def study():
    P=json.loads((HERE/'results_short_phases.json').read_text());params=tuple({int(k):v for k,v in P[n].items()} for n in ('learned_gaps','learned_ppm'));rules=[]
    # Identify magic from the November ledger, check rather than guessing undocumented parameter names.
    os,pos,_,_=au.read_period(au.DEFAULT_MT5,*au.PERIODS[0][1:]);training=defaultdict(Counter)
    for o in os:
        if o['id'] in pos:training[o['s'],abs(o['px']-o['sl']),abs(o['px']-o['tp'])][pos[o['id']]['magic']]+=1
    for key,v in json.loads((HERE/'results_scales.json').read_text())['rules'].items():
        if v['basis']=='fixed':continue
        sign,sl,tp=key.split('/');s=1 if sign=='B' else -1;sl=int(sl);tp=int(tp);counts=training[s,sl,tp];magic=min(counts,key=lambda k:(-counts[k],k));tf,k=v['name'].split('/unbroken');rules.append((magic,s,sl,tp,int(tf[1:]),int(k),v['ppm']))
    path=json.loads((HERE/'results_short_audit.json').read_text())['periods']['nov']['path'];start=au._ts('2026.10.01 00:00:00');end=au._ts('2026.12.06 00:00:00');bars=[b for b in rate_rows(au.PINNED) if start<=b[0]<end and b[-1]];results={}
    for label,port,first,last in au.PERIODS:
        a,b=(au._ts(x+' 00:00:00') for x in (first,last)); tape=list(market_candidates(bars,a,b,rules,path)); sims={name:replay(tape,params,guard) for name,guard in [('margin',True),('unlimited',False)]}
        orders,pos,_,_=au.read_period(au.DEFAULT_MT5,port,first,last);truth=Counter((o['t']//60,o['s'],abs(o['px']-o['sl']),abs(o['px']-o['tp']),o['px']) for o in orders);fills=Counter((q['t'],q['s'],q['px']) for q in pos.values() if q['family']=='stop');results[label]=dict(native_stop_profit=sum(q['profit'] for q in pos.values() if q['family']=='stop'),arms={n:dict(metrics,placement=score(ps,truth),fills=score(ts,fills)) for n,(ps,ts,metrics) in sims.items()})
    return dict(periods=results,protocol_sha256=digest(HERE/'MICRO_AUTONOME.md'),code_sha256=digest(Path(__file__)),rules=rules)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study();save(HERE/'results_short_clone.json',(json.dumps(r,sort_keys=True,indent=2,default=str)+'\n').encode(),args.verify)
    for k,v in r['periods'].items():print(k,v['native_stop_profit'],v['arms']['margin'])
