"""Freeze and compare historical Scraper Gold outcomes; never starts MT5."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import runpy

from . import engine, native_trace
from .rank_audit import ts
from .request_audit import reference


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as out:
        json.dump(value, out, indent=2)
        out.write('\n')


def cents(value):
    return int(Decimal(str(value).replace(' ', '')) * 100)


def settlement_metrics(settlements, balance, *, seed=1_000_000):
    cash = peak = seed
    drawdown = 0
    for amount in settlements:
        cash += amount
        peak = max(peak, cash)
        drawdown = max(drawdown, peak - cash)
    if cash != balance:
        raise ValueError(f'Net settlements do not reconcile: {cash} != {balance}')
    return dict(balance_cents=balance, net_cents=balance - seed,
                max_realized_drawdown_cents=drawdown)


def candidate(history, folder, arm, start, end):
    rows = engine.load_rows(history, start, end, warmup_start=start - 45 * 86400)
    window = [r for t, r in rows.items() if start <= t < end and r[-1]]
    if not window:
        raise ValueError('Empty candidate price window')
    cash = []
    trace, balance = engine.replay(rows, start=start, end=end, details=True,
                                   on_close=lambda _, net: cash.append(net))
    full, both_balance = engine.replay(rows, start=start, end=end, details=True,
                                       cancel_requests=True, refusals=True)
    assert both_balance == balance
    assert [e for e in full if e[1] not in ('cancel_failed', 'margin_refused')] == trace
    write_json(folder / f'{arm}.python.json', dict(
        start=start, end=end, metrics={**settlement_metrics(cash, balance), 'closes': len(cash),
                                      'open_at_end': sum(e[1] == 'deal_in' for e in trace) - len(cash)},
        rows_in_window=len(window), rows_warmup=len(rows) - len(window),
        rows_sha256=hashlib.sha256(json.dumps(list(rows.values()), separators=(',', ':')).encode()).hexdigest(),
        events=full))


def native(folder, arm):
    events, balance = reference(folder, arm)  # validates native hashes and reconciles deals
    log = folder / f'{arm}.tester.log'
    text = '\n'.join(line.split('\t', 3)[-1] for line in log.read_text().splitlines())
    parsed = native_trace.parse(text, extended=True)[0]
    parser = Path(__file__).resolve().parents[4] / '.opencode/skills/mt5-ex5-to-python/scripts/mt5_report.py'
    report = runpy.run_path(str(parser))['extract'](folder / f'{arm}.htm', 'utf-16')
    by_id = {int(row['Deal']): row for row in report['deals'] if row['Type'] in ('buy', 'sell')}
    order = [by_id[event.data['deal']] for event in parsed if event.kind == 'deal']
    costs = [sum(cents(row[k]) for k in ('Profit', 'Swap', 'Commission')) for row in order]
    assert len(costs) == len(by_id)
    metrics = {**settlement_metrics(costs, balance), 'closes': sum(d['Direction'] == 'out' for d in order),
               'commission_cents': sum(cents(d['Commission']) for d in order),
               'swap_cents': sum(cents(d['Swap']) for d in order),
               'end_related_log': [line for line in text.splitlines()
                                   if any(token in line.lower() for token in ('at end of test', 'closed at end'))][:8],
               'summary': [row for row in report['header_rows']
                           if any(k in ' '.join(row).lower() for k in ('history quality', 'equity drawdown maximal'))]}
    return [list(e) for e in events], metrics


def difference(a, b):
    idx = next((i for i, (left, right) in enumerate(zip_longest(a, b)) if left != right), len(a))
    return dict(ordered_match=idx, counts=[len(a), len(b)], exact_events=a == b,
                before_first_difference_a=a[max(0, idx - 2):idx],
                before_first_difference_b=b[max(0, idx - 2):idx],
                first_a=a[idx:idx + 1], first_b=b[idx:idx + 1],
                event_counts_a=dict(Counter(e[1] for e in a)), event_counts_b=dict(Counter(e[1] for e in b)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='action', required=True)
    freeze = commands.add_parser('freeze')
    freeze.add_argument('history', type=Path)
    freeze.add_argument('folder', type=Path)
    for arg in ('arm', 'start', 'end'):
        freeze.add_argument(arg)
    compare = commands.add_parser('compare')
    compare.add_argument('proof', type=Path)
    for arg in ('native_a', 'native_b'):
        compare.add_argument(arg)
    compare.add_argument('--candidate', type=Path)
    args = cli.parse_args()
    if args.action == 'freeze':
        s, e = (ts(t + ' 00:00:00') for t in (args.start, args.end))
        candidate(args.history, args.folder, args.arm, s, e)
        return
    a, ma = native(args.proof, args.native_a)
    b, mb = native(args.proof, args.native_b)
    result = dict(native_a=ma, native_b=mb, stability=difference(a, b), native_stable=a == b and ma == mb)
    if args.candidate:
        py = json.loads(args.candidate.read_text())
        result.update(python=py['metrics'], comparison=difference(a, py['events']),
                      exact=result['native_stable'] and a == py['events']
                      and ma['balance_cents'] == py['metrics']['balance_cents'])
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
