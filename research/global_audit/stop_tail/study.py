"""A1. Standard library, offline. Writes only results in this directory."""
from bisect import bisect_left
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from math import isfinite, log1p, ceil, floor
from pathlib import Path
from random import Random
from statistics import mean, pstdev

OUT = Path(__file__).resolve().parent
DATA = OUT.parents[2] / 'data' / 'analyses'
SYM = 'USDCAD.pro'
DAY = 86_400_000
WEEK = 7*DAY
BOUNDS = (1776643200000, 1783900800000, 1791158400000, 1796601600000)
REFS = {
    'three': ('2026-12-06-forex-flytrader-trois-signaux', 'fabe913270c954e6d780c1e20acac4e0863c1a7ca59afd5015a7e37063f03202', 'adcd6b6a8c8e67e512d90b2b26af8083fe40522440ea870290039515fb8743dc'),
    'multi': ('2026-12-06-forex-reflexe-simple-multipaires', '79bf886ed2ff637436774f74f5e6517d7ff3f56aec77e4044d7fc8dc76e75fca', 'b324996db5d3da3862e15cf6d055539a8cc01f14a01df291f2bf0ff45613cab1'),
    'reward': ('2026-12-06-forex-flytrader-recompense', 'b9c59cad727bbd9f2e76811def2f0e178ba3a7392c93f8dd932409572e8c4def', 'a48dec5f2aaca59fce57e9465511e0ff81cd5e5fe1363534ca8b96ad3c645378'),
}


def utc(t):return datetime.fromtimestamp(t/1000,timezone.utc)


def quant(v,p):
    v=sorted(v)
    if not v:return None
    i=(len(v)-1)*p
    return v[floor(i)]+(i-floor(i))*(v[ceil(i)]-v[floor(i)])


def stats(v):
    return {'n':len(v),'mean':mean(v) if v else None,'p50':quant(v,.5),'p90':quant(v,.9),
            'p99':quant(v,.99),'max':max(v,default=None)}


def get(ref):
    folder,p_hash,q_hash=REFS[ref];d=DATA/folder
    def sha(p):
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    assert sha(d/'panel.json')==p_hash and sha(d/'quotes.jsonl.gz')==q_hash, f'archive modifiée : {folder}'
    rows=json.loads((d/'panel.json').read_bytes())['rows']
    with gzip.open(d/'quotes.jsonl.gz','rb') as ff:
        for r,line in zip(rows,ff,strict=True):
            # Check symbol & timestamp of every selected stream; other contracts have no role.
            if r['symbol']!=SYM:continue
            raw=json.loads(line);assert (r['t'],r['symbol'])==(raw['t'],raw['symbol'])
            yield r,raw['ticks'],raw['error']


def key(r):return tuple(r[k] for k in ('t','symbol','entry','end','side','sl','tp','slip','stop_slip','time_slip','fee'))


def bad(q,prev):
    t,b,a=q
    if not (isfinite(b) and isfinite(a) and 0<b<=a):return 'invalid_quote'
    if prev is not None and not 0<=t-prev<=60_000:return 'gap_or_clock'
    return None


def features(ticks,j):
    """Accept only a historical prefix ending at j; ten mid returns require 11 quotes."""
    if j<10:return None
    h=ticks[j-10:j+1];m=[(a+b)/2 for _,b,a in h]
    t,b,a=h[-1]
    return (10_000*(a-b)/m[-1],(t-h[-2][0])/1000,
            pstdev(10000*(b/a-1) for a,b in zip(m,m[1:])))


def session(t):
    h=utc(t).hour
    return '00-08' if h<8 else '08-13' if h<13 else '13-17' if h<17 else '17-24'


