"""Matched approaches of the very same confirmed pivot. Read-only behavioural diagnostics."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D, ROUND_HALF_UP
from functools import lru_cache
import json
from pathlib import Path

from . import short_audit as au
from .levels import Bars, HERE, digest, rate_rows
from .passage_source import read_period
from .run import save
from .scales import scaled_price
from .short_margin import SKIP
from .timing import score


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y.%m.%d %H:%M:%S')


def branch(o):
    return o['s'], o['s']*(o['px']-o['sl']), o['s']*(o['tp']-o['px'])


class Market:
    def __init__(self, bars):
        self.frames={tf:Bars(tf*60) for tf in (60,240)}
        for t,_,hi,lo,*_ in bars:
            for f in self.frames.values(): f.add(t,hi,lo)
        for f in self.frames.values(): f.seal()
        self.times,self.ticks=au.tape(bars,'bull_low_first')
        # Query actual excursions up to but NOT including the decision tick.
        self.bids=[v[1] for v in self.ticks];self.asks=[v[2] for v in self.ticks]
        self.blocks={}
        for name,arr,op in [('high',self.bids,max),('ask_high',self.asks,max),('low',self.bids,min)]:
            self.blocks[name]=(arr,op,[op(arr[i:i+128]) for i in range(0,len(arr),128)])

    def extreme(self,name,start,index):
        i=bisect_left(self.times,start); j=index
        if i>=j:return None
        arr,op,blocks=self.blocks[name];a=(i+127)//128;b=j//128
        if a>=b:return op(arr[i:j])
        return op(arr[i:a*128]+blocks[a:b]+arr[b*128:j])

    @lru_cache(maxsize=16384)
    def pivots(self,tf,n,s,k):
        f=self.frames[tf];arr=f.high if s==1 else f.low;ixs=f.pivots[s,k];j=bisect_right(ixs,n-1-k);out=[]
        for ix in reversed(ixs[max(0,j-32):j]):
            if ix<n-96:break
            if s*(arr[ix]-(max if s==1 else min)(arr[ix+1:n]))>=0:
                out.append((arr[ix],f.times[ix],f.times[ix+k]+f.seconds))
        return out


class Ledger:
    """Only apply native state changes once their timestamp is strictly in the past."""
    def __init__(self,orders,pos):
        self.events=defaultdict(list);self.ops=defaultdict(list);self.attempts=defaultdict(Counter)
        for o in orders:
            self.events[o['t']].append(('add',o['id'],o));self.events[o['done']].append(('del',o['id'],o))
            self.ops[o['t']].append(o);self.attempts[o['t']][o['s']]+=1
        for k,q in pos.items():
            self.events[q['t']].append(('open',k,q));self.events[q['xt']].append(('close',k,q))
            if q['family']=='market':self.attempts[q['t']][q['s']]+=1
        self.clock=sorted(self.events);self.i=0;self.balance=D('10000');self.book={};self.active={}

    def advance(self,t):
        while self.i<len(self.clock) and self.clock[self.i]<t:
            events=self.events[self.clock[self.i]]
            for kind,k,o in events:
                if kind=='add':self.book[k]=o
                elif kind=='del':del self.book[k]
                elif kind=='open':self.active[k]=o
                else:
                    del self.active[k];self.balance+=o['profit']+o['swap']
            self.i+=1

    def snapshot(self,t,bid,ask,key):
        s=key[0]; reserve=Counter();need=D(ask if s==1 else bid)*(self.balance*D('.0000116')).quantize(D('.01'),rounding=ROUND_HALF_UP)/20
        for o in self.book.values():reserve[o['s']]+=D(o['px'])*o['vol']/20
        free=self.balance+sum((D(q['s']*((bid if q['s']==1 else ask)-q['px']))-D(q['px'])/20)*q['vol'] for q in self.active.values())
        headroom=free-max(reserve[s]+need,reserve[-s]);occupied=any(branch(o)==key for o in self.book.values())
        # Only enter original STOP trades in this comparison. q.sl is the initial bracket, not a future edit.
        position=any(q['family']=='stop' and branch(q)==key for q in self.active.values())
        return dict(room=round(float(headroom),2),eligible_budget=headroom>=0,pending=occupied,position=position,
                    clear=headroom>=0 and not occupied and not position,concurrent=t in self.events)


def annotate(market,idx,anchor,level,tf,s,confirm):
    t,bid,ask=market.ticks[idx];q=ask if s==1 else bid
    before=market.ticks[idx-1][2 if s==1 else 1];gap=s*(level-q);oldgap=s*(level-before)
    hi='high' if s==1 else 'low'; ex=market.extreme(hi,t//(tf*60)*(tf*60),idx)
    seen=market.extreme('ask_high' if s==1 else 'low',confirm,idx)
    return dict(gap=gap,spread=ask-bid,via=('from_far' if oldgap>675 else 'from_beyond' if oldgap<=0 else 'switched'),
                intact=ex is None or s*(ex-anchor)<0,virgin=seen is None or s*(seen-level)<0)


def compact(e,fields):return {k:e[k] for k in fields}


def samples(label,port,start,end,market,rules):
    orders,pos,_,meta=read_period(au.DEFAULT_MT5,port,start,end);ledger=Ledger(orders,pos)
    raw=au.DEFAULT_MT5/f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log';lines=raw.read_text(encoding='utf-16').splitlines();a,b=meta['bounds'];skips=Counter()
    for line in lines[a-1:b]:
        msg=line.split('\t',4)[-1];time,_,text=msg.partition('   ')
        if m:=SKIP.fullmatch(text):skips[au._ts(time),au.side(m[1])]+=1
    start,end=(au._ts(x+' 00:00:00') for x in (start,end)); episodes=[];running={};wanted=[];native=Counter()
    for o in orders:
        key=branch(o)
        if key in rules:native[o['t'],*key,o['px']]+=1
    for i in range(bisect_left(market.times,start),bisect_left(market.times,end)):
        t,bid,ask=market.ticks[i]; ledger.advance(t);counts={tf:bisect_right(f.times,t-f.seconds) for tf,f in market.frames.items()}
        actual=ledger.ops.get(t,());attempt=ledger.attempts.get(t,{})
        for key,(tf,k,ppm) in rules.items():
            s=key[0];q=ask if s==1 else bid;n=counts[tf]
            pivot=next((v for v in market.pivots(tf,n,s,k) if s*(v[0]-q)>0),None)
            level=scaled_price(pivot[0],q,s,'anchor',ppm) if pivot else None
            live=level is not None and 0<s*(level-q)<=675
            matches=[o for o in actual if branch(o)==key];prior=running.get(key)
            if live and (prior is None or prior['level']!=level):
                z,born,confirm=pivot
                prior=dict(key=key,t=t,born=born,anchor=z,level=level,accepted=[],skip_seconds=0,other_seconds=0,
                           tick_count=0,**annotate(market,i,z,level,tf,s,confirm),**ledger.snapshot(t,bid,ask,key));episodes.append(prior);running[key]=prior
            elif not live:running.pop(key,None);prior=None
            if live:
                prior['tick_count']+=1;prior['last']=t;prior['skip_seconds']+=bool(skips[t,s]);prior['other_seconds']+=bool(attempt.get(s))
            for o in matches:
                if live and abs(o['px']-level)<=5:
                    prior['accepted'].append((t,o['id'],o['px']))
                    obs=annotate(market,i,pivot[0],level,tf,s,pivot[2]);obs.update(ledger.snapshot(t,bid,ask,key));obs.update(id=o['id'],key=key,t=t,born=pivot[1],level=level,px=o['px'],approach=prior['t']);wanted.append(obs)
    return episodes,native,wanted,meta


def tabulate(episodes,native,wanted):
    defs={'all':lambda e: True,'from_far':lambda e:e['via']=='from_far','intact':lambda e:e['intact'],
          'virgin':lambda e:e['virgin'],'far_intact_virgin':lambda e:e['via']=='from_far' and e['intact'] and e['virgin'],
          'budget_book_conditional':lambda e:e['clear'],'all_conditions_conditional':lambda e:e['clear'] and e['via']=='from_far' and e['intact'] and e['virgin']}
    def minute(c):
        out=Counter()
        for (t,*rest),n in c.items():out[(t//60,*rest)]+=n
        return out
    models={}
    for name,predicate in defs.items():
        proposals=Counter((e['t'],*e['key'],e['level']) for e in episodes if predicate(e));models[name]=dict(second=score(proposals,native),minute=score(minute(proposals),minute(native)))
    counts=Counter(); flags=defaultdict(Counter);classified=defaultdict(list)
    for e in episodes:
        status=('accepted' if e['accepted'] else 'skip_same_side' if e['skip_seconds'] else 'other_same_side' if e['other_seconds'] else 'silent');e['status']=status;counts[status]+=1
        for f in ('clear','eligible_budget','pending','position','virgin','intact','concurrent'):
            flags[status][f]+=e[f]
        classified[e['key'],e['born'],e['anchor'],e['level']].append(e)
    veto={name:[sum(test(w) for w in wanted),len(wanted)] for name,test in [('previously_touched',lambda e:not e['virgin']),('current_tf_broken',lambda e:not e['intact']),('outside_06_22',lambda e:not 6<=e['t']%86400//3600<22),('not_first_tick_in_band',lambda e:e['approach']!=e['t'])]}
    pairs=[];fields=('t','last','key','level','anchor','born','gap','spread','room','via','intact','virgin','accepted','tick_count')
    for grp in classified.values():
        last=None
        for e in grp:
            # At the two approach starts there are no OPEN/CLOSE/cancel actions competing
            # for margin on the silent tick. At the positive tick require room before actions.
            if e['status']=='silent' and e['clear'] and not e['concurrent']:last=e
            elif e['accepted'] and e['clear'] and last and e['accepted'][0][0]==e['t']:
                pairs.append([compact(last,fields),compact(e,fields)]);last=None
    return dict(episodes=counts,features_by_episode=dict(flags),models=models,native_veto_counterexamples=veto,matched_pairs=pairs,
                near_native_witnesses=wanted,passage_rows=episodes)


def run():
    warm,end=(au._ts(s) for s in ('2026.10.01 00:00:00','2026.12.06 00:00:00'))
    bars=[b for b in rate_rows(au.PINNED) if warm<=b[0]<end and b[-1]]
    market=Market(bars);source=HERE/'results_scales.json';rules={}
    for key,v in json.loads(source.read_text())['rules'].items():
        if v['basis']=='fixed':continue
        s,sl,tp=key.split('/');tf,k=v['name'].split('/unbroken');rules[(1 if s=='B' else -1,int(sl),int(tp))]=(int(tf[1:]),int(k),v['ppm'])
    result={}
    for label,port,start,end in au.PERIODS:
        episodes,native,wanted,meta=samples(label,port,start,end,market,rules);out=tabulate(episodes,native,wanted)
        assert out['models']['all']['minute']==json.loads((HERE/'results_short_pivots_memory.json').read_text())['periods'][label]['arms']['cross']['exact']
        result[label]=out
    return dict(periods=result,source_sha256=digest(source),history_sha256=digest(au.PINNED),protocol_sha256=digest(HERE/'PASSAGES_PROTOCOLE.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');args=p.parse_args();res=run();save(HERE/'results_passages_sealed.json',(json.dumps(res,sort_keys=True,separators=(',',':'))+'\n').encode(),args.verify)
    for k,v in res['periods'].items():print(k,v['episodes'],v['native_veto_counterexamples'],len(v['matched_pairs']),{m:(s['second']['matched'],s['second']['predicted']) for m,s in v['models'].items()})
