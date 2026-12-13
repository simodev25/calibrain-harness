"""Offline position-ticket attribution for the native PF 1.780 Gold Beaver test.

python -m research.ea_analysis.beaver.attribution REPORT.htm AGENT.log -o results.json
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal as D
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import re
from statistics import median
from typing import NamedTuple

from ..beaver_reference import FIXED_LOT, _check, _number, _records, _time, load_reference
from .data import START_LINE, digest


FINISH = r'test Experts\Market\Gold Beaver.ex5 on GOLD.pro,M15 thread finished'
NUM = r'\d+(?:\.\d+)?'
SIDE = r'buy|sell'
QUOTE = rf'\(({NUM}) / ({NUM}) / {NUM}\)'
FILL = re.compile(rf'deal #(\d+) ({SIDE}) ({NUM}) GOLD\.pro at ({NUM}) done \(based on order #(\d+)\)')
POSITION = rf'#(\d+) ({SIDE}) ({NUM}) GOLD\.pro ({NUM}) sl: ({NUM})(?: tp: ({NUM}))?'
MOD = re.compile(rf'position modified \[{POSITION}\]')
TRIGGER = re.compile(rf'(stop loss|take profit) triggered {POSITION} \[#(\d+) ({SIDE}) ({NUM}) GOLD\.pro at ({NUM})\]')
STOP = re.compile(rf'order \[#(\d+) ({SIDE}) stop ({NUM}) GOLD\.pro at ({NUM})\] triggered')
MKT = re.compile(rf'market ({SIDE}) ({NUM}) GOLD\.pro sl: ({NUM})(?: tp: ({NUM}))? {QUOTE}')
CLOSE = re.compile(rf'market ({SIDE}) ({NUM}) GOLD\.pro, close #(\d+) {QUOTE}')


def completed_run(path):
    start, matches = None, []
    with path.open(encoding='utf-16') as stream:
        for i, line in enumerate(stream, 1):
            f = line.rstrip('\r\n').split('\t', 4)
            if len(f) != 5:
                continue
            source, msg = f[3:]
            if source == 'Tester' and ' started with inputs:' in msg:
                start = i if msg == START_LINE else None
                stats, balance, passed = [], [], 0
            elif start is not None:
                if source == 'Gold Beaver (GOLD.pro,M15)' and ' GBSTATS ' in msg:
                    stats.append(dict(x.split('=') for x in msg.split(' GBSTATS ')[1].split()))
                elif source == 'Tester':
                    if msg.startswith('final balance '):
                        balance.append(msg)
                    elif 'Test passed in ' in msg:
                        passed += 1
                    elif 'thread finished' in msg:
                        if (msg == FINISH and len(stats) == passed == 1 and balance == ['final balance 2012296.15 USD']
                                and (stats[0].get('PF'), stats[0].get('net'), stats[0].get('trades')) ==
                                ('1.780', '2002296.15', '10472')):
                            matches.append((start, i))
                        start = None
    _check(len(matches) == 1, f'Expected one unique completed PF 1.780 run, found {matches}')
    return matches[0]


def run_digest(path, bounds):
    """Hash the sealed run's decoded lines, independent of appends elsewhere in the agent log."""
    h = sha256()
    with path.open(encoding='utf-16') as f:
        for line in islice(f, bounds[0]-1, bounds[1]):
            h.update(line.encode('utf-8'))  # universal newlines -> LF
    return h.hexdigest()


class Fill(NamedTuple):
    time: str
    deal: int
    side: str
    lots: D
    price: D
    order: int


class Native(NamedTuple):
    fill: Fill
    raw: D
    net: D
    comment: str
    family: str
    requested: D
    sl: D
    tp: D | None


def _native(path):
    orders, halves = {}, {'in': {}, 'out': {}}
    for section, r in _records(path, {}):
        if section == 'Orders':
            if r[9] == 'filled':
                orders[int(r[1])] = r
        elif section == 'Deals' and r[3] != 'balance':
            time, deal, _, side, direction, lot, px, ticket, comm, carry, raw, _, comment = r
            order = int(ticket)
            f = Fill(time, int(deal), side, D(lot), D(px), order)
            o = orders[order]
            _check(order not in halves[direction] and o[8] == time and o[3].split()[0] == side
                   and D(o[4].split('/')[1]) == f.lots, f'Not a single fill of native order #{order}')
            family = {'buy stop':'stop','sell stop':'stop','buy':'market','sell':'market'}[o[3]]
            halves[direction][order] = Native(f, _number(raw), sum(map(_number, (comm, carry, raw))),
                                               comment, family, D(o[5]), D(o[6] or '0'), D(o[7]) if o[7] else None)
    return halves['in'], halves['out']


class State(NamedTuple):
    position: int
    side: str
    lots: D
    entry: D
    sl: D
    tp: D | None


