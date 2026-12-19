"""Adapter for the unmodified Microsoft Qlib runtime, run outside Calibrain."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from .dataset import BAR, Snapshot, load, split

TAG = '0.9.8'
CODE = 'EURUSD'
FREQ = '15min'


def _start_qlib(snapshot, upstream, work):
    import pandas as pd
    import qlib

    if qlib.__version__ != TAG:
        raise RuntimeError(f'Qlib {TAG} requis')
    export = work / f'{CODE}.csv'
    provider = work / 'quotes'
    with export.open('w', newline='') as f:
        out = csv.writer(f)
        out.writerow(('date', 'open', 'high', 'low', 'close', 'volume', 'factor', 'change'))
        last = None
        for stamp, op, high, low, close, volume in snapshot.bars:
            out.writerow((pd.Timestamp(stamp, unit='s'), op, high, low, close, volume, 1.,
                          close / last - 1 if last else 0.))
            last = close
    # Use Microsoft's converter rather than implementing Qlib's binary format.
    subprocess.run([sys.executable, str(upstream / 'scripts/dump_bin.py'), 'dump_all',
                    '--data_path', str(export), '--qlib_dir', str(provider), '--freq', FREQ,
                    '--max_workers', '1', '--exclude_fields', 'date'], check=True)
    calendar = provider / f'calendars/{FREQ}.txt'
    calendar.with_name(f'{FREQ}_future.txt').write_text(
        calendar.read_text() + str(pd.Timestamp(snapshot.bars[-1][0] + BAR, unit='s')) + '\n')
    os.environ['MLFLOW_ALLOW_FILE_STORE'] = 'true'
    qlib.init(provider_uri={FREQ: str(provider)}, region='us', kernels=1,
              expression_cache=None, dataset_cache=None,
              exp_manager={'class': 'MLflowExpManager', 'module_path': 'qlib.workflow.expm',
                           'kwargs': {'uri': (work / 'mlruns').as_uri(), 'default_exp_name': 'calibrain'}})


def _predict(window):
    import pandas as pd
    from qlib.contrib.model.gbdt import LGBModel
    from qlib.data.dataset import DatasetH
    from qlib.data.dataset.handler import DataHandlerLP
    from qlib.workflow import R

    def stamp(row):
        return pd.Timestamp(row.signal, unit='s')

    rows = window.train + window.test
    index = pd.MultiIndex.from_tuples([(stamp(row), CODE) for row in rows], names=['datetime', 'instrument'])
    cols = pd.MultiIndex.from_tuples([('feature', f) for f in ('r1', 'r4', 'range', 'body')] + [('label', 'direction')])
    # Test labels never enter the model dataset, even though preflight knows their maturity.
    table = pd.DataFrame([(*row.features, row.label if i < len(window.train) else float('nan'))
                          for i, row in enumerate(rows)], index=index, columns=cols)
    data = DatasetH(handler=DataHandlerLP.from_df(table), segments={
        'train': (stamp(window.train[0]), stamp(window.train[-1])),
        'test': (stamp(window.test[0]), stamp(window.test[-1])),
    })
    model = LGBModel(loss='binary', early_stopping_rounds=None, num_boost_round=40, seed=42,
                     num_threads=1, num_leaves=7, deterministic=True, force_col_wise=True)
    with R.start(experiment_name='calibrain'):
        model.fit(data, verbose_eval=0)
        predictions = model.predict(data)
    if not predictions.index.equals(index[len(window.train):]):
        raise RuntimeError('Qlib prediction index does not match holdout')
    return predictions.to_list()


def simulate(snapshot: Snapshot, rows, scores, cost: float, upstream: Path, work: Path, *, initialized=False) -> dict:
    import math

    import pandas as pd
    from qlib.backtest import backtest
    from qlib.backtest.decision import Order, TradeDecisionWO
    from qlib.backtest.executor import SimulatorExecutor
    from qlib.strategy.base import BaseStrategy
    from qlib.utils.time import Freq

    if not initialized:
        _start_qlib(snapshot, upstream, work)
    scores = list(scores)
    if len(scores) != len(rows) or not all(math.isfinite(p) and 0 <= p <= 1 for p in scores):
        raise ValueError('Invalid native Qlib probabilities')
    # Only this experiment's entry policy is ours. Quotes, fills, accounting and
    # fees are calculated by Microsoft Qlib, including its SimulatorExecutor.
    entries = {pd.Timestamp(row.entry, unit='s'): pd.Timestamp(row.exit, unit='s')
               for row, score in zip(rows, scores) if score > .5}

    class TimingStrategy(BaseStrategy):
        exit_at = None

        def generate_trade_decision(self, execute_result=None):
            start, end = self.trade_calendar.get_step_time()
            amount = self.trade_position.get_stock_amount(CODE)
            if self.exit_at == start and amount:
                return TradeDecisionWO([Order(CODE, amount, Order.SELL, start, end)], self)
            if self.exit_at is not None or start not in entries:
                return TradeDecisionWO([], self)
            price = self.trade_exchange.get_deal_price(CODE, start, end, Order.BUY)
            if price is None or not math.isfinite(price) or price <= 0:
                raise RuntimeError('Opening quote missing')
            self.exit_at = entries[start]
            return TradeDecisionWO([Order(CODE, self.trade_position.get_cash() * .95 / price,
                                          Order.BUY, start, end)], self)

        def post_exe_step(self, execute_result):
            for order, _, fee, price in execute_result:
                if not math.isclose(order.deal_amount, order.amount, rel_tol=1e-8):
                    raise RuntimeError('Qlib accepted a partial or refused fill')
                is_buy = order.direction == Order.BUY
                fills.append({'at': int(order.start_time.value // 10**9), 'side': 'buy' if is_buy else 'sell',
                              'price': float(price), 'amount': float(order.deal_amount), 'fee': float(fee)})
                if not is_buy:
                    self.exit_at = None

    fills = []
    start, end = pd.Timestamp(rows[0].signal, unit='s'), pd.Timestamp(rows[-1].exit, unit='s')
    # Use a flat-cash benchmark. Passing None makes Account's empty benchmark
    # config fall back to CSI300 and ask for unrelated 1-minute stock data.
    cash_benchmark = pd.Series(0., index=pd.to_datetime([r[0] for r in snapshot.bars], unit='s'))
    portfolio, _ = backtest(start_time=start, end_time=end, strategy=TimingStrategy(),
                            executor=SimulatorExecutor(time_per_step=FREQ, generate_portfolio_metrics=True),
                            account=100., benchmark=cash_benchmark,
                            exchange_kwargs={'freq': FREQ, 'codes': [CODE], 'deal_price': 'open',
                                             'trade_unit': None, 'min_cost': 0., 'limit_threshold': None,
                                             'open_cost': cost / 10_000, 'close_cost': cost / 10_000})
    frame, _ = portfolio['{}{}'.format(*Freq.parse(FREQ))]
    expected = {stamp: op for stamp, op, *_ in snapshot.bars}
    if len(fills) % 2 or any(not math.isclose(fill['price'], expected[fill['at']], rel_tol=1e-7) for fill in fills):
        raise RuntimeError('Qlib fills do not match the opening quotes')
    values, peak, max_dd = [], 100., 0.
    for dt, row in frame.iterrows():
        net = float(row['account'])
        peak = max(peak, net)
        max_dd = min(max_dd, net / peak - 1)
        values.append({'at': int(dt.value // 10**9) + BAR, 'net': net, 'gross': net + float(row['total_cost'])})
    return {'curve': values, 'fills': fills, 'net_return_pct': values[-1]['net'] - 100,
            'gross_return_pct': values[-1]['gross'] - 100, 'max_drawdown_pct': 100 * max_dd,
            'trades': len(fills) // 2, 'cost_points': float(frame['total_cost'].iloc[-1])}


def run(job: dict, directory: Path) -> None:
    snapshot = load(Path(job['snapshot']))
    if snapshot.digest != job['digest']:
        raise ValueError('Dataset changed since preview')
    window = split(snapshot, job['start'], job['end'])
    work = directory / 'work'
    work.mkdir()
    upstream = Path(job['upstream'])
    _start_qlib(snapshot, upstream, work)
    report = simulate(snapshot, window.test, _predict(window), job['cost_bps'], upstream, work, initialized=True)
    report.update(engine=f'Microsoft Qlib {TAG}', source='OANDA TMS · archive MT5', symbol='EURUSD.pro',
                  timeframe='M15', dataset_id=snapshot.digest, model='LightGBM',
                  start=job['start'], end=job['end'], cost_bps=job['cost_bps'],
                  train_count=len(window.train), test_count=len(window.test), test_start=window.test_start,
                  excluded=window.excluded)
    with (directory / 'fills.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, ('at', 'side', 'price', 'amount', 'fee'))
        writer.writeheader()
        writer.writerows(report['fills'])
    part = directory / 'report.tmp'
    part.write_text(json.dumps(report, allow_nan=False, separators=(',', ':')))
    part.replace(directory / 'report.json')


if __name__ == '__main__':
    path = Path(sys.argv[1]).resolve()
    run(json.loads(path.read_text()), path.parent)
