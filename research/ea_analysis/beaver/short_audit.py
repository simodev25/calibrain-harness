"""One-month, ticket-level audit with a separate early-December transfer check. Offline."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
import json
from pathlib import Path
import re

from .attribution import CLOSE, FILL, MKT, MOD, STOP, TRIGGER
from .exits import _ts
from .levels import DEFAULT_MT5, HERE, digest, rate_rows
from .month import PINNED
from .native_book import MARGIN, PLACEMENT, REMOVAL
from .run import save
from .timing import generate, opportunities, score

PERIODS = [('nov', 3000, '2026.11.03', '2026.12.01'), ('dec', 3001, '2026.12.01', '2026.12.06')]
PATHS = ('OHLC', 'OLHC', 'bull_low_first', 'bull_high_first')


def cents(s):
    return int(D(s)*100)


def side(s):
    return 1 if s.lower() == 'buy' else -1


def read_period(mt5, port, start, end):
    agent = mt5/f'Tester/Agent-127.0.0.1-{port}'
    log = agent/'logs/20261207.log'
    csvfile = agent/'MQL5/Files/Bober_GOLD.pro_Mode38_r01_Trades.csv'
    with csvfile.open() as f:
        pos = {int(r['PosID']): dict(magic=int(r['Magic']), t=_ts(r['OpenTime']), s=side(r['Side']),
                  px=cents(r['OpenPrice']), xt=_ts(r['CloseTime']), xp=cents(r['ClosePrice']),
                  profit=D(r['Profit']), swap=D(r['Swap']), fee=D(r['Commission']), net=D(r['NetProfit']),
                  edits=[]) for r in csv.DictReader(f, delimiter=';')}
    marker = rf'GOLD.pro,M15: testing of Experts\Market\Gold Beaver.ex5 from {start} 00:00 to {end} 00:00 started with inputs:'
    with log.open(encoding='utf-16') as f:
        lines=[l.rstrip('\r\n').split('\t',4) for l in f]
    begin=max(i for i,f in enumerate(lines) if f[-1]==marker)
    finish=next(i for i in range(begin+1,len(lines)) if 'thread finished' in lines[i][-1]); run=lines[begin:finish+1]
    assert not any('started with inputs:' in x[-1] for x in run[1:])
    assert any('Test passed in ' in x[-1] for x in run)
    stats=next(dict(x.split('=') for x in l[-1].split(' GBSTATS ')[1].split()) for l in run if ' GBSTATS ' in l[-1])
    places=[]; ends={}; quotes=set(); margins=set(); skips=Counter(); last=None; confirmed=set(); close_ids=set()
    for fields in run:
        src,msg=fields[-2:]; time, sep, e=msg.partition('   ')
        if not sep or not re.fullmatch(r'\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d',time): continue
        t=_ts(time)
        if src=='Trade' and (m:=PLACEMENT.fullmatch(e)):
            s,v,p,sl,tp,b,a=m.groups(); quotes.add((t,cents(b),cents(a)))
            places.append(dict(t=t,s=side(s),vol=D(v),px=cents(p),sl=cents(sl),tp=cents(tp)))
        elif src=='Trade' and (m:=REMOVAL.fullmatch(e)):
            state,k,s,v,p=m.groups(); assert int(k) not in ends
            ends[int(k)]=(state,t,side(s),D(v),cents(p))
        elif src=='Trade' and (m:=STOP.fullmatch(e)):
            k,s,v,p=m.groups(); assert int(k) not in ends
            ends[int(k)]=('filled',t,side(s),D(v),cents(p)); last=('in',int(k))
        elif src=='Trade' and (m:=MKT.fullmatch(e)):
            s,v,sl,tp,b,a=m.groups(); quotes.add((t,cents(b),cents(a))); last=('market',cents(sl),cents(tp or '0'))
        elif src=='Trade' and (m:=MOD.fullmatch(e)):
            k,s,v,p,sl,tp=m.groups(); q=pos[int(k)]; assert (q['s'],q['px'])==(side(s),cents(p))
            q['edits'].append((t,cents(sl)))
        elif src=='Trade' and (m:=TRIGGER.fullmatch(e)):
            reason,k,*_=m.groups();last=('out',int(k),'sl' if reason=='stop loss' else 'tp')
        elif src=='Trade' and (m:=CLOSE.fullmatch(e)):
            s,v,k,b,a=m.groups(); quotes.add((t,cents(b),cents(a)));last=('out',int(k),'market')
        elif src=='Trades' and (m:=FILL.fullmatch(e)):
            deal,s,v,p,k=m.groups(); k=int(k); kind,*args=last; last=None
            if kind=='out':
                pid,why=args; q=pos[pid]; assert pid not in close_ids and (t,cents(p),-side(s),D(v))==(q['xt'],q['xp'],q['s'],q['vol'])
                q['why']=why; close_ids.add(pid)
            else:
                q=pos[k]; assert k not in confirmed and (q['t'],q['s'],q['px'])==(t,side(s),cents(p))
                q.update(vol=D(v),family='market' if kind=='market' else 'stop'); confirmed.add(k)
                if kind=='market':q['sl'],q['tp']=args
                else: assert args==[k]
        elif m:=MARGIN.fullmatch(e): margins.add(int(m[1]))
        elif e.startswith('Skip ORDER_TYPE_') and 'not enough free margin' in e: skips[e.split()[1]]+=1
    assert len(places)==len(ends) and set(pos)==confirmed==close_ids and len(pos)==int(stats['trades'])
    for k,o in zip(sorted(ends),places,strict=True):  # admission order = ascending native ticket; check every identity
        state,t,s,v,p=ends[k]; assert (s,v,p)==(o['s'],o['vol'],o['px']) and o['t']<=t
        o.update(id=k,state=state,done=t)
        if state=='filled':pos[k].update(sl=o['sl'],tp=o['tp'])
    assert margins<=set(ends) and all(ends[k][0]!='filled' for k in margins)
    for q in pos.values():
        assert abs(D(q['s']*(q['xp']-q['px']))*q['vol']-q['profit'])<=D('.005')
        assert q['net']==q['profit']+q['fee']+q['swap']
    gross=sum(q['profit'] for q in pos.values()); net=sum(q['net'] for q in pos.values())
    assert gross+sum(q['swap'] for q in pos.values())==D(stats['net'])
    return places,pos,quotes,dict(tester=stats, csv_net=str(net),commission=str(sum(q['fee'] for q in pos.values())),
           margin_removals=len(margins),declined_margin_messages=skips,states=Counter(o['state'] for o in places),
           bounds=[begin+1,finish+1],csv_sha256=digest(csvfile))


def nodes(bar,path):
    t,o,h,l,c,sp,volume=bar
    high_first={'OHLC':True,'OLHC':False,'bull_low_first':c<o,'bull_high_first':c>=o}[path]
    return tuple((t+dt,px,px+sp) for dt,px in zip((0,20,40,59),(o,h if high_first else l,l if high_first else h,c)))


def tape(bars,path):
    ticks=[q for b in bars for q in nodes(b,path)]
    return [t for t,_,_ in ticks],ticks


def quote_check(quotes, times, ticks):
    c=Counter()
    for t,b,a in sorted(quotes):
        i=bisect_left(times,t); bucket='extreme' if t%60 in (20,40) else 'other'
        c[bucket]+=1
        if i<len(times) and times[i]==t:
            c['covered']+=1;c[bucket+'_bid_exact']+=ticks[i][1]==b;c['ask_exact']+=ticks[i][2]==a
    return c


def fills(orders,times,ticks):
    counts=Counter()
    for o in orders:
        lo=bisect_right(times,o['t']); hi=len(times) if o['state']=='filled' else bisect_left(times,o['done'])
        s=o['s']; p=o['px']; hit=next((ticks[i][0] for i in range(lo,hi) if (ticks[i][2]>=p if s==1 else ticks[i][1]<=p)),None)
        if o['state']=='filled':
            counts['native_filled']+=1
            if hit is None: counts['miss']+=1
            else: counts['same_second' if hit==o['done'] else 'other_second']+=1
        else: counts['false_fill' if hit is not None else 'correct_withdrawal']+=1
    return counts


def profile(pos,times,ticks):
    diffs=defaultdict(Counter)
    for q in pos.values():
        for t,sl in q['edits']:
            i=bisect_left(times,t)
            if i<len(times) and times[i]==t:
                quote=ticks[i][1 if q['s']==1 else 2]; diffs[q['magic']][q['s']*(quote-sl)]+=1
    modes={k:min((d for d,n in hist.items() if n==max(hist.values()))) for k,hist in diffs.items()}
    return modes,diffs


def bracket(q,times,ticks,distance,*,step=1):
    # Native fill is GIVEN. No native revision, close, or pending state is read here.
    s=q['s']; stop=q['sl']; tp=q['tp']; i=bisect_left(times,q['t'])
    for j in range(i,len(times)):
        t,b,a=ticks[j]; p=b if s==1 else a
        if s*(p-stop)<=0:return t,stop,'sl'
        if tp and s*(p-tp)>=0:return t,tp,'tp'
        if distance is not None and s*(p-stop)-distance>=step: stop=p-s*distance
    return None


def outcome_summary(pos,times,ticks,modes):
    totals={}; rows={}
    for key in ('static','80c','0.03pct','magic_mode'):
        c=Counter(); cash=D(0); cash_native=D(0); abs_err=D(0); details=[]
        for k,q in sorted(pos.items()):
            pct=(q['px']*3+5000)//10000; d={'static':None,'80c':80,'0.03pct':pct,'magic_mode':modes.get(q['magic'],pct)}[key]
            pred=bracket(q,times,ticks,d); c['positions']+=1
            if pred is None: c['open_at_end']+=1; details.append([k,None]); continue
            t,px,why=pred; c['closed']+=1; c['same_price']+=px==q['xp'];c['same_second']+=t==q['xt'];c['same_reason']+=why==q['why']; c['strict']+=(t,px,why)==(q['xt'],q['xp'],q['why'])
            pnl=(D(q['s']*(px-q['px']))*q['vol']).quantize(D('.01'));cash+=pnl;cash_native+=q['profit'];abs_err+=abs(pnl-q['profit']); details.append([k,t,px,why,str(pnl)])
        totals[key]=dict(c,gross_price_pnl_closed=str(cash),native_price_pnl_same_subset=str(cash_native),sum_abs_ticket_errors=str(abs_err)); rows[key]=details
    return totals,rows['magic_mode']


def independent_entries(orders, bars, start, stop):
    # Frozen V3, not optimized on either period. Warmup prices only.
    pred=generate((s for s in opportunities(iter(bars)) if start<=s[0]<stop),2000)
    ref=Counter((o['t']//60,o['s'],o['px']) for o in orders if (o['s']*(o['px']-o['sl']),o['s']*(o['tp']-o['px']))==(300,1000))
    return score(pred,ref)


def study():
    since=_ts('2026.10.30 00:00:00'); until=_ts('2026.12.06 00:00:00')
    bars=[r for r in rate_rows(PINNED) if since<=r[0]<until and r[-1]]
    output={}; selected=modes=None
    for label,port,first,last in PERIODS:
        orders,pos,quotes,meta=read_period(DEFAULT_MT5,port,first,last)
        start,stop=(_ts(d+' 00:00:00') for d in (first,last)); segment=[b for b in bars if start<=b[0]<stop]
        qc={path:quote_check(quotes,*tape(segment,path)) for path in PATHS}
        if selected is None: selected=max(PATHS,key=lambda p:qc[p]['extreme_bid_exact'])
        times,ticks=tape(segment,selected); observed,hist=profile(pos,times,ticks)
        if modes is None:modes=observed
        edits={k:{'observations':h.total(),'mode_cents':observed[k],'at_nov_mode':h[modes[k]] if k in modes else None,'top':h.most_common(5)} for k,h in hist.items()}
        pnl,details=outcome_summary(pos,times,ticks,modes)
        agg=defaultdict(lambda:[0,D(0),0]); magics=defaultdict(lambda:[0,D(0)])
        for q in pos.values():
            group='market' if q['family']=='market' else ('stop_3_10' if (abs(q['px']-q['sl']),abs(q['tp']-q['px']))==(300,1000) else 'other_stops')
            agg[group][0]+=1;agg[group][1]+=q['profit'];agg[group][2]+=q['profit']>0
            magics[q['magic']][0]+=1;magics[q['magic']][1]+=q['profit']
        output[label]=dict(meta=meta,positions=len(pos),placements=len(orders),quotes=qc,path=selected,fills=fills(orders,times,ticks),
             autonomous_3_10=independent_entries(orders,bars,start,stop),edits=edits,conditional_exits=pnl,exit_detail=details,
             pnl_by_family=dict(agg),pnl_by_magic=dict(magics))
    return dict(periods=output,trained_on='nov',history_sha256=digest(PINNED),protocol_sha256=digest(HERE/'MICRO_PROTOCOL.md'),code_sha256=digest(Path(__file__)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');p.add_argument('--out',type=Path,default=HERE/'results_short_audit.json');args=p.parse_args()
    res=study();save(args.out,(json.dumps(res,indent=2,sort_keys=True,default=str)+'\n').encode(),args.verify)
    for key,r in res['periods'].items():print(key,r['path'],r['fills'],r['autonomous_3_10'],r['conditional_exits']['magic_mode'])