def _state(values):
    ticket, side, lots, entry, sl, tp = values
    return State(int(ticket), side, D(lots), D(entry), D(sl), D(tp) if tp else None)


def _opposite(side):
    return {'buy':'sell', 'sell':'buy'}[side]


def _quotes(side, bid, ask):
    bid, ask = D(bid), D(ask)
    _check(0 < bid <= ask, 'Inverted quote')
    return (ask,bid) if side == 'buy' else (bid,ask)


@dataclass
class Position:
    entry: Native
    exit: Native
    anchor: D
    edits: list  # (broker timestamp, SL, TP), in journal order
    reason: str

    @property
    def sign(self):
        return 1 if self.entry.fill.side == 'buy' else -1

    def lock(self, sl):
        return self.sign * (sl - self.entry.fill.price)

    @property
    def first_edit_timing(self):
        if not self.edits:
            return 'none'
        return 'fill_second' if self.edits[0][0] == self.entry.fill.time else 'later'

    @property
    def exit_type(self):
        if self.reason != 'sl':
            return self.reason
        level = self.edits[-1][1] if self.edits else self.entry.sl
        lock = self.lock(level)
        return 'sl_above_cost' if lock > 0 else ('sl_below_cost' if lock < 0 else 'sl_at_cost')

    def signature(self, exact=False, fill=False):
        e = self.entry
        if not exact and e.tp is None:
            return e.family + ' variable/none'
        a = e.fill.price if fill else self.anchor
        sl = (a - e.sl) * self.sign
        tp = 'none' if e.tp is None else f'{(e.tp-a)*self.sign:.2f}'
        return f'{e.family} {sl:.2f}/{tp}'


def joined_positions(html, log, bounds):
    """Fail closed: every fill/close/accepted revision must have one consistent identity.

    Each synchronous Trade request must be immediately followed by its Trades deal.
    Market requests do not name the resulting order; their deal line names it. The
    close request itself supplies the *position* ID. Never sort, match by time or FIFO.
    """
    entries, exits = _native(html)
    anchors, edits, closed, used_exits = {}, defaultdict(list), set(), set()
    positions, pending = [], None

    def state_check(st):
        e = entries.get(st.position)
        _check(e and st.position in anchors and st.position not in closed and
               (st.side,st.lots,st.entry) == (e.fill.side,e.fill.lots,e.fill.price),
               f'Position state mismatch #{st.position}')
        return e

    with log.open(encoding='utf-16') as stream:
        for i, line in enumerate(islice(stream, bounds[0]-1, bounds[1]), bounds[0]):
            fields = line.rstrip().split('\t', 4)
            src, msg = fields[-2:] if len(fields) == 5 else ('','')
            t, event = msg[:19], msg[19:].lstrip()
            if pending is not None:
                pt, kind, m = pending
                deal = FILL.fullmatch(event) if pt == t and src == 'Trades' else None
                _check(deal is not None, f'Unconfirmed {kind} request at line {i-1}')
                d, side, vol, px, ticket = deal.groups()
                f = Fill(t, int(d), side, D(vol), D(px), int(ticket))
                if kind in ('stop','market'):
                    e = entries.get(f.order)
                    _check(e and e.fill == f and e.family == kind and e.net == 0 and f.order not in anchors,
                           f'Native entry identity mismatch at {i}: {f}')
                    if kind == 'stop':
                        order, rs, rv, rp = m.groups()
                        _check((int(order), rs, D(rv), D(rp)) == (f.order, f.side, f.lots, e.requested),
                               f'Stop trigger mismatch #{order}')
                        anchor = e.requested
                    else:
                        rs, rv, sl, tp, bid, ask = m.groups()
                        execution, anchor = _quotes(rs, bid, ask)
                        _check((rs,D(rv),D(sl),D(tp) if tp else None,execution) ==
                               (f.side,f.lots,e.sl,e.tp,f.price), f'Market entry quote mismatch at {i}')
                    anchors[f.order] = anchor
                else:
                    x = exits.get(f.order)
                    _check(x and x.fill == f and f.order not in used_exits, f'Native exit identity mismatch at {i}: {f}')
                    if kind == 'market_close':
                        rs, rv, position, bid, ask = m.groups()
                        pos = int(position)
                        _check((rs,D(rv),_quotes(rs,bid,ask)[0],x.comment) == (f.side,f.lots,f.price,''),
                               f'Market close quote mismatch at {i}')
                        reason = kind
                    else:
                        tag, *args = m.groups()
                        st = _state(args[:6]); pos = st.position
                        e = state_check(st)
                        last = edits[pos][-1][1:] if edits[pos] else (e.sl,e.tp)
                        _check(last == (st.sl,st.tp), f'Unreconciled final protection #{pos}')
                        ro, rs, rv, rp = args[6:]
                        reason = 'sl' if tag == 'stop loss' else 'tp'
                        words = x.comment.split()
                        level = st.sl if reason == 'sl' else st.tp
                        _check((int(ro),rs,D(rv),D(rp)) == (f.order,f.side,f.lots,level) and len(words) == 2
                               and words[0] == reason and D(words[1]) == level, f'Trigger/order mismatch at {i}')
                    _check(pos in anchors and pos not in closed, f'Duplicate or unknown close #{pos}')
                    e = entries[pos]
                    _check((f.side,f.lots) == (_opposite(e.fill.side),e.fill.lots) and
                           (edits[pos][-1][0] if edits[pos] else e.fill.time) <= f.time, f'Close mismatch #{pos}')
                    sign = 1 if e.fill.side == 'buy' else -1
                    _check(x.raw == sign * (f.price - e.fill.price) * f.lots * 100,
                           f'Gross price P&L mismatch #{pos}: {x.raw}')
                    closed.add(pos); used_exits.add(f.order)
                    positions.append(Position(e, x, anchors[pos], edits[pos], reason))
                pending = None
            elif src == 'Trades' and event.startswith('deal #'):
                raise ValueError(f'Orphan deal at {i}')
            elif src == 'Trade':
                if event.startswith('position modified'):
                    m = MOD.fullmatch(event)
                    _check(m, f'Unknown revision syntax at {i}')
                    st = _state(m.groups()); e = state_check(st)
                    history = edits[st.position]
                    _check((history[-1][0] if history else e.fill.time) <= t, f'Revision out of sequence at {i}')
                    history.append((t, st.sl, st.tp))
                else:
                    for kind, pattern in [('stop',STOP),('market',MKT),('market_close',CLOSE),('trigger',TRIGGER)]:
                        if m := pattern.fullmatch(event):
                            pending = t, kind, m
                            break
    _check(pending is None and closed == anchors.keys() == entries.keys() and used_exits == exits.keys(),
           f'Incomplete coverage: {len(closed)}/{len(entries)} entries; {len(used_exits)}/{len(exits)} exits')
    return positions


