"""Replay hors ligne du protocole gelé ; aucun apprentissage ni appel courtier."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'missingness'))
from audit import catalog, orig  # Lecture seule, aucune sortie de l'audit A2.

PROTOCOL = '50f0ff278c764b6ce4cc8d35098ebb38858b1e677b2dc340c33958a3a0700700'
N = 10_000
ARMS = ('local','heure','separe','consensus','cash','placebo','placebo_avant_fills')
COLUMNS = ('brut','spread','glissement','net','stress_2_5','stress_3')


def side(p):
    return 1 if p[0] >= p[1] else -1


def cell(r):
    return r['week'], r['hour']


def actionbook(rows):
    by = defaultdict(Counter)
    for r in rows:
        by[cell(r)][r['cons']] += 1
    return {k:(c[1]/c.total(), c[-1]/c.total()) for k,c in by.items()}


def payoff(weights, q):
    # All four prices are EUR/USD. We trade the same EUR amount across all arms.
    buy,sell = weights; b0,a0,b1,a1 = q
    gross = N*(buy-sell)*((a1+b1)-(a0+b0))/2
    quote = N*(buy*(b1-a0) + sell*(b0-a1))
    per_bp = N*(buy*(b1+a0)+sell*(b0+a1))/10_000
    return [gross,gross-quote,2*per_bp,quote-2*per_bp,quote-2.5*per_bp,quote-3*per_bp]


def weights(r, primary, prefill):
    vote=lambda s:(int(s==1),int(s==-1))
    a,b=vote(r['sl']),vote(r['sh'])
    return [a,b,tuple((i+j)/2 for i,j in zip(a,b)),vote(r['cons']),(0,0),primary[cell(r)],prefill[cell(r)]]


def dots(rows):
    return dict(armed=len(rows),local=dict(Counter(r['sl'] for r in rows)),
                heure=dict(Counter(r['sh'] for r in rows)),consensus=dict(Counter(r['cons'] for r in rows)),
                local_ties=sum(r['p1'][0]==r['p1'][1] for r in rows),
                heure_ties=sum(r['heure'][0]==r['heure'][1] for r in rows))


def clusters(key, scored, usd, bp):
    # n × arms × measures. Reuse exactly the same block counts for every contrast.
    labels = sorted({r[key] for r in scored}); groups=[[j for j,r in enumerate(scored) if r[key]==s] for s in labels]
    counts=np.array([len(g) for g in groups]); u=np.stack([usd[g].sum(axis=0) for g in groups]); b=np.stack([bp[g].sum(axis=0) for g in groups]); k=len(groups)
    rng=np.random.default_rng(23); draws=rng.multinomial(k,np.ones(k)/k,size=10_000); denom=draws@counts
    U=np.einsum('jg,gam->jam',draws,u)/denom[:,None,None]; B=np.einsum('jg,gam->jam',draws,b)/denom[:,None,None]
    desc={s:dict(n=int(n),net_usd={a:float(p) for a,p in zip(ARMS,row[:,3])}) for s,n,row in zip(labels,counts,u)}
    compare=[(a,'cash',3) for a in ARMS if a!='cash']+[(a,'cash',4) for a in ('separe','consensus')]+[
             ('consensus','separe',3),('consensus','local',3),('consensus','heure',3),
             ('consensus','placebo',0),('consensus','placebo',3),('consensus','placebo_avant_fills',3)]
    out={}
    for arm,ref,m in compare:
        i,j=ARMS.index(arm),ARMS.index(ref); delta=u[:,i,m]-u[:,j,m];x=U[:,i,m]-U[:,j,m];y=B[:,i,m]-B[:,j,m]
        out[f'{arm}-{ref}:{COLUMNS[m]}']=dict(mean_usd=float(delta.sum()/counts.sum()),
                ci_usd=np.quantile(x,[.025,.975]).tolist(),mean_bp=float((b[:,i,m]-b[:,j,m]).sum()/counts.sum()),
                ci_bp=np.quantile(y,[.025,.975]).tolist(),positive=int((delta>1e-9).sum()),blocks=k)
    return dict(blocks=desc,comparisons=out)


def main():
    assert hashlib.sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest()==PROTOCOL
    rows,_,hashes,match=catalog(); test=orig.read('test.json.gz'); point=test['point']
    fills={}
    for day in test['days']:
        tks=day['ticks']; stamps=[v[0] for v in tks]; lo=day['day']+7*orig.HOUR
        for t in range(lo,lo+9*orig.HOUR+1,orig.Q):
            fills[t]=orig.snapshot(t,tks,point,stamps)['fill']
    for r in rows:
        r['day']=r['utc'][:10]; r['sh']=side(r['heure'])
        if r['p1'] is not None:
            r['sl']=side(r['p1']); r['cons']=r['sl'] if r['sl']==r['sh'] else 0
    paired=[r for r in rows if r['p1'] is not None]
    # Only quote availability, never label category, defines the scored panel.
    scored=[r for r in paired if fills[r['at']] is not None and fills[r['at']+orig.Q] is not None]
    missing=[r for r in paired if fills[r['at']] is None or fills[r['at']+orig.Q] is None]
    pb,all_pb=actionbook(scored),actionbook(paired); data=[]; units=[]; coeff=[]; ledger={}
    spe=slip=0.; adv=Counter(); cnt_agree=Counter(); impact=defaultdict(list)
    orig_preds={r['at']:r for r in orig.read('predictions.json')}
    for r in scored:
        at=r['at']; en,ex=fills[at],fills[at+orig.Q]; prices=(en[1]*point,en[2]*point,ex[1]*point,ex[2]*point)
        assert (r['entry_ms'],r['exit_ms'])==(en[0],ex[0]); mid=(prices[0]+prices[1])/2
        W=weights(r,pb,all_pb); arr=np.array([payoff(w,prices) for w in W]); ai=ARMS.index('consensus'); si=ARMS.index('separe')
        for flag,w,den in ((0,(1,0),prices[1]),(1,(0,1),prices[0])):
            test_arm=payoff(w,prices)
            for m,field in ((3,'bp'),(4,'stress_bp')):
                assert abs(test_arm[m]*10_000/(N*den)-orig_preds[at][field][flag])<1e-10
        assert abs(arr[si,0]-arr[ai,0])<1e-9
        assert np.allclose(arr[si],(arr[0]+arr[1])/2,atol=1e-9,rtol=0)
        if r['cons']==0:
            b0,a0,b1,a1=prices
            saved_sp=N*((a0-b0)+(a1-b1))/2
            saved_sl=N*2e-4*(a0+b0+a1+b1)/2
            assert abs(saved_sp+saved_sl+arr[si,3])<1e-8
            spe+=saved_sp;slip+=saved_sl
        else:
            assert np.allclose(arr[si],arr[ai],rtol=0,atol=1e-9)
        cnt_agree[(r['cons']!=0,r['y'])]+=1
        impact['accord' if r['cons']!=0 else 'desaccord'].append(arr)
        for j,a in enumerate(ARMS[:4]):
            adv[(a,'positive')]+=int(arr[j,3]>1e-9)
            adv[(a,'negative')]+=int(arr[j,3]<-1e-9)
        data.append(arr);units.append([sum(w) for w in W]);coeff.append(10_000/(N*mid))
        ledger[at]=dict(bid_0=en[1],ask_0=en[2],bid_1=ex[1],ask_1=ex[2],
              placebo_long=W[5][0],placebo_short=W[5][1],
              **{a+'_usd':float(v) for a,v in zip(ARMS,arr[:,3])})
    usd=np.stack(data); bp=usd*np.array(coeff)[:,None,None]; qty=np.array(units)
    assert abs(qty[:,3].sum()-qty[:,5].sum())<1e-8
    assert all(abs(sum(1 for r in scored if cell(r)==k and r['cons']==s)-sum(cell(r)==k for r in scored)*pb[k][j])<1e-9
               for k in pb for j,s in enumerate((1,-1)))
    totals={};n=len(scored)
    for j,a in enumerate(ARMS):
        agg=usd[:,j,:].sum(axis=0); mean=bp[:,j,:].mean(axis=0); active=float(qty[:,j].sum())
        tickets=(4*n if a=='separe' else 2*active)  # Placebos: expected tickets, not simultaneous fractional books.
        totals[a]=dict(orders_roundtrip_equivalent=active,active_coverage=active/n,tickets=tickets,
                       turnover_eur=2*N*active,totals_usd=dict(zip(COLUMNS,agg.tolist())),
                       mean_bp_per_opportunity=dict(zip(COLUMNS,mean.tolist())),net_usd_per_opportunity=float(agg[3]/n),
                       net_usd_per_full_roundtrip=float(agg[3]/active) if active else None,
                       break_even_slip_bp_per_fill=float((agg[0]-agg[1])/(agg[2]/2)) if agg[2] else None,
                       signs=({k:adv[a,k] for k in ('positive','negative')} if a in ARMS[:4] else None))
    candidates=[r for r in rows if r['p1'] is None]
    sparse=Counter(r['cons'] for r in missing); rnet=totals['consensus']['totals_usd']['net']
    result=dict(protocol_sha256=PROTOCOL, panel=hashes, original_probability_max_error=match,lot=len(rows),paired=len(paired),scored=n,
            unknown_pair=len(missing),no_p1=len(candidates),no_p1_with_two_fills=sum(r['y'] is not None for r in candidates),
            observed_classes=dict(Counter(r['y'] for r in scored)),intentions=dots(paired),executables=dots(scored),unknown=dots(missing),
            agreement_by_label={k:dict((y,cnt_agree[b,y]) for y in orig.CLASSES) for b,k in ((True,'accord'),(False,'desaccord'))},
            per_hour={h:dict(prevues=dots([r for r in paired if r['hour']==h]),cotables=dots([r for r in scored if r['hour']==h])) for h in sorted({r['hour'] for r in paired},key=int)},
            arms=totals,attribution=dict(spread_saved_usd=spe,slippage_saved_usd=slip,
                 cancelled_turnover_eur=2*N*(n-totals['consensus']['orders_roundtrip_equivalent']),
                 by_state_totals={k:{a:dict(zip(COLUMNS,t.tolist())) for a,t in zip(ARMS,np.stack(lst).sum(axis=0))} for k,lst in impact.items()}),
            incomplete_active_break_even_usd_per_consensus=(-rnet/(sparse[1]+sparse[-1]) if sparse[1]+sparse[-1] else None),
            daily=clusters('day',scored,usd,bp),weekly=clusters('week',scored,usd,bp))
    cs=result['weekly']['comparisons'];result['passes_profit']=(rnet>0 and totals['consensus']['totals_usd']['stress_2_5']>0 and cs['consensus-cash:net']['ci_usd'][0]>0)
    result['passes_directional_contrast']=all(cs['consensus-placebo:'+k]['ci_usd'][0]>0 for k in ('brut','net'))
    (HERE/'outputs.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    z=[]
    for r in rows:
        en,ex=fills[r['at']],fills[r['at']+orig.Q]
        x=dict(utc=r['utc'],etat=('sans_prevision_locale' if r['p1'] is None else 'mesurable' if r['at'] in ledger else 'fill_inconnu'),
             p_local_achat=r['p1'][0] if r['p1'] else None,p_local_vente=r['p1'][1] if r['p1'] else None,
             p_heure_achat=r['heure'][0],p_heure_vente=r['heure'][1],local=r.get('sl'),heure=r['sh'],consensus=r.get('cons'),
             issue_observable=r['y'],entry_ms=r['entry_ms'],exit_ms=r['exit_ms'],
             bid_0=en[1] if en else None,ask_0=en[2] if en else None,bid_1=ex[1] if ex else None,ask_1=ex[2] if ex else None,
             cash_usd=0.,consensus_usd=0. if r.get('cons')==0 else None)
        x.update(ledger.get(r['at'],{})); z.append(x)
    fields=list(dict.fromkeys(k for x in z for k in x))
    with (HERE/'outputs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(z)
    print(n,'opportunités. Net et stress USD :',[(a,round(v['totals_usd']['net'],2),round(v['totals_usd']['stress_2_5'],2)) for a,v in totals.items()]);print('Accord cotable / total :',result['executables']['consensus'],result['intentions']['consensus']);print('Rentabilité / information :',result['passes_profit'],result['passes_directional_contrast'])


if __name__=='__main__':
    main()
