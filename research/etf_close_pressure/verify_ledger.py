"""Independent checks from persisted day-level evidence; standard library, no write operations."""
import csv,hashlib,json,math
from collections import Counter
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from statistics import median

P=Path(__file__).resolve().parent
def load(n):
    with (P/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def near(x,y,tol=1e-7):assert math.isclose(float(x),float(y),rel_tol=1e-12,abs_tol=tol),(x,y)

def verify():
    score=json.loads((P/'scores.json').read_bytes()); days=load('daily.csv'); raw=load('funds/fund_assets.csv'); quotes={r['date']:r for r in load('quotes/broker.csv')};weights={'UPRO':6,'SSO':2,'SH':2,'SDS':6,'SPXU':12}
    for name,h in score['hashes'].items():assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h
    assert len(days)==len(set(r['date'] for r in days))==1496
    cal={r['date']:r for r in load('xnys.csv')};calendar=sorted(k for k,v in cal.items() if v['full']=='1');si={d:i for i,d in enumerate(calendar)};spy={r['date']:r for r in load('volume/spy.csv')}
    # Independent reconstruction: use the exact preceding 20 scheduled full dates by index.
    # Includes days with missing RV; excludes today's volume even if available in the file.
    for r in days:
        i=si[r['date']];hist=[spy.get(k,{}) for k in calendar[max(0,i-20):i]]
        if len(hist)==20 and all(x.get('close_minutes')=='15' and x.get('close_dollar_volume') for x in hist):
            near(median([D(x['close_dollar_volume']) for x in hist]),r['v'])
        else:assert not r['v']
    dev=[r for r in days if r['phase']=='dev' and not r['signal_missing']]
    for key,col in [('etf','pressure'),('mom','amplitude'),('liq','amplitude_volume')]:
        if dev:
            v=sorted(float(r[col]) for r in dev);j,rem=divmod(4*(len(v)-1),5);q=(v[j]*(5-rem)+v[min(len(v)-1,j+1)]*rem)/5
            near(q,score['thresholds'][key],tol=max(1e-25,abs(q)*1e-12))
    opens=Counter(); totals=Counter(); bydate={}
    for r in days:
        if r['signal_missing']:continue
        d=r['date'];k=0
        for t,m in weights.items():
            pub,asof=r[t+'_public'],r[t+'_asof'];assert asof<=pub<d
            assert (date.fromisoformat(d)-date.fromisoformat(asof)).days<=180
            latest=max((a['asof'],a['public_date']) for a in raw if a['ticker']==t and a['public_date']<d and a['asof']<=a['public_date'])
            assert (asof,pub)==latest
            k+=D(r[t+'_assets'])*m
        near(k,r['K']);near(k*D(r['r']),r['D']);near(abs(float(r['D']))/float(r['v']),r['pressure'])
        for policy,col in [('etf','pressure'),('mom','amplitude'),('liq','amplitude_volume')]:assert (float(r[col])>score['thresholds'][policy])==(r[policy]=='True')
        if r['quote_ok']!='True':continue
        b=quotes[d];side=int(r['side']);bydate[d]=r
        for scenario,n,slip,fee in [('base',1,D('0.00005'),0),('stress',2,D('0.0001'),1)]:
            read=lambda leg,c: D(b[f'{leg}{n}_{c}']);mid=(read('en','ask')+read('en','bid'))/2
            buy,sell=(read('en','ask'),read('ex','bid')) if side==1 else (read('ex','ask'),read('en','bid'))
            delta=float(((1-slip)*sell-(1+slip)*buy)*10000/mid-fee) if side else 0.
            near(delta,r[scenario]);
            for name in ('etf','mom','liq','cash'):
                if r[name]=='True':
                    totals[r['phase'],name,scenario]+=delta
                    if scenario=='base':opens[r['phase'],name]+=1
    for ph in ('dev','test'):
        for key,s in score[ph]['policies'].items():
            assert s['n']==opens[ph,key]
            for scenario in ('base','stress'):near(totals[ph,key,scenario],s[scenario]['sum_bp'])
    pairs=load('matched.csv');assert len({r['xdate'] for r in pairs})==len({r['cdate'] for r in pairs})==len(pairs)
    for r in pairs:
        a,b=bydate[r['xdate']],bydate[r['cdate']];assert a['etf']=='True' and b['etf']=='False' and a['side']==b['side']
        assert abs(abs(float(a['r']))-abs(float(b['r'])))<=.0025
        assert all(2/3<=abs(float(a[c])/float(b[c]))<=1.5 for c in ('r','rv','v'))
        near(float(a['base'])-float(b['base']),r['delta_bp'])
    print('Verified source hashes, as-of vintages, train-only thresholds, native long/short cash flows, all policy totals,',len(pairs),'matched pairs on',len(bydate),'priced dates.')

if __name__=='__main__':verify()
