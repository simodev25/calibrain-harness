"""Frozen follow-up: staged exits, lot sizing, and autonomous branch clocks, short interval only."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from decimal import Decimal as D, ROUND_HALF_UP
import json
from pathlib import Path
from statistics import median

from . import short_audit as audit
from .levels import HERE, digest, rate_rows
from .run import save


def learn(pos,times,ticks):
    gaps=defaultdict(list); parameters=defaultdict(list); counts=defaultdict(Counter)
    for q in pos.values():
        s=q['s']; magic=q['magic']; i=bisect_left(times,q['t']); peak=s*q['px']
        for edit,sl in q['edits']:
            j=bisect_left(times,edit)
            if j==len(times) or times[j]!=edit: continue
            while i<=j:
                peak=max(peak,s*ticks[i][1 if s==1 else 2]); i+=1
            gap=peak-s*sl; gain=peak-s*q['px']; label='fill' if edit==q['t'] else 'after'
            counts[magic][label]+=1; counts[magic][label+'_gap_300']+=gap==300; counts[magic][label+'_gap_80']+=gap==80
            if magic in (987,988) and edit!=q['t']:gaps[magic].append(gap)
            if 945<=magic<=953 and abs(2*gap-gain)>2:parameters[magic].append(gap*1_000_000/q['px'])
    return ({k:round(median(v)) for k,v in gaps.items()}, {k:round(median(v)) for k,v in parameters.items()}),counts


def staged(q,times,ticks,params):
    s=q['s'];m=q['magic'];entry=q['px'];stop=q['sl'];peak=s*entry
    begin=bisect_left(times,q['t']); gaps,ratios=params; revisions=[]
    for j in range(begin,len(times)):
        t,b,a=ticks[j]; p=s*(b if s==1 else a); peak=max(peak,p); gain=peak-s*entry
        if t!=q['t']:
            if p<=s*stop: return (t,stop,'sl'),revisions
            if q['tp'] and p>=s*q['tp']:return (t,q['tp'],'tp'),revisions
        if m in (987,988,989) and t==q['t']: candidate=p-300
        elif m in (962,987,988,989) and gain>=100:candidate=peak-gaps.get(m,80)
        elif 945<=m<=953 and gain*1_000_000>=entry*225:
            d=(ratios.get(m,300)*entry+500_000)//1_000_000
            candidate=max(peak-d,s*entry+(gain+1)//2)
        else:continue
        if candidate<p and candidate-s*stop>=30:
            stop=s*candidate;revisions.append((t,stop))
    return None,revisions


def exit_score(pos,times,ticks,params):
    c=Counter();ge=defaultdict(Counter); ledger=[]; gross=D(0); ref=D(0); ae=D(0);modtp=Counter()
    for k,q in sorted(pos.items()):
        pred,ed=staged(q,times,ticks,params); m=q['magic']; ge[m]['n']+=1
        modtp['actual']+=len(q['edits']);modtp['proposed']+=len(ed);modtp['exact']+=(Counter(ed)&Counter(q['edits'])).total()
        strict=pred==(q['xt'],q['xp'],q['why']); ge[m]['strict']+=strict
        if pred:
            t,px,why=pred;cash=(D(q['s']*(px-q['px']))*q['vol']).quantize(D('.01'),rounding=ROUND_HALF_UP);gross+=cash;ref+=q['profit'];ae+=abs(cash-q['profit'])
            c['closed']+=1;c['exact_price']+=px==q['xp'];c['exact_time']+=t==q['xt'];c['strict']+=strict
        else:cash=None;c['open_at_end']+=1
        ledger.append(dict(id=k,magic=m,pred=pred,actual=(q['xt'],q['xp'],q['why']),pred_price_pnl=cash,actual_price_pnl=q['profit']))
    return dict(counts=c,by_magic=dict(ge),edits=modtp,gross_price_pnl_closed=gross,native_price_pnl_closed_subset=ref,sum_abs_errors=ae,tickets=ledger)


def sizing(orders,pos):
    closes=sorted((q['xt'],q['profit']+q['swap']) for q in pos.values()); ix=0; bal=D(10000); ratios=Counter();pairs=Counter()
    for o in sorted(orders,key=lambda r:r['t']):
        while ix<len(closes) and closes[ix][0]<o['t']:
            bal+=closes[ix][1]; ix+=1
        lots=(bal*D('.0000116')).quantize(D('.01'),rounding=ROUND_HALF_UP); ratios['total']+=1;ratios['formula']+=lots==o['vol'];ratios['fixed']+=o['vol']==D('.12'); pairs[str(o['vol'])]+=1
    return dict(ratios,actual_lots=pairs)


def clocks(bars,orders,pos,start,end,path,multi):
    # Each tuple is (bar seconds, number of completed bars, inward offset in cents).
    slots={987:(3600 if multi else 900,24 if multi else 96,200),988:(3600 if multi else 900,24 if multi else 96,100),989:(1800 if multi else 900,48 if multi else 96,100)}
    frames={tf:deque(maxlen=n) for tf,n,_ in slots.values()}; cur={}; work={};pred=Counter(); observed=Counter();conditional=defaultdict(Counter)
    placed=defaultdict(list)
    for o in orders:
        s=o['s']; p=o['px']
        if (s*(p-o['sl']),s*(o['tp']-p))==(300,1000):
            observed[o['t']//60,s,p]+=1
            if o['id'] in pos: placed[o['t']//60].append((s,p,pos[o['id']]['magic']))
    for row in bars:
        t,b,h,l,_,sp,_=row
        if t>=end: break
        for tf,queue in frames.items():
            bin_=t//tf
            if tf not in cur or cur[tf][0]!=bin_:
                if tf in cur:queue.append(cur[tf][1:])
                cur[tf]=(bin_,h,l)
            else:cur[tf]=(bin_,max(cur[tf][1],h),min(cur[tf][2],l))
        if t<start:continue
        def anchor(tf,s):
            f=frames[tf];return (max(x[0] for x in f) if s==1 else min(x[1] for x in f)) if len(f)==f.maxlen else None
        for s,p,m in placed.get(t//60,[]):
            tf,n,off=slots[m]; a=anchor(tf,s);c=conditional[m];c['n']+=1;c['exact']+=a is not None and a-s*off==p
        for tick,bid,ask in audit.nodes(row,path):
            for key,level in list(work.items()):
                if (ask>=level if key[1]==1 else bid<=level):del work[key]
            if tick!=t or t%300:continue
            for m,(tf,n,off) in slots.items():
                for s in (1,-1):
                    a=anchor(tf,s)
                    if a is None or s*(a-(ask if s==1 else bid))<2000:continue
                    level=a-s*off;k=(m,s)
                    if k not in work or s*(level-work[k])<0:
                        work[k]=level;pred[t//60,s,level]+=1
    return dict(exact_placement=audit.score(pred,observed),price_given_time_magic_on_filled=dict(conditional))


def study():
    parent=json.loads((HERE/'results_short_audit.json').read_text()); since=audit._ts('2026.10.30 00:00:00');end=audit._ts('2026.12.06 00:00:00'); bars=[b for b in rate_rows(audit.PINNED) if since<=b[0]<end and b[-1]]
    result={};params=None
    for label,port,first,last in audit.PERIODS:
        orders,pos,_,meta=audit.read_period(audit.DEFAULT_MT5,port,first,last);a,b=(audit._ts(x+' 00:00:00') for x in (first,last));path=parent['periods']['nov']['path']
        times,ticks=audit.tape([r for r in bars if a<=r[0]<b],path); model,events=learn(pos,times,ticks)
        if params is None:params=model
        result[label]=dict(staged=exit_score(pos,times,ticks,params),sizing=sizing(orders,pos),edit_evidence=events,
           clocks={key:clocks(bars,orders,pos,a,b,path,multi) for key,multi in [('M15',False),('H1_M30',True)]})
    return dict(learned_gaps=params[0],learned_ppm=params[1],results=result,protocol_sha256=digest(HERE/'MICRO_PHASES.md'),code_sha256=digest(Path(__file__)),parent_sha256=digest(HERE/'results_short_audit.json'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify',action='store_true');args=parser.parse_args(); r=study();save(HERE/'results_short_phases.json',(json.dumps(r,sort_keys=True,indent=2,default=str)+'\n').encode(),args.verify)
    for name,v in r['results'].items():print(name, v['staged']['counts'], v['staged']['gross_price_pnl_closed'], v['sizing'],v['clocks'])
