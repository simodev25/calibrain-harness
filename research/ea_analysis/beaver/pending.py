"""Mode 38, SL3/TP10: native-vs-autonomous pending-book ablation. No terminal API."""
import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from ..beaver_reference import _records
from .levels import DEFAULT_MT5, HERE, digest, load_orders, rate_rows
from .run import save
from .timing import Armer, CUT, END, LONG_END, TRAIN_START, YEAR26, score

PERIODS = {'2018-21': (TRAIN_START,CUT), '2022-25': (CUT,LONG_END), '2026': (YEAR26,END)}
ARMS = {'memory205': ('memory',205), 'slots205': ('slots',205),
        'slots72': ('slots',72), 'slots240': ('slots',240)}


class Book:
    def __init__(self, mode, ttl):
        if mode not in ('memory','slots') or ttl <= 0:
            raise ValueError('Invalid book mode/lifetime')
        self.mode, self.ttl = mode, ttl
        self.active = {}  # (side, price or slot id) -> (level cents, expiry seconds)
        self.stats = Counter()

    def expire(self,t):
        for k,(_,deadline) in list(self.active.items()):
            if t >= deadline:
                del self.active[k]; self.stats['expired'] += 1

    def touches(self,ask_high,bid_low):
        for k,(px,_) in list(self.active.items()):
            if (ask_high >= px if k[0]==1 else bid_low <= px):
                del self.active[k]; self.stats['filled_proxy'] += 1

    def place(self,t,side,anchor,valid,v3):
        if not valid: return ()
        if self.mode=='memory':
            proposals=((p,p) for p in v3)
        else:
            proposals=enumerate((anchor-side*200,anchor-side*100,anchor-side*100))
        placed=[]
        for slot,price in proposals:
            k=(side,slot)
            if k in self.active:
                self.stats['occupied_skips']+=1
                continue
            self.active[k]=(price,t+self.ttl)
            placed.append(price)
        self.stats['placed']+=len(placed)
        return tuple(placed)


def contrast(pred,base,native):
    m,b=pred&native,base&native
    res=score(pred,native)
    res.update(new_matches=(m-b).total(),lost_matches=(b-m).total(),
               false_removed=score(base,native)['false_proposals']-res['false_proposals'])
    return res


