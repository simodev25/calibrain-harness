"""Local Scraper clones: one editable Scraper Gold clone per validated symbol.

Each clone has its own ``PARAMS`` entry (offsets, trailing, spread gates, ages)
so it can be tuned independently without touching Scraper Gold or the others.
Prices are scaled to gold's reference volatility so the gold-calibrated
distances stay proportional to the symbol's noise.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from ..broker.mt5_clock import BrokerClock
from . import scraper_gold as base
from .journal import JobError

#: model id -> traded symbol. Add a line here to expose another clone.
CLONES = {
    'scraper-eth': 'ETHUSD',
    'scraper-btc': 'BTCUSD',
    'scraper-sol': 'SOLUSD',
    'scraper-us100': 'US100.pro',
    'scraper-us500': 'US500.pro',
}
TIMEFRAME = '15'


def _default_params() -> dict:
    """A fresh copy of Scraper Gold's geometry; edit each clone's copy freely."""
    return {
        'offsets': {('A', 'buy'): (270, 300, 1100), ('A', 'sell'): (240, 825, 2000),
                    ('B', 'buy'): (450, 900, 2500), ('B', 'sell'): (230, 525, 1300),
                    ('C', 'buy'): (390, 950, 2500), ('C', 'sell'): (250, 900, 1300),
                    ('D', 'buy'): (270, 800, 1100), ('D', 'sell'): (150, 900, 1200)},
        'trailing': {('A', 'buy'): (71, 70), ('A', 'sell'): (70, 40),
                     ('B', 'buy'): (106, 86), ('B', 'sell'): (70, 40),
                     ('C', 'buy'): (45, 70), ('C', 'sell'): (80, 134),
                     ('D', 'buy'): (141, 160), ('D', 'sell'): (192, 148)},
        'c_spread': 79, 'd_spread': 79, 'b_spread': 80,
        'c_sell_age': 199, 'a_age': 49, 'd_age': 234,
        'a_max_pending': 6, 'a_occupancy': 'side', 'margin_phase': 'entry',
        'weekend_block': True,
    }


#: model id -> its own tunable geometry (defaults mirror Scraper Gold).
PARAMS: dict[str, dict] = {model: _default_params() for model in CLONES}

#: Crypto trades 24/7: the gold weekend rule is removed for these three only.
for _crypto in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
    PARAMS[_crypto]['weekend_block'] = False


def _canonical(value):
    if isinstance(value, dict):
        return {str(k): _canonical(v) for k, v in value.items()}
    return value


def params_digest(model: str) -> str:
    """A stable hash of a clone's effective geometry, frozen into the preview."""
    payload = json.dumps(_canonical(PARAMS[model]), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def symbol_for(model: str) -> str | None:
    return CLONES.get(model)


def history_ready(symbol: str) -> bool:
    path = base.HISTORY_ROOT / symbol
    return path.is_dir() and any(path.glob('*.hcc'))


def history_digest(model: str, start_ms: int, end_ms: int) -> str | None:
    """A stable hash of the tester M1 rows a clone will replay, including bar spreads.

    Frozen into the preview and re-checked at run: an edited M1 or spread that leaves
    M15 unchanged still changes this digest, so the run refuses instead of silently
    producing a different result."""
    symbol = symbol_for(model)
    engine = base.engine_module()
    if symbol is None or engine is None:
        return None
    start, end = start_ms // 1000, end_ms // 1000
    try:
        rows = engine.load_rows(base.history_dir(symbol), start, end, warmup_start=start - 45 * 86400)
    except FileNotFoundError:
        return None
    digest = hashlib.sha256()
    for t in sorted(rows):
        digest.update(repr(rows[t]).encode())
    return digest.hexdigest()


@dataclass(frozen=True)
class ScraperCloneTariff:
    model: str
    max_microusd: int = 0
    evidence: str = 'Local deterministic replay; no API charges'


class ScraperCloneProvider:
    def __init__(self, model: str):
        self.model = model
        self.tariff = ScraperCloneTariff(model)

    @property
    def available(self):
        symbol = symbol_for(self.model)
        return base.engine_module() is not None and symbol is not None and history_ready(symbol)

    async def ask(self, payload):
        raise RuntimeError('scraper_clone_has_no_per_candidate_answer')

    async def close(self):
        return None


def run_period(model: str, start_ms, end_ms, *, symbol=None, history=None, required_bars=None):
    """Replay one clone; return trace, balance, realized cents by ref, scale factor."""
    engine = base.engine_module()
    if engine is None:
        raise RuntimeError('scraper_clone_engine_unavailable')
    symbol = symbol or symbol_for(model)
    if symbol is None:
        raise JobError('unknown_scraper_clone')
    params = PARAMS[model]
    start, end = start_ms // 1000, end_ms // 1000
    try:
        rows = engine.load_rows(history if history is not None else base.history_dir(symbol), start, end,
                                warmup_start=start - 45 * 86400)
    except FileNotFoundError as exc:
        raise JobError('insufficient_history') from exc
    chart_slots = {}
    for t, o, h, l, c, _, volume in rows.values():
        if start <= t < end and volume:
            old = chart_slots.setdefault(t - t % 900, [o, h, l, c])
            old[1:] = max(old[1], h), min(old[2], l), c
    required_bars = required_bars or {}
    if not chart_slots or not chart_slots.keys() >= required_bars.keys():
        raise JobError('insufficient_history')
    if any(tuple(chart_slots[t]) != ohlc for t, ohlc in required_bars.items()):
        raise JobError('historical_price_mismatch')
    factor = base.scale_factor(rows, symbol, before=start)
    cash = {}
    trace, balance = engine.replay(base.scaled_rows(rows, factor), start=start, end=end, details=True,
                                   offsets=params['offsets'], trailing=params['trailing'],
                                   c_spread=params['c_spread'], d_spread=params['d_spread'],
                                   b_spread=params['b_spread'], c_sell_age=params['c_sell_age'],
                                   a_age=params['a_age'], d_age=params['d_age'],
                                   a_max_pending=params['a_max_pending'], a_occupancy=params['a_occupancy'],
                                   margin_phase=params['margin_phase'], weekend_block=params.get('weekend_block', True),
                                   on_close=cash.__setitem__)
    return trace, balance, cash, factor


async def run(service, run):
    """Replay a historical period for the clone named in the run's manifest."""
    db, ident = service.journal, run['id']
    dataset, manifest, _ = db.preview(run['preview_id'])
    model = manifest.get('model')
    if model not in CLONES:
        raise JobError('model_manifest_mismatch')
    if manifest.get('params_sha256') != params_digest(model):
        raise JobError('scraper_params_changed')   # refuse rather than silently replay edited geometry
    period = dataset.request.period
    sealed_history = manifest.get('history_sha256')
    if sealed_history and sealed_history != history_digest(model, period.start_ms, period.end_ms):
        raise JobError('scraper_history_changed')  # M1 or spreads moved under the sealed preview
    symbol = dataset.request.symbol
    clock = BrokerClock(dataset.timezone, dataset.broker)
    start, end = (base._wall_bound(clock, t) for t in (period.start_ms, period.end_ms))
    required_bars = {round(clock.from_utc(b.start_ms / 1000)): tuple(round(p * 100) for p in (b.open, b.high, b.low, b.close))
                     for b in dataset.bars.get(TIMEFRAME, ()) if period.start_ms <= b.start_ms < period.end_ms}
    try:
        events, balance, cash, factor = await asyncio.to_thread(run_period, model, start, end, symbol=symbol,
                                                                required_bars=required_bars)
    except JobError as exc:
        if str(exc) not in ('insufficient_history', 'historical_price_mismatch'):
            raise
        status = 'stopped' if db.get(ident)['status'] == 'stopping' else 'error'
        db.finish(ident, status, {'segments': {}, 'partial': True, 'error': str(exc)})
        return
    rows = base.event_rows(events, cash, clock, factor=factor)
    db.complete_local_replay(ident, rows, base._report(rows, balance, manifest.get('control_ms'),
                                                       symbol=symbol, factor=factor))
