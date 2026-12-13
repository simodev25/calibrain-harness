"""E32a: audit realized balance and lot sizing against archived HTML deals."""
from __future__ import annotations

import argparse
import importlib.util
import json
from collections import Counter
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from pathlib import Path

from .compare_trace import chronological
from .rank_audit import reconcile


def number(value):
    return Decimal(''.join(str(value).split()))


def audit(events, report):
    events = list(chronological(events))
    if 'orders' in report:
        reconcile(events, [dict(open=row['Open Time'], ticket=row['Order'], type=row['Type'],
                                price=row['Price'], sl=row['S / L'], tp=row['T / P'],
                                close=row['Time'], state=row['State'])
                           for row in report['orders'] if row['Type'] in ('buy stop', 'sell stop')])
    seeds = [d for d in report['deals'] if d['Type'] == 'balance']
    if len(seeds) != 1:
        raise ValueError('Le diagnostic exige un seul dépôt sans ajustement de compte')
    deals = {int(d['Deal']): d for d in report['deals'] if d['Type'] in ('buy', 'sell')}
    if len(deals) != len(report['deals']) - 1:
        raise ValueError('Deals dupliqués ou ajustements non pris en charge')
    realized = balance_field = number(seeds[0]['Balance'])
    placements = reconciled = stale = 0
    matches, first_error = Counter(), {}
    for event in events:
        stamp, d = event['time'], event['data']
        if event['kind'] == 'deal':
            key = d['deal']
            row = deals.pop(key, None)
            if row is None or (
                row['Time'], row['Type'], row['Symbol'], int(row['Order']),
                number(row['Price']), number(row['Volume']),
            ) != (stamp, d['side'], d['sym'], d['order'], number(d['px']), number(d['lot'])):
                raise ValueError(f'Identité ou champs incompatibles pour le deal {key}')
            realized += sum(number(row[k]) for k in ('Profit', 'Swap', 'Commission'))
            balance_field = number(row['Balance'])
            stale += realized != balance_field
            reconciled += 1
        elif event['kind'] == 'place_stop':
            placements += 1
            for name, balance, rounding in (
                ('truncated_net', realized, ROUND_DOWN),
                ('rounded_net', realized, ROUND_HALF_UP),
                ('truncated_report_balance', balance_field, ROUND_DOWN),
            ):
                predicted = (balance / 100_000).quantize(Decimal('.001'), rounding=rounding)
                matches[name] += predicted == number(d['lot'])
                if predicted != number(d['lot']):
                    first_error.setdefault(name, dict(time=stamp, balance=str(balance),
                                                     expected=str(d['lot']), predicted=str(predicted)))
    if deals or realized != number(report['footer_totals'][-1]) or not placements:
        raise ValueError('Couverture des deals, solde final ou poses non réconciliés')
    return dict(placements=placements, matches=matches, first_error=first_error,
                reconciled_deals=reconciled, balance_field_differs=stale, final_balance=str(realized))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', type=Path)
    parser.add_argument('jsonl', type=Path)
    args = parser.parse_args()
    path = (Path(__file__).resolve().parents[4] / '.opencode/skills/mt5-ex5-to-python'
            / 'scripts/mt5_report.py')
    spec = importlib.util.spec_from_file_location('sg_mt5_report', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with args.jsonl.open() as f:
        events = (json.loads(line, parse_float=Decimal) for line in f)
        print(json.dumps(audit(events, module.extract(args.html, 'utf-16')), indent=2))


if __name__ == '__main__':
    main()
