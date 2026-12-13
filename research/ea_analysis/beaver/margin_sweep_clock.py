"""Offline, journal-only Mode 38 test of a quarter-minute directional margin sweep.

python -B -m research.ea_analysis.beaver.margin_sweep_clock [--verify]
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal as D, ROUND_HALF_UP
import json
from itertools import islice
from pathlib import Path
import re
from typing import NamedTuple

from .attribution import CLOSE, FILL, MKT, MOD, STOP, TRIGGER, run_digest
from .exits import _ts
from .levels import DEFAULT_MT5, HERE, digest
from .native_book import EA, MARGIN, PLACEMENT, REMOVAL
from .run import save
from .short_audit import PERIODS
from .short_margin import SKIP


SIDES = ('buy', 'sell')
CENT = D('.01')
EMPTY = ((), ())
END_DATES = {'nov': '2026.12.01', 'dec': '2026.12.05'}  # requested exclusive cutoffs
SEALED = {'nov': (25,2396,'b22ffbfd45246ad3c0cec56041b94402fa8a38442b09c85453ae7c5da46a4332'),
          'dec': (2352,2912,'e76b769defd79217aed2d6c960f3347f921e2a30c822150bf4ed1789b0e9a120')}


class Order(NamedTuple):
    side: str
    lots: D
    price: D

    @property
    def reserve(self):
        return 5 * self.lots * self.price


class Event(NamedTuple):
    t: int
    line: int
    kind: str
    args: tuple


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y.%m.%d %H:%M:%S')


@dataclass
class Snapshot:
    queues: tuple  # directional (ticket, Order), already sorted by the frozen rule
    reserves: tuple
    free: D | None
    npos: int
    quote_time: int | None

    @property
    def pending(self):
        return self.queues != EMPTY

    def prediction(self, pct):
        if self.free is None:
            return None
        budget = self.free * pct / 100
        result = []
        for queue, total in zip(self.queues, self.reserves):
            drop = []
            for ticket, order in queue:
                if total <= budget:
                    break
                drop.append(ticket)
                total -= order.reserve
            result.append(tuple(drop))
        return tuple(result)


class State:
    def __init__(self, balance):
        self.balance = balance
        self.book = {}
        self.positions = {}
        self.brackets = {}
        self.quote = self.quote_time = None

    def apply(self, event):
        t, _, kind, args = event
        if kind == 'add':
            k, o = args
            assert k not in self.book
            self.book[k] = o
        elif kind == 'end':
            del self.book[args[0]]
        elif kind == 'open':
            k, o = args
            assert k not in self.positions
            self.positions[k] = (t, o)
        elif kind == 'close':
            k, exit_order = args
            opened, o = self.positions.pop(k)
            self.brackets.pop(k,None)
            assert o.side != exit_order.side and o.lots == exit_order.lots
            assert opened // 86400 == t // 86400, 'Overnight position: swap not observed'
            gross = 100 * o.lots * (exit_order.price - o.price) * (1 if o.side == 'buy' else -1)
            self.balance += gross.quantize(CENT, rounding=ROUND_HALF_UP)
        elif kind == 'quote':
            self.quote_time, self.quote = t, args
        elif kind == 'bracket':
            k,sl,tp = args
            assert k in self.positions
            self.brackets[k] = (sl,tp)

    def free_bounds(self):
        """Conditional on live stops/targets not crossed at the last processed quote.

        Sum per-position outer ranges (also conservative for correlated marks).
        An absent TP/SL makes this diagnostic unavailable; do not invent one.
        """
        lo = hi = self.balance
        for k,(_,o) in self.positions.items():
            sl,tp = self.brackets.get(k,(None,None))
            if not sl or not tp: return None
            sign = 1 if o.side == 'buy' else -1
            if sign*(tp-sl) < 0: return None  # native can move SL beyond TP on the fill tick
            lo += sign * 100*o.lots*(sl-o.price) - o.reserve
            hi += sign * 100*o.lots*(tp-o.price) - o.reserve
        assert lo <= hi
        return lo,hi

    def snapshot(self):
        free = self.balance
        for _, o in self.positions.values():
            if self.quote is None:
                free = None
                break
            bid, ask = self.quote
            free += 100 * o.lots * (bid-o.price if o.side == 'buy' else o.price-ask) - o.reserve
        queues = tuple(tuple(sorted(((k,o) for k,o in self.book.items() if o.side == s),
                                    key=lambda item: (item[1].price,item[0]), reverse=True)) for s in SIDES)
        return Snapshot(queues, tuple(sum((o.reserve for _,o in q), D(0)) for q in queues),
                        free, len(self.positions), self.quote_time)


def replay_second(state, changes, inspect=None):
    """Strictly earlier state, then apply journal lines in order; no next quote lookup."""
    pre = state.snapshot()
    for event in changes:
        if inspect:
            inspect(state, event)
        state.apply(event)
    return pre, state.snapshot()


def journal(label, port, first, end, root):
    """Seal the original short_audit.read_period runs; ignore subsequent runs and CSVs."""
    path = root / f'Tester/Agent-127.0.0.1-{port}/logs/20261207.log'
    start_line, finish_line, expected_sha = SEALED[label]
    run_sha = run_digest(path,(start_line,finish_line))
    assert run_sha == expected_sha, 'Native journal block differs'
    with path.open(encoding='utf-16') as f:
        run = [line.rstrip('\r\n').split('\t', 4)[-2:] for line in islice(f,start_line-1,finish_line)]
    marker = rf'GOLD.pro,M15: testing of Experts\Market\Gold Beaver.ex5 from {first} 00:00 to {end} 00:00 started with inputs:'
    assert run[0][-1] == marker and 'thread finished' in run[-1][-1]
    assert not any('started with inputs:' in row[-1] for row in run[1:])
    assert any('Test passed in ' in row[-1] for row in run)
    assert [v.strip() for s,v in run if s == 'Tester' and v.strip().startswith('Mode=')] == ['Mode=38']
    starts, ends, event_rows, reports = [], {}, [], {}
    entry_brackets = []
    actual = defaultdict(lambda: [[], []]); market_days = set(); expected = None; initial = final = None
    forced = []; clocks = []
    for ln, (src, msg) in enumerate(run, start_line):
        if src == 'Tester' and msg.startswith('final balance '):
            final = D(msg.split()[2])
        time, sep, e = msg.partition('   ')
        if not sep or not re.fullmatch(r'\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d', time):
            continue
        t = _ts(time)
        def add(kind, *args):
            event_rows.append(Event(t, ln, kind, args))
        if src == EA and e.startswith('[Margin] one '):
            initial = D(re.search(r'free margin ([\d.]+)\)', e)[1]); continue
        if src == 'Trade' and (m := PLACEMENT.fullmatch(e)):
            s,v,p,sl,tp,bid,ask = m.groups(); o = Order(s,D(v),D(p))
            add('quote',D(bid),D(ask)); add('placement_index',len(starts),o); starts.append((ln,o))
            entry_brackets.append((D(sl),D(tp)))
        elif src == 'Trade' and ((m := REMOVAL.fullmatch(e)) or (m := STOP.fullmatch(e))):
            state,k,s,v,p = m.groups() if len(m.groups()) == 5 else ('filled',*m.groups())
            k = int(k); assert k not in ends
            ends[k] = (ln,t,Order(s,D(v),D(p)),state); add('end',k)
            if state == 'filled': expected = ('open', k, None)
            if state == 'canceled due end of test': forced.append(t)
        elif src == 'Trade' and (m := MKT.fullmatch(e)):
            add('quote',D(m[5]),D(m[6])); expected = ('open', None, (D(m[3]),D(m[4] or '0')))
        elif src == 'Trade' and (m := CLOSE.fullmatch(e)):
            add('quote',D(m[4]),D(m[5])); expected = ('close', int(m[3]), None)
        elif src == 'Trade' and (m := TRIGGER.fullmatch(e)):
            expected = ('close', int(m[2]), None)
        elif src == 'Trades' and (m := FILL.fullmatch(e)):
            _,s,v,p,k = m.groups(); kind, pid, bracket = expected; expected = None
            if kind == 'open': assert pid in (None, int(k))
            add(kind, int(k) if kind == 'open' else pid, Order(s,D(v),D(p)))
            if kind == 'open':
                if bracket is None: add('bracket_by_id',int(k))
                else: add('bracket',int(k),*bracket)
        elif src == EA and (m := MARGIN.fullmatch(e)):
            k,free,s,reserve = m.groups(); k = int(k)
            assert k not in reports and ends[k][:2] == (ln-1,t) and ends[k][2].side == s and ends[k][3] == 'canceled'
            reports[k] = (D(free),D(reserve)); actual[t][SIDES.index(s)].append(k)
        elif src == EA and (m := SKIP.fullmatch(e)):
            add('skip_check',D(m[6]),D(m[4]),D(m[5]))
        elif src == 'Trade' and (m := MOD.fullmatch(e)):
            add('bracket',int(m[1]),D(m[5]),D(m[6] or '0'))
            add('tick_evidence')
        else:
            assert '[Margin] pending #' not in e and (src != 'Trades' or not e.startswith('deal #'))
            assert src != 'Trade' or not e.startswith(('buy stop ','sell stop ','order [#','order canceled','order expired','market ','take profit triggered','stop loss triggered'))
    assert expected is None and initial is not None and final is not None
    ids = sorted(ends); groups = defaultdict(list)
    brackets = dict(zip(ids,entry_brackets,strict=True))
    for k,(ln,o) in zip(ids,starts,strict=True): assert ln < ends[k][0] and o == ends[k][2]
    for ev in event_rows:
        if ev.kind == 'placement_index':
            idx,o = ev.args; ev = ev._replace(kind='add',args=(ids[idx],o))
        elif ev.kind == 'bracket_by_id':
            k, = ev.args; ev = ev._replace(kind='bracket',args=(k,*brackets[k]))
        if ev.kind in ('open','close','quote','tick_evidence','skip_check'):
            market_days.add(ev.t//86400)
        groups[ev.t].append(ev); clocks.append(ev.t)
    assert clocks == sorted(clocks)
    cutoff = min([_ts(END_DATES[label]+' 00:00:00')]+forced)
    assert all(t < cutoff for t in actual)
    return groups, actual, reports, initial, final, market_days, cutoff, dict(
        agent=port, log=path.name, bounds=[start_line,finish_line], run_sha256=run_sha,
        placements=len(ids), scored_end_exclusive=stamp(cutoff))


def cm(counter, prediction, observed):
    counter[('tp' if observed else 'fp') if prediction else ('fn' if observed else 'tn')] += 1


def counter4():
    return Counter({k:0 for k in ('tp','fp','fn','tn')})


def period(label, port, first, end, root):
    groups, actual, reports, initial, final, days, cutoff, source = journal(label,port,first,end,root)
    state = State(initial); snaps = state.snapshot(); preds = {p: EMPTY for p in (90,95,100)}
    counts = defaultdict(counter4); shape = Counter(); selection = Counter(); checks = defaultdict(list)
    errors = []; collisions = []; witnesses = {}; extrema = {}; positives = []; since_market = None
    sidescore = counter4(); first_t = _ts(first+' 00:00:00'); labels = set()
    interval = state.free_bounds(); bound_checks = Counter(); bound_score=counter4(); oracle = Counter()
    thresholds = {}; boundary_types=defaultdict(Counter); recent_change=None

    def printed_in_bounds(st,tag,free):
        if not st.positions: return
        pair=st.free_bounds(); bound_checks[tag+'_open']+=1
        if pair is not None:
            bound_checks[tag+'_bounded']+=1
            bound_checks[tag+'_within_10c']+=pair[0]-D('.10')<=free<=pair[1]+D('.10')

    def inspect(st, ev):
        if ev.kind == 'skip_check':
            free, *reserves = ev.args; q = st.snapshot()
            printed_in_bounds(st,'skip',free)
            for old,seen in zip(q.reserves,reserves): checks['skip_reserve'].append(abs(old-seen))
            checks['skip_free_open' if q.npos else 'skip_free_flat'].append(abs(q.free-free))
        elif ev.kind == 'end' and ev.args[0] in reports:
            k, = ev.args; q = st.snapshot(); i = SIDES.index(st.book[k].side); pool = q.queues[i]; ids = [j for j,_ in pool]
            high = pool[0][1].price; same_price = [j for j,o in pool if o.price == high]
            selection['total'] += 1; selection['highest_then_id'] += ids[0] == k
            selection['multiple_choices'] += len(ids)>1; selection['tie_at_highest'] += len(same_price)>1
            selection['latest_id_only'] += max(ids) == k; selection['earliest_id_only'] += min(ids) == k
            selection['notional_then_id'] += max(pool,key=lambda x:(x[1].reserve,x[0]))[0] == k
            free, shown = reports[k]; checks['removal_reserve'].append(abs(q.reserves[i]-shown))
            printed_in_bounds(st,'margin',free)
            checks['removal_free_open' if q.npos else 'removal_free_flat'].append(abs(q.free-free))
            selection['printed_over_95pct'] += shown > free*D('.95')

    # 5s candidate polling lattice includes every 15s candidate; replay :59 and any
    # other off-grid trade timestamps as well. Empty seconds reuse an immutable snapshot.
    times = sorted(set(range(first_t,cutoff,5)) | set(groups))
    for t in times:
        events = groups.get(t,()); before = snaps; pre_preds = preds; pre_interval=interval
        observed = tuple(tuple(x) for x in actual.get(t,EMPTY)); yes = observed != EMPTY
        mutations = {e.kind for e in events if e.kind in ('add','open','close','quote','end') and
                     not (e.kind == 'end' and e.args[0] in reports)}
        if events:
            _, snaps = replay_second(state, events, inspect)
            preds = {p: snaps.prediction(p) for p in (90,95,100)}
            interval=state.free_bounds()
        in_domain = t < cutoff and t//86400 in days
        fresh = since_market is not None and 0 < t-since_market <= 15
        if in_domain and t%15 == 0 and mutations and (before.pending or snaps.pending):
            shape['boundary_with_mutation_or_quote'] += 1
            collision_type = '+'.join(sorted(mutations)); bt=boundary_types[collision_type]; bt['slots']+=1
            bt['observed_sweep']+=yes
            if yes: shape['sweep_with_simultaneous_mutation_or_quote'] += 1
            # At a silent boundary positive information must not be used to select a prefix.
            if not yes and pre_preds[95] != preds[95]:
                shape['silent_boundary_pre_post_different_ids'] += 1
                if (pre_preds[95] == EMPTY) != (preds[95] == EMPTY):
                    shape['silent_boundary_pre_post_different_trigger'] += 1
                    bt['silent_trigger_flips']+=1
                    if len(collisions)<4:
                        collisions.append(dict(t=stamp(t), native_lines=sorted({e.line for e in events}),
                                               pre=pre_preds[95],post=preds[95],changes=sorted(mutations)))
        if in_domain and t%5 == 0 and before.pending:
            assert before.free is not None
            for cadence in (5,15,30,60):
                cm(counts[f'clock_{cadence}s_95_on_common_5s_grid'],t%cadence==0 and pre_preds[95]!=EMPTY,yes)
            if t%15 == 0:
                if yes: labels.add(t)
                guess = pre_preds[95]; hit = guess != EMPTY
                strata = ['all', 'open' if before.npos else 'flat']
                if fresh: strata.append('recent_nonmargin_event_le15s')
                next_after_change = recent_change is not None and 0 < t-recent_change <= 15
                if next_after_change: strata.append('first_quarter_after_native_book_or_position_change')
                cm(counts['quarter_95_gated_on_recent_book_or_position_change'],hit and next_after_change,yes)
                if mutations: strata.append('same_second_mutation_or_quote')
                if before.npos:
                    age = t-before.quote_time
                    strata.append('open_quote_age_le15s' if age<=15 else 'open_quote_age_gt15s')
                    # Check across the whole admissible free-margin interval, not just
                    # at a single stale mark. Ten cents clearance for rounding.
                    peak=max(before.reserves)
                    if pre_interval is None: bound_checks['open_unbounded']+=1
                    elif peak > (pre_interval[1]+D('.10'))*D('.95')+D('.10'): cm(bound_score,True,yes)
                    elif peak <= (pre_interval[0]-D('.10'))*D('.95')-D('.10'): cm(bound_score,False,yes)
                    else: bound_checks['open_indeterminate']+=1
                for key in strata: cm(counts['quarter_95_'+key],hit,yes)
                for p in (90,100): cm(counts[f'quarter_{p}_all'],pre_preds[p]!=EMPTY,yes)
                for i in range(2):
                    if before.queues[i]: cm(sidescore,bool(guess[i]),bool(observed[i]))
                if yes:
                    shape['exact_directional_sequences_positive'] += guess==observed
                    # Diagnostic only: this free margin is printed after the cancellation.
                    fs={reports[k][0] for ks in observed for k in ks}; assert len(fs)==1; printed=fs.pop()
                    oracle['episodes']+=1; oracle['exact_sequences']+=replace(before,free=printed).prediction(95)==observed
                    if printed > 0:
                        for i,q in enumerate(before.queues):
                            pool=dict(q); reserve=before.reserves[i]
                            for k in observed[i]:
                                ratio=100*reserve/printed
                                if 'min_before_removal' not in thresholds or ratio < thresholds['min_before_removal'][0]:
                                    thresholds['min_before_removal']=(ratio,stamp(t),SIDES[i],k)
                                reserve-=pool[k].reserve
                            ratio=100*reserve/printed
                            if 'max_after_episode' not in thresholds or ratio > thresholds['max_after_episode'][0]:
                                thresholds['max_after_episode']=(ratio,stamp(t),SIDES[i])
                    positives.append(dict(t=stamp(t), observed=observed,predicted=guess,
                        free=str(before.free),reserve=[str(x) for x in before.reserves],positions=before.npos,
                        since_prior_book_or_position_change_s=t-recent_change if recent_change is not None else None,
                        last_explicit_quote_age_s=t-before.quote_time if before.quote_time is not None else None))
                if guess != observed and len(errors)<15:
                    errors.append(dict(t=stamp(t), pre=guess, observed=observed, positions=before.npos,
                        last_explicit_quote_age_s=t-before.quote_time if before.quote_time is not None else None))
                if not before.npos and before.free > 0:
                    key='lowest_positive' if yes else 'highest_negative'
                    ratio=100*max(before.reserves)/before.free
                    if key not in extrema or (ratio<extrema[key] if yes else ratio>extrema[key]):
                        extrema[key]=ratio; witnesses[key]=dict(t=stamp(t),pct=str(ratio),free=str(before.free),
                            reserves=[str(v) for v in before.reserves],observed=observed)
        elif yes:
            shape['positive_outside_scoring_domain'] += 1
        if mutations or any(e.kind in ('tick_evidence','skip_check') for e in events): since_market=t
        if mutations & {'end','add','open','close'}: recent_change=t

    assert not state.positions and not state.book and state.balance == final
    # No positive may silently disappear from the 5s or quarterly denominators.
    out_of_quarter = sorted(set(actual)-labels)
    freq=Counter(stamp(t)[-2:] for t in actual)
    shape['sweep_with_simultaneous_mutation_or_quote']+=0
    def summary(xs):
        v=sorted(xs); return dict(n=len(v),within_1c=sum(x<=CENT for x in v),within_10c=sum(x<=D('.1') for x in v),
                                  median_abs_usd=str(v[len(v)//2]),max_abs_usd=str(v[-1]))
    return dict(source=source, balance_reconciled=str(final),event_seconds=len(actual),seconds_of_minute=freq,
                unscored_positive_seconds=[stamp(t) for t in out_of_quarter], native_removals=len(reports),
                clocks=counts,side_quarter_95=sidescore,selection=selection,shape=shape,
                accounting_checks={k:summary(v) for k,v in checks.items()},flat_threshold_witnesses=witnesses,
                contemporaneous_free_diagnostic=dict(oracle,threshold_witness_pct={k:[str(v[0]),*v[1:]] for k,v in thresholds.items()}),
                open_bracket_sensitivity=dict(confusion_when_decisive=bound_score,coverage_checks=bound_checks),
                simultaneous_boundary_types=boundary_types,
                pre_post_examples=collisions,sequence_mismatch_examples=errors,positive_seconds=positives)


def study(root=DEFAULT_MT5):
    return dict(protocol={
        'split':'November first; fixed 15s phase 0, 95%, max-by-direction and highest price/highest ticket also evaluated unchanged in December.',
        'domain':'One candidate per broker quarter minute with a strictly prior pending on dates with independent journal trade activity; exclude forced test end. Silence = no margin removal, not proof timer ran. Includes illiquid and closed hours on these dates.',
        'common_grid':'5/15/30/60s models compared on the SAME 5s wall lattice and SAME native history; no self-generated book.',
        'features':'Only earlier journal events. Reserves=5*lots*entry USD each, independently per side. Free=initial cash + rounded realized gross + floating at last earlier explicit bid/ask - entry margin of open positions. No HCC, CSV or fill-price-as-quote. Assert no overnight position and reconcile terminal balance.',
        'timing':'Main score takes state before all lines of the second, even when a quote, placement or fill has that timestamp. Positives reconciled to adjacent cancellation line. Also compare post-state at silent simultaneous boundaries; last quote may be stale. Per-ticket selection uses exact native line order.',
        'cascade':'For each side remove highest (price,ID) while side reserve > 95% of free. Sequence equality is ordered within each side; no assertion of inter-side priority.',
        'negative_controls':'90% and 100% budget and alternative clock periods prespecified. Recent activity = latest prior non-margin mutation, explicit quote, edit or refusal at most 15s ago. Repeated silent slots are not independent trials.',
        'oracle':'Only for labeled positive episodes: separately substitute the free amount printed AFTER removal, validate the entire cascade and tabulate the maximum surviving and minimum removed directional reserve/free. Not a forecast.',
        'bracket_sensitivity':'Secondary diagnostic for open positions only: if executable marks lie inside every current native SL/TP, bound free by summing individual worst/best marked PnLs. Missing/inverted brackets abstain; use 10c clearance for both free and reserve. The tester can defer a trigger, so validate the assumption against printed free, not a hard bound.',
        'threshold':'For flat pre-second snapshots, strict positive if max side reserve/free > threshold. Highest negative is inclusive lower bound; lowest positive exclusive upper bound. Rounded source amounts limit identification.'},
        code_sha256=digest(Path(__file__)),periods={label:period(label,port,first,end,root) for label,port,first,end in PERIODS})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',action='store_true'); parser.add_argument('--out',type=Path,default=HERE/'results_margin_sweep_clock.json')
    args = parser.parse_args(); result = study()
    save(args.out,(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),args.verify)
    for label,v in result['periods'].items(): print(label,v['clocks']['quarter_95_all'],v['shape'],v['selection'])
