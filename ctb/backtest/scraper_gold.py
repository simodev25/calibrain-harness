"""Local Scraper Gold replay exposed as a Backtest model.

The engine is a deterministic research replay, not a Jev/Laya forecast provider:
it consumes the dedicated tester's M1 history and yields an ordered event trace
plus a final balance. Its sealed coverage is 11 of 12 native references
(`research/ea_analysis/scraper_gold/E169_B_CONFIRMATION.md`), so the UI presents
it as a research replay, never as proven parity.
"""
from __future__ import annotations

import asyncio
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..broker.mt5_clock import BrokerClock
from .journal import JobError
from .report import performance

SCRAPER_GOLD = 'scraper-gold'
SYMBOL, TIMEFRAME = 'GOLD.pro', '15'
#: Symbols offered to the Backtest. GOLD.pro is exact; the others are scaled to gold's
#: reference volatility. ETH/BTC/SOL/indices were positive on three distinct windows
#: (screening + reserved), so they are exposed; SILVER/OILWTI are kept for exploration.
SYMBOLS = ('GOLD.pro', 'SILVER.pro', 'OILWTI.pro', 'ETHUSD', 'BTCUSD', 'SOLUSD', 'US100.pro', 'US500.pro')
HISTORY_ROOT = (Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5'
                / 'drive_c/MT5-sg/bases/OANDATMS-MT5/history')
HISTORY = HISTORY_ROOT / SYMBOL
#: Gold's median M15 high-low range (cents), the volatility the engine's distances were derived at.
GOLD_REF_RANGE_CENTS = 839


def history_dir(symbol=SYMBOL):
    return HISTORY_ROOT / symbol


