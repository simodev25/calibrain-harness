"""Read-only dissection of the market-entry families, including priced rejects."""
import argparse
from collections import Counter, deque
from itertools import islice
import json
from pathlib import Path
import re

from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .passage_source import read_period
from .passage_twins import RUNS, archive
from .passages import stamp
from .run import save
from .timing import score

FAILED = re.compile(r'failed market (buy|sell) [\d.]+ GOLD\.pro sl: ([\d.]+)(?: tp: ([\d.]+))? \[Volume limit reached\]')
WINDOWS = (1,5,24)


def crosses(side, before, now, level):
    return side*(before-level)<=0 < side*(now-level)


def raw_kind(side,bid,ask,sl,tp):
    anchor=bid if side==1 else ask
    if not tp:return 'no_tp'
    return '4/51' if (side*(anchor-sl),side*(tp-anchor))==(400,5100) else 'other'


def archived_market(tape):
    run=archive(*RUNS['long_OHLC']);f=au.DEFAULT_MT5/'Tester/Agent-127.0.0.1-3001/logs/20261206.log';a,b=run['bounds'];outputs={k:[] for k, *_ in au.PERIODS}
    with f.open(encoding='utf-16') as stream:
        for line in islice(stream,a-1,b):
            fields=line.rstrip().split('\t',4)
            if len(fields)!=5:continue
            src,msg=fields[-2:];when,_,e=msg.partition('   ')
            if not '2026.11.03'<=when[:10]<'2026.12.05':continue
            filled=au.MKT.fullmatch(e) if src=='Trade' else None
            refused=FAILED.fullmatch(e) if src=='Trades' else None
            if not (filled or refused):continue
            t=au._ts(when);d=tape[t];bid,ask=d[0:2]
            s=au.side((filled or refused)[1]);sl,tp=(filled.groups()[2:4] if filled else refused.groups()[1:3]);sl=au.cents(sl);tp=au.cents(tp or '0')
            if filled and (au.cents(filled[5]),au.cents(filled[6]))!=(bid,ask):
                raise ValueError(f'Market quote mismatch in archive: {when}')
            outputs['nov' if when[:10]<'2026.12.01' else 'dec'].append(dict(t=t,s=s,sl=sl,tp=tp,kind=raw_kind(s,bid,ask,sl,tp),observed='submitted' if filled else 'volume_refusal'))
    return outputs


def candidates(bars,start,end):
    window=deque(maxlen=max(WINDOWS));last=None;preds={k:Counter() for k in ['jump','body','body_and_range',*[f'break_{n}' for n in WINDOWS],*[f'break_{n}_jump' for n in WINDOWS]]}
    for bar in bars:
        t,op,hi,lo,cl,spread,_=bar
        if t>=end:break
        if t>=start and last and t-last[0]==1:
            before=window[-1];body=before[4]-before[1];sid=1 if body>0 else -1
            if abs(body)>=1000:
                preds['body'][t,sid]+=1
                if before[2]-before[3]>=1200:preds['body_and_range'][t,sid]+=1
        levels={n:(max(x[2] for x in list(window)[-n:]),min(x[3]+x[5] for x in list(window)[-n:])) for n in WINDOWS if len(window)>=n}
        for t,bid,ask in au.nodes(bar,'bull_low_first'):
            if t>=start and last and t-last[0]<=60:
                for s in (1,-1):
                    p=bid if s==1 else ask;pre=last[1 if s==1 else 2];jump=s*(p-pre)>=150
                    if jump:preds['jump'][t,s]+=1
                    for n,lv in levels.items():
                        if crosses(s,pre,p,lv[0 if s==1 else 1]):
                            preds[f'break_{n}'][t,s]+=1
                            if jump:preds[f'break_{n}_jump'][t,s]+=1
            last=t,bid,ask
        window.append(bar)
    return preds


def study():
    warm,end=(au._ts(x) for x in ('2026.10.30 00:00:00','2026.12.06 00:00:00'));bars=[r for r in rate_rows(au.PINNED) if warm<=r[0]<end and r[-1]]
    tape={t:(b,a) for t,b,a in au.tape(bars,'bull_low_first')[1]};remote=archived_market(tape);out={}
    for label,port,a,b in au.PERIODS:
        start,end=(au._ts(x+' 00:00:00') for x in (a,b));_,positions,_,_=read_period(au.DEFAULT_MT5,port,a,b);local=[]
        for k,q in positions.items():
            if q['family']!='market':continue
            t=q['t'];bid,ask=tape[t];s=q['s'];anchor=bid if s==1 else ask
            local.append(dict(id=k,magic=q['magic'],t=t,s=s,fill=q['px'],sl=q['sl'],tp=q['tp'],kind=raw_kind(s,bid,ask,q['sl'],q['tp']),
                              sl_distance=s*(anchor-q['sl']),liquidation_reason=q['why'],holding_seconds=q['xt']-t))
        mkt4=[r for r in local if r['magic']==962];mkt0=[r for r in local if r['magic']==963]
        assert all(r['kind']=='4/51' for r in mkt4) and all(r['kind']=='no_tp' for r in mkt0)
        preds=candidates(bars,start,end)
        native4=Counter((r['t'],r['s']) for r in mkt4);native0=Counter((r['t'],r['s']) for r in mkt0)
        remote4=Counter({(r['t'],r['s']):1 for r in remote[label] if r['kind']=='4/51'})
        remote0=Counter({(r['t'],r['s']):1 for r in remote[label] if r['kind']=='no_tp'})
        results={k:dict(local=score(c,native0 if k.startswith('body') else native4),
                        other_run_priced_union=score(c,(remote0|native0) if k.startswith('body') else (remote4|native4))) for k,c in preds.items()}
        out[label]=dict(natives=local,archive=remote[label],autonomous_signals=results)
    return dict(periods=out,sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'MARCHE_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');a=p.parse_args();r=study()
    save(HERE/'results_market_branches.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),a.verify)
    for label,s in r['periods'].items():
        print(label,Counter(o['magic'] for o in s['natives']),{k:{n:(v['matched'],v['predicted'],v['native']) for n,v in d.items()} for k,d in s['autonomous_signals'].items()})