def _measure(values, total_net):
    gain = sum((x for x in values if x>0), D(0))
    loss = sum((x for x in values if x<0), D(0))
    net = gain + loss
    return {'gross_profit':float(gain), 'gross_loss':float(loss), 'net':float(net),
            'pf':float(gain/-loss) if loss else None,
            'net_share_pct':float(100*net/total_net) if total_net else None}


def _fixed(p):
    return p.exit.net * FIXED_LOT / p.exit.fill.lots


def _stats(rows, totals):
    cash = [p.exit.net for p in rows]
    return {'n':len(rows), 'buys':sum(p.entry.fill.side == 'buy' for p in rows),
            'net_wins':sum(v>0 for v in cash), 'net_flats':cash.count(0),
            'native':_measure(cash,totals[0]), 'fixed':_measure([_fixed(p) for p in rows],totals[1])}


def _compact_stats(rows):
    """Exact-distance ledger serialization; retain both gross legs so PF is recoverable."""
    result = [len(rows)]
    for unit in (lambda p:p.exit.net, _fixed):
        values = [unit(p) for p in rows]
        result.extend([float(sum(v for v in values if v > 0)), float(sum(v for v in values if v < 0))])
    return result


def _groups(rows, key):
    groups = defaultdict(list)
    for p in rows:
        groups[key(p)].append(p)
    return sorted(groups.items())