def trace(r,ticks,err):
    """First original absorbing event. No post-hit condition in the primary inclusion rule."""
    t0=r['entry'];end=r['end'];sgn=1 if r['side']=='long' else -1
    col=1 if sgn==1 else 2
    path={'id':r['t'],'date':str(utc(r['t']).date()),'side':r['side'],'end':end,
          'full':False,'stop_bp':r['sl'],'status':'source_error' if err else 'missing_entry'}
    if err or not ticks:return path
    stamps=[q[0] for q in ticks]; n=len(ticks)
    first_bad=next(((k,why) for k,q in enumerate(ticks) if (why:=bad(q,stamps[k-1] if k else None))),None)
    good_n=first_bad[0] if first_bad else n
    if not good_n or stamps[0]>t0:return path
    i=bisect_left(stamps,t0,0,good_n)
    if i==good_n or stamps[i]>t0+2000:return path
    j=bisect_left(stamps,end,0,good_n)
    path['full']=bool(not first_bad and j<n and stamps[j]<=end+2000)
    entry=ticks[i][3-col]*(1+sgn*r['slip']/10000);risk=entry*r['sl']/10000
    stop=entry-sgn*risk;tp=entry*(1+sgn*r['tp']/10000)
    for k in range(i,good_n):
        t=stamps[k];q=ticks[k][col]
        if t>end+2000:break
        if sgn*(q-stop)<=0:
            dy=sgn*(stop-q)
            path.update(status='stop',cross=t,entry_price=entry,stop=stop,cross_quote=q,
                        y_bp=10000*dy/stop,y_r=dy/risk,y_cad=100000*dy,
                        risk_budget_cad=100000*risk,slip5_bp=5*q/stop)
            reason=('stop_at_entry' if k==i else 'same_ms' if t==stamps[k-1] else 'short_history' if k<11 else None)
            path['feature_status']=reason or 'ok'
            if not reason:
                x=features(ticks,k-1);assert x is not None
                path.update(pred_at=stamps[k-1],session=session(stamps[k-1]),spread_bp=x[0],last_gap_s=x[1],vol10_bp=x[2])
            z=bisect_left(stamps,t+1000,k+1,good_n)
            if z<good_n and stamps[z]<=t+3000:
                px=ticks[z][col]
                path.update(delay_bp=10000*sgn*(stop-px)/stop,delay_plus1_bp=10000*sgn*(stop-px*(1-sgn*.0001))/stop)
            return path
        if sgn*(q-tp)>=0:path.update(status='target',exit_at=t);return path
        if t>=end:path.update(status='time',exit_at=t);return path
    path['status']=first_bad[1] if first_bad else 'missing_end'
    return path


def wq90(y,w):
    # Multiplying both sides avoids ambiguity at 9/10 for unit weights.
    total=sum(w);s=0
    for x,a in sorted(zip(y,w)):
        s+=a
        if 10*s>=9*total-1e-12*total:return x
    return max(y)


def xx(r):return tuple(log1p(r[k]) for k in ('spread_bp','last_gap_s','vol10_bp'))


def forecast(train,row,scales):
    sub=[r for r in train if r['session']==row['session']];fallback=len(sub)<5
    if fallback:sub=train
    n=len(sub); ys=[r['y_bp'] for r in sub];dest=xx(row)
    ks=[1/(1+mean(((x-y)/scale)**2 for x,y,scale in zip(xx(r),dest,scales))) for r in sub]
    sw=sum(ks);return wq90(ys,[1]*n),wq90(ys,[.5/n+.5*k/sw for k in ks]),n,fallback


def pin(y,q):return .9*max(y-q,0)+.1*max(q-y,0)


def scores(rows):
    if not rows:return {'n':0}
    b=mean(r['base_loss'] for r in rows);a=mean(r['a1_loss'] for r in rows)
    return dict(n=len(rows),weeks=len({utc(r['cross']).isocalendar()[:2] for r in rows}),
                baseline_loss=b,a1_loss=a,gain_bp=b-a,gain_fraction=1-a/b if b else None,
                baseline_covered=sum(r['y_bp']<=r['base_q'] for r in rows),a1_covered=sum(r['y_bp']<=r['a1_q'] for r in rows),
                tail=sum(r['y_bp']>r['base_q'] for r in rows),fallback=sum(r['fallback'] for r in rows),
                changed=sum(r['base_q']!=r['a1_q'] for r in rows),quotes_bp=stats([r['y_bp'] for r in rows]))


