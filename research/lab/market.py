"""Frozen G01 calendar, quote boundaries and simulation accounting."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import math

SYMBOLS = ('EURUSD.pro', 'EURJPY.pro', 'USDJPY.pro')
SERVER = 'OANDATMS-MT5'
ZONE = 'Europe/Warsaw'
CAPITAL = 100_000
START, END = '2024-01-01', '2025-12-31'
MINUTE = 60_000


def opportunity_days():
    start, end = date.fromisoformat(START), date.fromisoformat(END)
    holidays = {'2024-03-29', '2025-04-18'}
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    return [d.isoformat() for d in days if d.weekday() < 5 and (d.month, d.day) not in
            {(1, 1), (12, 25)} and d.isoformat() not in holidays]


def at(day, hour):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc, hour=hour).timestamp()) * 1000


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def valid_quote(q):
    return (isinstance(q, (tuple, list)) and len(q) == 3 and type(q[0]) is int and
            positive(q[1]) and positive(q[2]) and q[1] <= q[2])


def boundary(ticks, target_ms, *, before=False):
    """Nearest strict pre-decision quote or first at/after request, with bounded age."""
    low, high = (target_ms - 5000, target_ms - 1) if before else (target_ms, target_ms + 10000)
    eligible = [q for q in ticks if low <= q[0] <= high]
    if not eligible:
        return None
    stamp = (max if before else min)(q[0] for q in eligible)
    selected = [q for q in eligible if q[0] == stamp]
    if not all(valid_quote(q) and q == selected[0] for q in selected):
        return None
    return selected[0]


def valid_bar(b):
    return (isinstance(b, (list, tuple)) and len(b) == 5 and type(b[0]) is int and
            all(positive(x) for x in b[1:]) and b[3] <= min(b[1], b[4]) <= max(b[1], b[4]) <= b[2])


def path_features(bars, h1, start_ms):
    if not valid_bar(h1) or len(bars) != 16 or any(
            not valid_bar(b) or b[0] != start_ms + i * 15 * MINUTE for i, b in enumerate(bars)):
        return None
    tail = bars[-4:]
    expected = [tail[0][0], tail[0][1], max(b[2] for b in tail), min(b[3] for b in tail), tail[-1][4]]
    if list(h1) != expected:
        return None
    return (bars[0][1], *(b[4] for b in bars))


def position_units(spec, leverage):
    if ((spec.get('currency_base'), spec.get('currency_profit')) != ('EUR', 'USD') or
            spec.get('trade_calc_mode') != 0 or spec.get('chart_mode') not in (0, 1) or spec.get('trade_mode') != 4 or
            not positive(spec.get('trade_contract_size')) or spec.get('margin_initial') != 0 or not positive(leverage)):
        raise ValueError('Unsupported FX symbol specification or demo margin')
    lot = Decimal('0.10')
    lo, hi, step = (spec.get(f'volume_{f}') for f in ('min', 'max', 'step'))
    if not all(map(positive, (lo, hi, step))) or not Decimal(str(lo)) <= lot <= Decimal(str(hi)) or (
            (lot - Decimal(str(lo))) % Decimal(str(step))):
        raise ValueError('Unsupported broker volume grid')
    return float(lot * Decimal(str(spec['trade_contract_size']))), min(30, leverage)


def settle(side, entry, exit_quote, units, leverage, *, slip_bp, fee_bp, spread_multiplier=1):
    if side is None:
        return None, None, 'missing_signal'
    if side == 0:
        return 0., 0., 'flat'
    if not valid_quote(entry):
        return None, None, 'entry_unknown'

    def taker(q, sign):
        mid = (q[1] + q[2]) / 2
        half = (q[2] - q[1]) * spread_multiplier / 2
        return (mid + sign * half) * (1 + sign * slip_bp / 10000)

    entry_notional = units * taker(entry, side)
    if entry_notional / leverage > CAPITAL:
        return None, None, 'margin_refused'
    if not valid_quote(exit_quote) or exit_quote[0] <= entry[0]:
        return None, entry_notional, 'exit_unknown'
    exit_notional = units * taker(exit_quote, -side)
    commission = (entry_notional + exit_notional) / 2 * fee_bp / 10000
    return side * (exit_notional - entry_notional) - commission, entry_notional, 'closed'
