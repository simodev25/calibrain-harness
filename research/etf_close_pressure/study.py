"""Offline X21 replay. No network or broker access. Default mode verifies frozen outputs."""
from __future__ import annotations
import argparse,csv,hashlib,io,json,math
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from statistics import median
import numpy as np
from core import LEV, boundary, demand, lag_volume, latest, match, net_bp

HERE=Path(__file__).resolve().parent
PIN='04df120bff6c2d8b3177a065abf74a268fd533bc676b0603b5fd0ec243d65993'
POL={'etf':'ETF', 'mom':'momentum', 'liq':'momentum_volume', 'cash':'cash'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def dated(p):
    rs=rows(p); out={date.fromisoformat(x['date']):x for x in rs}; assert len(out)==len(rs);return out
def val(x,k):
    s=x.get(k)
    if s in ('',None): return None
    v=float(s);return v if math.isfinite(v) else None
def csv_bytes(data):
    o=io.StringIO();w=csv.DictWriter(o,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data);return o.getvalue().encode()


def ready(spy,quote,assets,calendar):
    days=[d for d,z in sorted(calendar.items()) if z['full']=='1']
    volumes={d:val(x,'close_dollar_volume') for d,x in spy.items() if x.get('close_minutes')=='15' and x.get('scheduled_minutes')=='390'}
    sessions=sorted(calendar);previous=dict(zip(sessions[1:],sessions[:-1]))
    lagged=lag_volume(days,volumes);out=[]
    for d in days:
        if not 2020<=d.year<=2025:continue
        x=spy.get(d,{}); c=quote.get(d,{}); z={'date':str(d),'phase':'dev' if d.year<=2022 else 'test'}
        feat={k:latest(assets,k,d) for k in LEV}
        a={k:feat[k][2] for k in LEV if feat[k]}
        p0,p1,rv=val(x,'prev_close'),val(x,'price_1545'),val(x,'rv');v=lagged[d]
        if x:
            assert x['prev_date']==str(previous[d]) and x['scheduled_minutes']=='390'
            if p0 and p1:assert abs(p1/p0-1-float(x['ret_1545']))<1e-11
        z.update(v=v,rv=rv,r=p1/p0-1 if p1 and p0 and p0>0 and p1>0 else None)
        for k,f in feat.items():
            if f:
                z[k+'_asof'],z[k+'_public'],z[k+'_assets']=str(f[0]),str(f[1]),f[2]
        errors=[]
        if len(a)!=len(LEV):errors.append('assets')
        if not v:errors.append('trailing_volume')
        if z['r'] is None:errors.append('return')
        if rv is None or rv<=0:errors.append('rv')
        z['signal_missing']=';'.join(errors)
        if not errors:
            z['K']=demand(a,1);z['D']=z['K']*z['r'];z['pressure']=abs(z['D'])/v
            z['amplitude']=abs(z['r']);z['amplitude_volume']=z['amplitude']/v
            z['side']=int(np.sign(z['r']));z['oldest_age_days']=max((d-f[0]).days for f in feat.values())
        legs={k:boundary(c,d,k) for k in ('en1','ex1','en2','ex2')}
        z['quote_missing']=';'.join(k for k,q in legs.items() if not q)
        z['quote_ok']=not z['quote_missing'];z['base_entry_seen']=bool(legs['en1']);z['base_exit_seen']=bool(legs['ex1'])
        if z['quote_ok'] and not errors:
            quotes={i:legs[f'en{i}']+legs[f'ex{i}'] for i in (1,2)}
            s=z['side'];b0,a0,b1,a1=quotes[1];z['en_spread_bp']=(a0-b0)*20000/(a0+b0)
            z['mid']=s*((b1+a1)/(b0+a0)-1)*10000;z['sides']=net_bp(s,quotes[1],0,0) if s else 0.
            z['base']=net_bp(s,quotes[1],.5,0) if s else 0.;z['stress']=net_bp(s,quotes[2],1,1) if s else 0.
        out.append(z)
    return out


def timed_ci(rows, vectors):
    # Same 4-week moving-block draws for all series; each arm is (numerator, denominator).
    # Different matched dates may receive different weights, unlike treating both as one day.
    if not rows:return {}
    ds=[date.fromisoformat(r['date']) for r in rows]; start=ds[0]-timedelta(days=ds[0].weekday());weeks=np.array([(d-start).days//7 for d in ds]);n=weeks.max()+1
    rng=np.random.default_rng(2145);idx=((rng.integers(n,size=(10000,(n+3)//4,1))+np.arange(4))%n).reshape(10000,-1)[:,:n]
    def boot(a):return np.bincount(weeks, weights=a,minlength=n)[idx].sum(axis=1)
    results={}
    for key,terms in vectors.items():
        vals=np.zeros(len(idx));point=0.
        for sign,nums,dens in terms:
            den=boot(dens);vals+=sign*np.divide(boot(nums),den,out=np.full_like(den,np.nan),where=den>0)
            if sum(dens)==0:point=None;break
            point+=sign*sum(nums)/sum(dens)
        good=vals[np.isfinite(vals)]
        if point is not None and len(good):results[key]={'mean':float(point),'ci95':np.quantile(good,[.025,.975]).tolist(),'valid_draws':len(good)}
    return results


def summarize(allrows):
    dev=[z for z in allrows if z['phase']=='dev' and not z['signal_missing']];keys={'etf':'pressure','mom':'amplitude','liq':'amplitude_volume'}
    thresholds={k:float(np.quantile([z[key] for z in dev],.8)) for k,key in keys.items()} if dev else {}
    for r in allrows:
        if not r['signal_missing'] and thresholds:
            for k,key in keys.items():r[k]=r[key]>thresholds[k]
            r['cash']=False
    sb={'thresholds':thresholds};pairs=[]
    for part in ('dev','test'):
        full=[z for z in allrows if z['phase']==part];vars_=[z for z in full if not z['signal_missing']]
        good=[z for z in vars_ if z['quote_ok'] and 'etf' in z];bad=[z for z in vars_ if not z['quote_ok'] and 'etf' in z]
        s={'planned':len(full),'variables':len(vars_),'common':len(good),'no_price_signals':{k:sum(z[k] for z in bad) for k in POL},'missing_reasons':dict(Counter(z['signal_missing'] for z in full if z['signal_missing'])),'policies':{}};sb[part]=s
        if not good:continue
        s['median_oldest_asset_days']=median(z['oldest_age_days'] for z in vars_);s['max_oldest_asset_days']=max(z['oldest_age_days'] for z in vars_)
        for k in POL:
            acts=[z for z in good if z[k]];p=s['policies'][k]={'n':len(acts),'longs':sum(z['side']>0 for z in acts),'shorts':sum(z['side']<0 for z in acts)}
            for col in ('mid','sides','base','stress'):
                net=sum(z[col] for z in acts);p[col]={'sum_bp':net,'bp_day':net/len(good),'bp_trade':net/len(acts) if acts else None}
            loss=-sum(min(0,z['base']) for z in acts);p['pf']=sum(max(0,z['base']) for z in acts)/loss if loss else None
            curve=np.r_[0.,np.cumsum([z['base'] if z[k] else 0 for z in good])];p['max_dd_fixed_bp']=float((np.maximum.accumulate(curve)-curve).max())
            p['by_year']={yy:sum(z['base'] for z in acts if z['date'][:4]==yy) for yy in sorted({z['date'][:4] for z in good})}
            p['by_side']={str(side):sum(z['base'] for z in acts if z['side']==side) for side in (-1,1)}
        if part!='test':continue
        s['overlap']={k:sum(r['etf'] and r[k] for r in good) for k in ('mom','liq')}
        s['missing_entry_exit']={k:dict(Counter('no_base_entry' if not r['base_entry_seen'] else 'entered_no_base_exit' if not r['base_exit_seen'] else 'stress_only' for r in bad if r[k])) for k in POL}
        s['switch_days']={}
        for k in ('mom','liq'):
            switch={}
            for cat,cond in [('etf_only',lambda r:r['etf'] and not r[k]),('control_only',lambda r:r[k] and not r['etf'])]:
                zz=[z for z in good if cond(z)];switch[cat]={'known':len(zz),'unknown':sum(cond(z) for z in bad),'sum_bp':sum(z['base'] for z in zz)}
            nn=switch['etf_only']['unknown']+switch['control_only']['unknown'];diff=switch['etf_only']['sum_bp']-switch['control_only']['sum_bp'];switch['break_even_signed_bp_per_missing_difference']=-diff/nn if nn else None;s['switch_days'][k]=switch
        # Exposure-attributable evidence depends on overlap/support at similar momentum and liquidity.
        matched=match(good);xidx={i for i,j in matched};cidx={j for i,j in matched};pairs=[{'xdate':good[i]['date'],'cdate':good[j]['date'],'x_bp':good[i]['base'],'c_bp':good[j]['base'],'delta_bp':good[i]['base']-good[j]['base'],**{which+n:good[ii][n] for which,ii in [('x_',i),('c_',j)] for n in ('r','rv','v','K')}} for i,j in matched]
        s['n_pairs']=len(pairs);s['matched_differences']={n:float(np.mean([abs(good[i][n]/good[j][n]-1) for i,j in matched])) for n in ('r','rv','v','K')} if pairs else {}
        s['matched_signed_relative_differences']={n:float(np.mean([good[i][n]/good[j][n]-1 for i,j in matched])) for n in ('r','rv','v','K')} if pairs else {}
        cutoff=s['no_price_signals']['etf'];s['break_even_bp_per_unknown_trade']=-s['policies']['etf']['base']['sum_bp']/cutoff if cutoff else None
        base=np.array([r['base'] for r in good]);flags={k:np.array([r[k] for r in good],int) for k in POL};one=np.ones(len(good));vectors={k:[(1,base*(flags['etf']-flags[k]),one)] for k in ('cash','mom','liq')}
        if pairs:
            m1=np.array([i in xidx for i in range(len(good))]);m0=np.array([i in cidx for i in range(len(good))]);vectors['matched']=[(1,base*m1,m1),(-1,base*m0,m0)]
        s['delta_ci']=timed_ci(good,vectors)
    t=sb['test'];p=t['policies'].get('etf',{});n=p.get('n',0)
    sb['coverage_gate']=(len(dev)>=250 and t['variables']>=400 and t['common']>=.9*t['variables'] and n>=80 and len(pairs)>=max(40,n*.5))
    ci=t.get('delta_ci',{});sb['economic_gate']=bool(all(k in ci and ci[k]['ci95'][0]>0 for k in ('cash','mom','liq')) and ci.get('matched',{}).get('mean',0)>0 and p.get('stress',{}).get('sum_bp',0)>0)
    sb['validated']=sb['coverage_gate'] and sb['economic_gate'];return sb,pairs


def outputs():
    assert sha(HERE/'PROTOCOL.md')==PIN
    files=[HERE/f for f in ('xnys.csv','funds/fund_assets.csv','volume/spy.csv','quotes/broker.csv')]
    a=[(r['ticker'],date.fromisoformat(r['asof']),date.fromisoformat(r['public_date']),float(r['assets_usd'])) for r in rows(files[1])];assert {v[0] for v in a}==set(LEV)
    z=ready(dated(files[2]),dated(files[3]),a,dated(files[0]));s,pairs=summarize(z)
    s['hashes']={str(p.relative_to(HERE)):sha(p) for p in files+[HERE/'PROTOCOL.md',HERE/'study.py',HERE/'core.py']}
    return {'daily.csv':csv_bytes(z),'matched.csv':csv_bytes(pairs) if pairs else b'xdate,cdate,delta_bp\n','scores.json':(json.dumps(s,indent=2,allow_nan=False)+'\n').encode()}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--create',action='store_true');args=parser.parse_args()
    for name,blob in outputs().items():
        p=HERE/name
        if not p.exists() and args.create:
            with p.open('xb') as f:f.write(blob)
        if p.read_bytes()!=blob:raise ValueError(f'{p}: differs from recomputation')
        print(f'{name} {len(blob)} bytes, verified')
