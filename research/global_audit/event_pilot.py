"""Score archived decisions against the first quote after a scheduled early exit.

python3 research/global_audit/event_pilot.py                     # offline score
PYTHONPATH=. .venv/bin/python research/global_audit/event_pilot.py --capture NEW.json
"""
import argparse
import asyncio
import csv
import gzip
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / 'data/analyses/2026-12-05-jev-semaine'
FILL = SRC / 'entrees-verifiees.csv'
DOSSIER = SRC / 'dossiers-primaires.jsonl.gz'


def ms(x):
    return round(datetime.fromisoformat(x).timestamp() * 1000)


def cohort():
    with FILL.open(encoding='utf-8-sig', newline='') as f:
        positions = {int(r['id']): r for r in csv.DictReader(f)}
    seen, eligible, tags = set(), {}, Counter()
    with gzip.open(DOSSIER, 'rt') as f:
        for line in f:
            d = json.loads(line)
            i = d['decision_id']
            if i not in positions:
                continue
            assert i not in seen
            seen.add(i)
            r = positions[i]
            assert all(float(r[k]) == 0 for k in ['fee_eur', 'swap_eur', 'commission_eur'])
            c = d['state']['economic_calendar']
            if c['status'] != 'healthy' or not c['available']:
                tags['unavailable'] += 1
                continue
            t = ms(r['entry_utc'])
            assert ms(d['utc']) <= t and c['fetched_at'] * 1000 <= t
            times = sorted(round(1000 * e['time']) for e in c['events'] if e['impact'] == 'High'
                           and t + 300_000 <= 1000 * e['time'] <= t + int(r['horizon_min']) * 60_000)
            if not times:
                tags['no_listed_release_in_horizon'] += 1
                continue
            trigger = times[0] - 300_000
            if ms(r['exit_utc']) <= trigger:
                tags['already_closed'] += 1
                continue
            tags['active_at_trigger'] += 1
            eligible[i] = (r, trigger)
    assert set(positions) == seen
    return eligible, tags


async def capture(path):
    from ctb.broker.mt5_mcp import Mt5McpClient
    from ctb.config import load_settings

    if path.exists():
        raise FileExistsError(path)
    s = load_settings()
    client = Mt5McpClient(s.mt5_command, s.mt5_args, allow_trading=False,
                          timezone_name=s.mt5_timezone, timezone_server=s.mt5_timezone_server)
    start = ms('2020-01-01T00:00:00+00:00') / 1000
    end = ms('2026-12-07T00:00:00+00:00') / 1000
    with sqlite3.connect((ROOT / 'data/ctb.db').as_uri() + '?mode=ro', uri=True) as db:
        db.execute('BEGIN')
        (scope,), = db.execute("select distinct market_id from trades where venue='mt5' and opened_ts >= ? and opened_ts < ?", (start, end))
        ledger = {int(k): Decimal(str(v)).quantize(Decimal('.01')) for k, v in db.execute(
            "select broker_position_id,realized_pnl from trades where venue='mt5' and status='closed' and opened_ts >= ? and closed_ts < ?", (start, end))}
    await client.start()
    try:
        async def guard():
            a = await client.call('account')
            assert a['connected'] and a['mode'] == 'demo' and a['read_only'] and a['currency'] == 'EUR'
            assert a['time_basis']['timezone'] == 'Europe/Warsaw' and a['server'] == 'OANDATMS-MT5'
            assert 'mt5:' + hashlib.sha256(a['account_id'].encode()).hexdigest()[:20] == scope
        await guard()
        by_position = defaultdict(list)
        for deal in await client.call('deals', {'since': start}):
            if deal['position_id'] and deal['time'] < end:
                by_position[int(deal['position_id'])].append(deal)
        cb = {k: ds for k, ds in by_position.items() if any(d['entry'] == 0 and d['magic'] == 261124071
              and d['comment'].startswith('cb:') for d in ds)}
        def net(ds):
            return sum(Decimal(str(d[k])) for d in ds for k in ('profit', 'swap', 'commission', 'fee')).quantize(Decimal('.01'))
        assert {k: net(ds) for k, ds in cb.items()} == ledger
        fingerprint = hashlib.sha256('\n'.join(f'{i}:{int(100 * ledger[i])}' for i in sorted(cb)).encode()).hexdigest()
        obj = {'source': 'OANDA TMS MT5 demo; UTC via Europe/Warsaw', 'cb_ledger': {'n': len(cb),
               'net_eur': str(sum(ledger.values())), 'position_and_net_cents_sha256': fingerprint},
               'inputs': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (FILL, DOSSIER)}, 'quotes': {}}
        eligible, _ = cohort()
        for i, (r, t) in eligible.items():
            b = t + 250
            obj['quotes'][str(i)] = await client.call('quote_history', {'symbol': r['instrument'], 'start_ms': b, 'end_ms': b + 2000})
        await guard()
        with path.open('x') as f:
            json.dump(obj, f, indent=2, allow_nan=False)
            f.write('\n')
    finally:
        await client.stop()


def score(path):
    obj = json.loads(path.read_bytes())
    assert obj['inputs'] == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (FILL, DOSSIER)}
    eligible, counts = cohort()
    assert set(map(int, obj['quotes'])) == set(eligible)
    rows = []
    for i, (r, t) in eligible.items():
        q = obj['quotes'][str(i)]
        ticks = q['ticks'] if q['covered'] else []
        assert all(t + 250 <= stamp <= t + 2250 and 0 < bid <= ask for stamp, bid, ask in ticks)
        if not ticks:
            counts['unknown_quote'] += 1
            continue
        stamp, bid, ask = min(enumerate(ticks), key=lambda x: (x[1][0], x[0]))[1]
        if ms(r['exit_utc']) <= stamp:
            counts['exited_before_fill'] += 1
            continue
        sign = 1 if r['action'] == 'long' else -1
        fill, old = float(r['entry_price']), float(r['exit_price'])
        risk = abs(fill - float(r['sl']))
        new = bid if sign == 1 else ask
        delta = sign * (new - old) / risk
        rows.append({'id': i, 'symbol': r['instrument'], 'release_ms': t + 300_000,
                     'exit_demo_Rprix': sign * (old - fill) / risk, 'exit_pre_Rprix': sign * (new - fill) / risk,
                     'delta': delta, 'stress_delta': delta - .0001 * new / risk, 'demo_EUR': float(r['net_eur'])})
    return {'counts': dict(counts), 'covered_changes': len(rows), 'release_times': len({r['release_ms'] for r in rows}),
            'sums_on_covered': {k: sum(r[k] for r in rows) for k in ['exit_demo_Rprix', 'exit_pre_Rprix', 'delta', 'stress_delta', 'demo_EUR']}, 'rows': rows}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--capture', type=Path)
    cli.add_argument('--input', type=Path, default=HERE / 'event_quotes.json')
    args = cli.parse_args()
    if args.capture:
        asyncio.run(capture(args.capture))
    print(json.dumps(score(args.capture or args.input), indent=2, allow_nan=False))
