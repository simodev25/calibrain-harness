"""Unseeded control: first priced indication per distinct level; no receipt of the native key."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passages import Market, branch
from .passage_source import read_period
from .passage_twins import archive, RUNS
from .scales import scaled_price
from .run import save
from .timing import score


def earliest(events):
    out={}
    for t,k,p in events:
        z=(k,p);out[z]=min(t,out.get(z,t))
    return out


def compare(model,target):
    both=model.keys()&target.keys();return dict(predicted_levels=len(model),native_levels=len(target),level_in_both=len(both),
           first_second_exact=sum(model[k]==target[k] for k in both),first_minute_exact=sum(model[k]//60==target[k]//60 for k in both),
           early=sum(model[k]<target[k] for k in both),late=sum(model[k]>target[k] for k in both))


def run():
    long=archive(*RUNS['long_OHLC']);warm,end=(au._ts(d+' 00:00:00') for d in ('2026.10.01','2026.12.06'));market=Market([r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]])
    rules=[]
    for key,v in json.loads((HERE/'results_scales.json').read_text())['rules'].items():
        if v['basis']=='fixed':continue
        sk,sl,tp=key.split('/');tf,k=v['name'].split('/unbroken');rules.append(((1 if sk=='B' else -1,int(sl),int(tp)),int(tf[1:]),int(k),v['ppm']))
    @lru_cache(maxsize=16384)
    def dominant(tf,n,s):
        f=market.frames[tf];bars=120 if tf==60 else 30;arr=f.high if s==1 else f.low
        return (max if s==1 else min)(arr[max(0,n-bars):n]) if n else None
    out={}
    for label,port,a,b in au.PERIODS:
        lo,hi=(au._ts(d+' 00:00:00') for d in (a,b));state={};models=defaultdict(dict);cur={}
        for t,bid,ask in market.ticks:
            if not lo<=t<hi:continue
            ns={tf:bisect_right(f.times,t-f.seconds) for tf,f in market.frames.items()}
            for tf in ns:
                z=t//(60*tf)
                if tf not in cur or cur[tf][0]!=z:cur[tf]=(z,bid,bid)
                else:cur[tf]=(z,max(cur[tf][1],bid),min(cur[tf][2],bid))
            for key,tf,k,ppm in rules:
                s=key[0];q=ask if s==1 else bid;n=ns[tf];pivot=next((v for v in market.pivots(tf,n,s,k) if s*(v[0]-q)>0),None)
                level=scaled_price(pivot[0],q,s,'anchor',ppm) if pivot else None;live=level if level is not None and 0<s*(level-q)<=675 else None
                clock=300 if key in ((1,200,1500),(-1,180,1600)) else 900
                if live is not None and (live!=state.get(key) or t%clock==0):
                    anchor,born,_=pivot;intact=s*(cur[tf][1 if s==1 else 2]-anchor)<0
                    for name,keep in [('recent',True),('intact',intact),('intact_not_old',intact and t-born<=7*86400),('intact_dominant',intact and anchor==dominant(tf,n,s))]:
                        if keep:models[name].setdefault((key,level),t)
                state[key]=live
        os,_,_,_=read_period(au.DEFAULT_MT5,port,a,b);ref=earliest((o['t'],branch(o),o['px']) for o in os if branch(o)[1:]!=(300,1000));priced=earliest((t,k,p) for t,k,p,tag in long['events'][label] if k[1:]!=(300,1000))
        out[label]={name:dict(local=compare(m,ref),priced_long=compare(m,priced)) for name,m in models.items()}
    return dict(periods=out,protocol_sha256=digest(HERE/'PASSAGES_PREMIERE_POSE.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_pivot_first.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify);print(res['periods'])
