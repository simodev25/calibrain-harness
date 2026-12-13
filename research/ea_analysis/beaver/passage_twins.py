"""Same-calendar historical replay controls. No data labels from outside the short window."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
import re

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passages import branch, stamp
from .passage_source import read_period
from .run import save

RUNS={'jan_OHLC':(3000,'2026.01.01','240608.75'), 'long_OHLC':(3001,'1995.06.01','6515574.79')}
LIMIT=re.compile(r'failed (buy|sell) stop ([\d.]+) GOLD\.pro at ([\d.]+) sl: ([\d.]+) tp: ([\d.]+) \[Volume limit reached\]')


def archive(port,first,net):
    filename=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261206.log'; active=False;model=''; matches=[];cur=None
    marker=rf'GOLD.pro,M15: testing of Experts\Market\Gold Beaver.ex5 from {first} 00:00 to 2026.12.05 00:00 started with inputs:'
    with filename.open(encoding='utf-16') as f:
        for i,line in enumerate(f,1):
            fields=line.rstrip().split('\t',4)
            if len(fields)!=5:continue
            src,msg=fields[-2:]
            if src=='Tester' and ('generating' in msg or 'real ticks' in msg):model=msg
            if src=='Tester' and 'started with inputs:' in msg:
                active=msg==marker and model.endswith('1 minutes OHLC ticks generating');start=i
                if active:cur={'events':defaultdict(list),'quotes':defaultdict(set),'inputs':{},'net':None,'mode':None,'passed':False,'model':model}
                continue
            if not active:continue
            if src=='Tester' and msg.startswith('  ') and '=' in msg and '====' not in msg:
                k,v=msg.strip().split('=',1);cur['inputs'][k]=v
            if src.startswith('Gold Beaver') and '[Mode]' in msg:cur['mode']=msg.split('[Mode]')[-1].strip()
            if src.startswith('Gold Beaver') and ' GBSTATS ' in msg:cur['net']=dict(p.split('=') for p in msg.split(' GBSTATS ')[1].split())['net']
            if src=='Tester' and 'Test passed in ' in msg:cur['passed']=True
            if src=='Tester' and 'thread finished' in msg:
                if cur['net']==net and cur['passed'] and cur['mode']=='using input Mode: 38 (Combo Scalper)':cur['bounds']=[start,i];matches.append(cur)
                active=False;continue
            if not '2026.11.03'<=msg[:10]<'2026.12.05':continue
            period='nov' if msg[:10]<'2026.12.01' else 'dec';time,_,text=msg.partition('   ')
            place=au.PLACEMENT.fullmatch(text) if src=='Trade' else None; fail=LIMIT.fullmatch(text) if src=='Trades' else None
            if place or fail:
                m=place or fail;t=au._ts(time);s=au.side(m[1]);p,sl,tp=map(au.cents,m.groups()[2:5]);
                if place:cur['quotes'][period].add((t,au.cents(m[6]),au.cents(m[7])))
                cur['events'][period].append((t,(s,s*(p-sl),s*(tp-p)),p,'placed' if place else 'refused_volume'))
    if len(matches)!=1:raise ValueError(f'Expected unique sealed native reference: {first}/{net}')
    return matches[0]


def lookup(events):
    by=defaultdict(list)
    for t,key,p,out in events:by[key].append((t,p,out))
    result={}
    for k,vals in by.items():
        vals.sort();result[k]=([v[0] for v in vals],vals)
    return result


def seek(table,key,first,last,price,tol):
    times,items=table.get(tuple(key),([],[]));i=bisect_left(times,first)
    while i<len(items) and items[i][0]<=last:
        if abs(items[i][1]-price)<=tol:yield items[i]
        i+=1


def compare(period,cases,run,market):
    events=run['events'][period];table=lookup(events);es=cases['passage_rows'];r={}; controls={};witnesses=[]
    times,ticks=market;quotes=run['quotes'][period];coincidence=au.quote_check(quotes,times,ticks)
    for name,predicate in [('all_silent',lambda e:e['status']=='silent'),('free_and_intact_silent',lambda e:e['status']=='silent' and e['clear'] and e['intact'] and not e['concurrent']),('skip_same_side',lambda e:e['status']=='skip_same_side')]:
        counts=Counter();examples=[]
        for e in es:
            if not predicate(e):continue
            counts['n']+=1
            for label,end in [('onset',e['t']),('episode',e['last'])]:
                for tol in (0,5):
                    hits=list(seek(table,e['key'],e['t'],end,e['level'],tol));counts[f'{label}_{tol}']+=bool(hits)
                    if tol==0 and label=='episode' and hits:
                        counts['same_episode_placed']+=any(h[2]=='placed' for h in hits);counts['same_episode_limit']+=any(h[2]=='refused_volume' for h in hits)
                        if len(examples)<4:examples.append(dict(start=stamp(e['t']),last=stamp(end),signature=e['key'],level=e['level'],other=(stamp(hits[0][0]),*hits[0][1:])))
        r[name]=dict(counts=counts,examples=examples)
    # All actual accepted pivot tickets, not only those that our level model explains. Keep multiplicity.
    port,first,end=next(x[1:] for x in au.PERIODS if x[0]==period);orders,_,_,_=read_period(au.DEFAULT_MT5,port,first,end)
    native=Counter((o['t'],branch(o),o['px']) for o in orders if branch(o)[1:]!=(300,1000)); charged=Counter((t,k,p) for t,k,p,_ in events)
    controls=dict(actual_pivot_tickets=native.total(),matched_priced_attempts=(native&charged).total(),
                  accepted_overlap=(native&Counter((t,k,p) for t,k,p,tag in events if tag=='placed')).total(),
                  volume_only_remaining=((native-Counter((t,k,p) for t,k,p,tag in events if tag=='placed')) & Counter((t,k,p) for t,k,p,tag in events if tag=='refused_volume')).total())
    return dict(cases=r,positive_control=controls,bid_ask_control=coincidence,priced_events=Counter(tag for t,k,p,tag in events if k[1:]!=(300,1000)))


def memory(period):
    port,first,end=next(x[1:] for x in au.PERIODS if x[0]==period);orders,pos,_,_=read_period(au.DEFAULT_MT5,port,first,end);last={};c=Counter();ex=defaultdict(list)
    for o in orders:
        key=branch(o);p=o['px'];t=o['t']
        if key[1:]==(300,1000):continue
        prev=last.get((key,p));last[key,p]=o
        if prev is None:continue
        gap=t-prev['done']; c['repeat_exact']+=1
        tag=('after_fill_and_close' if prev['state']=='filled' and pos[prev['id']]['xt']<t else 'within_5min_after_cancel' if prev['state']=='canceled' and 0<=gap<300 else 'other')
        c[tag]+=1
        if len(ex[tag])<6:ex[tag].append([prev['id'],o['id'],p,stamp(prev['done']),stamp(t),gap])
    return dict(counts=c,examples=dict(ex))


def run():
    parent=HERE/'results_passages_sealed.json';data=json.loads(parent.read_text());start,end=(au._ts(d+' 00:00:00') for d in ('2026.11.03','2026.12.06'));market=au.tape([b for b in rate_rows(au.PINNED) if start<=b[0]<end and b[-1]],'bull_low_first');out={}
    for name,r in RUNS.items():
        ref=archive(*r);out[name]=dict(inputs=ref['inputs'],bounds=ref['bounds'],mode=ref['mode'],model=ref['model'],periods={k:compare(k,cases,ref,market) for k,cases in data['periods'].items()})
    return dict(archives=out,repeats={k:memory(k) for k in data['periods']},parent_sha256=digest(parent),protocol_sha256=digest(HERE/'PASSAGES_CONTREFACTUEL.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_passage_twins.json',(json.dumps(res,sort_keys=True,indent=2)+'\n').encode(),args.verify)
    for name,a in res['archives'].items():
        for k,r in a['periods'].items(): print(name,k,r['bid_ask_control'],r['priced_events'],r['positive_control'],r['cases']['free_and_intact_silent']['counts'])
