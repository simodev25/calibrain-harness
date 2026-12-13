"""Offline falsification of the frozen margin sweep using the PINNED synthetic M1 tape.

python -B -m research.ea_analysis.beaver.margin_sweep_tape [--verify]
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import replace
from decimal import Decimal as D
import json
from pathlib import Path
from statistics import median

from . import margin_sweep_clock as clock
from . import short_audit as au
from .levels import HERE, digest, rate_rows
from .run import save


ARMS = ('last_print', 'strict', 'inclusive')
HCC_SHA = '06c3a52f384ca0725e3add0aa7a7379d74b3a4fbfb91f36d823d95f027309eba'


def last_tick(times, ticks, t, inclusive):
    index = (bisect_right if inclusive else bisect_left)(times,t) - 1
    return ticks[index] if index >= 0 else None


def marked_free(state, tick):
    """Same units as short_margin: quote cents × lots is USD of P&L on a 100oz contract."""
    _,bid,ask = tick
    free = state.balance
    for _,order in state.positions.values():
        entry = order.price*100
        free += order.lots*(bid-entry if order.side=='buy' else entry-ask) - order.reserve
    return free


def empty_score():
    return dict(trigger=clock.counter4(), sequences=Counter({k:0 for k in (
        'quarters','positive_episodes','directional_exact_all','directional_exact_positive',
        'ticket_ids_predicted','ticket_ids_observed','ticket_ids_in_both_at_same_quarter',
        'chronological_buy_first_exact_positive','chronological_sell_first_exact_positive')}))


def score(summary, guess, observed, native_order):
    positive = observed != clock.EMPTY
    clock.cm(summary['trigger'], guess!=clock.EMPTY, positive)
    c=summary['sequences']; c['quarters']+=1; c['positive_episodes']+=positive
    c['directional_exact_all']+=guess==observed
    c['directional_exact_positive']+=positive and guess==observed
    predicted=guess[0]+guess[1]
    c['ticket_ids_predicted']+=len(predicted); c['ticket_ids_observed']+=len(native_order)
    c['ticket_ids_in_both_at_same_quarter']+=len(set(predicted).intersection(native_order))
    if positive:
        c['chronological_buy_first_exact_positive']+=predicted==native_order
        c['chronological_sell_first_exact_positive']+=(guess[1]+guess[0])==native_order


def analyze(spec, times, ticks):
    label,port,first,end=spec
    events, actual, reports, initial, final, days, cutoff, source=clock.journal(label,port,first,end,au.DEFAULT_MT5)
    state=clock.State(initial); before=state.snapshot(); prior_change=None
    scores={arm:{s:empty_score() for s in ('all_quarters','first_after_change')} for arm in ARMS}
    paired=Counter(); checks={a:{'open':[],'flat':[]} for a in ARMS}
    episodes=[]; failures=[]; compared=set(); native_quotes=set(); crossing_examples=[]; old_only=[]
    grid=range(au._ts(first+' 00:00:00'),cutoff,15)
    for t in sorted(set(events) | set(grid)):
        group=events.get(t,())
        if t in grid and t//86400 in days and before.pending:
            observed=tuple(tuple(v) for v in actual.get(t,clock.EMPTY)); positive=observed!=clock.EMPTY
            native_order=tuple(e.args[0] for e in group if e.kind=='end' and e.args[0] in reports)
            assert sorted(native_order)==sorted(observed[0]+observed[1])
            if positive: compared.add(t)
            first_after=prior_change is not None and 0<t-prior_change<=15
            a=last_tick(times,ticks,t,False); b=last_tick(times,ticks,t,True)
            assert a is not None and b is not None and a[0]<t and b[0]<=t
            free={'last_print':before.free,'strict':marked_free(state,a),'inclusive':marked_free(state,b)}
            assert all(f is not None for f in free.values())
            guesses={arm:replace(before,free=f).prediction(95) for arm,f in free.items()}
            for arm,guess in guesses.items():
                score(scores[arm]['all_quarters'],guess,observed,native_order)
                if first_after: score(scores[arm]['first_after_change'],guess,observed,native_order)
            paired['simultaneous_tick_quarters']+=b[0]==t
            paired['simultaneous_tick_with_position']+=b[0]==t and before.npos>0
            paired['simultaneous_tick_positive']+=b[0]==t and positive
            paired['simultaneous_tick_positive_with_position']+=b[0]==t and positive and before.npos>0
            paired['different_free']+=free['strict']!=free['inclusive']
            paired['different_trigger']+=(guesses['strict']==clock.EMPTY)!=(guesses['inclusive']==clock.EMPTY)
            paired['different_sequence']+=guesses['strict']!=guesses['inclusive']
            if free['strict']!=free['inclusive'] and len(crossing_examples)<3:
                crossing_examples.append(dict(t=clock.stamp(t),prior_tick=a,same_second_tick=b,
                    strict_free=str(free['strict']),inclusive_free=str(free['inclusive']),observed=observed,
                    strict=guesses['strict'],inclusive=guesses['inclusive']))
            if guesses['last_print']!=observed and guesses['strict']==observed and len(old_only)<3:
                old_only.append(dict(t=clock.stamp(t),printed_quote_age_s=t-before.quote_time,
                    first_after_change=first_after,reserves=list(map(str,before.reserves)),free={k:str(v) for k,v in free.items()},
                    old=guesses['last_print'],strict=guesses['strict'],observed=observed))
            if positive or any(guesses[k]!=observed for k in ('strict','inclusive')):
                row=dict(t=clock.stamp(t),native_order=native_order,observed=observed,predicted=guesses,
                    first_after_change=first_after,open_positions=before.npos,reserves=list(map(str,before.reserves)),
                    free={k:str(v) for k,v in free.items()},strict_tick=a,inclusive_tick=b)
                if positive:
                    shown={reports[k][0] for k in native_order}; assert len(shown)==1
                    printed=shown.pop(); row['printed_free']=str(printed)
                    for arm,estimate in free.items():
                        checks[arm]['open' if before.npos else 'flat'].append(abs(estimate-printed))
                    episodes.append(row)
                if any(guesses[k]!=observed for k in ('strict','inclusive')): failures.append(row)
        # Neither the quote nor any placement, fill or removal at t is visible in
        # the pre-timer ledger. Current lines affect only later decision opportunities.
        for event in group:
            if event.kind=='quote': native_quotes.add((t,*event.args))
            if event.kind in ('add','open','close','end') and not (event.kind=='end' and event.args[0] in reports):
                prior_change=t
            state.apply(event)
        if group: before=state.snapshot()
    assert compared==set(actual) and not state.positions and not state.book and state.balance==final
    quote_check=Counter(total=len(native_quotes))
    for t,bid,ask in native_quotes:
        tick=last_tick(times,ticks,t,True)
        quote_check['timestamp_exact']+=tick is not None and tick[0]==t
        quote_check['bid_ask_both_exact']+=tick==(t,bid*100,ask*100)
    def summary(xs):
        return dict(n=len(xs),within_10c=sum(x<=D('.10') for x in xs),
                    median_abs_usd=str(median(xs)) if xs else None,max_abs_usd=str(max(xs)) if xs else None)
    return dict(source=source,scores=scores,strict_vs_inclusive=paired,quote_crosscheck=quote_check,
                free_vs_printed_per_positive_episode={k:{s:summary(xs) for s,xs in groups.items()} for k,groups in checks.items()},
                synthetic_sequence_errors=failures,positive_episodes=episodes,quote_order_examples=crossing_examples,
                stale_print_corrected_examples=old_only)


def study():
    pinned_hash=digest(au.PINNED); assert pinned_hash==HCC_SHA
    begin=au._ts('2026.10.30 00:00:00'); end=au._ts('2026.12.05 00:00:00')
    bars=(b for b in rate_rows(au.PINNED) if begin<=b[0]<end and b[-1]); times,ticks=au.tape(bars,'bull_low_first')
    assert all(a<b for a,b in zip(times,times[1:]))
    prior_path=HERE/'results_margin_sweep_clock.json'; prior=json.loads(prior_path.read_text())
    r={label:analyze((label,port,a,b),times,ticks) for label,port,a,b in au.PERIODS}
    for name,p in r.items():
        control=p['scores']['last_print']; old=prior['periods'][name]
        for scope,key in [('all_quarters','quarter_95_all'),('first_after_change','quarter_95_first_quarter_after_native_book_or_position_change')]:
            assert control[scope]['trigger']==old['clocks'][key]
        assert control['all_quarters']['sequences']['directional_exact_positive']==old['shape']['exact_directional_sequences_positive']
    return dict(method={
        'scope':'Same sealed native history and quarter opportunities as margin_sweep_clock; November then December unchanged. Previous JSON only checked after scoring. No new tester run.',
        'tape':'PINNED positive-volume M1 bars, bull_low_first: bullish/equal O,L,H,C; bearish O,H,L,C at 0,20,40,59 s. Ask=bid+bar spread. Cents. Carry last tick over gaps; completed-bar synthesis, not tick history or a live feed.',
        'arms':'Strict selects greatest tick time < timer; inclusive selects <= timer. Both always use book, positions and cash strictly BEFORE the timer second. last_print is the unchanged journal-only baseline.',
        'budget':'5 USD * lots * requested price per pending on its own side; 5 * lots * entry margin for each open position. Free=cash+floating at bid (buy) or ask (sell) less open margin. Remove highest (price,ID) per side until reserve <= 95% of free.',
        'score':'All quarter boundaries with preexisting pending on native-active dates; first_after_change is subset with native non-margin book/position mutation 1..15 seconds earlier. Native prior history is given; repeated negatives are not independent. Printed margin is only a post-score diagnostic.',
        'sequence':'Exact directional lists include multiplicity and within-side order. Also score chronological buy-first and sell-first conventions against the actual interleaved removal lines; empty-negative exact matches are separately identifiable. Ticket overlap uses ID and timer second.'},
        sources=dict(code_sha256=digest(Path(__file__)),clock_code_sha256=digest(Path(clock.__file__)),
            tape_code_sha256=digest(Path(au.__file__)),pinned_sha256=pinned_hash,previous_artifact_sha256=digest(prior_path)),periods=r)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--verify',action='store_true')
    p.add_argument('--out',type=Path,default=HERE/'results_margin_sweep_tape.json'); args=p.parse_args()
    r=study(); save(args.out,(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    for label,v in r['periods'].items():
        print(label,{a:g['all_quarters']['trigger'] for a,g in v['scores'].items()},v['strict_vs_inclusive'])
