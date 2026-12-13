"""Offline reader for the English Gold Beaver GOLD.pro M15 2018–2025 HTML export.

Only the supplied file is opened. Run ``python -m research.ea_analysis.beaver_reference
REPORT.htm`` to print the reconciled summary. No terminal or broker timezone is used.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html.parser import HTMLParser
from pathlib import Path
from statistics import median


IDENTITY = {'Expert': 'Gold Beaver', 'Symbol': 'GOLD.pro',
            'Period': 'M15 (2018.01.01 - 2025.12.31)', 'Currency': 'USD'}
METRICS = {'Initial Deposit', 'Total Trades', 'Total Deals', 'Total Net Profit', 'Gross Profit',
           'Gross Loss', 'Profit Factor', 'Equity Drawdown Relative'}
COLUMNS = {
    'Orders': 'Open Time|Order|Symbol|Type|Volume|Price|S / L|T / P|Time|State|Comment'.split('|'),
    'Deals': 'Time|Deal|Symbol|Type|Direction|Volume|Price|Order|Commission|Swap|Profit|Balance|Comment'.split('|'),
}
EPOCH = datetime(1970, 1, 1)
_MINUTE = timedelta(minutes=1)
CENT = FIXED_LOT = Decimal('.01')


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _number(text):
    try:
        value = Decimal(text.replace(' ', ''))  # HTML whitespace (including NBSP) normalized below
    except InvalidOperation as exc:
        raise ValueError(f'invalid report number: {text!r}') from exc
    _check(value.is_finite(), f'non-finite report number: {text!r}')
    return value


def _time(text):
    dt = datetime.strptime(text, '%Y.%m.%d %H:%M:%S')
    _check(2018 <= dt.year <= 2025, f'timestamp outside report Period: {text}')
    return dt


class _Rows(HTMLParser):
    """Stream physical cells (a colspan is one value), including nested text and empty cells."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            _check(self.row is None, 'unclosed report row')
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            _check(self.cell is None, 'unclosed report cell')
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            _check(self.cell is None, 'unclosed report cell')
            self.rows.append(self.row)
            self.row = None


def _rows(path):
    parser = _Rows()
    with Path(path).expanduser().open(encoding='utf-16') as stream:
        for chunk in iter(lambda: stream.read(128 * 1024), ''):
            parser.feed(chunk)
            yield from parser.rows
            parser.rows.clear()
        parser.close()
        yield from parser.rows
    _check(parser.row is None, 'truncated report row')


def _records(path, header):
    section = None
    need_columns = ended = False
    for row in _rows(path):
        if not any(row):
            continue
        if len(row) == 1 and row[0] in COLUMNS:
            _check((section, row[0]) in ((None, 'Orders'), ('Orders', 'Deals')) and not need_columns,
                   'missing or repeated Orders / Deals section')
            section, need_columns = row[0], True
            if section == 'Orders':
                for key, value in IDENTITY.items():
                    _check(header.get(key) == value, f'unexpected {key}: {header.get(key)!r}')
                _check(METRICS <= header.keys(), f'missing report metrics: {METRICS - header.keys()}')
        elif section is None:
            for key, value in zip(row, row[1:]):
                name = key.removesuffix(':')
                if key.endswith(':') and (name in IDENTITY or name in METRICS):
                    _check(name not in header, f'repeated report field: {name}')
                    header[name] = value
        elif need_columns:
            _check(row == COLUMNS[section], f'unexpected {section} columns: {row}')
            need_columns = False
        elif section == 'Deals' and len(row) == 6 and row[0] == row[-1] == '':
            _check(not ended, 'repeated Deals footer')
            ended = True
            yield 'Totals', row[1:-1]
        else:
            _check(not ended and len(row) == len(COLUMNS[section]), f'malformed {section} row: {row}')
            yield section, row
    _check(ended, 'missing Deals totals (incomplete report)')


@dataclass
class _Order:
    kind: str
    state: str
    volume_filled: Decimal
    sl: Decimal
    tp: Decimal


def _order(row, orders, placements):
    placed, ticket, symbol, kind, volume, price, sl, tp, done, state, _ = row
    _check(symbol == IDENTITY['Symbol'], f'unexpected order Symbol: {symbol}')
    _check(ticket.isdigit() and ticket not in orders, f'invalid or duplicate order {ticket}')
    side, _, style = kind.partition(' ')
    _check(side in ('buy', 'sell') and style in ('', 'stop', 'limit', 'stop limit'), f'unknown order type: {kind}')
    requested, filled = map(_number, volume.split('/'))
    _check(requested > 0 and ((state == 'filled' and filled == requested) or
                             (state == 'canceled' and filled == 0)), f'unsupported order state/volume: {ticket}')
    _check(_time(placed) <= _time(done), f'inverted order timestamps: {ticket}')
    orders[ticket] = _Order(kind, state, filled, _number(sl or '0'), _number(tp or '0'))
    if style == 'stop':
        placements[placed][side].append(_number(price))


