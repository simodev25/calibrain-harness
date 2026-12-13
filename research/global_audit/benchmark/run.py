"""Offline replay. Output paths depend only on this script, not the current directory."""
import gzip
import io
import json
import sys
import numpy as np
import pandas as pd
from acquire import PAIRS, ROOT, PIN, sha
from ticks import SOURCE, AMENDMENT
from market import load, features, signals, RULES
from ledger import ENV, offers, fills, portfolio
from risk import boot, block_indices, stats, holm

OUT = ROOT/'outputs'
PERIODS = {'wf': ('2021-01-01', '2024-01-01', 3), 'final': ('2024-01-01', '2026-01-01', 2)}


def write(frame, filename):
    def emit(f):
        frame.to_csv(f, index=False, lineterminator='\n', float_format='%.12g', na_rep='')
    dest = OUT/filename
    if filename.endswith('.gz'):
        with dest.open('wb') as f, gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=6) as g:
            with io.TextIOWrapper(g, encoding='utf-8') as text:
                emit(text)
    else:
        with dest.open('w', encoding='utf-8', newline='') as f:
            emit(f)


def main():
    OUT.mkdir(exist_ok=True)
    books, qc = load()
    write(qc, 'quality.csv')
    metrics, inference, calibrations, pairs, halves, daily, ledger, coverage, lags = [], [], [], [], [], [], [], [], []
    days = {k: pd.bdate_range(a, b, inclusive='left', tz='UTC') for k,(a,b,_) in PERIODS.items()}
    indices = {k: (block_indices(len(d), len(d)), block_indices(len(d), 252)) for k,d in days.items()}
    for tf in (1, 4):
        fs = features(books, tf)
        decisions, fits = signals(fs, tf)
        calibrations.extend(fits)
        for env in ENV:
            menu = {p: offers(books[p], decisions[p].index, tf, env) for p in PAIRS}
            if env=='base':
                for p, offer in menu.items():
                    for k,(start,end,_) in PERIODS.items():
                        r=offer.loc[(offer.index>=start)&(offer.index<end)]
                        en=(r.entry-r.index).dt.total_seconds(); ex=(r.exit-r.index-pd.Timedelta(hours=tf)).dt.total_seconds()
                        lags.append(dict(period=k,pair=p,tf=tf,observed_slots=len(r),
                                         entry_p50_s=en.median(),entry_p99_s=en.quantile(.99),entry_max_s=en.max(),
                                         exit_p50_s=ex.median(),exit_p99_s=ex.quantile(.99),exit_max_s=ex.max(),
                                         late_exit_hours=r.late.sum(),spread_p50_pips=r.en_sp.median()*1e4,
                                         spread_p95_pips=r.en_sp.quantile(.95)*1e4))
            for rule in RULES:
                trades = pd.concat([fills(menu[p], decisions[p][rule], p, env) for p in PAIRS])
                for k, (start, end, years) in PERIODS.items():
                    group = dict(period=k, tf=tf, rule=rule, scenario=env)
                    take = (trades.index >= start) & (trades.index < end)
                    ret, tr = portfolio(trades.loc[take], books, days[k])
                    metrics.append(dict(**group, **stats(ret, tr, years)))
                    daily.append(ret.rename_axis('day').reset_index().assign(**group))
                    if env != 'base':
                        continue
                    inference.append(dict(period=k, tf=tf, rule=rule, **boot(ret, *indices[k])))
                    ledger.append(tr.rename_axis('signal_utc').reset_index().assign(period=k, tf=tf, rule=rule))
                    for p in PAIRS:
                        sub = tr[tr.pair == p]
                        sig = decisions[p].loc[(decisions[p].index>=start)&(decisions[p].index<end),rule]
                        chosen = sig[sig != 0]
                        available = chosen.index.isin(menu[p].index).sum()
                        coverage.append(dict(period=k, tf=tf, rule=rule, pair=p, slots=len(sig),
                                             signals=len(chosen), unavailable=len(chosen)-available,
                                             occupied=available-len(sub), filled=len(sub)))
                        pairs.append(dict(period=k, tf=tf, rule=rule, pair=p, n=len(sub),
                                          exp_trade_bp=sub.net.mean()*1e4, pnl_initial_nav=sub.pnl_usd.sum(),
                                          longs=(sub.side==1).sum(), shorts=(sub.side==-1).sum()))
                    for (year, half), z in ret.groupby([ret.index.year, (ret.index.month>6).astype(int)+1]):
                        halves.append(dict(period=k,tf=tf,rule=rule,year=year,half=half,ret=(1+z).prod()-1))
    # Cash (0) is explicit and is not an additional hypothesis or TF.
    for k, ix in days.items():
        ret = pd.Series(0., index=ix, name='ret')
        empty = tr.iloc[0:0]
        group = dict(period=k, tf=0, rule='cash', scenario='base')
        daily.append(ret.rename_axis('day').reset_index().assign(**group))
        metrics.append(dict(**group, **stats(ret,empty,PERIODS[k][2])))
    inf = pd.DataFrame(inference)
    inf['p_holm'] = inf.groupby('period').p_one.transform(lambda z: holm(z.to_numpy()))
    write(inf, 'bootstrap.csv')
    write(pd.DataFrame(metrics), 'metrics.csv')
    write(pd.DataFrame(calibrations), 'fits.csv')
    write(pd.DataFrame(pairs), 'pairs.csv')
    write(pd.DataFrame(halves), 'semesters.csv')
    write(pd.DataFrame(coverage), 'coverage.csv')
    write(pd.DataFrame(lags), 'slot_quotes.csv')
    write(pd.concat(daily, ignore_index=True), 'daily.csv.gz')
    write(pd.concat(ledger,ignore_index=True), 'base_trades.csv.gz')
    print(json.dumps(dict(python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                          manifest_sha=sha(SOURCE.read_bytes()), protocol_sha=PIN, amendment_sha=AMENDMENT,
                          metric_rows=len(metrics), tests=len(inference)), indent=2))


if __name__ == '__main__':
    main()
