"""Compare an autonomous Scraper C leg to its sealed native run (offline only)."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from decimal import Decimal
from itertools import zip_longest
from pathlib import Path

from . import native_trace
from .admission_audit import replay_book
from .ledger_audit import audit, number
from .rank_audit import PivotBook, cents, open_hour_prefixes, reconcile, ts
from .scheduler import PRICE_WINDOW, ShortInterestSwap, TradeEvent, replay_c_both, replay_c_buy, replay_c_sell
from .tick_audit import rates_until, tape

WARMUP = ts('2024.01.02 00:00:00')
START = ts('2025.01.02 00:00:00')
END = ts('2025.01.22 00:00:00')
# Instrument terms observed independently in the E117 tester probe (USD).
E107_SWAP = ShortInterestSwap(Decimal('0.93'), (1, 1, 3, 1, 1, 0, 0))


def compare_lifecycle(reference, candidate):
    if not reference:
        raise ValueError('Empty E107 reference')
    index = len(reference)
    left = right = None
    for i, (a, b) in enumerate(zip_longest(reference, candidate)):
        if a != b:
            index, left, right = i, a, b
            break
    observed, actual = Counter(reference), Counter(candidate)
    return dict(equal_prefix=index, reference_events=len(reference), candidate_events=len(candidate),
                first_reference=left._asdict() if left else None,
                first_candidate=right._asdict() if right else None,
                missing=sum((observed - actual).values()), extra=sum((actual - observed).values()))


def observed_events(events, report, *, side='sell'):
    stops = [r for r in report['orders'] if r['Type'] in ('buy stop', 'sell stop')]
    allowed = ('buy stop', 'sell stop') if side == 'both' else (f'{side} stop',)
    if side not in ('buy', 'sell', 'both') or not stops or any(r['Type'] not in allowed or r['Comment'] != 'Scrap C' for r in stops):
        raise ValueError(f'Expected only Scrap C {side} stops in the reference')
    pairs = reconcile(events, [dict(open=r['Open Time'], ticket=r['Order'], engine=r['Comment'],
                                   type=r['Type'], price=r['Price'], sl=r['S / L'], tp=r['T / P'],
                                   close=r['Time'], state=r['State']) for r in stops])
    _, final = replay_book(events, pairs, report['deals'])
    audit(events, report)
    order_refs = {int(row['ticket']): ref for ref, (_, row) in enumerate(pairs, 1)}
    place_refs = {e['seq']: ref for ref, (e, _) in enumerate(pairs, 1)}
    close_refs = {}
    out = []
    for event in events:
        kind, d, t = event['kind'], event['data'], ts(event['time'])
        lot = number(d['lot']) * 1000
        if d['sym'] != 'GOLD.pro' or lot != lot.to_integral_value():
            raise ValueError('Unexpected E107 symbol or off-grid lot')
        steps = int(lot)
        if kind == 'place_stop':
            out.append(TradeEvent(t, kind, place_refs[event['seq']], cents(d['px']), steps,
                                  *(cents(d[k]) for k in ('sl', 'tp', 'bid', 'ask'))))
        elif kind in ('trigger', 'cancel', 'cancel_eot'):
            out.append(TradeEvent(t, kind, order_refs[d['ticket']], cents(d['px']), steps))
        elif kind in ('modify', 'sl_trigger', 'tp_trigger'):
            ref = order_refs[d['ticket']]
            if kind != 'modify':
                close_refs[d['close']] = ref
            out.append(TradeEvent(t, kind, ref, cents(d['open' if kind == 'modify' else 'cpx']),
                                  steps, cents(d['sl']), cents(d['tp'])))
        elif kind == 'deal':
            if d['order'] in order_refs:
                role, ref = 'deal_in', order_refs[d['order']]
            else:
                role, ref = 'deal_out', close_refs.pop(d['order'])
            out.append(TradeEvent(t, role, ref, cents(d['px']), steps))
        else:
            raise ValueError(f'Unmapped E107 event: {kind}')
    return out, cents(final.balance)


def load_e107(folder):
    return load_reference(folder, side='sell')


def load_reference(folder, *, side):
    name, placements, coverage = {'sell': ('c-sell', 42, 146), 'buy': ('c_buy', 50, 268),
                                  'both': ('c-control', 92, 414)}[side]
    seal = json.loads((folder / 'sha256.json').read_text())
    for filename in (f'{name}.tester.log', f'{name}.htm', f'native-{name}.ini'):
        if hashlib.sha256((folder / filename).read_bytes()).hexdigest() != seal[filename]:
            raise ValueError(f'Reference seal mismatch for {filename}')
    text = '\n'.join(line.split('\t', 3)[-1] for line in (folder / f'{name}.tester.log').read_text().splitlines())
    parsed, counts, _ = native_trace.parse(text, extended=True)
    if counts['place_stop'] != placements or len(parsed) != coverage:
        raise ValueError(f'Unexpected {name} coverage')
    script = Path(__file__).resolve().parents[4] / '.opencode/skills/mt5-ex5-to-python/scripts/mt5_report.py'
    spec = importlib.util.spec_from_file_location('sg_mt5_report', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return observed_events([e.as_dict() for e in parsed], module.extract(folder / f'{name}.htm', 'utf-16'), side=side)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', required=True, type=Path, help='GOLD.pro directory with 2024.hcc and 2025.hcc')
    parser.add_argument('--evidence', required=True, type=Path,
                        help='Sealed native-evidence directory (E107 sell/both or E124 buy)')
    parser.add_argument('--side', choices=('buy', 'sell', 'both'), default='sell')
    args = parser.parse_args()
    digest = hashlib.sha256()
    rates, h1 = {}, {}
    for year in (2024, 2025):
        for row in rates_until(args.history / f'{year}.hcc', END):
            t, _, high, low, *_ = row
            if t < WARMUP:
                continue
            rates[t] = row
            bar = h1.setdefault(t - t % 3600, [high, low])
            bar[:] = max(high, bar[0]), min(low, bar[1])
            digest.update((','.join(map(str, row)) + '\n').encode())
    book = PivotBook([(hi, lo, t) for t, (hi, lo) in h1.items()], *PRICE_WINDOW)
    prefixes = open_hour_prefixes(row[:5] for t, row in rates.items() if t >= START)
    ticks = (tick for tick in tape(rates) if tick[0] >= START)
    if args.side == 'sell':
        result = replay_c_sell(book, prefixes, ticks, balance_cents=1_000_000, swap_terms=E107_SWAP)
    elif args.side == 'both':
        result = replay_c_both(book, prefixes, ticks, balance_cents=1_000_000, swap_terms=E107_SWAP)
    else:
        result = replay_c_buy(book, prefixes, ticks, balance_cents=1_000_000)
    open_positions = result.unclosed_positions if args.side=='both' else (() if result.unclosed_position is None else (result.unclosed_position,))
    reference, native_balance = load_reference(args.evidence, side=args.side)
    diff = compare_lifecycle(reference, result.events)
    print(json.dumps(dict(**diff, market_sha256=digest.hexdigest(),
                          market_m1=sum(t >= START for t in rates), warmup_m1=sum(t < START for t in rates),
                          reference_counts=Counter(e.kind for e in reference),
                          candidate_counts=Counter(e.kind for e in result.events),
                          native_balance_cents=native_balance, python_balance_cents=result.balance_cents,
                          python_settled_swap_cents=result.settled_swap_cents,
                          unclosed_positions=open_positions), indent=2))
    return int(diff['first_reference'] is not None or diff['first_candidate'] is not None or
               native_balance != result.balance_cents or bool(open_positions))


if __name__ == '__main__':
    raise SystemExit(main())
