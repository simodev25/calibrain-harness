"""One-direction limit-level replacement experiment; no broker API or order submission."""
import argparse
from collections import Counter
from decimal import Decimal
from itertools import chain, takewhile, tee
import json
from pathlib import Path

from .pending import Book, PERIODS, contrast
from .timing import opportunities, END, YEAR26, CUT
from .levels import HERE, DEFAULT_MT5, digest, load_orders, rate_rows
from .run import save


class ReplaceBook(Book):
    def __init__(self, policy):
        super().__init__('slots',1)
        if policy not in ('hold','inward','either'): raise ValueError('Unknown replacement policy')
        self.policy=policy

    def expire(self,t):
        pass  # no lifetime inferred; working orders survive across days

    def place(self,t,side,anchor,valid,v3):
        if not valid: return ()
        placed=[]
        for i,offset in enumerate((200,100,100)):
            k=side,i; price=anchor-side*offset
            if k in self.active:
                before,_=self.active[k]; delta=side*(price-before)
                if delta==0 or self.policy=='hold' or (self.policy=='inward' and delta>0):continue
                self.stats['replaced']+=1
            self.active[k]=(price,None);placed.append(price)
        self.stats['placed']+=len(placed)
        return tuple(placed)


def market_predictions(history,current_year_cache):
    paths=[history/f'{y}.hcc' for y in range(2018,2026)]+[current_year_cache]
    rows=(r for r in takewhile(lambda r:r[0]<END,chain.from_iterable(rate_rows(path) for path in paths)) if r[-1])
    tape,features=tee(rows); slots=opportunities(features); slot=next(slots,None)
    pred={};states={}; clock=Counter();label=last_spread=None
    for t,op,h,l,_,spread,_ in tape:
        s='2018-21' if t<CUT else '2022-25' if t<YEAR26 else '2026'
        if s!=label:
            books={k:ReplaceBook(k) for k in ('hold','inward','either')};books['slots205']=Book('slots',205*3600)
            pred[s]={k:Counter() for k in books};states[s]=books;label=s
        slot_now=slot is not None and slot[0]==t
        if t<PERIODS[s][1]:
            spread0=last_spread or 0
            for k,b in books.items():
                if b.active:
                    b.expire(t)
                    if slot_now:b.touches(op+spread0,op)
                if slot_now:
                    _,hi,lo,ask,bid=slot
                    for side,anchor,q in ((1,hi,ask),(-1,lo,bid)):
                        for px in b.place(t,side,anchor,side*(anchor-q)>=2000,()):pred[s][k][t//60,side,px]+=1
                if b.active:b.touches(h+spread0,l)
            clock[s]+=int(slot_now)
        if slot_now:slot=next(slots,None)
        last_spread=spread
    return pred,states,clock


def replacement_evidence(ledger):
    records=[dict(zip(ledger['ticket_columns'],r)) for r in ledger['tickets']]; ids={r['ticket']:r for r in records}; result={}
    for name,(start,end) in [('2018-21',('2018','2022')),('2022-25',('2022','2026'))]:
        direction=Counter();strict=Counter();examples=[]
        for r in records:
            if not(start<=r['opened'][:4]<end and r['ended'][:4]<end and r['reason']=='unspecified'):continue
            nxt=r['next_side']
            if not nxt or nxt[0]!=0:continue
            side=1 if r['side']=='buy' else -1;price=Decimal(r['requested_price'])
            changes=[side*(Decimal(ids[i]['requested_price'])-price) for i in nxt[1]]
            sign='all_inward' if max(changes)<0 else 'all_outward' if min(changes)>0 else 'mixed_or_equal'
            direction[sign]+=1
            if nxt[2]=='all_after_terminal':strict[sign]+=1
            if not examples and sign=='all_inward' and nxt[2]=='all_after_terminal':
                examples.append(dict(closed_ticket=r['ticket'],time=r['ended'],side=r['side'],old=str(price),
                                     new=[ids[i]['requested_price'] for i in nxt[1]]))
        result[name]=dict(at_same_second=direction,all_placements_after_terminal_line=strict,example=examples)
    return result


def study(mt5,log,current_year_cache):
    hist=mt5/'Bases/OANDATMS-MT5/history/GOLD.pro'; v4=json.loads((HERE/'results_pending_pinned.json').read_bytes())
    hashes={f'{y}.hcc':digest(hist/f'{y}.hcc') for y in range(2018,2026)};hashes['2026.hcc']=digest(current_year_cache)
    if hashes!=v4['history_sha256']:raise ValueError('Market inputs differ from V4')
    pred,states,clock=market_predictions(hist,current_year_cache); long=load_orders(log);ext=load_orders(log,True)
    result={}
    for s,(a,b) in PERIODS.items():
        native=Counter((o.t//60,o.side,o.price) for o in (ext if s=='2026' else long) if a<=o.t<b and (o.sl,o.tp)==(300,1000))
        scores={k:contrast(p,pred[s]['slots205'],native) for k,p in pred[s].items()}
        control=v4['segments'][s]['scores']['slots205']
        if clock[s]!=v4['segments'][s]['m5_opportunities'] or any(scores['slots205'][j]!=control[j] for j in ('matched','predicted','native')):
            raise ValueError('Control differs from V4')
        books={}
        for k,book in states[s].items():
            stat=dict(book.stats,at_end=len(book.active));books[k]=stat
            if stat['placed']!=stat.get('filled_proxy',0)+stat['at_end']+stat.get('expired',0)+stat.get('replaced',0):
                raise ValueError('Count of tickets does not reconcile')
        result[s]=dict(scores=scores,book=books)
    ledger=HERE/'native_book.json'
    return dict(segments=result,native_replacement=replacement_evidence(json.loads(ledger.read_bytes())),
                previous_sha256=digest(HERE/'results_pending_pinned.json'),ledger_sha256=digest(ledger),
                protocol_sha256=digest(HERE/'REPLACEMENT_PROTOCOL.md'),code_sha256=digest(Path(__file__)))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--agent-log',type=Path);p.add_argument('--out',type=Path,default=HERE/'results_replacement.json');p.add_argument('--verify',action='store_true')
    p.add_argument('--current-year-cache',type=Path,default=HERE.parents[2]/'data/research-lab/beaver_pending/2026.hcc')
    a=p.parse_args();r=study(a.mt5,a.agent_log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log',a.current_year_cache)
    save(a.out,(json.dumps(r,sort_keys=True,indent=2)+'\n').encode(),a.verify)
    for s,v in r['segments'].items():print(s,{k:(d['matched'],d['predicted'],d['native']) for k,d in v['scores'].items()})


if __name__=='__main__': main()
