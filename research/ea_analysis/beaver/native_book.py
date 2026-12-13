"""Native pending-ticket ledger, Mode 38 stop 3/10, from two offline exports.

python -B -m research.ea_analysis.beaver.native_book [--verify]
"""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal as D
from itertools import islice
import json
from pathlib import Path
import re
from statistics import median

from ..beaver_reference import _check, _number, _records, _time
from .attribution import NUM, QUOTE, STOP, completed_run, run_digest
from .data import digest
from .levels import DEFAULT_MT5, HERE


EA = 'Gold Beaver (GOLD.pro,M15)'
SIDES = ('buy', 'sell')
FMT = '%Y.%m.%d %H:%M:%S'
PLACEMENT = re.compile(rf'(buy|sell) stop ({NUM}) GOLD\.pro at ({NUM}) sl: ({NUM}) tp: ({NUM}) {QUOTE}')
REMOVAL = re.compile(rf'order (canceled due end of test|canceled|expired) \[#(\d+) (buy|sell) stop ({NUM}) GOLD\.pro at ({NUM})\]')
MARGIN = re.compile(rf"\[Margin\] pending #(\d+) removed - free margin (-?{NUM}) cannot carry this chart's (buy|sell) orders \(({NUM})\)")


def signature(side, price, sl, tp):
    sign = 1 if side == 'buy' else -1
    return (sign * (price - sl), sign * (tp - price)) == (3, 10)


@dataclass
class Ticket:
    id: int
    opened: datetime
    ended: datetime
    side: str
    price: D
    lots: D
    html_state: str
    status: str = ''
    reason: str = ''
    deal: int | None = None
    terminal_line: int | None = None
    reason_line: int | None = None
    placement_lines: list = field(default_factory=list)  # indistinguishable requests share a candidate list

    @property
    def age(self):
        return int((self.ended - self.opened).total_seconds())


def from_records(records):
    tickets = {}
    for section, r in records:
        if section == 'Orders':
            opened, raw, symbol, kind, volume, price, sl, tp, ended, state, _ = r
            if kind not in ('buy stop', 'sell stop') or not sl or not tp:
                continue
            side = kind.split()[0]
            if not signature(side, D(price), D(sl), D(tp)):
                continue
            n = int(raw)
            lots, filled = map(_number, volume.split('/'))
            t = Ticket(n, _time(opened), _time(ended), side, D(price), lots, state)
            _check(symbol == 'GOLD.pro' and n not in tickets and t.age >= 0 and lots > 0 and
                   ((state == 'filled' and filled == lots) or (state in ('canceled','expired') and not filled)),
                   f'Invalid native stop order #{n}')
            tickets[n] = t
        elif section == 'Deals' and r[7] and (t := tickets.get(int(r[7]))) is not None:
            _check(t.html_state == 'filled' and t.deal is None and t.ended == _time(r[0]) and
                   (r[2], r[3], r[4], D(r[5])) == ('GOLD.pro', t.side, 'in', t.lots),
                   f'Inconsistent native deal {r[1]} for #{t.id}')
            t.deal = int(r[1])
    _check(all((t.deal is not None) == (t.html_state == 'filled') for t in tickets.values()), 'Missing entry deal')
    return tickets


def events(log, bounds):
    with log.open(encoding='utf-16') as f:
        for n, line in enumerate(islice(f, bounds[0]-1, bounds[1]), bounds[0]):
            parts = line.rstrip('\r\n').split('\t', 4)
            if len(parts) == 5:
                yield n, parts[3], parts[4]