def _median(values):
    return float(median(values)) if values else None


def _stop_stats(groups):
    """Group by exact broker second, then side. A group of 3 gives one disjoint pair."""
    sizes = Counter(len(prices) for sides in groups.values() for prices in sides.values())
    gaps = [abs(prices[0] - prices[1]) for sides in groups.values() for prices in sides.values() if len(prices) == 2]
    return {'orders': sum(size * n for size, n in sizes.items()), 'seconds': len(groups),
            'opposite_side_seconds': sum(len(sides) == 2 for sides in groups.values()),
            'same_side_exactly_two_groups': sizes[2],
            'same_side_nonoverlapping_pairs': sum((size // 2) * n for size, n in sizes.items()),
            'same_side_group_sizes': {str(size): n for size, n in sorted(sizes.items())},
            'exact_two_price_gap_median': _median(gaps), 'exact_two_price_gap_one': gaps.count(1)}


@dataclass
class _Year:
    sides: Counter = field(default_factory=Counter)
    lots: list = field(default_factory=list)
    exits: list = field(default_factory=list)
    fixed: list = field(default_factory=list)


def _bounds(values):
    return (sum(v for v in values if v > 0), sum(v for v in values if v < 0))


def _ratio(gain, loss):
    return float(gain / -loss) if loss else None


def _annual(y):
    return {'entries': len(y.lots), 'buys': y.sides['buy'], 'sells': y.sides['sell'],
            'entry_lot_min': float(min(y.lots)) if y.lots else None, 'entry_lot_median': _median(y.lots),
            'entry_lot_max': float(max(y.lots)) if y.lots else None, 'exits': len(y.exits),
            'net_usd': float(sum(y.exits)), 'net_fixed_lot_usd': float(sum(y.fixed)),
            'pf_fixed_lot': _ratio(*_bounds(y.fixed))}


def _periods(years):
    windows = {}
    for start, end in [('2018', '2021'), ('2022', '2025'), ('2018', '2025')]:
        closed = [y for year, y in years.items() if start <= year <= end]
        native = [net for y in closed for net in y.exits]
        fixed = [net for y in closed for net in y.fixed]
        windows[f'{start}-{end}'] = {'trades': len(native), 'pf_native': _ratio(*_bounds(native)),
                                     'pf_fixed_lot': _ratio(*_bounds(fixed))}
    return windows


def load_reference(path: str | Path) -> tuple[dict, Counter[tuple[int, int]]]:
    """Return JSON-safe metrics and counts keyed by (broker wall-clock epoch minute, ±1).

    Buy = +1. Subtract the *naive* epoch from Deals.Time; do not convert local time
    or infer a UTC offset. Annual entries/exits use their own deal timestamps;
    periods use exit year, unrounded PF and None for windows with no gross loss.
    Reject a foreign report, unsupported cash flows, or a non-reconciling ledger.
    """
    header, orders = {}, {}
    placements, fills = (defaultdict(lambda: defaultdict(list)) for _ in range(2))
    entries, types, reasons, matched = Counter(), Counter(), Counter(), Counter()
    protections = defaultdict(lambda: ([], []))
    years = defaultdict(_Year)
    seen_deals = set()
    deposit = None
    balance = commission = swap = profit = Decimal(0)
    profitable_sl = 0

    for section, row in _records(path, header):
        if section == 'Orders':
            _order(row, orders, placements)
            continue
        if section == 'Totals':
            _check(tuple(map(_number, row)) == (commission, swap, profit, balance), 'Deals footer totals mismatch')
            continue
        time, deal, symbol, side, direction, volume, price, ticket, comm, carry, raw, bal, comment = row
        dt = _time(time)
        _check(deal.isdigit() and deal not in seen_deals, f'invalid or duplicate deal {deal}')
        seen_deals.add(deal)
        comm, carry, raw = map(_number, (comm, carry, raw))
        net = comm + carry + raw
        if side == 'balance':
            _check(len(seen_deals) == 1 and not (direction or symbol or comm or carry) and
                   raw == _number(header['Initial Deposit']) and raw > 0, 'unexpected deposit or balance operation')
            deposit = raw
            balance = raw
        else:
            _check(deposit is not None, 'missing initial deposit')
            order = orders.get(ticket)
            _check(symbol == IDENTITY['Symbol'] and order and order.state == 'filled' and
                   side == order.kind.split()[0], f'deal {deal}: unmatched/inconsistent order {ticket}')
            lot, px = _number(volume), _number(price)
            _check(lot > 0 and px > 0, f'nonpositive volume or price: deal {deal}')
            matched[ticket] += lot
            year = years[str(dt.year)]
            if direction == 'in':
                _check(comm == carry == raw == 0, f'nonzero entry commission, swap or profit: deal {deal}')
                sign = 1 if side == 'buy' else -1
                minute = (dt - EPOCH) // _MINUTE
                entries[minute, sign] += 1
                types[order.kind] += 1
                year.sides[side] += 1
                year.lots.append(lot)
                sl, tp = protections[order.kind]
                if order.sl:
                    sl.append((px - order.sl) * sign)
                if order.tp:
                    tp.append((order.tp - px) * sign)
                if order.kind.endswith(' stop'):
                    fills[time][side].append(px)
            elif direction == 'out':
                year.exits.append(net)
                year.fixed.append(net * FIXED_LOT / lot)
                reason = comment.partition(' ')[0].lower()
                reason = reason if reason in ('sl', 'tp') else ('other' if comment else 'unlabeled')
                reasons[reason] += 1
                profitable_sl += int(reason == 'sl' and net > 0)
            else:
                raise ValueError(f'unsupported deal direction: {direction!r}')
            commission += comm
            swap += carry
            profit += raw
            balance += net
        _check(balance == _number(bal), f'Deals balance mismatch at deal {deal}')

    _check(deposit is not None, 'missing initial deposit')
    for ticket, order in orders.items():
        _check(matched[ticket] == order.volume_filled, f'unreconciled filled volume on order {ticket}')
    exits = [v for y in years.values() for v in y.exits]
    fixed = [v for y in years.values() for v in y.fixed]
    trades = int(header['Total Trades'])
    _check(trades == len(exits) == sum(entries.values()), 'Total Trades mismatch against entry/exit deals')
    _check(len(seen_deals) - 1 == int(header['Total Deals']), 'Total Deals mismatch (excluding deposit)')
    gain, loss = _bounds(exits)
    for key, observed in [('Gross Profit', gain), ('Gross Loss', loss), ('Total Net Profit', balance - deposit)]:
        _check(observed == _number(header[key]), f'{key} mismatch: {observed} vs {header[key]}')
    pf = _number(header['Profit Factor'])
    _check(loss < 0 and (gain / -loss).quantize(CENT, rounding=ROUND_HALF_UP) == pf, 'Profit Factor mismatch')
    dd, sep, _ = header['Equity Drawdown Relative'].partition('%')
    _check(sep and 0 <= _number(dd) <= 100, 'invalid Equity Drawdown Relative')
    fg, fl = _bounds(fixed)
    order_states = Counter(o.state for o in orders.values())
    summary = {
        'expert': header['Expert'], 'symbol': header['Symbol'], 'period': header['Period'],
        'initial_deposit_usd': float(deposit), 'native_trades': trades, 'native_deals': len(seen_deals) - 1,
        'native_net_usd': float(balance - deposit), 'native_pf': float(pf), 'pf_from_deals': _ratio(gain, loss),
        'native_equity_dd_relative_pct': float(_number(dd)), 'final_balance_usd': float(balance),
        'exit_profit_usd': float(profit), 'exit_commission_usd': float(commission), 'exit_swap_usd': float(swap),
        'entry_commission_usd': 0.0, 'entry_swap_usd': 0.0, 'fixed_lot': float(FIXED_LOT),
        'native_pf_fixed_lot': _ratio(fg, fl), 'native_net_fixed_lot_usd': float(fg + fl),
        'gross_profit_fixed_lot_usd': float(fg), 'gross_loss_fixed_lot_usd': float(fl),
        'fixed_lot_method': 'Each observed exit (profit + swap + commission) times 0.01 / exit lots; '
                            'each entry cash component verified zero. Linear normalization of rounded cash flows, '
                            'not a rerun with different margin, fills, sizing or equity drawdown.',
        'orders': len(orders), 'order_states': dict(order_states), 'entry_order_types': dict(types),
        'distinct_entry_minute_sides': len(entries), 'stop_placements': _stop_stats(placements),
        'stop_entry_fills': _stop_stats(fills), 'exit_reasons': dict(reasons), 'profitable_sl_exits': profitable_sl,
        'entry_protections': {k: {'sl_count': len(sl), 'sl_distance_median': _median(sl),
                                  'tp_count': len(tp), 'tp_distance_median': _median(tp)}
                              for k, (sl, tp) in protections.items()},
        'protection_method': 'Entry order S/L and T/P relative to actual entry deal price, signed in '
                             'protective/target direction, in GOLD.pro price units. Exit reasons from comments; '
                             'no position ID or history of stop revisions is available.',
        'by_year': {year: _annual(y) for year, y in sorted(years.items())},
        'periods': _periods(years),
    }
    return summary, entries


if __name__ == '__main__':
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    print(json.dumps(load_reference(parser.parse_args().path)[0], indent=2, allow_nan=False))
