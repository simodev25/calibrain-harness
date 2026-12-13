"""Replay only the pinned boundary archive; Python 3.9+ and numpy; no MT5 or network."""
import csv, gzip, hashlib, io, json, math
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import NormalDist
import numpy as np
from calendar_fx import CLOCKS, HERE, PIN, SYMBOLS, anchor, dates, digest, offset, pin

ARMS={'fix':('16:05','17:05',1),'plac':('14:35','15:35',1),'opp':('16:05','17:05',-1),
      'pre':('15:30','16:00',-1),'post':('16:00','16:30',1),'ppre':('14:30','15:00',-1),'ppost':('15:00','15:30',1)}
GROUPS={'x4':('fix','plac','opp'),'diag':('pre','post','ppre','ppost')}
METRICS=('mid','quote','net','stress','stress_fee','usd','usd_stress','usd_stress_fee','coef')
ALL=list(dates());MONTH_END={max(x for x in ALL if x.strftime('%Y-%m')==m) for m in {d.strftime('%Y-%m') for d in ALL}}
def monday(d):return d-timedelta(days=d.weekday())
def weeks(ds):
    a,b=monday(ds[0]),monday(ds[-1]);return [a+timedelta(weeks=i) for i in range((b-a).days//7+1)]

def decode(x):
    if x[0]!='ticks':return None,x[0]
    _,n,prev,p1,q1,p2,q2=x
    def valid(q):return q is None or (0<=q[0]<n and -30000<=q[1]<=32000 and 0<q[2]<=q[3])
    assert all(map(valid,[prev,p1,q1,p2,q2])) and n>0
    if prev is None:return None,'no_pre30'
    assert prev[1]<0
    prices=[]
    for delay,p,q in ((1000,p1,q1),(2000,p2,q2)):
        if q is None:return None,'no_quote_'+str(delay)
        assert p is not None and p[0]+1==q[0] and p[1]<delay<=q[1] and p[0]>=prev[0]
        if q[1]>delay+30000:return None,'late_'+str(delay)
        prices.append((q[2]/1e5,q[3]/1e5))
    assert q2[0]>=q1[0]
    return prices,''

def calc(points,arm):
    a,b,sgn=ARMS[arm];u,v=points[a],points[b]
    def value(i,g):
        bi,ai=u[i];bo,ao=v[i];m=(bi+ai)/2
        e,x=(ai,bo) if sgn==1 else (bi,ao)
        change=sgn*(x-e)-(e+x)*g*1e-4
        return change/m*10000,change*100000,(e+x)/m,m,sgn*((bo+ao)/2-m)/m*10000
    q=value(0,0); net=value(0,2); stress=value(1,3)
    return dict(zip(METRICS,(q[4],q[0],net[0],stress[0],stress[0]-1,net[1],stress[1],stress[1]-10*stress[3],q[2])))

def load():
    pin();manifest=json.loads((HERE/'capture.json').read_text());assert manifest['protocol_sha256']==PIN and manifest['same_demo_before_after'] and manifest['account']['mode']=='demo'
    assert digest(HERE/'capture.py')==manifest['extractor_sha256'] and digest(HERE/'calendar_fx.py')==manifest['calendar_sha256']
    assert tuple(manifest['columns'])==CLOCKS
    obs={};missing=defaultdict(Counter)
    for f,sha in sorted(manifest['months'].items()):
        path=HERE/'boundaries'/f;assert digest(path)==sha
        for line in gzip.open(path,'rt'):
            r=json.loads(line);d=date.fromisoformat(r['d']);s=r['s'];assert d.isoformat()[:7]==f[:7] and (d,s) not in obs
            assert r['utc0']==anchor(d,CLOCKS[0]) and r['shift']==offset(r['utc0']) and r['raw0']==r['utc0']+r['shift'] and len(r['b'])==len(CLOCKS)
            pts={}; reasons={}
            for h,z in zip(CLOCKS,r['b']):pts[h],reasons[h]=decode(z)
            arms={}
            for group,names in GROUPS.items():
                fails={reasons[h] for a in names for h in ARMS[a][:2] if pts[h] is None}
                if fails:
                    missing[s,group,'test' if d.year>=2023 else 'dev']['+'.join(sorted(fails))]+=1;continue
                for a in names: arms[a]=calc(pts,a)
                if group=='diag':
                    for total,pre,post in [('both','pre','post'),('pboth','ppre','ppost')]:arms[total]={k:arms[pre][k]+arms[post][k] for k in METRICS}
            obs[d,s]=arms
    assert set(obs)=={(d,s) for d in ALL for s in SYMBOLS}
    return obs,missing

def matrix(ds):
    ws=weeks(ds);n=len(ws);rnd=np.random.default_rng(1605)
    nrep=19999;blk=4
    start=rnd.integers(n,size=(nrep,math.ceil(n/blk)))
    ids=((start[:,:,None]+np.arange(blk))%n).reshape(nrep,-1)[:,:n]
    weights=np.zeros((nrep,n),dtype=np.int16);np.add.at(weights,(np.arange(nrep)[:,None],ids),1)
    return ws,weights.astype(float)

def infer(values,ws,weights):
    k={w:i for i,w in enumerate(ws)};a=np.zeros(len(ws));counts=np.zeros(len(ws));
    for d,x in values:
        j=k[monday(d)];a[j]+=x;counts[j]+=1
    if not len(values):return None
    theta=float(a.sum()/counts.sum());den=weights@counts;valid=den>0;rep=(weights@a)[valid]/den[valid]
    L,U=np.quantile(rep,[.025,.975]);lb=float(np.quantile(rep,.05));ub=float(np.quantile(rep,.95));p=(1+int(np.sum(rep-theta>=theta)))/(len(rep)+1)
    return dict(mean=theta,ci=[float(L),float(U)],lo95=lb,hi95=ub,p=p,se=float(rep.std(ddof=1)),weeks=int(np.sum(counts>0)),replicates=len(rep))

def summarize(obs,missing,s,ds,label,boot):
    result={}; ws,W=boot
    for arm in (*ARMS,'both','pboth'):
        rows=[(d,obs[d,s][arm]) for d in ds if arm in obs[d,s]]
        if not rows:result[arm]=dict(n=0);continue
        m={k:float(np.mean([x[k] for _,x in rows])) for k in METRICS};n=len(rows);w=len({monday(d) for d,x in rows});usd=sum(x['usd'] for d,x in rows)
        m.update(n=n,w=w,usd_total=usd,usd_week=usd/w,usd_stress_total=sum(x['usd_stress'] for d,x in rows),usd_fee_total=sum(x['usd_stress_fee'] for d,x in rows),break_total=m['quote']/m['coef'],break_add=m['net']/m['coef']);result[arm]=m
    diffs={}
    contrasts=[('fix_mid','fix',None,'mid'),('fix_quote','fix',None,'quote'),('fix_net','fix',None,'net'),('fix_stress','fix',None,'stress'),('fix_fee','fix',None,'stress_fee'),('fix_minus_plac','fix','plac','net'),('fix_minus_opp','fix','opp','net'),('diag_minus_plac','both','pboth','net'),('plac_net','plac',None,'net'),('opp_net','opp',None,'net')]
    for n,a,b,key in contrasts+[(a+'_net',a,None,'net') for a in ('pre','post','both','ppre','ppost','pboth')]:
        rows=[(d,obs[d,s][a][key]-(obs[d,s][b][key] if b else 0)) for d in ds if a in obs[d,s]];diffs[n]=infer(rows,ws,W)
    subgroup={}
    for name,subset in [(str(y),[d for d in ds if d.year==y]) for y in sorted({d.year for d in ds})]+[('fin_mois',[d for d in ds if d in MONTH_END]),('autres',[d for d in ds if d not in MONTH_END])]:
        active=[obs[d,s] for d in subset if 'fix' in obs[d,s]];n=len(active)
        subgroup[name]=dict(n=n,eligible=len(subset),**({k:float(np.mean([r['fix'][k] for r in active])) for k in ('mid','net','stress')} if n else {}))
    p=max(diffs['fix_minus_plac']['p'],diffs['fix_minus_opp']['p']) if result['fix']['n'] else None
    return dict(eligible=len(ds),weeks_planned=len(ws),arms=result,stats=diffs,month_year=subgroup,missing={g:dict(missing[s,g,label]) for g in GROUPS},p_holm=None if p is None else min(1.,20*p))

def offline():
    obs,missing=load();results={}
    seq={'dev':[d for d in ALL if d.year<2023],'test':[d for d in ALL if d.year>=2023]};boot={k:matrix(ds) for k,ds in seq.items()}
    for s in SYMBOLS:
        z={k:summarize(obs,missing,s,ds,k,boot[k]) for k,ds in seq.items()};N=NormalDist();pows={}
        for k in ('fix_minus_plac','fix_minus_opp'):
            stat=z['dev']['stats'][k]
            if stat and stat['se']>0:
                se=stat['se']*math.sqrt(z['dev']['weeks_planned']/z['test']['weeks_planned']);pows[k]=N.cdf(.5/se-N.inv_cdf(1-.05/20))
        z['planned_power']=pows;results[s]=z
    text=io.StringIO(newline='');w=csv.writer(text,lineterminator='\n');w.writerow(['date','symbol','arm',*METRICS]);
    for (d,s),arms in sorted(obs.items()):
        for a,r in arms.items():w.writerow([d,s,a,*[f'{r[k]:.9f}' for k in METRICS]])
    blob=text.getvalue().encode();(HERE/'daily.csv.gz').write_bytes(gzip.compress(blob,mtime=0));results['daily_uncompressed_sha256']=hashlib.sha256(blob).hexdigest();(HERE/'summary.json').write_text(json.dumps(results,indent=2,allow_nan=False,ensure_ascii=False)+'\n');return results

if __name__=='__main__':
    results=offline()
    for s in SYMBOLS:
        for k in ('dev','test'):
            z=results[s][k];print(s,k,z['eligible'],'dates, fix :',z['arms']['fix'],'écarts',z['stats']['fix_minus_plac'],z['stats']['fix_minus_opp'],'Holm',z['p_holm'])
        print('puissance',results[s]['planned_power'])