def reconcile(tickets, journal):
    """Terminal and reason by ticket identity; accepted requests without IDs by multiset."""
    expected = defaultdict(list)
    for t in tickets.values():
        expected[t.opened, t.side, t.lots, t.price].append(t)
    placements = defaultdict(list)
    mode = []
    for n, source, message in journal:
        clock, text = message[:19], message[19:].lstrip()
        if source == 'Tester' and message.strip().startswith('Mode='):
            mode.append(message.strip())
        elif source == EA and (m := MARGIN.fullmatch(text)):
            raw, _, side, _ = m.groups()
            if (t := tickets.get(int(raw))) is not None:
                _check(t.ended == _time(clock) and t.side == side and t.reason == 'unspecified' and
                       t.reason_line is None, f'Inconsistent margin reason #{t.id} at {n}')
                t.reason, t.reason_line = 'free_margin', n
        elif source == 'Trade':
            if m := PLACEMENT.fullmatch(text):
                side, lots, price, sl, tp, _, _ = m.groups()
                if signature(side, D(price), D(sl), D(tp)):
                    placements[_time(clock), side, D(lots), D(price)].append(n)
                continue
            if m := STOP.fullmatch(text):
                raw, side, lots, price = m.groups()
                status, reason = 'filled', 'stop_trigger'
            elif m := REMOVAL.fullmatch(text):
                tag, raw, side, lots, price = m.groups()
                status, reason = {'canceled': ('canceled', 'unspecified'), 'expired': ('expired', 'explicit_expiry'),
                                  'canceled due end of test': ('canceled', 'end_of_test')}[tag]
            else:
                continue
            if (t := tickets.get(int(raw))) is not None:
                _check(t.terminal_line is None and (t.ended,t.side,t.lots,t.price) == (_time(clock),side,D(lots),D(price)) and
                       (status == t.html_state or (status == 'expired' and t.html_state == 'canceled')),
                       f'Inconsistent terminal event #{t.id} at {n}')
                t.status, t.reason, t.terminal_line = status, reason, n
                if reason != 'unspecified':
                    t.reason_line = n
    _check(mode == ['Mode=38'], f'Wrong mode: {mode}')
    _check(expected.keys() == placements.keys() and all(len(v) == len(placements[k]) for k,v in expected.items()),
           'Accepted placement multiset differs from native HTML tickets')
    for k, group in expected.items():
        for t in group:
            _check(t.terminal_line is not None, f'Missing terminal event #{t.id}')
            t.placement_lines = placements[k]


