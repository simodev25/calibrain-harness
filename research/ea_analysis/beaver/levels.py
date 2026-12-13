"""Conditional GOLD.pro pending-level identification. Offline, prices in cents/oz."""
import argparse
from array import array
from bisect import bisect_right, bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from itertools import combinations, groupby
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

from .data import PLACED, START_LINE, INDEX, digest, minutes
from .run import DEFAULT_MT5

WINDOWS = (2, 4, 6, 8, 12, 16, 24, 32, 48, 72, 96)
STRENGTHS = (1, 2, 3, 5, 8, 12, 20)
TF = (5, 15, 60, 240)
CUT = 1640995200  # 2022-01-01 in raw tester time
HERE = Path(__file__).resolve().parent


@dataclass(frozen=True, slots=True)
class Order:
    t: int
    side: int
    price: int
    sl: int
    tp: int
    quote: int

    @property
    def key(self):
        return f'{"B" if self.side==1 else "S"}/{self.sl}/{self.tp}'


def load_orders(log, liveyear=False):
    start = START_LINE if not liveyear else START_LINE.replace('2018.01.01','2026.01.01').replace('2025.12.31','2026.12.05')
    end = 'GBSTATS net=1505625.34 ' if liveyear else 'GBSTATS net=2002296.15 '
    complete, active = [], False
    with log.open(encoding='utf-16') as f:
        for line in f:
            parts = line.rstrip().split('\t',4)
            if len(parts)!=5: continue
            src,msg=parts[-2:]
            if src=='Tester' and ' started with inputs:' in msg:
                active=msg==start
                if active: orders=[]
            elif src=='Tester' and 'thread finished' in msg: active=False
            elif active and src=='Trade' and (m:=PLACED.fullmatch(msg)):
                side=1 if m[2]=='buy' else -1
                p,s,g,bid,ask=(round(float(m[i])*100) for i in range(3,8))
                t=int(datetime.strptime(msg[:19],'%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
                orders.append(Order(t,side,p,side*(p-s),side*(g-p),ask if side==1 else bid))
            elif active and src=='Gold Beaver (GOLD.pro,M15)' and end in msg:
                complete.append(orders); active=False
    if not complete or not complete[0] or any(x!=complete[0] for x in complete):
        raise ValueError('Missing or ambiguous complete run: '+start)
    if any(b.t<a.t for a,b in zip(complete[0],complete[0][1:])): raise ValueError('Unsorted native orders')
    return complete[0]


class Bars:
    def __init__(self, seconds):
        self.seconds=seconds
        self.times=array('q'); self.high=array('i'); self.low=array('i'); self.pivots={}

    def add(self, t, hi, lo):
        k=t//self.seconds*self.seconds
        if self.times and self.times[-1]==k:
            if hi>self.high[-1]: self.high[-1]=hi
            if lo<self.low[-1]: self.low[-1]=lo
        else:
            self.times.append(k); self.high.append(hi); self.low.append(lo)

    def seal(self):
        for side,arr in ((1,self.high),(-1,self.low)):
            # Strict peak/trough with s complete bars on either side. Store its index;
            # features() enforces its confirmation time, including at session gaps.
            for s in STRENGTHS:
                out=array('i')
                for i in range(s,len(arr)-s):
                    p=arr[i]
                    if side==1:
                        if arr[i-1]<p>arr[i+1] and p>max(arr[i-s:i]) and p>max(arr[i+1:i+s+1]): out.append(i)
                    elif arr[i-1]>p<arr[i+1] and p<min(arr[i-s:i]) and p<min(arr[i+1:i+s+1]): out.append(i)
                self.pivots[side,s]=out

    def features(self,t,side,quote,windows=WINDOWS,strengths=STRENGTHS):
        n=bisect_right(self.times,t-self.seconds)  # end of even the last usable bar <= t
        arr=self.high if side==1 else self.low
        extreme=max if side==1 else min
        feat={f'roll{k}':extreme(arr[n-k:n]) if n>=k else None for k in windows}
        for s in strengths:
            piv=self.pivots[side,s]; j=bisect_right(piv,n-1-s)
            feat[f'pivot{s}']=arr[piv[j-1]] if j else None
            val=None
            for ix in reversed(piv[max(0,j-32):j]):
                if ix<n-96: break
                z=arr[ix]
                if side*(z-quote)>0 and side*(z-extreme(arr[ix+1:n]))>=0:
                    val=z; break
            feat[f'unbroken{s}']=val
        if self.seconds==300:
            start=bisect_left(self.times,t//86400*86400)
            feat['session']=extreme(arr[start:n]) if start<n else None
            pd=(self.times[start-1]//86400*86400) if start else None
            feat['prior_day']=extreme(arr[bisect_left(self.times,pd):start]) if start else None
        return feat


def make_frames(bars,orders):
    frames=[]
    for o in orders:
        f={}
        for tf,b in bars.items():
            for k,v in b.features(o.t,o.side,o.quote).items():
                f[sys.intern(f'M{tf}/{k}')]=v
        frames.append(f)
    return frames


def rate_rows(path):
    if path.stem != '2026':
        yield from minutes(path);return
    # The current-year cache may have a trailing header-only day. Validate it,
    # then project just populated blocks through the existing strict reader.
    buf=bytearray(path.read_bytes())
    for i in range(228,15144-INDEX.size+1,INDEX.size):
        day,n,_,_,size,off=INDEX.unpack_from(buf,i)
        if not day: break
        if n: continue
        if not (size==189 and off+size==len(buf) and buf[off:off+2]==b'\x81\x00'
                and buf[i+INDEX.size:i+2*INDEX.size]==bytes(INDEX.size)):
            raise ValueError('Unknown empty HCC block')
        buf[i:i+INDEX.size]=bytes(INDEX.size)
        with TemporaryDirectory() as tmp:
            local=Path(tmp)/path.name;local.write_bytes(buf[:off]);yield from minutes(local)
        return
    yield from minutes(path)


def memory(orders):
    """Prior *native* order placebo, not a market-only feature. Never same second."""
    prior={}; seen=set(); last=[]; first=[]
    for _,g in groupby(orders,key=lambda o:o.t):
        group=list(g)
        for o in group:
            last.append(prior.get(o.key)); k=(o.t//86400,o.key,o.price)
            first.append(k not in seen); seen.add(k)
        for o in group: prior[o.key]=o.price
    return last,first


def fit(orders,frames):
    typed=defaultdict(list)
    for i,o in enumerate(orders): typed[o.key].append(i)
    rules={}
    for key,indices in sorted(typed.items()):
        best=None
        for name in frames[indices[0]]:
            counts=Counter()
            for i in indices:
                o=orders[i]; v=frames[i][name]
                if v is not None:
                    delta=o.side*(o.price-v)
                    if abs(delta)<=200: counts[delta]+=1
            if not counts: continue
            offset=min(counts,key=lambda d:(-counts[d],abs(d),d))
            rank=(counts[offset],-abs(offset))
            if best is None or rank>best[0]: best=(rank,name,offset)
        if best:
            rules[key]=dict(name=best[1],offset=best[2],fit_exact=best[0][0],fit_n=len(indices),
                            fixed=int(median([orders[i].side*(orders[i].price-orders[i].quote) for i in indices])))
    return rules


def predict(rule,side,frame):
    v=frame.get(rule['name']) if rule else None
    return None if v is None else v+side*rule['offset']


def pair_displacements(orders):
    """One observation per distinct price-pair per broker day/signature pair."""
    by=defaultdict(Counter); seen=set()
    for t,g in groupby(orders,key=lambda o:o.t):
        for a,b in combinations(sorted(g,key=lambda o:o.key),2):
            if a.side!=b.side or a.key==b.key: continue
            k=(t//86400,a.key,b.key,a.price,b.price)
            if k in seen: continue
            seen.add(k); by[a.key+'|'+b.key][a.side*(b.price-a.price)]+=1
    return by


def err_metrics(errors):
    vals=[abs(x) for x in errors if x is not None]; n=len(errors)
    return dict(n=n,covered=len(vals),exact=vals.count(0),within_10c=sum(x<=10 for x in vals),
                median_abs_cents=median(vals) if vals else None)


def evaluate(orders,frames,rules):
    prev,first=memory(orders); arms=defaultdict(list); family=defaultdict(list); years=defaultdict(list); example={}
    for i,(o,f) in enumerate(zip(orders,frames)):
        rule=rules.get(o.key); px=predict(rule,o.side,f); y=datetime.fromtimestamp(o.t,timezone.utc).year
        placebo_sign=1 if hashlib.sha256(f'{o.t}-{o.key}'.encode()).digest()[0]%2 else -1
        pred={'anchor':px,'global_fixed':o.quote+o.side*611,'signature_fixed':o.quote+o.side*rule['fixed'] if rule else None,
              'last_native':prev[i],'shifted_anchor':px+placebo_sign*100 if px is not None else None}
        # Compare against lagged anchor expressed relative to the earlier quote.
        # Last confirmed prior same-signature order can be used for the churn diagnostic only.
        for k,v in pred.items():
            e=None if v is None else v-o.price
            arms[k,'all'].append(e); arms[k,'new' if first[i] else 'repeat'].append(e)
            if k=='anchor' and first[i]:
                family[o.key].append(e); years[y].append(e)
                if e==0 and o.key not in example:
                    example[o.key]=dict(time_broker=datetime.fromtimestamp(o.t,timezone.utc).isoformat()[:19],
                                        anchor_cents=f[rule['name']],order_cents=o.price,bid_or_ask_cents=o.quote)
    return dict(metrics={k:{s:err_metrics(v) for (j,s),v in arms.items() if j==k} for k in sorted({k for k,_ in arms})},
                first_by_signature={k:err_metrics(v) for k,v in family.items()},first_by_year={k:err_metrics(v) for k,v in years.items()},
                example_exact=example)


def calculate(mt5, log):
    orders=load_orders(log); ext=load_orders(log,True)
    hist=mt5/'Bases/OANDATMS-MT5/history/GOLD.pro'
    hashes={}; bars={n:Bars(n*60) for n in TF}
    for year in range(2018,2027):
        path=hist/f'{year}.hcc'; hashes[path.name]=digest(path)
        for t,_,hi,lo,_,_,vol in rate_rows(path):
            if t>=1796428800: break  # 2026-12-05 00:00; strictly before reserved holdout
            if vol:
                for b in bars.values(): b.add(t,hi,lo)
    for b in bars.values(): b.seal()
    train=[o for o in orders if o.t<CUT]; val=[o for o in orders if o.t>=CUT]; fs=make_frames(bars,train)
    _,fresh=memory(train)
    selected=[i for i,x in enumerate(fresh) if x]; rules=fit([train[i] for i in selected],[fs[i] for i in selected]);
    pairs=pair_displacements(train)
    results={}
    for label,oo,ff in [('train',train,fs),('2022-25',val,None),('2026',ext,None)]:
        if ff is None: ff=make_frames(bars,oo)
        a=evaluate(oo,ff,rules); vv=pair_displacements(oo)
        a['pair_offsets']={}
        for key,c in sorted(pairs.items()):
            if c.total()<25: continue
            offset=min(c,key=lambda v:(-c[v],abs(v),v)); v=vv.get(key,Counter())
            a['pair_offsets'][key]=dict(fit_mode_cents=offset,fit_count=c[offset],fit_n=c.total(),exact=v[offset],n=v.total())
        results[label]=a
    return dict(method='conditional-levels-v1', candidates_per_signature=len(fs[0]), rules=rules, segments=results,
                input_hashes=hashes,order_digests=[hashlib.sha256(repr(o).encode()).hexdigest() for o in (orders,ext)],
                code_sha256=digest(Path(__file__)),protocol_sha256=digest(HERE/'LEVELS_PROTOCOL.md'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--agent-log',type=Path);p.add_argument('--out',type=Path, default=HERE/'results_levels.json');p.add_argument('--verify',action='store_true')
    a=p.parse_args(); out=calculate(a.mt5,a.agent_log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    blob=(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if a.verify or a.out.exists():
        if a.out.read_bytes()!=blob: raise ValueError('Snapshot differs; use a fresh output path')
    else:
        with a.out.open('xb') as f:f.write(blob)
    for k,s in out['segments'].items(): print(k,s['metrics']['anchor']['new'])
    print(a.out)


if __name__=='__main__':main()
