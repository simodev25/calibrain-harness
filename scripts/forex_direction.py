"""Train, evaluate or query the offline EUR/USD v1; run via python -m scripts.forex_direction."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from math import isfinite
from pathlib import Path
from random import Random
from statistics import mean

from ctb.forex_direction import DAY, HOUR, QUARTER, features, fit, probability, samples


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/analyses'
DEFAULT_OUT = DATA / '2026-12-06-forex-maison-direction'
PERIODS = (
    ('eurusd-amplitude-60min', '2025-08-11', '2025-11-03', '62b5022e969277625144ad909c348f2791c6a466602fcde5f6ba724440a2330a'),
    ('amplitude-forex-comparatif/EURUSD.pro', '2025-11-03', '2025-12-22', '6beb7837b4b98efcc0105a7903ac8278d28ad23023984fe6c6623c9ac090ecba'),
    ('amplitude-ablation', '2025-12-29', '2026-02-09', '441e5a428ddc1050e40d04f203f0a8851ad50a3bd1af68fa3dbb2ba191b6be0c'),
    ('amplitude-information', '2026-02-09', '2026-03-23', '7ffbf3ae8653c03845408f752c78fcd049c96b9504136154b0867ca559e2fb99'),
    ('amplitude-contextuelle', '2026-03-30', '2026-05-11', 'fcd120c7c466a73e51cfd607e28e26d2fe73ad8a5ddfdd66836887fa93172cac'),
    ('amplitude-correction', '2026-05-11', '2026-06-29', 'a9986bcb59e20322780f724636cb08a9ef5dd5f80fffa34f84dcf84c48cfe3f8'),
)


def stamp(s):
    t = datetime.fromisoformat(s)
    return int((t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp()*1000)


def archive(period):
    name, lo, hi, digest = period
    with gzip.open(DATA/f'2026-12-05-jev-{name}'/'native-history.json.gz', 'rt') as f:
        data = json.load(f)
    meta = data['request']
    if (meta['symbol'], meta['timeframe'], meta['period']) != (
        'EURUSD.pro', '15', {'start_ms': stamp(lo), 'end_ms': stamp(hi)}
    ) or data.pop('digest') != digest:
        raise ValueError('Unexpected source archive')
    encoded = json.dumps({**data, 'digest': ''}, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    if hashlib.sha256(encoded).hexdigest() != digest:
        raise ValueError('Archive integrity check failed')
    five = 5 * 60_000
    m5 = {b['end_ms']:b for b in data['bars']['5'] if b['end_ms']-b['start_ms'] == five}
    book = {}
    for b in data['bars']['15']:
        t = b['end_ms']
        if t % QUARTER or t-b['start_ms'] != QUARTER or any(t-i*five not in m5 for i in range(3)):
            continue
        c = b['close']
        if c > 0 and isfinite(c) and abs(m5[t]['close']-c) < data['point']/2:
            book[t] = c
    return book, data['market_id']


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def evaluate(scored):
    if not scored:
        raise ValueError('No valid test hours')
    weekly = defaultdict(list)
    for t,y,p,b in scored:
        w = datetime.fromtimestamp(t/1000,timezone.utc).strftime('%G-W%V')
        weekly[w].append((b-y)**2 - (p-y)**2)
    blocks = [(len(v),sum(v)) for v in weekly.values()]
    rng = Random(17)
    draws = []
    for _ in range(5000):
        batch = rng.choices(blocks,k=len(blocks))
        draws.append(sum(g for _,g in batch)/sum(n for n,_ in batch))
    draws.sort()
    interval = [draws[125], draws[4874]]
    brier = mean((p-y)**2 for _,y,p,_ in scored)
    base = mean((b-y)**2 for _,y,_,b in scored)
    return dict(n=len(scored), weeks=len(blocks), weeks_won=sum(g>0 for _,g in blocks),
                weekly={k:dict(n=len(v),gain=mean(v)) for k,v in weekly.items()},
                up_rate=mean(y for _,y,_,_ in scored), mean_p_up=mean(p for _,_,p,_ in scored),
                accuracy=mean((p>.5)==y for _,y,p,_ in scored), baseline_accuracy=mean((b>.5)==y for _,y,_,b in scored),
                brier=brier, baseline_brier=base, coin_brier=.25, gain=base-brier, interval_95=interval,
                promising=len(scored)>=800 and len(blocks)>=10 and interval[0]>0 and brier<.25)


def load_split(periods):
    rows, counts, markets = [], {}, set()
    for period in periods:
        name, start, end, _ = period
        book, market = archive(period)
        markets.add(market)
        selected = list(samples(book, stamp(start), stamp(end)))
        counts[name] = len(selected)
        rows.extend(selected)
    if len(markets)!=1 or not rows or any(a[0]+HOUR>b[0] for a,b in zip(rows, rows[1:])):
        raise ValueError('Mixed markets, empty or overlapping cohort')
    return rows, counts, markets.pop()


def train(out):
    train_rows, counts, market = load_split(PERIODS[:4])
    model = fit(train_rows)
    baseline = (sum(y for _,_,y in train_rows)+1)/(len(train_rows)+2)
    model.update(baseline=baseline, training_periods=[list(p) for p in PERIODS[:4]],
                 trained_through_ms=max(t+HOUR for t,_,_ in train_rows))
    out.mkdir(parents=True, exist_ok=False)
    write(out/'model.json',model)
    frozen = json.loads((out/'model.json').read_text())
    test, test_counts, test_market = load_split(PERIODS[4:])
    if test_market != market or test[0][0] <= frozen['trained_through_ms']:
        raise ValueError('Training and test must come from the same market in strictly increasing time')
    scored = [(t,y,probability(frozen,x),baseline) for t,x,y in test]
    result = evaluate(scored)
    result.update(training_count=len(train_rows), baseline=baseline, train_counts=counts, test_counts=test_counts,
                  test_periods=[list(p) for p in PERIODS[4:]],
                  model_sha256=hashlib.sha256((out/'model.json').read_bytes()).hexdigest())
    with (out/'predictions.csv').open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(('close_time_ms','up_after_1h','model_p_up','baseline_p_up'))
        writer.writerows(scored)
    write(out/'scores.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('weekly','test_periods')},indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest='cmd', required=True)
    build = cmd.add_parser('train')
    build.add_argument('--out',type=Path,default=DEFAULT_OUT,help='New directory for outputs')
    infer = cmd.add_parser('predict')
    infer.add_argument('--at',required=True,help='Historical M15 close, ISO 8601 (UTC by default)')
    infer.add_argument('--model',type=Path,default=DEFAULT_OUT/'model.json')
    args = parser.parse_args()
    if args.cmd=='train':
        train(args.out)
        return
    t = stamp(args.at)
    for period in PERIODS:
        if stamp(period[1]) <= t < stamp(period[2]):
            book,_ = archive(period)
            x = features(book,t)
            if x is not None:
                p = probability(json.loads(args.model.read_text()),x)
                print(json.dumps({'symbol':'EURUSD.pro','as_of_ms':t,'horizon_min':60,'p_up':p}))
                return
    parser.error('No complete verified M15 input at that archived time')


if __name__ == '__main__':
    main()