def profile(hist):
    """Weighted median, including the standard average on an even split."""
    n = sum(hist.values())
    def at(i):
        for value, count in sorted(hist.items()):
            if i < count:
                return value
            i -= count
    return {'n': n, 'median': (at((n-1)//2) + at(n//2))/2 if n else None, 'max': max(hist, default=None),
            'histogram': {str(k): v for k,v in sorted(hist.items())}}


def book(tickets, start, end, links):
    # Only positive-duration intersections matter. Ends release their slots before
    # starts at the same broker second; placement order among equal starts is immaterial.
    adds, removes, active = defaultdict(list), defaultdict(list), {s: {} for s in SIDES}
    clocks = {start, end}
    for t in tickets.values():
        if t.opened >= end or t.ended <= start or t.opened == t.ended:
            continue
        if t.opened < start:
            active[t.side][t.id] = t
        else:
            adds[t.opened].append(t); clocks.add(t.opened)
        if t.ended < end:
            removes[t.ended].append(t); clocks.add(t.ended)
    hist, dups, max_at = defaultdict(Counter), Counter(), Counter()
    times = sorted(clocks)
    for now, later in zip(times, times[1:]):
        for t in removes[now]:
            del active[t.side][t.id]
        placed_sides = set()
        for t in sorted(adds[now], key=lambda x: x.id):
            placed_sides.add(t.side)
            pending = active[t.side]
            for other in pending.values():
                if other.price == t.price:
                    links[t.id]['overlaps'].append(other.id)
                    dups[t.side, 'same' if t.opened == other.opened else 'older'] += 1
            pending[t.id] = t
        for side, pending in active.items():
            levels = Counter(t.price for t in pending.values())
            max_at[side] = max(max_at[side], max(levels.values(), default=0))
            hist[side, 'wall'][len(levels)] += int((later-now).total_seconds())
            if side in placed_sides:
                hist[side, 'prices'][len(levels)] += 1
                hist[side, 'tickets'][len(pending)] += 1
    return {s: {'placement_seconds': {'distinct_prices': profile(hist[s,'prices']), 'tickets': profile(hist[s,'tickets'])},
                'wall_clock_distinct_prices': profile(hist[s,'wall']), 'max_tickets_at_one_price': max_at[s],
                'same_open_second_pairs': dups[s,'same'], 'older_live_pairs': dups[s,'older']} for s in SIDES}


class Openings:
    def __init__(self, cohort):
        self.batches = defaultdict(lambda: defaultdict(list))
        for t in cohort:
            for key in (t.side, (t.side,t.price)):
                self.batches[key][t.opened].append(t)
        self.times = {k: sorted(v) for k,v in self.batches.items()}

    def next_batch(self, t, key):
        times = self.times[key]
        i = bisect_left(times, t.ended)
        while i < len(times):
            ts = times[i]
            group = [other for other in self.batches[key][ts] if other.id != t.id]
            if group:
                lag = int((ts-t.ended).total_seconds())
                relation = 'later_second'
                if lag == 0:
                    lines = [n for other in group for n in other.placement_lines]
                    relation = ('all_after_terminal' if lines and min(lines) > t.terminal_line else
                                'all_before_terminal' if lines and max(lines) < t.terminal_line else 'mixed_or_unknown')
                return [lag, sorted(x.id for x in group), relation]
            i += 1
        return None


def top(counts, n=10):
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def terminal_profile(rows):
    ages = sorted(t.age for t in rows)
    clocks, days = Counter(), defaultdict(set)
    wd = ('Mon','Tue','Wed','Thu','Fri','Sat','Sun')
    week = Counter()
    for t in rows:
        hh = t.ended.strftime('%H:%M:%S')
        clocks[hh] += 1; days[hh].add(t.ended.date()); week[wd[t.ended.weekday()] + ' ' + hh] += 1
    return {'n': len(ages), 'duration_s': {'min': ages[0], 'p25': ages[(len(ages)-1)//4], 'median': median(ages),
                                          'p75': ages[3*(len(ages)-1)//4], 'max': ages[-1]},
            'top_exact_durations_s': top(Counter(ages)), 'top_clocks': [[k,n,len(days[k])] for k,n in top(clocks)],
            'top_weekday_clocks': top(week)}


def repost_profile(group, links):
    out = {'terminal_tickets': len(group)}
    for label in ('next_side', 'next_price'):
        hits = [hit for t in group if (hit := links[t.id][label]) is not None]
        gaps = [hit[0] for hit in hits]
        out[label] = {'observed': len(hits), 'median_s_if_observed': median(gaps) if gaps else None,
                      'within_s_inclusive': {str(s): sum(x <= s for x in gaps) for s in (0,60,300,900,3600,86400)},
                      'same_second_journal_order': dict(Counter(order for gap,_,order in hits if gap == 0))}
    return out


def window(tickets, start, end):
    cohort = sorted((t for t in tickets.values() if start <= t.opened < end), key=lambda t: t.id)
    links = {t.id: {'overlaps': [], 'next_side': None, 'next_price': None} for t in cohort}
    opened = Openings(cohort)
    finished = [t for t in cohort if t.ended < end]
    groups = defaultdict(list)
    for t in finished:
        groups[t.reason].append(t)
        if t.status in ('expired', 'canceled'):
            links[t.id].update(next_side=opened.next_batch(t,t.side), next_price=opened.next_batch(t,(t.side,t.price)))
    statuses = Counter(t.status for t in finished)
    return {'start': start.strftime(FMT), 'end_exclusive': end.strftime(FMT), 'placed': len(cohort),
            'placed_by_side': dict(Counter(t.side for t in cohort)),
            'carry_in': sorted(t.id for t in tickets.values() if t.opened < start <= t.ended),
            'still_pending_at_cutoff': [t.id for t in cohort if t.ended >= end],
            'outcomes': {s: statuses[s] for s in ('canceled','expired','filled')},
            'by_reason': {k: terminal_profile(v) for k,v in sorted(groups.items())},
            'after_unfilled': {k: repost_profile(v,links) for k,v in sorted(groups.items()) if v[0].status != 'filled'},
            'book': book(tickets,start,end,links)}, links


def analyze(html, log, timing):
    bounds = completed_run(log)
    header = {}
    tickets = from_records(_records(html, header))
    _check(_number(header['Total Trades']) == 10472 and _number(header['Total Net Profit']) == D('2002296.15'),
           'Not the closed reference report')
    reconcile(tickets, events(log, bounds))
    control = json.loads(timing.read_text(encoding='utf-8'))
    _check(control['signature'] == '3.00/10.00; both directions', 'Different timing signature')
    start, cut, end = datetime(2018,1,1), datetime(2022,1,1), datetime(2025,12,31)
    periods = {}
    for label,a,b in [('2018-21',start,cut), ('2022-25',cut,end)]:
        s, _ = window(tickets,a,b)
        native = control['segments'][label]['primary']['native']
        _check(native == s['placed'], f'{label}: HTML placements {s["placed"]} != timing native {native}')
        s['timing_native'] = native
        periods[label] = s
    full, links = window(tickets,start,end)
    _check(full['placed'] == len(tickets) and not full['still_pending_at_cutoff'], 'Ticket outside closed run')
    periods['2018-25'] = full
    ledger = []
    for n,t in sorted(tickets.items()):
        l = links[n]
        ledger.append([n,t.side,str(t.price),str(t.lots),t.opened.strftime(FMT),t.ended.strftime(FMT),t.age,
                       t.html_state,t.status,t.reason,t.deal,t.placement_lines,t.terminal_line,t.reason_line,
                       sorted(l['overlaps']),l['next_side'],l['next_price']])
    return {'scope': 'Mode 38 / GOLD.pro / buy & sell stop / signed SL 3.00 and TP 10.00 from requested price',
            'sources': {'html': html.name, 'html_sha256': digest(html), 'journal': log.name,
                        'journal_lines_inclusive': list(bounds), 'journal_run_utf8_lf_sha256': run_digest(log,bounds),
                        'timing_reference_sha256': digest(timing)},
            'definitions': {
                'split': 'Broker clock. Only 2018-21 is for rule selection. Outcomes/reposts use the placement cohort and observations strictly before its cutoff. Carry-ins affect occupancy, not the new placement cohort. Full ledger is retrospective.',
                'status': 'Terminal journal event by ID, side, price, lots and time; HTML status retained. No inference of expiration from age, reset time, or repost. free_margin requires a ticket-specific EA note.',
                'duration': 'Elapsed wall seconds from accepted order to terminal, weekends included. p25/p75 are lower order statistics. top_clocks = [HH:MM:SS, ticket count, distinct dates]; mode lists count tickets, not independent decisions.',
                'slots': 'Branch only. Positive-length [open,end) overlap; slot = exact requested price per side. Placement snapshots once per second with a placement on that side, after all changes. Wall histogram weighted by seconds including inactive/weekend time.',
                'duplicates': 'Pairs of different live tickets at identical side and price. For tied openings the lower ID is listed as prior solely to enumerate a pair once; terminal/open contacts of zero length are excluded.',
                'placement_lines': 'Journal accepted placements are anonymous. All line IDs for the identical second/side/price/lot/signature are retained, with multiplicity reconciled to the report.',
                'next': 'For unfilled terminals only: [wall seconds, all ticket IDs in first qualifying placement second, journal ordering]. next_side = any price; next_price = exact same price and side. Same-second order is explicit when known. Descriptive per terminal, possibly many-to-one; not proof of causal replacement. Null = none seen by cutoff.'},
            'periods': periods,
            'ticket_columns': ['ticket','side','requested_price','lots','opened','ended','duration_s','html_state','status',
                               'reason','entry_deal','placement_candidate_lines','terminal_line','reason_line','prior_overlap_ids',
                               'next_side','next_price'], 'tickets': ledger}


def render(result):
    header = {k:v for k,v in result.items() if k != 'tickets'}
    return (json.dumps(header, indent=2, allow_nan=False)[:-2] + ',\n  "tickets": [\n' +
            ',\n'.join('    ' + json.dumps(row, separators=(',',':'), allow_nan=False) for row in result['tickets']) + '\n  ]\n}\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--html', type=Path, default=DEFAULT_MT5/'GB_2018_2025.htm')
    p.add_argument('--log', type=Path, default=DEFAULT_MT5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    p.add_argument('--timing', type=Path, default=HERE/'results_timing.json')
    p.add_argument('--out', type=Path, default=HERE/'native_book.json')
    p.add_argument('--verify', action='store_true')
    a = p.parse_args()
    result = analyze(a.html,a.log,a.timing)
    blob = render(result).encode()
    if a.verify or a.out.exists():
        _check(a.out.read_bytes() == blob, 'Different result; use a fresh --out')
    else:
        with a.out.open('xb') as f:
            f.write(blob)
    for name,s in result['periods'].items():
        print(name, 'placed', s['placed'], s['outcomes'], 'pending at cutoff', s['still_pending_at_cutoff'])


if __name__ == '__main__':
    main()
