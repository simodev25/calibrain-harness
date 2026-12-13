"""Compare the independent Python policy with the observed native run, offline."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from research.ea_analysis.beaver_reference import load_reference
from .data import digest, fit_offset, minutes
from .model import Engine

HERE = Path(__file__).resolve().parent
DEFAULT_MT5 = (Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5/'
               'drive_c/Program Files/MetaTrader 5')
START, SPLIT, END = (int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp())
                     for d in ('2018-01-01', '2022-01-01', '2025-12-31'))
PERIODS = {'2018-2021': (START, SPLIT), '2022-2025': (SPLIT, END), '2018-2025': (START, END)}
SCENARIOS = {
    'base_OLHC': {}, 'base_OHLC': {'low_first': False},
    'stress_OLHC': dict(spread_floor=40, spread_mult=1.5, slip=15),
    'stress_OHLC': dict(spread_floor=40, spread_mult=1.5, slip=15, low_first=False),
    'variable_OLHC': dict(compound=True),
}


def event_match(ours, native):
    overlaps = (ours & native).total()
    return dict(matches=overlaps, model_entries=ours.total(), native_entries=native.total(),
                precision=overlaps/ours.total() if ours else None, recall=overlaps/native.total() if native else None)


def summarize(trades, native):
    profits = [t.side*(t.exit-t.entry)*t.ounces for t in trades]
    gains, losses = sum(max(v, 0) for v in profits), -sum(min(v, 0) for v in profits)
    n = len(trades)
    return dict(trades=n, net_usd=sum(profits)/100, profit_factor=gains/losses if losses else None,
                win_rate=sum(v>0 for v in profits)/n if n else None, gross_wins_usd=gains/100,
                gross_losses_usd=losses/100, exits=dict(Counter(t.reason for t in trades)),
                gap_exposed_trades=sum(t.gap for t in trades), hold_mean_minutes=(
                    sum(t.closed-t.opened for t in trades)/60/n if n else None),
                entry_match=event_match(Counter((t.opened//60,t.side) for t in trades), native))


def replay(mt5, h1_file, agent_log):
    history = mt5 / 'Bases/OANDATMS-MT5/history/GOLD.pro'
    html = mt5 / 'GB_2018_2025.htm'
    native, entries = load_reference(html)
    if native['native_net_usd'] != 2002296.15 or native['native_trades'] != 10472:
        raise ValueError('Not the original reference run named in the protocol')
    calibration = fit_offset(agent_log)
    source_hashes = {'report_htm':digest(html), 'h1_export':digest(h1_file)}
    history_h1 = json.loads(h1_file.read_bytes())
    if (history_h1['symbol'], history_h1['timeframe']) != ('GOLD.pro', 'H1'):
        raise ValueError('Unexpected SDK H1 export')
    reference_h1 = {b[0]:tuple(round(x*100) for x in b[1:5]) for b in history_h1['bars'] if START<=b[0]<END}
    all_trades = {k:[] for k in SCENARIOS}
    quality, results = {}, {k:{} for k in SCENARIOS}
    for segment, years in [('2018-2021',range(2018,2022)), ('2022-2025',range(2022,2026))]:
        sims = {k:Engine(calibration['offset_cents'], **opts) for k,opts in SCENARIOS.items()}
        for year in years:
            path = history / f'{year}.hcc'
            source_hashes[path.name] = digest(path)
            annual, days, hours = Counter(), set(), {}
            for t,op,hi,lo,close,spread,volume in minutes(path):
                if not START <= t < END:
                    continue
                annual['minutes'] += 1
                annual['zero_spreads'] += spread == 0
                days.add(t//86400)
                k = t//3600*3600
                if k in hours:
                    z = hours[k]; z[1]=max(z[1],hi); z[2]=min(z[2],lo); z[3]=close
                else:
                    hours[k] = [op,hi,lo,close]
                if not volume:
                    annual['zero_volume_excluded'] += 1
                    continue
                for sim in sims.values():
                    sim.minute(t,op,hi,lo,close,spread)
            subset = {k for k in reference_h1 if datetime.fromtimestamp(k,timezone.utc).year==year}
            common = subset & hours.keys()
            mismatches = sum(tuple(hours[k])!=reference_h1[k] for k in common)
            if year >= 2020 and (len(common)<5000 or mismatches or subset != hours.keys()):
                raise ValueError(f'{year}: M1/SDK H1 discrepancy: {len(common)} matches in time and {mismatches} price differences')
            quality[str(year)] = dict(annual, days=len(days), hours=len(hours), sdk_h1_checked=len(common),
                                      sdk_h1_ohlc_differences=mismatches)
        a,b = PERIODS[segment]
        native_slice = Counter({k:v for k,v in entries.items() if a<=k[0]*60<b})
        for key,sim in sims.items():
            sim.finish()
            rec = summarize(sim.trades,native_slice)
            if abs((sim.cash/100 - 10000) - rec['net_usd']) > 1e-8:
                raise ValueError('Cash ledger mismatch')
            rec.update(equity_dd_pct=100*sim.dd, order_pairs=sim.pairs, margin_skips=sim.margin_skips,
                       gap_events=sim.gaps, carried_over_date=sim.rollovers,
                       ambiguous_oco_pairs_excluded=sim.ambiguous_pairs)
            results[key][segment] = rec
            all_trades[key].extend(sim.trades)
    for key, trades in all_trades.items():
        # The variable-size illustration restarts its capital in 2022.
        results[key]['2018-2025'] = summarize(trades,entries)
    e = results['base_OLHC']['2022-2025']; ref_pf = native['periods']['2022-2025']['pf_fixed_lot']
    gates = {'precision_at_least_half': (e['entry_match']['precision'] or 0) >= .5,
             'recall_at_least_half': (e['entry_match']['recall'] or 0) >= .5,
             'pf_distance_at_most_0.20': e['profit_factor'] is not None and abs(e['profit_factor']-ref_pf)<=.20}
    code={p.name:digest(p) for p in (HERE/'model.py', HERE/'data.py', HERE/'run.py', HERE.parent/'beaver_reference.py')}
    return dict(protocol_sha256=digest(HERE/'PROTOCOLE.md'), code_sha256=code, source_sha256=source_hashes, calibration=calibration,
                quality=quality, native=native, scenarios=results, fidelity_gates=gates,
                verdict='concordant_on_screen' if all(gates.values()) else 'not_reproduced'), all_trades['base_OLHC']


def trade_bytes(trades):
    text = io.StringIO(newline='')
    w = csv.writer(text,lineterminator='\n')
    w.writerow(['entry_broker_minute','exit_broker_minute','side','entry_price','exit_price','lots','net_usd','reason','gap'])
    def time_label(t):
        return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%d %H:%M')
    for t in trades:
        w.writerow([time_label(t.opened),time_label(t.closed),t.side,f'{t.entry/100:.2f}',f'{t.exit/100:.2f}',
                    f'{t.ounces/100:.2f}',f'{t.pnl:.2f}',t.reason,int(t.gap)])
    return text.getvalue().encode()


def save(path, payload, verify):
    if path.exists():
        if path.read_bytes()!=payload:
            raise ValueError(f'Existing artifact differs: {path}. Use a new --out for a different experiment.')
    elif verify:
        raise FileNotFoundError(path)
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        with NamedTemporaryFile(dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(payload); f.flush(); os.fsync(f.fileno())
                os.link(tmp, path)  # atomic publication without replacing an existing result
            finally:
                tmp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--sdk-h1',type=Path,default=HERE.parent/'gold_H1.json')
    p.add_argument('--agent-log',type=Path,help='UTF-16 agent log containing the completed native run')
    p.add_argument('--out',type=Path,default=HERE/'results_v1_1')
    p.add_argument('--verify',action='store_true')
    args = p.parse_args()
    data, trades = replay(args.mt5,args.sdk_h1,args.agent_log or args.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log')
    csv_data=trade_bytes(trades)
    data['base_trades_csv_sha256']=hashlib.sha256(csv_data).hexdigest()
    save(args.out/'trades.csv.gz',gzip.compress(csv_data,mtime=0),args.verify)
    save(args.out/'summary.json',(json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n').encode(),args.verify)
    print('Verified' if args.verify else 'Calculated', args.out, data['verdict'])
    print(json.dumps(data['scenarios']['base_OLHC']['2022-2025'], indent=2))


if __name__=='__main__':
    main()
