"""Frozen conditional and autonomous pivot-entry comparison on the two short runs."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as audit
from .levels import Bars, HERE, digest, rate_rows
from .scales import scaled_price
from .run import save
from .timing import score


def timings(c):
    out=Counter()
    for (minute,s,sl,tp,price),n in c.items():out[minute,s,sl,tp]+=n
    return out


def study():
    rules=[]; source=HERE/'results_scales.json'
    for key,v in json.loads(source.read_text())['rules'].items():
        if v['basis']=='fixed':continue
        assert v['basis']=='anchor'
        side,sl,tp=key.split('/'); tf,strength=v['name'].split('/unbroken')
        rules.append((1 if side=='B' else -1,int(sl),int(tp),int(tf[1:]),int(strength),v['ppm']))
    start=audit._ts('2026.10.01 00:00:00');end=audit._ts('2026.12.06 00:00:00'); bars=[b for b in rate_rows(audit.PINNED) if start<=b[0]<end and b[-1]]
    frames={tf:Bars(tf*60) for tf in {v[3] for v in rules}}
    for t,_,hi,lo,*_ in bars:
        for b in frames.values():b.add(t,hi,lo)
    for b in frames.values():b.seal()

    @lru_cache(maxsize=16384)
    def candidates(tf,n,s,k):
        b=frames[tf];arr=b.high if s==1 else b.low;piv=b.pivots[s,k];j=bisect_right(piv,n-1-k);out=[]
        for ix in reversed(piv[max(0,j-32):j]):
            if ix<n-96:break
            z=arr[ix]; after=arr[ix+1:n]
            if s*(z-(max(after) if s==1 else min(after)))>=0:out.append(z)
        return out

    out={}; parent=json.loads((HERE/'results_short_audit.json').read_text()); path=parent['periods']['nov']['path']
    for label,port,first,last in audit.PERIODS:
        orders,_,_,_=audit.read_period(audit.DEFAULT_MT5,port,first,last);a,b=(audit._ts(x+' 00:00:00') for x in (first,last));native=Counter();target=defaultdict(list)
        for o in orders:
            s=o['s']; p=o['px'];sl=s*(p-o['sl']);tp=s*(o['tp']-p)
            if sl==300 and tp==1000:continue
            key=(s,sl,tp);native[o['t']//60,*key,p]+=1;target[o['t'],key].append(p)
        state={};book={};seen=set(); proposals={name:Counter() for name in ('cross','book','once','daily')};c=Counter(); distances=[]
        for bar in bars:
            if not a<=bar[0]<b:continue
            for t,bid,ask in audit.nodes(bar,path):
                for key,level in list(book.items()):
                    if (ask>=level if key[0]==1 else bid<=level):del book[key]
                n_by_tf={tf:bisect_right(f.times,t-f.seconds) for tf,f in frames.items()}
                for s,sl,tp,tf,k,ppm in rules:
                    key=s,sl,tp;q=ask if s==1 else bid
                    z=next((z for z in candidates(tf,n_by_tf[tf],s,k) if s*(z-q)>0),None)
                    level=None if z is None else scaled_price(z,q,s,'anchor',ppm)
                    live=level if level is not None and 0<s*(level-q)<=675 else None
                    if live is not None:
                        if state.get(key)!=live:
                            event=(t//60,*key,level); proposals['cross'][event]+=1
                            for name,tag in [('once',(key,level)),('daily',(t//86400,key,level))]:
                                if tag not in seen:proposals[name][event]+=1;seen.add(tag)
                        if book.get(key)!=live:proposals['book'][t//60,*key,level]+=1;book[key]=level
                    state[key]=live
                    for p in target.get((t,key),()):
                        distances.append(s*(p-q));c['native']+=1;c['exact']+=p==level;c['within_5']+=level is not None and abs(p-level)<=5
                        c['inside_band']+=0<s*(p-q)<=675
        assert c['native']==native.total()
        out[label]=dict(conditional=c,range_cents=[min(distances),max(distances)],arms={k:dict(exact=score(v,native),clock=score(timings(v),timings(native))) for k,v in proposals.items()})
    return dict(periods=out,rules_sha256=digest(source),protocol_sha256=digest(HERE/'MICRO_PIVOTS.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();r=study();save(HERE/'results_short_pivots_memory.json',(json.dumps(r,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for label,v in r['periods'].items():print(label,[(k,d['exact']['predicted'],d['exact']['matched']) for k,d in v['arms'].items()])
