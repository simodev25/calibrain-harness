"""Independent output checks and archived no-reflex bracket checks (offline)."""
import csv
import json
from collections import Counter
from math import isclose
from statistics import mean

from study import DATA, OUT, REFS, SYM, trace, wq90


def main():
    rows=list(csv.DictReader((OUT/'paths.csv').open()));m=json.loads((OUT/'metrics.json').read_text())
    assert len({r['id'] for r in rows})==len({r['date'] for r in rows})==len(rows)==165
    assert all(int(a['end'])<int(b['id']) for a,b in zip(rows,rows[1:]))
    valid={(r['fold'],int(r['id'])):r for r in rows if r['full']=='True'}
    assert Counter(r['fold'] for r in valid.values())=={'A':51,'B':54,'C':39}
    for fold,ref in [('A','three'),('B','multi')]:
        arc=json.loads((DATA/REFS[ref][0]/'scored.json').read_bytes())
        originals={r['t']:(r['baseline'] if fold=='B' else r['results']['baseline']) for r in arc if r['symbol']==SYM}
        assert set(originals)=={t for f,t in valid if f==fold}
        for t,old in originals.items():
            row=valid[fold,t]; assert row['status']==old['reason']
            assert int(row['cross'] or row['exit_at'])==old['at']
            if row['status']=='stop':
                s=1 if row['side']=='long' else -1
                assert isclose(float(row['cross_quote'])*(1-s*.0005),old['price'],abs_tol=1e-12)
    arc=json.loads((DATA/REFS['reward'][0]/'labels.json').read_bytes())['rows']
    originals={r['t']:r for r in arc if r['symbol']==SYM and r['t']>=1791158400000 and r['net_r'] is not None}
    assert set(originals)=={t for f,t in valid if f=='C'}
    cstops=[r for (f,t),r in valid.items() if f=='C' and r['status']=='stop']
    for r in cstops:
        s=1 if r['side']=='long' else -1;e=float(r['entry_price']);px=float(r['cross_quote'])*(1-s*.0005)
        net=s*(px-e)/(e*float(r['stop_bp'])*.0001)
        assert isclose(net,originals[int(r['id'])]['net_r'],abs_tol=1e-10)
    oos=[r for r in rows if r['a1_q']];assert len(oos)==41
    for r in oos:
        y=float(r['y_bp']);assert int(r['pred_at'])<int(r['cross'])
        for arm in ('a1','base'):
            q=float(r[arm+'_q']);assert isclose(float(r[arm+'_loss']),(y-q)*(.9-(y<q)),abs_tol=1e-12)
    assert all(isclose(mean(float(r[col]) for r in oos),m['oos'][k]) for col,k in [('base_loss','baseline_loss'),('a1_loss','a1_loss')])
    assert sum(float(r['y_bp'])>float(r['base_q']) for r in oos)==m['oos']['tail']==4
    assert sum(r['base_q']!=r['a1_q'] for r in oos)==1
    # A late gap cannot remove an observable crossing; an early gap must censor.
    r=dict(entry=500,end=25_000,t=0,side='short',sl=10,tp=15,slip=2)
    q=[[i*1000,1.,1.0001] for i in range(30)];q[15][2]=1.003;q[25][0]+=65_000
    z=trace(r,q,None);assert z['cross']==15000 and z['pred_at']==14000 and z['cross_quote']==1.003 and not z['full']
    q[15][0]=14000;assert trace(r,q,None)['feature_status']=='same_ms'
    q[14][0]+=80_000;assert trace(r,q,None)['status']=='gap_or_clock'
    assert wq90(list(range(1,11)),[1]*10)==9
    print('OK: 165 dates ; 105 motifs et heures A/B ; 39 admissibilités C et 17 stops C en R ; 41 paires OOS et 4 queues ; censure/horloge.')


if __name__=='__main__':main()
