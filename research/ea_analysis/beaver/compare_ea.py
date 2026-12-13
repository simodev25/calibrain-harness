"""Compare an MQL5 decision journal with the frozen 962/963 replays."""
import argparse
from collections import Counter
import sys
from pathlib import Path

from . import short_audit as au
from .levels import rate_rows
from .market_transfer import FOMC, NFP
from .passages import Market
from .replay_962 import PERIODS, Trade962

EVENTS = ('entry', 'edit', 'exit_sl', 'exit_tp', 'exit_market')
HEADER = ('time', 'magic', 'event', 'side', 'price', 'sl', 'tp')
REASONS = {'exit_sl': 'sl', 'exit_tp': 'tp', 'exit_market': 'market'}
ARMS = ('without_calendar', 'exploratory_NFP_FOMC')


def _cents(text):
    return int(round(float(text) * 100))


def parse_journal(text):
    """Turn the EA decision journal into Trade962 traces; reject malformed rows.

    Each ``entry`` row opens a new position; following ``edit``/``exit_*`` rows
    attach to the most recent open position of the same (magic, side).
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return ()
    header = tuple(lines[0].split(';'))
    if header != HEADER:
        raise ValueError(f'Unexpected journal header: {header}')
    built = {}
    order = []
    active = {}
    for line in lines[1:]:
        time, magic, event, side, price, sl, tp = line.split(';')
        if event not in EVENTS:
            raise ValueError(f'Unknown journal event: {event}')
        t, code, s = au._ts(time), int(magic), au.side(side)
        if event == 'entry':
            key = (code, s, t)
            if key in built:
                raise ValueError(f'Duplicate entry for {key}')
            built[key] = dict(entry=(t, s, _cents(price), _cents(sl), _cents(tp)), edits=[], exit=None)
            order.append(key)
            active[(code, s)] = key
            continue
        key = active.get((code, s))
        if key is None:
            raise ValueError(f'No entry before {event} for {(code, s)}')
        row = built[key]
        if event == 'edit':
            row['edits'].append((t, _cents(sl)))
        else:
            if row['exit'] is not None:
                raise ValueError(f'Duplicate exit for {key}')
            row['exit'] = (t, _cents(price), REASONS[event])
            del active[(code, s)]
    return tuple(Trade962(built[k]['entry'], tuple(sorted(built[k]['edits'])), built[k]['exit']) for k in order)


def _index(traces, label):
    out = {}
    for q in traces:
        key = q.entry[:2]
        if key in out:
            raise ValueError(f'Duplicate {label} signal: {key}')
        out[key] = q
    return out


def compare(actual, reference, *, allowed_extras=()):
    """Diff an EA journal against the frozen traces; extras are explicit, never hidden."""
    seen, expected = _index(actual, 'actual'), _index(reference, 'reference')
    allowed_set = set(allowed_extras)
    matching = sorted(seen.keys() & expected.keys())
    extra_keys = sorted(seen.keys() - expected.keys())
    missing_keys = sorted(expected.keys() - seen.keys())
    allowed = [seen[k].entry[:3] for k in extra_keys if k in allowed_set]
    extra = [seen[k].entry[:3] for k in extra_keys if k not in allowed_set]
    missing = [expected[k].entry[:3] for k in missing_keys]
    differences = [dict(predicted=(seen[k].entry, seen[k].edits, seen[k].exit),
                        expected=(expected[k].entry, expected[k].edits, expected[k].exit))
                   for k in matching if seen[k] != expected[k]]
    return dict(matched=len(matching), allowed=allowed, extra=extra, missing=missing,
                differences=differences, ok=not extra and not missing and not differences)


def reference_traces(branch, period, arm):
    """Frozen traces for one branch, window and calendar arm, rebuilt from the pinned M1 cache."""
    if arm not in ARMS:
        raise ValueError(f'Unknown arm: {arm}')
    blocked = () if arm == 'without_calendar' else (*NFP, *FOMC)
    spec = next((p for p in PERIODS if p[0] == period), None)
    if spec is None:
        raise ValueError(f'Unknown period: {period}')
    _, _, first, last = spec[:4]
    a, b = (au._ts(d + ' 00:00:00') for d in (first, last))
    if branch == 962:
        from . import replay_962 as model
        warm, end = au._ts('2026.10.16 00:00:00'), au._ts('2026.12.01 00:00:00')
        bars = [row for row in rate_rows(au.PINNED) if warm <= row[0] < end and row[-1]]
        _, ticks = au.tape(bars, 'bull_low_first')
        return model.replay(ticks, a, b, excluded_dates=blocked)
    if branch == 963:
        from . import replay_963 as model
        warm, end = au._ts('2026.08.01 00:00:00'), au._ts('2026.12.05 00:00:00')
        market = Market([row for row in rate_rows(au.PINNED) if warm <= row[0] < end and row[-1]])
        return model.replay(market, a, b, excluded_dates=blocked)
    raise ValueError(f'Unknown branch: {branch}')


def _window(period):
    spec = next(p for p in PERIODS if p[0] == period)
    return (au._ts(spec[2] + ' 00:00:00'), au._ts(spec[3] + ' 00:00:00'))


def within(traces, period):
    """Keep only the traces whose entry falls in the period window."""
    a, b = _window(period)
    return tuple(q for q in traces if a <= q.entry[0] < b)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--journal', type=Path, required=True)
    parser.add_argument('--branch', type=int, choices=(962, 963), required=True)
    parser.add_argument('--period', choices=tuple(p[0] for p in PERIODS), required=True)
    parser.add_argument('--arm', choices=ARMS, default='exploratory_NFP_FOMC')
    parser.add_argument('--allow', nargs='*', default=[], help='allowed extra keys as "YYYY.MM.DD HH:MM:SS side"')
    args = parser.parse_args(argv)
    allowed = set()
    for item in args.allow:
        when, side = item.rsplit(' ', 1)
        allowed.add((au._ts(when), au.side(side)))
    lines = args.journal.read_text().splitlines()
    keep = [lines[0]] + [ln for ln in lines[1:] if len(ln.split(';')) > 1 and ln.split(';')[1] == str(args.branch)]
    actual = within(parse_journal('\n'.join(keep)), args.period)
    verdict = compare(actual, reference_traces(args.branch, args.period, args.arm),
                      allowed_extras=allowed)
    print({k: verdict[k] for k in ('ok', 'matched', 'allowed', 'extra', 'missing')})
    for d in verdict['differences']:
        print('DIFF', d)
    return 0 if verdict['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