def _median_m15_range(rows):
    slots = {}
    for t, (_, o, h, l, c, _sp, v) in rows.items():
        if not v:
            continue
        s = slots.setdefault(t - t % 900, [o, h, l, c])
        s[1], s[2], s[3] = max(s[1], h), min(s[2], l), c
    ranges = sorted(s[1] - s[2] for s in slots.values() if s[3] > 0)
    if not ranges:
        raise JobError('insufficient_history')
    return ranges[len(ranges) // 2]


def scale_factor(rows, symbol, *, before=None):
    """1.0 for gold (exact); for another symbol, the factor that brings its median M15
    range to gold's reference. ``before`` restricts the reference to the warm-up only,
    so the factor is point-in-time and does not depend on the tested period's length."""
    if symbol == SYMBOL:
        return 1.0
    reference = rows if before is None else {t: r for t, r in rows.items() if t < before}
    return GOLD_REF_RANGE_CENTS / _median_m15_range(reference)


def scaled_rows(rows, factor):
    """Scale every price field (open/high/low/close/spread) so the gold distances stay proportional."""
    if factor == 1.0:
        return rows
    return {t: (t, o*factor, h*factor, l*factor, c*factor, sp*factor, v)
            for t, (t, o, h, l, c, sp, v) in rows.items()}


@dataclass(frozen=True)
class ScraperGoldTariff:
    model: str = SCRAPER_GOLD
    max_microusd: int = 0
    evidence: str = 'Local deterministic replay; no API charges'


def engine_module():
    """Import the research engine, from the package or from CTB_HOME.

    The deploy bundle ships ``ctb``/``scripts``/``web-next`` only, so the engine
    (a research artifact) is resolved from ``CTB_HOME`` when it is not on the
    import path. The engine is stdlib-only, so no extra dependency is pulled in.
    """
    try:
        from research.ea_analysis.scraper_gold import engine
        return engine
    except ImportError:
        pass
    home = os.environ.get('CTB_HOME')
    if home and home not in sys.path:
        sys.path.insert(0, home)
    try:
        from research.ea_analysis.scraper_gold import engine
    except ImportError:
        return None
    return engine


def history_ready(path=HISTORY):
    return path.is_dir() and any(path.glob('*.hcc'))


class ScraperGoldProvider:
    """Local engine handle. It has no per-candidate answer, so the worker runs
    the whole period instead of calling ``ask`` once per decision instant."""

    tariff = ScraperGoldTariff()

    @property
    def available(self):
        return engine_module() is not None and history_ready()

    async def ask(self, payload):
        raise RuntimeError('scraper_gold_has_no_per_candidate_answer')

    async def close(self):
        return None


def run_period(start_ms, end_ms, *, symbol=SYMBOL, history=None, required_bars=None):
    """Replay tester wall-clock bounds; return trace, balance, realized cents by ref, scale factor."""
    engine = engine_module()
    if engine is None:
        raise RuntimeError('scraper_gold_engine_unavailable')
    start, end = start_ms // 1000, end_ms // 1000
    try:
        rows = engine.load_rows(history if history is not None else history_dir(symbol), start, end,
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
    factor = scale_factor(rows, symbol)
    cash = {}
    trace, balance = engine.replay(scaled_rows(rows, factor), start=start, end=end, details=True,
                                   on_close=cash.__setitem__)
    return trace, balance, cash, factor


def event_rows(events, net_by_ref, clock, *, factor=1.0):
    """One replay step per fill, stop update or booked exit, in engine order.

    ``factor`` unscales the engine's prices back to the symbol (1.0 for gold)."""
    levels, live, exit_reason = {}, {}, {}
    rows = []
    px = lambda cents: cents / 100 / factor
    for e in events:
        stamp, kind, ref = e[:3]
        if kind == 'place_stop':
            levels[ref] = ('long' if e[6] == 'buy' else 'short', e[7], e[8])
        elif kind in ('sl_trigger', 'tp_trigger', 'market_close'):
            exit_reason[ref] = kind
        if kind not in ('deal_in', 'modify', 'deal_out'):
            continue
        at = round(clock.to_utc(stamp) * 1000)
        price, size = e[3:5]
        row = {'at_ms': at, 'model_status': 'ok'}
        if kind == 'deal_in':
            side, sl, tp = levels[ref]
            live[ref] = (at, price)
            event = {'kind': 'entry', 'action': side, 'price': px(price), 'sl': px(sl), 'tp': px(tp)}
            row.update(action='entry', reason=f'{side} #{ref} · SL {px(sl):.2f} · TP {px(tp):.2f}',
                       outcomes={'original': {'status': 'filled', 'entry': {'price': px(price), 'at_ms': at}}})
        elif kind == 'modify':
            event = {'kind': 'stop_update', 'sl': px(price)}
            row.update(action='stop_update', reason=f'SL #{ref} → {px(price):.2f}')
        else:
            side, sl, _ = levels[ref]
            opened, entry = live.pop(ref)
            net = net_by_ref[ref]
            risk = abs(entry - sl) * size
            net_r = net * 10 / risk if risk else None
            reason = exit_reason.pop(ref)
            event = {'kind': 'exit', 'price': px(price), 'pnl_cents': net, 'net_r': net_r, 'reason': reason}
            trade = {'status': 'closed' if net_r is not None else 'unavailable', 'exit_ms': at,
                     'price': px(price), 'reason': reason, 'pnl_cents': net, 'net_r': net_r, 'side': side,
                     'entry': {'status': 'filled', 'price': px(entry), 'at_ms': opened}}
            row.update(action='exit', reason=f'{reason} #{ref}', outcomes={'original': trade})
        row['replay_event'] = {**event, 'position_id': ref}
        rows.append(row)
    return rows


def _wall_bound(clock, at_ms):
    # A UTC bound is unambiguous as an instant even when its wall-clock label
    # is repeated. The history is sliced by that label but individual events
    # still go through the strict to_utc conversion, never guessing a fold.
    local = datetime.fromtimestamp(at_ms / 1000, clock.zone)
    return round(local.replace(tzinfo=timezone.utc).timestamp() * 1000)


def _report(rows, balance, control, *, symbol=SYMBOL, factor=1.0):
    groups = {'all': rows} if control is None else {
        'tuning': [r for r in rows if r['at_ms'] < control],
        'control': [r for r in rows if r['at_ms'] >= control],
    }
    segments = {}
    for key, group in groups.items():
        closes = [r['outcomes']['original'] for r in group if r['action'] == 'exit']
        # A trade that crosses the tuning/control split (opened before, closed at/after
        # control) straddles it: signal it rather than silently scoring it as control.
        straddling = [r for r in group if control is not None and r['action'] == 'exit'
                      and r['at_ms'] >= control
                      and (r['outcomes']['original'].get('entry') or {}).get('at_ms', control) < control]
        segments[key] = {'forecast': {'windows': 0, 'skill': None, 'interval': [None, None], 'verdict': 'insufficient'},
                         'processed': len(group), 'total': len(group), 'straddling': len(straddling),
                         'scenarios': {'original': performance(closes)}}
    return {'segments': segments, 'partial': False, 'processed': len(rows), 'total': len(rows),
            'model_errors': 0, 'skipped_context': 0, 'balance_cents': balance,
            'symbol': symbol, 'scale_factor': factor, 'approximation': symbol != SYMBOL}


async def run(service, run):
    """Replay a historical period and archive its actual position events."""
    db, ident = service.journal, run['id']
    dataset, manifest, _ = db.preview(run['preview_id'])
    if manifest.get('model') != SCRAPER_GOLD:
        raise JobError('model_manifest_mismatch')
    period = dataset.request.period
    symbol = dataset.request.symbol
    clock = BrokerClock(dataset.timezone, dataset.broker)
    start, end = (_wall_bound(clock, t) for t in (period.start_ms, period.end_ms))
    required_bars = {round(clock.from_utc(b.start_ms / 1000)): tuple(round(p * 100) for p in (b.open, b.high, b.low, b.close))
                     for b in dataset.bars.get(TIMEFRAME, ()) if period.start_ms <= b.start_ms < period.end_ms}
    try:
        events, balance, cash, factor = await asyncio.to_thread(run_period, start, end, symbol=symbol, required_bars=required_bars)
    except JobError as exc:
        if str(exc) not in ('insufficient_history', 'historical_price_mismatch'):
            raise
        status = 'stopped' if db.get(ident)['status'] == 'stopping' else 'error'
        db.finish(ident, status, {'segments': {}, 'partial': True, 'error': str(exc)})
        return
    rows = event_rows(events, cash, clock, factor=factor)
    db.complete_local_replay(ident, rows, _report(rows, balance, manifest.get('control_ms'), symbol=symbol, factor=factor))
