"""Compare engine tuples, including rejected requests, in original journal order.

Run against a captured <arm>.tester.log and <arm>.htm. Only the comparison
side opens them. Native fields not present in the engine tuple format (for
example the Last quote) are not scored. Never turn a silent opportunity into
a refusal, or discard a native rejection to declare a match.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
from itertools import zip_longest
import json
from pathlib import Path

from . import engine, native_trace
from .ledger_audit import audit
from .rank_audit import cents, reconcile, ts


def reference(folder, arm):
    html, log = (folder / f'{arm}.{ext}' for ext in ('htm', 'tester.log'))
    manifest = json.loads((folder / 'sha256.json').read_text())
    for path in (html, log):
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[path.name]:
            raise ValueError(f'Native evidence mismatch: {path.name}')
    parser = Path(__file__).resolve().parents[4] / '.opencode/skills/mt5-ex5-to-python/scripts/mt5_report.py'
    spec = importlib.util.spec_from_file_location('sg_report', parser)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    report = reader.extract(html, 'utf-16')
    text = '\n'.join(line.split('\t', 3)[-1] for line in log.read_text().splitlines())
    events = [e.as_dict() for e in native_trace.parse(text, extended=True)[0]]
    balance = cents(audit(events, report)['final_balance'])
    orders = [dict(open=r['Open Time'], ticket=r['Order'], engine=r['Comment'], type=r['Type'],
                   price=r['Price'], sl=r['S / L'], tp=r['T / P'], close=r['Time'], state=r['State'])
              for r in report['orders'] if r['Type'] in ('buy stop', 'sell stop')]
    pairs = reconcile(events, orders)
    ids = {int(row['ticket']): i for i, (_, row) in enumerate(pairs, 1)}
    branches = {i: row['engine'].removeprefix('Scrap ') for i, (_, row) in enumerate(pairs, 1)}
    placed = {e['seq']: i for i, (e, _) in enumerate(pairs, 1)}
    closes, out, market = {}, [], None
    for e in events:
        t, k, d = ts(e['time']), e['kind'], e['data']
        if k == 'margin_refused':
            out.append((t, k, d['engine'], d['side'], d['retcode'], d['error'], cents(d['free_margin']),
                        d.get('similar_messages_suppressed')))
            continue
        lot = round(d['lot'] * 1000)
        if k == 'place_stop':
            ref = placed[e['seq']]
            row = (ref, cents(d['px']), lot, branches[ref], d['side'], *(cents(d[f]) for f in ('sl','tp','bid','ask')))
        elif k in ('trigger', 'cancel', 'cancel_eot', 'modify', 'cancel_failed'):
            ref = ids[d['ticket']]
            row = (ref, cents(d['sl' if k == 'modify' else 'px']), lot)
            if k == 'cancel_failed':
                row += (branches[ref], d['side'], cents(d['sl']), cents(d['tp']), d['reason'])
        elif k == 'place_failed':
            row = (d['side'], cents(d['px']), lot, cents(d['sl']), cents(d['tp']), d['reason'])
        elif k in ('sl_trigger', 'tp_trigger'):
            closes[d['close']] = ref = ids[d['ticket']]
            row = (ref, cents(d['cpx']), lot)
        elif k == 'market_close':
            if market is not None:
                raise ValueError('Ambiguous market close')
            market = ids[d['ticket']]
            row = (market, cents(d['ask' if d['side'] == 'buy' else 'bid']), lot)
        elif k == 'deal':
            if d['order'] in ids:
                k, ref = 'deal_in', ids[d['order']]
            elif d['order'] in closes:
                k, ref = 'deal_out', closes.pop(d['order'])
            elif market is not None:
                k, ref, market = 'deal_out', market, None
            else:
                raise ValueError(f'Unmatched closing deal: {e}')
            row = (ref, cents(d['px']), lot)
        else:
            raise ValueError(f'Unscored journal kind: {k}')
        out.append((t, k, *row))
    if market is not None or closes:
        raise ValueError('Unfilled closing request in capture')
    return out, balance


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('folder', 'arm', 'history', 'start', 'end'):
        p.add_argument(key, type=Path if key in ('folder', 'history') else str)
    args = p.parse_args()
    start, end = (ts(v + ' 00:00:00') for v in (args.start, args.end))
    ref, balance = reference(args.folder, args.arm)
    rows = engine.load_rows(args.history, start, end)
    got, amount = engine.replay(rows, start=start, end=end, details=True, cancel_requests=True, refusals=True)
    i = next((i for i, (a, b) in enumerate(zip_longest(ref, got)) if a != b), len(ref))
    counts = lambda seq: dict(Counter(e[1] for e in seq))
    print(json.dumps(dict(prefix=i, matched=counts(ref[:i]), native=counts(ref), engine=counts(got),
                          native_next=ref[i:i+1], engine_next=got[i:i+1],
                          balances_cents=(balance, amount), exact=ref == got and balance == amount), indent=2))
    return 0 if ref == got and balance == amount else 1


if __name__ == '__main__':
    raise SystemExit(main())
