"""Local Scraper clones: one editable Scraper Gold clone per validated symbol.

Each clone has its own ``PARAMS`` entry (offsets, trailing, spread gates, ages)
so it can be tuned independently without touching Scraper Gold or the others.
Prices are scaled to gold's reference volatility so the gold-calibrated
distances stay proportional to the symbol's noise.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import math

from ..broker.mt5_clock import BrokerClock
from . import scraper_gold as base
from .history import DAY, HOUR, MINUTE, _clock_ranges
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
WARMUP_DAYS = 45
#: Tick mode is bounded: a day costs ~144 verified bridge windows.
TICK_MAX_DAYS = 2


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
        'weekend_block': True, 'swap_long': -6.93, 'swap_short': 0.93, 'swap_weekday': (1, 1, 3, 1, 1, 0, 0),
        'vol_min': None,
    }


#: model id -> its own tunable geometry (defaults mirror Scraper Gold).
PARAMS: dict[str, dict] = {model: _default_params() for model in CLONES}

#: Crypto trades 24/7: the gold weekend rule is removed for these three only.
for _crypto in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
    PARAMS[_crypto]['weekend_block'] = False

#: Per-instrument financing (broker swap rates, 2026-12-14): crypto pays much more
#: than gold, the indices none. Applied through the engine's annual-interest model.
for _model, (_long, _short) in {'scraper-eth': (-33.93, -26.07), 'scraper-btc': (-33.93, -26.07),
                                'scraper-sol': (-33.93, -26.07), 'scraper-us100': (0.0, 0.0),
                                'scraper-us500': (0.0, 0.0)}.items():
    PARAMS[_model]['swap_long'], PARAMS[_model]['swap_short'] = _long, _short

#: Crypto is charged financing every day (no free weekend, no triple Wednesday).
for _crypto in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
    PARAMS[_crypto]['swap_weekday'] = (1, 1, 1, 1, 1, 1, 1)

#: A 60-minute realized-volatility floor was tested on 440 tick days and REJECTED:
#: it looked strong when conditioning on the volatility at the *fill*, but a real
#: strategy can only condition at the decision slot, and there it makes both halves
#: worse (train +118 -> +30, test -2.5 -> -10.6). The engine keeps the capability;
#: no clone enables it. See docs/scraper-eth-research-report.md.
PARAMS['scraper-eth']['vol_min'] = None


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
        return base.engine_module() is not None and symbol_for(self.model) is not None

    async def ask(self, payload):
        raise RuntimeError('scraper_clone_has_no_per_candidate_answer')

    async def close(self):
        return None


def run_period(model: str, start_ms, end_ms, *, symbol=None, history=None, required_bars=None, rows=None,
               ticks=None, session_time=None):
    """Replay one clone; return trace, balance, realized cents by ref, scale factor.

    App runs pass sealed UTC rows. Direct research callers may use tester wall-time files."""
    engine = base.engine_module()
    if engine is None:
        raise RuntimeError('scraper_clone_engine_unavailable')
    symbol = symbol or symbol_for(model)
    if symbol is None:
        raise JobError('unknown_scraper_clone')
    params = PARAMS[model]
    start, end = start_ms // 1000, end_ms // 1000
    if rows is None:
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
    # Imported ticks carry float prices; the engine works in scaled cents.
    observed = ([(t, round(b * 100 * factor), round(a * 100 * factor)) for t, b, a in ticks] if ticks else None)
    trace, balance = engine.replay(base.scaled_rows(rows, factor), start=start, end=end, details=True,
                                   observed_ticks=observed,
                                   offsets=params['offsets'], trailing=params['trailing'],
                                   c_spread=params['c_spread'], d_spread=params['d_spread'],
                                   b_spread=params['b_spread'], c_sell_age=params['c_sell_age'],
                                   a_age=params['a_age'], d_age=params['d_age'],
                                   a_max_pending=params['a_max_pending'], a_occupancy=params['a_occupancy'],
                                   margin_phase=params['margin_phase'], weekend_block=params.get('weekend_block', True),
                                   swap_long=params.get('swap_long', -6.93),
                                   swap_short=params.get('swap_short', 0.93),
                                   swap_weekday=params.get('swap_weekday', (1, 1, 3, 1, 1, 0, 0)),
                                   vol_min=params.get('vol_min'),
                                   on_close=cash.__setitem__, session_time=session_time)
    return trace, balance, cash, factor


def validate_m1(dataset):
    """Cross-check quoted minutes against independent broker candle counts."""
    start, end = dataset.request.period.start_ms, dataset.request.period.end_ms
    requested = start - WARMUP_DAYS * DAY
    m1 = tuple(b for b in dataset.bars.get('1', ()) if requested <= b.start_ms and b.end_ms <= end)
    if not m1 or not any(b.start_ms >= start and b.tick_volume for b in m1):
        raise JobError('insufficient_scraper_m1')
    if any(b.spread_points is None for b in m1):
        raise JobError('missing_scraper_spread')
    clock = BrokerClock(dataset.timezone, dataset.broker)
    exclusions = [(a, b) for a, b, reliable in _clock_ranges(clock, requested, end) if not reliable]
    if any(start <= cut <= end for cut in dataset.clock_breaks) or any(b > start for a, b in exclusions):
        raise JobError('scraper_clock_gap')
    first, last = m1[0].start_ms, m1[-1].end_ms
    # Allow for scheduled weekends/holidays at the leading boundary. Use coarse
    # candles below to validate activity throughout the actual imported window.
    if first >= start or first > requested + 3 * DAY:
        raise JobError('insufficient_scraper_warmup')

    def comparable(at, step):
        # A coarse candle can be rejected when only its closing boundary is
        # ambiguous, although all constituent M1 open times were imported.
        return (not any(at <= cut <= at + step for cut in dataset.clock_breaks)
                and not any(at < b and a <= at + step for a, b in exclusions))

    for tf, step in (('15', 15 * MINUTE), ('60', HOUR)):
        coarse = {b.start_ms: b.tick_volume for b in dataset.bars.get(tf, ())
                  if requested <= b.start_ms and b.end_ms <= end and b.tick_volume
                  and comparable(b.start_ms, step)}
        if not coarse:
            if tf == '15':
                raise JobError('insufficient_scraper_m1')
            continue
        volume = {}
        for b in m1:
            key = b.start_ms // step * step
            if b.tick_volume and comparable(key, step):
                volume[key] = volume.get(key, 0) + b.tick_volume
        if volume != coarse:
            raise JobError('scraper_m1_coverage_mismatch')
    return {'from_ms': first, 'to_ms': last, 'minutes': len(m1),
            'requested_warmup_ms': requested, 'clock_breaks': dataset.clock_breaks,
            'excluded_clock_ranges': exclusions}, m1


def instrument_cash(events, factor, terms, *, commission_bp=None, session_time=lambda t: t, rows=None):
    """Revalue simulated closed fills; never use this estimate to claim native fills."""
    currency = terms.get('currency_profit')
    names = ('trade_contract_size', 'volume_min', 'volume_max', 'volume_step', 'trade_tick_size')
    if (not currency or terms.get('trade_calc_mode') not in (0, 2, 3, 4, 5)
            or any(type(terms.get(k)) not in (float, int) or not math.isfinite(terms[k]) or terms[k] <= 0
                   for k in names)):
        return {'basis': 'unavailable', 'reason': 'missing_or_unsupported_contract_terms'}
    contract, minimum, maximum, lot_step, tick = (Decimal(str(terms[k])) for k in names)
    factor = Decimal(str(factor))
    commission_known = (type(commission_bp) in (float, int) and math.isfinite(commission_bp) and commission_bp >= 0)
    cash, commission, financing = Decimal(0), Decimal(0), Decimal(0)
    multipliers = [terms.get('swap_' + day) for day in
                   ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')]
    rollover_quotes = {}
    if rows and terms.get('swap_mode') == 5:
        for at, (_, _, _, _, close, spread, _) in rows.items():
            local = session_time(at)
            # Only use a close in the final minute of the broker day. No stale
            # mark is invented when a priced rollover falls inside a data gap.
            if local % 86400 == 86340:
                rollover_quotes[local // 86400] = close, close + spread
    places, fills = {}, {}
    valued = rejected = 0
    funding_known = True

    def price(cents):
        raw = Decimal(str(cents)) / 100 / factor
        return (raw / tick).quantize(Decimal(1), rounding=ROUND_HALF_UP) * tick

    for when, kind, ref, raw, size, *extra in events:
        if kind == 'place_stop':
            lots = Decimal(str(size)) * factor / (10 * contract)
            lots = round(lots / lot_step) * lot_step
            places[ref] = (1 if extra[1] == 'buy' else -1, lots)
        elif kind == 'deal_in':
            fills[ref] = (when, price(raw))
        elif kind == 'deal_out':
            opened, entry = fills.pop(ref)
            sign, lots = places[ref]
            if not minimum <= lots <= maximum:
                rejected += 1
                continue
            exit_price = price(raw)
            cash += sign * (exit_price - entry) * contract * lots
            valued += 1
            if commission_known:
                commission += (entry + exit_price) * contract * lots * Decimal(str(commission_bp)) / 20_000
            for day in range(session_time(opened) // 86400, session_time(when) // 86400):
                if terms.get('swap_mode') == 0:
                    break
                multiplier = multipliers[(day + 3) % 7]
                rate = terms.get('swap_long' if sign == 1 else 'swap_short')
                if terms.get('swap_mode') != 5 or type(multiplier) not in (float, int):
                    funding_known = False
                elif multiplier != 0:
                    quote = rollover_quotes.get(day)
                    if quote is None or type(rate) not in (float, int):
                        funding_known = False
                    else:
                        mark = Decimal(str(quote[0 if sign == 1 else 1])) / 100
                        financing += mark * contract * lots * Decimal(str(multiplier)) * Decimal(str(rate)) / 36_000
    net = cash - commission + financing if commission_known and funding_known and not rejected else None
    amount = lambda value: float(round(value, 2)) if value is not None else None
    return {'basis': 'synthetic_fills_current_contract', 'currency': currency, 'valued': valued,
            'volume_outside_limits': rejected, 'gross': amount(cash),
            'commission': amount(commission) if commission_known else None,
            'financing': amount(financing) if funding_known else None, 'net': amount(net),
            'account_net': amount(net) if currency == terms.get('account_currency') else None}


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
    symbol = dataset.request.symbol
    clock = BrokerClock(dataset.timezone, dataset.broker)
    start, end = period.start_ms, period.end_ms
    imported_ticks = tuple(dataset.ticks) if dataset.ticks else None
    required_bars = {b.start_ms // 1000: tuple(round(p * 100) for p in (b.open, b.high, b.low, b.close))
                     for b in dataset.bars.get(TIMEFRAME, ()) if period.start_ms <= b.start_ms < period.end_ms}
    try:
        if manifest.get('history_source') != 'broker_m1':
            raise JobError('scraper_preview_requires_refresh')
        if dataset.sealed().digest != dataset.digest:
            raise JobError('scraper_history_changed')
        _, candles = validate_m1(dataset)
        m1_rows = {t: (t, round(b.open * 100), round(b.high * 100), round(b.low * 100), round(b.close * 100),
                       round(b.spread_points * dataset.point * 100), b.tick_volume)
                   for b in candles for t in (b.start_ms // 1000,)}
        events, balance, cash, factor = await asyncio.to_thread(run_period, model, start, end, symbol=symbol,
                                                                required_bars=required_bars, rows=m1_rows,
                                                                ticks=imported_ticks, session_time=clock.session_second)
    except JobError as exc:
        status = 'stopped' if db.get(ident)['status'] == 'stopping' else 'error'
        db.finish(ident, status, {'segments': {}, 'partial': True, 'error': str(exc)})
        return
    rows = base.event_rows(events, cash, BrokerClock(), factor=factor)
    report = base._report(rows, balance, manifest.get('control_ms'), symbol=symbol, factor=factor)
    report.update(execution_basis='ticks' if imported_ticks else 'synthetic_m1', pnl_basis='gold_equivalent')
    report['instrument_cash'] = instrument_cash(events, factor, dataset.instrument,
        commission_bp=manifest.get('instrument_commission_bp'), session_time=clock.session_second, rows=m1_rows)
    db.complete_local_replay(ident, rows, report)
