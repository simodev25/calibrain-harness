"""Independent cash-flow and cohort reconstruction from witnesses, no MT5 or numpy."""
import csv,gzip,json,hashlib
from collections import defaultdict
from datetime import date
from calendar_fx import HERE,PIN,SYMBOLS,CLOCKS,dates,digest,pin

def verify():
    pin(); meta=json.loads((HERE/'capture.json').read_text());summary=json.loads((HERE/'summary.json').read_text())
    assert PIN==meta['protocol_sha256'] and meta['account']['server']=='OANDATMS-MT5' and meta['same_demo_before_after']
    blob=gzip.decompress((HERE/'daily.csv.gz').read_bytes());assert hashlib.sha256(blob).hexdigest()==summary['daily_uncompressed_sha256']
    exported={(r['date'],r['symbol'],r['arm']):r for r in csv.DictReader(blob.decode().splitlines())}
    design={'fix':(6,8,1),'opp':(6,8,-1),'plac':(1,4,1),'pre':(3,5,-1),'post':(5,7,1),'ppre':(0,2,-1),'ppost':(2,3,1)}
    assert [CLOCKS[i] for i in (6,8,1,4)]==['16:05','17:05','14:35','15:35']
    def prices(x):
        if x[0]!='ticks' or not x[2]:return None
        rs=[]
        for target,index in [(1000,4),(2000,6)]:
            pre,q=x[index-1:index+1]
            if q is None or not target<=q[1]<=target+30000:return None
            assert pre[1]<target and pre[0]+1==q[0];rs.append(q[2:])
        return rs
    seen=set();e_max=0;coh=defaultdict(list)
    for f,h in meta['months'].items():
        path=HERE/'boundaries'/f;assert digest(path)==h
        for row in gzip.open(path,'rt'):
            d=json.loads(row);sym=d['s'];day=d['d'];q=[prices(x) for x in d['b']];part='dev' if day<'2023' else 'test'
            for names,inds in [(('fix','plac','opp'),[1,4,6,8]),(('pre','post','ppre','ppost'),[0,2,3,5,7])]:
                if any(q[i] is None for i in inds):continue
                for a in names:
                    i,j,direction=design[a];key=(day,sym,a);actual=exported[key];seen.add(key)
                    for delay,cost,usd_col,bp_col in [(0,.0002,'usd','net'),(1,.0003,'usd_stress','stress')]:
                        eb,ea=q[i][delay];xb,xa=q[j][delay];cash=(xb*(1-cost)-ea*(1+cost)) if direction==1 else (eb*(1-cost)-xa*(1+cost)) # integer prices × 1e-5, notional 1e5
                        bp=cash/((eb+ea)/2)*10000
                        err=max(abs(float(actual[usd_col])-cash),abs(float(actual[bp_col])-bp));e_max=max(e_max,err)
                        if delay==0:coh[sym,part,a].append(cash)
    assert e_max<1e-7 and seen=={k for k in exported if k[2] in design}
    for (s,t,a),v in coh.items():
        vals=summary[s][t]['arms'][a];assert len(v)==vals['n'] and abs(sum(v)-vals['usd_total'])<1e-6
    assert len(list(dates()))==1261;print(f'{len(seen)} allers-retours observés, base et stress recalculés ; écart maximal USD ou pb {e_max:.3g}. Cohortes, SHA-256 et sommes concordants.')

if __name__=='__main__':verify()