def interval(rows):
    if not rows:return None
    weeks=[[] for _ in range((BOUNDS[-1]-BOUNDS[1])//WEEK)]
    for r in rows:weeks[(r['cross']-BOUNDS[1])//WEEK].append(r)
    rng=Random(1901);d=[]
    for _ in range(5000):
        sampled=[]
        while len(sampled)<len(weeks):
            i=rng.randrange(len(weeks)-1);sampled.extend(weeks[i:i+2])
        sample=[r for w in sampled[:len(weeks)] for r in w];b=sum(r['base_loss'] for r in sample)
        if b:d.append(1-sum(r['a1_loss'] for r in sample)/b)
    return [quant(d,.025),quant(d,.975)]


def main():
    old={}; rows=[]; dedup=Counter()
    for r,q,e in get('multi'):
        assert BOUNDS[1]<=r['t']<BOUNDS[2] and r['t'] not in old
        old[r['t']]=(key(r),trace(r,q,e))
    for ref in ('three','reward'):
        for r,q,e in get(ref):
            at=r['t'];fold='A' if at<BOUNDS[1] else 'B' if at<BOUNDS[2] else 'C'
            assert BOUNDS[0]<=at<BOUNDS[-1] and (ref=='three')==(fold=='A')
            assert r['symbol']==SYM and r['side'] in ('long','short') and r['entry']==at+500 and r['end']==r['entry']+14400000
            assert (r['slip'],r['stop_slip'],r['time_slip'],r['fee'])==(2,5,2,0) and r['tp']==1.5*r['sl']
            p=trace(r,q,e);p['fold']=fold;rows.append(p)
            if fold=='B':
                sig,prev=old[at];assert sig==key(r)
                dedup['identical_plan']+=1;dedup['full_legacy']+=prev['full'];dedup['full_reexport']+=p['full']
                dedup['old_first_stops']+=prev['status']=='stop';dedup['same_first_stops']+=(p['status']==prev['status']=='stop' and p['cross']==prev['cross'] and abs(p['y_bp']-prev['y_bp'])<1e-9)
    rows.sort(key=lambda r:r['id']);assert len(old)==dedup['identical_plan']
    assert len({r['date'] for r in rows})==len({r['id'] for r in rows})==len(rows)
    assert all(a['end']<b['id'] for a,b in zip(rows,rows[1:]))
    crossings=[r for r in rows if r['status']=='stop']; eligible=[r for r in crossings if r['feature_status']=='ok']
    coverage={};fold_scores={};oos=[]
    for j,f in enumerate('ABC'):
        some=[r for r in rows if r['fold']==f];hits=[r for r in some if r['status']=='stop'];complete=[r for r in some if r['full']]
        coverage[f]=dict(planned=len(some),full=len(complete),status=Counter(r['status'] for r in some),
                         complete_status=Counter(r['status'] for r in complete),feature_status=Counter(r['feature_status'] for r in hits),
                         quotes_bp=stats([r['y_bp'] for r in hits]))
        if not j:continue
        train=[r for r in eligible if r['end']<BOUNDS[j] and r['cross']<BOUNDS[j]]
        batch=[r for r in eligible if r['fold']==f];scored=[]
        if len(train)>=10:
            scales=[max(.1,quant(v,.75)-quant(v,.25)) for v in zip(*(xx(r) for r in train))]
            for r in batch:
                assert max(t['end'] for t in train)<r['pred_at']<r['cross']
                b,a,n,fb=forecast(train,r,scales);r.update(base_q=b,a1_q=a,base_loss=pin(r['y_bp'],b),
                    a1_loss=pin(r['y_bp'],a),fallback=fb,ref_n=n,train_n=len(train));scored.append(r)
        oos.extend(scored);fold_scores[f]=dict(train_n=len(train),scored=scores(scored))
    all_stats={k:stats([r[k] for r in crossings if k in r]) for k in ('y_bp','y_r','y_cad','delay_bp','delay_plus1_bp','slip5_bp')}
    out={'sources':REFS,'dedup_b':dedup,'coverage':coverage,'folds':fold_scores,'oos':scores(oos),
         'oos_gain_fraction_95_block':interval(oos),'sample_gates':{'min_crossings':200,'min_tail':20},'all_stops':all_stats,
         'economics_all':dict(quote_cad_sum=sum(r['y_cad'] for r in crossings),quote_R_sum=sum(r['y_r'] for r in crossings),
                              touch_zero=sum(r['y_bp']==0 for r in crossings),sides=Counter(r['side'] for r in crossings)),
         'training_only_A':len([r for r in eligible if r['fold']=='A'])}
    (OUT/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with (OUT/'paths.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=='__main__':main()
