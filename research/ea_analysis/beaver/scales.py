"""Test proportional rather than absolute offsets; no execution or account access."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
from pathlib import Path

from .levels import (Bars, CUT, DEFAULT_MT5, HERE, TF, digest, err_metrics, evaluate, fit,
                     groupby, load_orders, make_frames, memory, rate_rows)


def scaled_price(anchor,quote,side,basis,coefficient):
    denom=anchor if basis=='anchor' else quote
    return anchor+(side*coefficient*denom+500000)//1000000


def forecast(rule,o,f):
    if not rule or (anchor:=f.get(rule['name'])) is None: return None
    if rule['basis']=='fixed': return anchor+o.side*rule['offset']
    return scaled_price(anchor,o.quote,o.side,rule['basis'],rule['ppm'])


def fit_scaled(orders,frames):
    fixed=fit(orders,frames)
    ix=defaultdict(list)
    for i,o in enumerate(orders): ix[o.key].append(i)
    rules={}
    for key,ids in sorted(ix.items()):
        r=fixed.get(key); best=r['fit_exact'] if r else -1
        if r: rules[key]={**r,'basis':'fixed'}
        s=orders[ids[0]].side
        tested=0
        for name in frames[ids[0]]:
            rows=[(frames[i][name],orders[i].quote,orders[i].price) for i in ids if frames[i][name] is not None]
            if len(rows)<=best:continue
            for basis in ('anchor','quote'):
                sample=[(a if basis=='anchor' else q,p-a) for a,q,p in rows]
                coarse=Counter(round(s*d*100000/v)*10 for v,d in sample if abs(d)*1000000<=2000*v)
                peaks=sorted(coarse,key=lambda z:(-coarse[z],abs(z),z))[:3]
                candidates=sorted({p+i for p in peaks for i in range(-7,8) if abs(p+i)<=2000},key=lambda x:(abs(x),x))
                for k in candidates:
                    tested+=1
                    hits=sum((s*k*v+500000)//1000000==d for v,d in sample)
                    if hits>best:
                        rules[key]={'name':name,'basis':basis,'ppm':k,'fit_n':len(ids),'fit_exact':hits}
                        best=hits
        if key in rules:rules[key]['ppm_scores_evaluated']=tested
    return rules


def compare(orders,frames,rules,fixed):
    # Use the same masks, control construction and counting as the first screen.
    adapted=[{'pred':forecast(rules.get(o.key),o,f)} for o,f in zip(orders,frames)]
    patched={key:{'name':'pred','offset':0,'fixed':r['fixed']} for key,r in fixed.items()}
    scored=evaluate(orders,adapted,patched)
    _,fresh=memory(orders); prior={}; placebo=[]
    for _,g in groupby(enumerate(orders),key=lambda x:x[1].t):
        group=list(g); updates={}
        for i,o in group:
            prev=prior.get(o.key); v=adapted[i]['pred']
            if fresh[i]:placebo.append(None if prev is None else prev+o.quote-o.price)
            updates[o.key]=None if v is None else v-o.quote
        prior.update(updates)
    scored['lagged_predicted_distance_new']=err_metrics(placebo)
    pairs=Counter(); seen=set()
    for t,group in groupby(enumerate(orders),key=lambda x:x[1].t):
        subs=defaultdict(list)
        for i,o in group:
            if (o.sl,o.tp)==(300,1000):subs[o.side].append((i,o.price))
        for side,values in subs.items():
            if len(values)!=2:continue
            prices=sorted(p for _,p in values);k=(t//86400,side,*prices)
            if k in seen:continue
            seen.add(k);pairs['n']+=1
            a=frames[values[0][0]]['M15/roll96']; pairs['gap_one_usd']+=prices[1]-prices[0]==100
            if a is not None:
                pairs['both_exact']+=prices==sorted((a-side*100,a-side*200))
    # Example prices, not dummy residual offsets from the scoring adapter.
    for key,ex in scored['example_exact'].items():
        k=next(i for i,o in enumerate(orders) if o.key==key and o.price==ex['order_cents'] and
               datetime.fromtimestamp(o.t,timezone.utc).isoformat()[:19]==ex['time_broker'])
        ex['anchor_cents']=frames[k][rules[key]['name']]
    scored['branch_3_10_paired']=dict(pairs)
    return scored


def study(mt5,log):
    orders=load_orders(log);ext=load_orders(log,True)
    bars={n:Bars(n*60) for n in TF}; hashes={}
    for y in range(2018,2027):
        f=mt5/f'Bases/OANDATMS-MT5/history/GOLD.pro/{y}.hcc';hashes[f.name]=digest(f)
        for t,_,h,l,_,_,vol in rate_rows(f):
            if t>=1796428800:break
            if vol:
                for b in bars.values():b.add(t,h,l)
    for b in bars.values():b.seal()
    train=[o for o in orders if o.t<CUT];fs=make_frames(bars,train);_,fr=memory(train)
    ii=[i for i,x in enumerate(fr) if x];oo=[train[i] for i in ii];ff=[fs[i] for i in ii]
    rules=fit_scaled(oo,ff); fixed=fit(oo,ff); results={}
    for name,rows in [('train',train),('2022-25',[o for o in orders if o.t>=CUT]),('2026',ext)]:
        results[name]=compare(rows,fs if name=='train' else make_frames(bars,rows),rules,fixed)
    return dict(rules=rules,segments=results,input_sha256=hashes,first_screen_sha256=digest(HERE/'results_levels.json'),
                protocol_sha256=digest(HERE/'SCALE_PROTOCOL.md'),code_sha256={p.name:digest(p) for p in (Path(__file__), HERE/'levels.py',HERE/'data.py')})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--log',type=Path);p.add_argument('--out',type=Path,default=HERE/'results_scales.json');p.add_argument('--verify',action='store_true')
    a=p.parse_args(); r=study(a.mt5,a.log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    blob=(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if a.verify or a.out.exists():
        if a.out.read_bytes()!=blob:raise ValueError('Stored output differs; use a new --out')
    else:
        with a.out.open('xb') as f:f.write(blob)
    for k,s in r['segments'].items():print(k,s['metrics']['anchor']['new'],s['branch_3_10_paired'])


if __name__=='__main__':main()