def native_context(pred,native,intervals):
    """Diagnostic only: book just *before* an M5 decision, never a model input."""
    groups=defaultdict(list)
    for (minute,side,price),n in pred.items():groups[minute*60].append((side,price,n))
    ordered=sorted(intervals); i=0; active=[]; stats={'true':Counter(), 'false':Counter()}
    endings=Counter((end//60,side) for _,end,side,_ in ordered)
    for t,items in sorted(groups.items()):
        while i<len(ordered) and ordered[i][0]<t:
            if ordered[i][1]>=t:active.append(ordered[i])
            i+=1
        active=[r for r in active if r[1]>=t]
        for side,price,n in items:
            same=[p for _,_,s,p in active if s==side]
            hit=min(n,native[t//60,side,price])
            for k,num in [('true',hit),('false',n-hit)]:
                s=stats[k];s['n']+=num;s['same_price']+=num*(price in same)
                s['side_at_least_three']+=num*(len(same)>=3)
                s['same_price_or_side_at_least_three']+=num*(price in same or len(same)>=3)
                s['same_side_resolution_in_minute']+=num*bool(endings[t//60,side])
    return stats


def html_intervals(html):
    def stamp(s):return int(datetime.strptime(s,'%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
    out=[]
    for section,r in _records(html,{}):
        if section!='Orders':break
        if r[2]!='GOLD.pro' or r[3] not in ('buy stop','sell stop'):continue
        side=1 if r[3]=='buy stop' else -1
        p,sl,tp=(int(Decimal(r[i] or '0')*100) for i in (5,6,7))
        if (side*(p-sl),side*(tp-p))==(300,1000): out.append((stamp(r[0]),stamp(r[8]),side,p))
    return out


def replay(history,current_year_cache=None):
    bars=deque(maxlen=96); quarter=hi=lo=prev_spread=prev_day=label=None
    counts={s:{a:Counter() for a in ('v3',*ARMS)} for s in PERIODS}; diagnostics={}; clocks=Counter()
    for year in range(2018,2027):
        s='2018-21' if year<2022 else '2022-25' if year<2026 else '2026'
        if s!=label:
            books={a:Book(kind,hours*3600) for a,(kind,hours) in ARMS.items()}
            diagnostics[s]=books; armer=Armer(2000);label=s
        path=current_year_cache if year==2026 and current_year_cache is not None else history/f'{year}.hcc'
        for t,op,high,low,_,spread,volume in rate_rows(path):
            if t>=END:break
            if not volume:continue
            q,day=t//900,t//86400
            if quarter!=q:
                if quarter is not None:bars.append((hi,lo))
                quarter,hi,lo=q,high,low
            else:hi,lo=max(hi,high),min(lo,low)
            if t<PERIODS[s][1]:  # preserve price warmup (not orders) in 31 Dec 2025 gap
                est_spread=prev_spread or 0
                slot=len(bars)==96 and t%300==0 and prev_day==day
                for book in books.values():
                    if book.active:
                        book.expire(t)
                        if slot:book.touches(op+est_spread,op)
                if slot:
                    clocks[s]+=1
                    for side,anchor,quote in ((1,max(x[0] for x in bars),op+est_spread),(-1,min(x[1] for x in bars),op)):
                        base=armer.step(t,side,anchor,quote);valid=side*(anchor-quote)>=2000
                        for price in base:counts[s]['v3'][t//60,side,price]+=1
                        for a,book in books.items():
                            for price in book.place(t,side,anchor,valid,base):counts[s][a][t//60,side,price]+=1
                for book in books.values():
                    if book.active:book.touches(high+est_spread,low)
            prev_spread,prev_day=spread,day
    states={}
    for s,books in diagnostics.items():
        states[s]={}
        for a,book in books.items():
            state=dict(book.stats,at_end=len(book.active));states[s][a]=state
            assert state['placed']==state.get('expired',0)+state.get('filled_proxy',0)+state['at_end']==counts[s][a].total()
    return counts,states,clocks


def study(mt5,log,current_year_cache=None):
    history=mt5/'Bases/OANDATMS-MT5/history/GOLD.pro'
    prev=json.loads((HERE/'results_timing.json').read_bytes())
    hashes={f'{y}.hcc':digest(history/f'{y}.hcc') for y in range(2018,2027)}
    old=prev['history_sha256']; raw_changes={k:[old.get(k),v] for k,v in hashes.items() if old.get(k)!=v}
    if any(k!='2026.hcc' for k in raw_changes):raise ValueError('Closed-year V3/V4 market histories differ')
    source=current_year_cache or history/'2026.hcc'
    if current_year_cache and current_year_cache.name!='2026.hcc':raise ValueError('Expected a pinned 2026.hcc')
    hashes['2026.hcc']=digest(source)
    predictions,states,clocks=replay(history,source)
    # Only now open the native order labels and their actual resolution times.
    html=mt5/'GB_2018_2025.htm'; intervals=html_intervals(html)
    targets={}; r={}
    for ext in (False,True):
        records=load_orders(log,ext)
        for s,(a,b) in PERIODS.items():
            if (s=='2026')!=ext:continue
            targets[s]=Counter((o.t//60,o.side,o.price) for o in records if a<=o.t<b and (o.sl,o.tp)==(300,1000))
    for s,(start,end) in PERIODS.items():
        v3=predictions[s]['v3']; native=targets[s]
        if score(v3,native)!=prev['segments'][s]['primary'] or clocks[s]!=prev['segments'][s]['m5_opportunities']:
            raise ValueError('V3 control not reproduced in '+s)
        scores={a:contrast(p,v3,native) for a,p in predictions[s].items()}
        r[s]=dict(scores=scores,book=states[s],m5_opportunities=clocks[s],native_placements_sha256=hashlib.sha256(
            repr(sorted(native.items())).encode()).hexdigest())
        if s!='2026':
            if Counter((t//60,side,p) for t,_,side,p in intervals if start<=t<end)!=native:
                raise ValueError('HTML placement times disagree with journal in '+s)
            r[s]['native_context_not_an_input']=native_context(v3,native,intervals)
    return dict(history_sha256=hashes,v3_changed_hashes={k:[old.get(k),v] for k,v in hashes.items() if old.get(k)!=v},
                report_sha256=digest(html),code_sha256={f.name:digest(f) for f in
                [Path(__file__),HERE/'timing.py',HERE/'levels.py',HERE/'data.py',HERE.parent/'beaver_reference.py']},
                protocol_sha256=digest(HERE/'BOOK_PROTOCOL.md'),segments=r)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--agent-log',type=Path);p.add_argument('--out',type=Path,default=HERE/'results_pending_pinned.json');p.add_argument('--verify',action='store_true')
    p.add_argument('--current-year-cache',type=Path,default=HERE.parents[2]/'data/research-lab/beaver_pending/2026.hcc')
    a=p.parse_args();r=study(a.mt5,a.agent_log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log',a.current_year_cache)
    save(a.out,(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n').encode(),a.verify)
    for s,v in r['segments'].items():print(s,{a:(d['matched'],d['predicted'],d['native']) for a,d in v['scores'].items()})


if __name__=='__main__':main()