def _quantiles(vals):
    if not vals:
        return None
    s = sorted(vals)
    return [float(x) for x in (s[0],s[(len(s)-1)//4],median(s),s[3*(len(s)-1)//4],s[-1])]


def _trailing(rows):
    first, last, steps, delays, counts = [], [], [], [], []
    loose = unchanged = changed_tp = positive_first = 0
    for p in rows:
        if not p.edits:
            continue
        counts.append(len(p.edits))
        first.append(p.lock(p.edits[0][1])); last.append(p.lock(p.edits[-1][1]))
        positive_first += first[-1] > 0
        delays.append((_time(p.edits[0][0])-_time(p.entry.fill.time)).total_seconds())
        sl, tp = p.entry.sl, p.entry.tp
        for i, (_, new_sl, new_tp) in enumerate(p.edits):
            step = (new_sl-sl)*p.sign
            loose += step < 0; unchanged += step == 0; changed_tp += tp != new_tp
            if i:
                steps.append(step)
            sl, tp = new_sl, new_tp
    return {'positions':len(rows), 'modified_positions':len(counts), 'revisions':sum(counts),
            'edited_once':counts.count(1), 'first_lock_positive':positive_first,
            'first_edit_at_fill_second':delays.count(0),
            'sl_loosened':loose, 'sl_unchanged':unchanged, 'tp_changed':changed_tp,
            'revisions_per_edited_q':_quantiles(counts), 'seconds_to_first_edit_q':_quantiles(delays),
            'first_lock_q':_quantiles(first), 'last_lock_q':_quantiles(last), 'subsequent_step_q':_quantiles(steps)}


def period(rows):
    totals = sum(p.exit.net for p in rows), sum(_fixed(p) for p in rows)
    out = {'total':_stats(rows, totals)}
    for k, key in [('family',lambda p:p.entry.family), ('signature',lambda p:p.signature()),
                   ('exit',lambda p:p.exit_type), ('family_exit',lambda p:f'{p.entry.family} | {p.exit_type}'),
                   ('signature_exit',lambda p:f'{p.signature()} | {p.exit_type}'),
                   ('management_exit',lambda p:('revised' if p.edits else 'initial')+' | '+p.exit_type),
                   ('family_first_edit',lambda p:f'{p.entry.family} | {p.first_edit_timing}')]:
        out['by_'+k] = {g:_stats(sub, totals) for g,sub in _groups(rows,key)}
    out['trailing'] = {'all':_trailing(rows), **{g:_trailing(sub) for g,sub in _groups(rows,lambda p:p.signature())}}
    # Compact, lossless grouping by exact distance, including the variable-SL/no-TP tail.
    for name, fill in [('quote_or_order',False), ('execution',True)]:
        out['exact_'+name] = {g:_compact_stats(sub)
                              for g,sub in _groups(rows,lambda p:p.signature(exact=True, fill=fill))}
    return out


def analyze(html, log):
    html, log = Path(html).expanduser(), Path(log).expanduser()
    bounds = completed_run(log)
    ref, _ = load_reference(html)  # independent native ledger: gross, net, balances, costs, filled volumes, periods
    rows = joined_positions(html, log, bounds)
    windows = {}
    for start,end in [(2018,2021),(2022,2025),(2018,2025)]:
        key = f'{start}-{end}'
        w = windows[key] = period([p for p in rows if start <= int(p.exit.fill.time[:4]) <= end])
        control = ref['periods'][key]
        _check(w['total']['n'] == control['trades'] and all(abs(w['total'][k]['pf'] - control[c]) < 1e-12
                    for k,c in [('native','pf_native'),('fixed','pf_fixed_lot')]), f'PF or count mismatch: {key}')
    t = windows['2018-2025']['total']
    _check(t['native']['net'] == ref['native_net_usd'] == 2002296.15 and t['n'] == ref['native_trades'] == 10472
           and abs(t['fixed']['net']-ref['native_net_fixed_lot_usd']) < 1e-9, 'Run/ledger identity mismatch')
    return {'report_sha256':digest(html), 'agent_run_utf8_lf_sha256':run_digest(log,bounds), 'journal_lines_inclusive':list(bounds),
            'coverage':{'html_positions':ref['native_trades'], 'ticket_joined_positions':len(rows),
                        'validated_deals':2*len(rows), 'unmatched_entries':0, 'unmatched_exits':0,
                        'gross_price_pnl_reconciled_at_100_usd_per_lot_per_price_unit':len(rows),
                        'stop_fills_off_order_price':sum(p.entry.family=='stop' and p.anchor!=p.entry.fill.price for p in rows),
                        'sl_tp_fills_off_trigger_level':sum(p.reason!='market_close' and p.exit.fill.price!=D(p.exit.comment.split()[1]) for p in rows)},
            'definitions':{'period':'exit deal year (broker clock)', 'fixed':'USD at 0.01 lot per observed exit: net * .01 / exit lots; not a rerun',
                           'net_share_pct':'signed share of period net in the same unit; PFs are not additive',
                           'signatures':'side-signed SL/TP distances in GOLD.pro price units; anchor = stop order price, or current bid for market buy / ask for market sell',
                           'exit_type':'sl_above/below_cost denotes the SL level on profitable/adverse side of entry price before costs, including shorts; net cash may differ',
                           'exact_tables':'key = family dSL/dTP, array = [count,native gross profit,native gross loss,fixed gross profit,fixed gross loss]; quote_or_order uses signature anchor; execution uses deal fill price',
                           'q':'min, lower order-statistic quartile, median, lower order-statistic third quartile, max; edits = accepted position modified; lock = signed (SL - entry price); subsequent steps exclude first edit'},
            'periods':windows}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html',type=Path); parser.add_argument('log',type=Path); parser.add_argument('-o','--output',type=Path)
    a = parser.parse_args()
    text = json.dumps(analyze(a.html,a.log), indent=2, allow_nan=False)+'\n'
    if a.output:
        a.output.write_text(text,encoding='utf-8')
    else:
        print(text,end='')
