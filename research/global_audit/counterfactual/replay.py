"""Offline, paired replay of frozen triggers. No MT5 imports, network, or models."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from decimal import Decimal, ROUND_CEILING
import gzip
from itertools import groupby
from io import StringIO
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, median

from prepare import OUT, INPUTS, csvrows, prepare, sha
from causal import PIN, apply, ceil_ms
from scope_pin import check_capture

def distance(mid,pct,step):
    return float((mid*Decimal(str(pct))/(100*step)).to_integral_value(rounding=ROUND_CEILING)*step)

def side_run(r,side,blocks,starts,step):
    """Inspect only certified intervals. Blocks are half-open, stable native time order."""
    t=r['trigger']; entry=None; en=None; prev=None
    z={'id':r['id'],'side':side,'known':False}
    def missing(reason): return {**z,'reason':reason}
    d=1 if side=='long' else -1
    ix=bisect_right(starts,t)-1
    if ix<0 or blocks[ix]['hi']<=t: return missing('start_not_archived')
    for i in range(ix,len(blocks)):
        b=blocks[i]
        if i>ix and blocks[i-1]['hi']!=b['lo']: return missing('interval_not_archived')
        if not b['covered']: return missing('uncertified_block'+(':'+b['error'] if b['error'] else ''))
        q=b['ticks']; j=bisect_left(q,t,key=lambda x:x[0]) if i==ix else 0
        for k in range(j,len(q)):
            at,bid,ask=q[k]
            if en is None:
                if at-t>30_000: return missing('entry_later_than_30s')
                en=at; entry=ask if d==1 else bid; mid=(Decimal(str(bid))+Decimal(str(ask)))/2
                risk=distance(mid,r['stop_pct'],step); reward=distance(mid,r['target_pct'],step);assert risk>0 and reward>0
                sl=entry-d*risk; tp=entry+d*reward; deadline=at+r['h']*60_000; spread0=ask-bid
                z.update(entry_ms=en,entry=entry,entry_lag_ms=en-t,risk=risk,reward=reward,stop=sl,target=tp,
                         entry_spread=spread0)
            elif at-prev>120_000: return missing('gap_over_120s')
            if at>deadline+30_000: return missing('exit_later_than_30s')
            gap_ms=0 if prev is None else at-prev;prev=at
            mark=bid if d==1 else ask; tol=float(step)*1e-8
            if d*(mark-sl)<=tol: why='stop'; price=mark
            elif d*(mark-tp)>=-tol: why='target'; price=tp
            elif at>=deadline: why='time'; price=mark
            else: continue
            pnl=d*(price-entry); spread_cost=(spread0+ask-bid)/2
            midpnl=d*((bid+ask)/2-float(mid)); limit_cap=d*(mark-price)
            assert isclose(pnl,midpnl-spread_cost-limit_cap,abs_tol=float(step)*1e-6)
            extra=(entry*1e-4+(entry+price)*.5e-4)/risk
            return {**z,'known':True,'reason':why,'exit_ms':at,'exit':price,'exit_bid':bid,'exit_ask':ask,'exit_gap_ms':gap_ms,
                    'r':pnl/risk,'bp':pnl/entry*10000,'mid_r':midpnl/risk,'spread_r':spread_cost/risk,
                    'target_cap_r':limit_cap/risk,'stop_gap_r':max(0.,-1-pnl/risk) if why=='stop' else None,
                    'extra_r':extra,'moderate_r':pnl/risk-extra,'severe_r':pnl/risk-2*extra}
        if en is None and b['hi']>t+30_000: return missing('no_entry_within_30s')
        if en is not None and b['hi']>deadline+30_000: return missing('no_exit_within_30s')
    return missing('end_not_archived')

def select(rows,key):
    until={}; sel=[]
    for r in rows:
        k=key(r)
        if r['trigger']>=until.get(k,0):
            sel.append(r);until[k]=r['trigger']+30_000+r['h']*60_000
    return sel

def pf(vals):
    loss=-sum(x for x in vals if x<0)
    return sum(x for x in vals if x>0)/loss if loss else None

def stat(vals,active):
    return {'n':len(vals),'active':len(active),'sum':sum(vals) if vals else None,'mean':mean(vals) if vals else None,
            'median':median(vals) if vals else None,'mean_trade':mean(active) if active else None,
            'win_rate':sum(x>0 for x in active)/len(active) if active else None,'pf':pf(active)}

def cohort(rows,legs):
    paired=[r for r in rows if all(x['known'] for x in legs[r['id']])]; result={}
    for name,ix,gate in [('original',0,None),('inverse',1,None),('original_ev_pos',0,'ev'),('inverse_ev_pos',1,'ev_inv'),('abstention',None,None)]:
        pol={}
        for field in ['r','moderate_r','severe_r']:
            vals=[];active=[]
            for r in paired:
                trade=ix is not None and (gate is None or r[gate]>0)
                value=legs[r['id']][ix][field] if trade else 0.;vals.append(value)
                if trade:active.append(value)
            pol[field]=stat(vals,active)
        result[name]=pol
    diff={}
    for f in ['r','moderate_r','severe_r']:
        vals=[legs[r['id']][1][f]-legs[r['id']][0][f] for r in paired]
        diff[f]=stat(vals,vals)
    return dict(candidates=len(rows),paired=len(paired),policies=result,difference=diff)

def csvbytes(rows):
    f=StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
    w.writeheader();w.writerows(rows);return f.getvalue().encode()

def artifacts(version):
    files={}
    panel=prepare(); assert panel==json.loads((OUT/'opportunities.json').read_bytes())
    cap=json.loads((OUT/'capture.json').read_bytes());check_capture(cap)
    assert sha(OUT/'quotes.jsonl.gz')=='789469e55a304febbcfc89b4c3b13d65d9f1f05f0456d065b503a013666007ff'
    assert sha(OUT/'opportunities.json')==cap['opportunities_sha256'] and sha(OUT/'PROTOCOL.md')==cap['protocol_sha256']
    old=panel
    if version=='v2':
        assert sha(PIN)=='5b85acfaadf5c03ac47bc07bd898e37bdaf6146b4d46d759e04bf5282704c6d4'
        evidence=json.loads(PIN.read_bytes());panel=apply(old,evidence)
    else:assert version=='v1'
    legs={}; by=defaultdict(list)
    for r in panel:by[r['symbol']].append(r)
    with gzip.open(OUT/'quotes.jsonl.gz','rt') as f:
        for sym,iterator in groupby(map(json.loads,f),key=lambda b:b['s']):
            blocks=list(iterator);starts=[b['lo'] for b in blocks]; prev=0
            for b in blocks:
                assert prev<=b['lo']<b['hi'];prev=b['hi'];t=b['lo']
                for at,bid,ask in b['ticks']:
                    assert t<=at<b['hi'] and 0<bid<=ask and isfinite(ask);t=at
            agg=cap['stats'][sym];assert (len(blocks),sum(b['covered'] for b in blocks),sum(len(b['ticks']) for b in blocks))==(agg['chunks'],agg['certified'],agg['ticks'])
            step=Decimal(str(cap['tick_size'][sym])) if sym in cap['tick_size'] else None
            for r in by[sym]:
                assert r['id'] not in legs
                pair=[side_run(r,side,blocks,starts,step) for side in (r['side'],'short' if r['side']=='long' else 'long')]
                if all('entry_ms' in x for x in pair):assert pair[0]['entry_ms']==pair[1]['entry_ms'] and pair[0]['risk']==pair[1]['risk']
                if version=='v2':assert all(x.get('entry_ms',r['trigger'])>=r['trigger']>=r['model_event_ceil_ms'] for x in pair)
                legs[r['id']]=pair
    assert len(legs)==len(panel); byid={r['id']:r for r in panel}
    files['legs.csv']=csvbytes([{**byid[i],'arm':s,**x} for i in byid for s,x in zip(('original','inverse'),legs[i])])
    files['coverage.csv']=csvbytes([{**r,'paired':all(x['known'] for x in legs[r['id']]),
                               'original_status':legs[r['id']][0]['reason'],'inverse_status':legs[r['id']][1]['reason']} for r in panel])
    sums={}; micro={};capacity=[]
    for key,rows in [('entered',[r for r in panel if r['entered']]),('refused',[r for r in panel if not r['entered']]),('all',panel)]:
        sets={'pool':rows,'one_per_symbol':select(rows,lambda r:r['symbol']),'one_global':select(rows,lambda r:'all')}
        if version=='v2':
            old_rows=[r for r in old if key=='all' or r['entered']==(key=='entered')]
            for name,fn in [('one_per_symbol',lambda r:r['symbol']),('one_global',lambda r:'all')]:
                old_ids={r['id'] for r in select(old_rows,fn)};new_ids={r['id'] for r in sets[name]}
                for r in rows:
                    i=r['id'];capacity.append(dict(cohort=key,rule=name,id=i,v1=i in old_ids,v2=i in new_ids,paired_v2=all(x['known'] for x in legs[i])))
        sets.update({'day:'+k:[r for r in rows if r['date']==k] for k in sorted({r['date'] for r in rows})})
        sets.update({'family:'+k:[r for r in rows if r['family']==k] for k in sorted({r['family'] for r in rows})})
        sets.update({'ev:'+tag:[r for r in rows if fn(r['ev'])] for tag,fn in [('negative',lambda x:x<0),('zero',lambda x:x==0),('positive',lambda x:x>0)]})
        sums[key]={k:cohort(rr,legs) for k,rr in sets.items()}
        paired=[r for r in rows if all(x['known'] for x in legs[r['id']])];micro[key]={}
        for j,s in enumerate(('original','inverse')):
            xs=[legs[r['id']][j] for r in paired];stops=[x['stop_gap_r'] for x in xs if x['reason']=='stop']
            micro[key][s]={'exits':dict(Counter(x['reason'] for x in xs)),'spread_mean_r':mean(x['spread_r'] for x in xs) if xs else None,
                          'mean_bp':mean(x['bp'] for x in xs) if xs else None,'stop_gap_mean_r':mean(stops) if stops else None,
                          'stop_gap_max_r':max(stops,default=None),'lag_median_ms':median(x['entry_lag_ms'] for x in xs) if xs else None,
                          'missing':dict(Counter(legs[r['id']][j]['reason'] for r in rows if not legs[r['id']][j]['known']))}
    actual=csvrows('entrees-verifiees.csv'); ad=[]
    assert all(x['net_eur'] for x in actual)
    for r in actual:
        i=int(r['id']); x=legs[i][0]; real=float(r['entry_price']); bp=((x['entry']-real)/real*1e4*(1 if r['action']=='long' else -1)) if 'entry' in x else None
        ad.append(dict(id=i,symbol=r['instrument'],entry_utc=r['entry_utc'],fill=real,replay=x.get('entry'),adverse_diff_bp=bp,
                       actual_net_eur=float(r['net_eur']),commission=float(r['commission_eur']),swap=float(r['swap_eur']),fee=float(r['fee_eur']),
                       actual_exit_reason=r['exit_reason'],actual_exit_utc=r['exit_utc']))
    files['deal_reference.csv']=csvbytes(ad);diffs=[x['adverse_diff_bp'] for x in ad if x['adverse_diff_bp'] is not None]; net=[x['actual_net_eur'] for x in ad]
    real={'n':len(net),'wins':sum(x>0 for x in net),'pf':pf(net),'net_eur':sum(net),'with_quote':len(diffs),
          'median_adverse_diff_bp':median(diffs) if diffs else None,'median_abs_diff_bp':median(abs(x) for x in diffs) if diffs else None,
          'max_abs_diff_bp':max(map(abs,diffs),default=None),**{k:sum(x[k] for x in ad) for k in ('commission','swap','fee')}}
    summary={'cohorts':sums,'execution':micro,'actual':real,'upstream_sha256':INPUTS}
    if version=='v2':
        assert sha(OUT/'legs.csv')=='768f7bcd96334af851b3588e4f8d5677391aae0423323a37b2736b577056f977'
        with (OUT/'legs.csv').open(newline='') as f:prev={(int(x['id']),x['arm']):x for x in csv.DictReader(f)}
        evid={r['id']:r for r in evidence['rows']};impact=[]
        for r in panel:
            i=r['id'];e=evid[i];v1=prev[i,'original'];v2=legs[i][0];p1=all(prev[i,k]['known']=='True' for k in ('original','inverse'));p2=all(x['known'] for x in legs[i]);a=int(v1['entry_ms']) if v1['entry_ms'] else None;b=v2.get('entry_ms');last=ceil_ms(max(x['response']['ts'] for x in e['roles'].values()))
            line=dict(id=i,symbol=r['symbol'],entered=r['entered'],trigger_v1=int(v1['trigger']),trigger_v2=r['trigger'],last_response_ceil_ms=last,
                      event_ceil_ms=r['model_event_ceil_ms'],fill_v1=a,fill_v2=b,v1_paired=p1,v2_paired=p2,
                      v1_before_response=a<last if a is not None else None,v1_before_decision=a<r['model_event_ceil_ms'] if a is not None else None)
            for ix,k in enumerate(('original','inverse')):
                y=prev[i,k];z=legs[i][ix];line.update({f'{k}_v1_r':y['r'],f'{k}_v2_r':z.get('r'),f'{k}_delta_r':z['r']-float(y['r']) if p1 and p2 else None})
            impact.append(line)
        files['impact.csv']=csvbytes(impact);files['capacity.csv']=csvbytes(capacity)
        summary.update(version='v2',evidence_sha256=sha(PIN),amendment_sha256=sha(OUT/'AMENDEMENT_V2.md'))
    files['summary.json']=json.dumps(summary,indent=1,allow_nan=False).encode();return files

def output(files,reference,new_dir=None):
    if new_dir is None:
        for name,data in files.items():
            if (reference/name).read_bytes()!=data:raise ValueError(f'Replay differs from frozen bytes: {reference/name}')
        print(f'{len(files)} regenerated files match {reference.name} (read-only).')
    else:
        new_dir.mkdir()  # exclusive reservation, even an empty existing directory is refused
        for name,data in files.items():
            with (new_dir/name).open('xb') as f:f.write(data)

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--version',choices=['v1','v2'],default='v2');ap.add_argument('--new-dir',type=Path);a=ap.parse_args()
    if a.new_dir is not None and a.new_dir.exists():ap.error('--new-dir must not already exist')
    output(artifacts(a.version),OUT if a.version=='v1' else OUT/'v2',a.new_dir)

if __name__=='__main__':main()
