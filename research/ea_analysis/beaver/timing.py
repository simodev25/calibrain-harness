"""Autonomous arming events for one branch; reference tickets used only in scoring."""
import argparse
from collections import Counter, deque
from itertools import chain, takewhile
import json
from pathlib import Path

from .levels import CUT, HERE, DEFAULT_MT5, digest, load_orders, rate_rows

TRAIN_START = 1514764800
LONG_END = 1767139200  # 2025-12-31 00:00, exclusive
YEAR26 = 1767225600
END = 1796428800
THRESHOLDS = (1600,1800,2000,2200,2400)


def opportunities(rows, lookback=96):
    finished = deque(maxlen=lookback)
    current = high = low = prev_spread = prev_day = None
    for t,op,hi,lo,_,spread,volume in rows:
        if not volume: continue
        quarter,day=t//900,t//86400
        if quarter!=current:
            if current is not None: finished.append((high,low))
            current,high,low=quarter,hi,lo
        else:
            high,low=max(hi,high),min(lo,low)
        if len(finished)==lookback and prev_day==day and t%300==0:
            yield t,max(v[0] for v in finished),min(v[1] for v in finished),op+prev_spread,op
        prev_spread,prev_day=spread,day


class Armer:
    def __init__(self, distance):
        self.distance=distance
        self.state={}

    def step(self, t, side, anchor, quote):
        valid=side*(anchor-quote)>=self.distance and side*(anchor-quote)>200
        state=(t//86400,anchor,valid)
        old=self.state.get(side)
        self.state[side]=state
        if valid and state!=old:
            return anchor-side*100,anchor-side*200
        return ()


def generate(slots, distance):
    orders=Counter(); armer=Armer(distance)
    for t,h,l,ask,bid in slots:
        for side,anchor,q in [(1,h,ask),(-1,l,bid)]:
            for price in armer.step(t,side,anchor,q): orders[t//60,side,price]+=1
    return orders


def score(pred,native):
    hit=(pred&native).total();n=pred.total();m=native.total()
    return dict(matched=hit,predicted=n,native=m,false_proposals=n-hit,missed_native=m-hit,
                precision=hit/n if n else None,recall=hit/m if m else None,f1=2*hit/(n+m) if n+m else None)


def timing_only(counter):
    out=Counter()
    for (minute,side,_),count in counter.items():out[minute,side]+=count
    return out


def study(mt5,log):
    hist=mt5/'Bases/OANDATMS-MT5/history/GOLD.pro'
    files=[hist/f'{y}.hcc' for y in range(2018,2027)]
    labels=load_orders(log); ext=load_orders(log,True)
    # Market history flows only into proposals. Continuous warm-up across the splits.
    slots=list(opportunities(takewhile(lambda r:r[0]<END,chain.from_iterable(rate_rows(f) for f in files))))

    def segment(a,b,records):
        return [s for s in slots if a<=s[0]<b],Counter((o.t//60,o.side,o.price) for o in records if a<=o.t<b and (o.sl,o.tp)==(300,1000))

    train,targets=segment(TRAIN_START,CUT,labels)
    training={d:score(generate(train,d),targets) for d in THRESHOLDS}
    selected=max(THRESHOLDS,key=lambda d:(training[d]['f1'],-abs(d-2000),-d))
    result={}
    for name,a,b,records in [('2018-21',TRAIN_START,CUT,labels),('2022-25',CUT,LONG_END,labels),('2026',YEAR26,END,ext)]:
        xx,actual=segment(a,b,records)
        pred=generate(xx,selected)
        delayed=Counter({(t+5,s,p):n for (t,s,p),n in pred.items() if (t+5)*60<b})
        result[name]=dict(m5_opportunities=len(xx),primary=score(pred,actual),
                          time_and_side_only=score(timing_only(pred),timing_only(actual)),
                          delayed_five_minutes=score(delayed,actual),extremum_only=score(generate(xx,0),actual))
    return dict(signature='3.00/10.00; both directions',threshold_cents=selected,training=training,segments=result,
                code_sha256={f.name:digest(f) for f in [Path(__file__),HERE/'levels.py',HERE/'data.py']},
                history_sha256={f.name:digest(f) for f in files},protocol_sha256=digest(HERE/'ARMEMENT.md'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--log',type=Path);p.add_argument('--out',type=Path,default=HERE/'results_timing.json');p.add_argument('--verify',action='store_true')
    a=p.parse_args();result=study(a.mt5,a.log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log');blob=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if a.verify or a.out.exists():
        if a.out.read_bytes()!=blob:raise ValueError('Different input or result; use a fresh --out')
    else:
        with a.out.open('xb') as f:f.write(blob)
    print('distance (cents)',result['threshold_cents']);print(json.dumps(result['segments'],indent=2))


if __name__=='__main__':main()
