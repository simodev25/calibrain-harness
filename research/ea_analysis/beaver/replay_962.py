"""Autonomous 962 signal/protection replay; native Titan trades are scoring data only."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from itertools import islice, takewhile
import json
from pathlib import Path

from . import short_audit as au
from .attribution import run_digest
from .day_breakout import BreakoutRule, candidates
from .levels import HERE, digest, rate_rows
from .market_transfer import FOMC, NFP
from .passages import stamp
from .short_phases import staged


# Fixed run bounds and archived trade hashes from TITAN_MODE36.md.
PERIODS = (
    ('oct', 'mode36_2026_10', '2026.10.23', '2026.10.31', (102819, 102954),
     '35228334ee0729c9e8d7259d285d3705e141d88015e877044c7f1f9e0cab3b35',
     '3ac6d33414f2dfa9de9523308cbaaebef6dc3c196cabc08bc09e3599742d3cfe'),
    ('nov', 'mode36_2026_11', '2026.11.03', '2026.12.01', (102982, 103269),
     'b69853de2c4abde38690b7d5d680087a697e393da8a0f697c91fb79acb984257',
     'bbd8528ca75cd47a10498a5466847eaac59b224cc4d749270c7023a57d5f8aff'),
)
AGENT_LOG = au.DEFAULT_MT5/'Tester/Agent-127.0.0.1-3000/logs/20261207.log'


@dataclass(frozen=True)
class Trade962:
    entry: tuple[int, int, int, int, int]  # time, side, fill, SL, TP, in cents
    edits: tuple[tuple[int, int], ...]
    exit: tuple[int, int, str] | None


def replay(ticks, start: int, end: int, *, excluded_dates=()) -> tuple[Trade962, ...]:
    """Replay signals with hypothetical immediate fills; no account or native trades."""
    if start >= end:
        raise ValueError('Start must precede end')
    tape = tuple(takewhile(lambda tick:tick[0]<end, ticks))
    times = tuple(t for t, _, _ in tape)
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('Quotes must be strictly increasing')
    quotes = {t: (bid, ask) for t, bid, ask in tape}
    blocked = frozenset(excluded_dates)
    proposals = candidates(tape, start, end, BreakoutRule(buy_quote='ask', sell_quote='bid'))
    trades = []
    for t, s in sorted(proposals):
        if stamp(t)[:10] in blocked:
            continue
        bid, ask = quotes[t]
        fill, opposite = (ask, bid) if s == 1 else (bid, ask)
        sl, tp = opposite-s*400, opposite+s*5100
        q = dict(t=t, s=s, magic=962, px=fill, sl=sl, tp=tp)
        exit_, edits = staged(q, times, tape, ({}, {}))
        trades.append(Trade962((t, s, fill, sl, tp), tuple(edits), exit_))
    return tuple(trades)


def native_trades(log, period, *, magic=962):
    """Identify the native events by position ticket; reject mismatched sources."""
    _, folder, first, last, bounds, log_sha, csv_sha = period
    csv_path = HERE/'data'/folder/'Bober_GOLD.pro_Mode36_r01_Trades.csv'
    if digest(csv_path) != csv_sha or run_digest(log, bounds) != log_sha:
        raise ValueError(f'Unexpected reference files for {folder}')
    with csv_path.open(newline='') as stream:
        refs = {}
        for r in csv.DictReader(stream, delimiter=';'):
            if r['Magic'] != str(magic):
                continue
            ticket = int(r['PosID'])
            if ticket in refs:
                raise ValueError(f'Duplicate reference position: {ticket}')
            refs[ticket] = r
    start, end = (au._ts(d+' 00:00:00') for d in (first, last))
    entries, exits, edits = {}, {}, defaultdict(list)
    pending = None
    def enqueue(request, when):
        if pending is not None:
            raise ValueError(f'Unpaired request before {when}')
        return request

    with log.open(encoding='utf-16') as stream:
        for line in islice(stream, bounds[0]-1, bounds[1]):
            source, msg = line.rstrip().split('\t', 4)[-2:]
            when, sep, event = msg.partition('   ')
            if not sep or not first <= when[:10] < last:
                continue
            t = au._ts(when)
            if source == 'Trade' and (m := au.MKT.fullmatch(event)):
                s, sl, tp = au.side(m[1]), au.cents(m[3]), au.cents(m[4] or '0')
                pending = enqueue(('entry', t, s, sl, tp), when)
            elif source == 'Trade' and (m := au.MOD.fullmatch(event)):
                ticket = int(m[1])
                if ticket in refs:
                    if ticket not in entries or ticket in exits:
                        raise ValueError(f'Edit without active position at {when}: {ticket}')
                    if au.cents(m[6] or '0') != entries[ticket][4]:
                        raise ValueError(f'Unexpected change of take profit at {when}: {ticket}')
                    edits[ticket].append((t, au.cents(m[5])))
            elif source == 'Trade' and (m := au.TRIGGER.fullmatch(event)):
                pending = enqueue(('exit', t, int(m[2]), 'sl' if m[1]=='stop loss' else 'tp',
                                   au.side(m[9]), int(m[8])), when)
            elif source == 'Trade' and (m := au.CLOSE.fullmatch(event)):
                pending = enqueue(('exit', t, int(m[3]), 'market', au.side(m[1]), None), when)
            elif source == 'Trades' and (m := au.FILL.fullmatch(event)):
                if pending is None or pending[1] != t:
                    raise ValueError(f'Unpaired deal at {when}')
                px = au.cents(m[4])
                s, order = au.side(m[2]), int(m[5])
                if pending[0] == 'entry':
                    _, _, wanted_side, sl, tp = pending
                    if s != wanted_side or order in entries:
                        raise ValueError(f'Invalid or duplicate entry at {when}')
                    entries[order] = (t, s, px, sl, tp)
                else:
                    _, _, ticket, why, wanted_side, wanted_order = pending
                    if wanted_order is not None and order != wanted_order:
                        raise ValueError(f'Wrong closing order at {when}')
                    if s != wanted_side or ticket not in entries or ticket in exits or entries[ticket][1] != -s:
                        raise ValueError(f'Invalid or duplicate exit at {when}')
                    exits[ticket] = (t, px, why)
                pending = None
    trades = []
    if pending is not None:
        raise ValueError('Unpaired terminal event')
    for ticket, r in refs.items():
        if ticket not in entries or ticket not in exits:
            raise ValueError(f'Incomplete native position: {ticket}')
        entry, exit_ = entries[ticket], exits[ticket]
        expected = au._ts(r['OpenTime']), au.side(r['Side']), au.cents(r['OpenPrice'])
        if entry[:3] != expected or not start <= entry[0] < end:
            raise ValueError(f'Native entry not reconciled: {ticket}')
        reason = {'3':'market','4':'sl','5':'tp'}[r['ReasonClose']]
        if exit_ != (au._ts(r['CloseTime']), au.cents(r['ClosePrice']), reason):
            raise ValueError(f'Native exit not reconciled: {ticket}')
        trades.append(Trade962(entry, tuple(edits[ticket]), exit_))
    return tuple(trades)


def show(q):
    t, s, fill, sl, tp = q.entry
    return dict(entry=[stamp(t), s, fill, sl, tp], edits=[(stamp(at), px) for at, px in q.edits],
                exit=(stamp(q.exit[0]), *q.exit[1:]) if q.exit else None)


def compare(pred, native, *, magic=962):
    expected, seen = {}, {}
    for trades, index in ((pred, seen), (native, expected)):
        for q in trades:
            key = q.entry[:2]
            if key in index:
                raise ValueError(f'Duplicate {magic} signal: {key}')
            index[key] = q
    keys = sorted(seen.keys() & expected.keys())
    pairs = [(seen[k], expected[k]) for k in keys]
    exact_entry = [(p, q) for p, q in pairs if p.entry == q.entry]
    return dict(predicted=len(seen), native=len(expected), time_side_exact=len(keys),
                entries_exact=len(exact_entry),
                exits_exact=sum(p.exit == q.exit for p, q in exact_entry),
                edit_paths_exact=sum(p.edits == q.edits for p, q in exact_entry),
                edits_exact=sum((Counter(p.edits) & Counter(q.edits)).total() for p, q in exact_entry),
                native_edits_on_matched_entries=sum(len(q.edits) for _, q in exact_entry),
                full_traces_exact=sum(p == q for p, q in pairs),
                extra=[show(seen[k]) for k in sorted(seen.keys()-expected.keys())],
                missing=[show(expected[k]) for k in sorted(expected.keys()-seen.keys())],
                differences=[dict(predicted=show(p), native=show(q)) for p, q in pairs if p != q])


def study(history=au.PINNED, agent_log=AGENT_LOG):
    warm = au._ts('2026.10.16 00:00:00')
    end = au._ts('2026.12.01 00:00:00')
    bars = [row for row in rate_rows(history) if warm <= row[0] < end and row[-1]]
    _, ticks = au.tape(bars, 'bull_low_first')
    periods = {}
    for period in PERIODS:
        label, _, first, last, *_ = period
        a, b = (au._ts(d+' 00:00:00') for d in (first, last))
        arms = {'without_calendar': replay(ticks, a, b),
                'exploratory_NFP_FOMC': replay(ticks, a, b, excluded_dates=(*NFP, *FOMC))}
        native = native_trades(agent_log, period)
        periods[label] = {key:compare(trades, native) for key, trades in arms.items()}
    return dict(periods=periods, sources=dict(history=digest(history)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', type=Path, default=au.PINNED)
    parser.add_argument('--agent-log', type=Path, default=AGENT_LOG)
    args = parser.parse_args()
    print(json.dumps(study(args.history, args.agent_log), indent=2, sort_keys=True))
