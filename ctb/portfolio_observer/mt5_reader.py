"""Read an already selected demo account; no trade methods are exposed here."""
from datetime import datetime, timezone
import math

from ..broker.mt5_clock import BrokerClock, ClockConversionError
from .ledger import Contract, MAX_FX_AGE_MS, Quote, Registry, Snapshot, owner, positive


def _account(sdk, registry):
    term, account = sdk.terminal_info(), sdk.account_info()
    if not term or not term.connected or not account:
        raise RuntimeError('MT5 connection unavailable')
    if (account.login, account.server, account.trade_mode) != (
            registry.login, registry.server, sdk.ACCOUNT_TRADE_MODE_DEMO):
        raise PermissionError('expected OANDA demo account not confirmed')
    return account


def _bound(clock, ms):
    return datetime.fromtimestamp(clock.from_utc(ms/1000), timezone.utc)


def _rows(values, clock, label):
    if values is None:
        raise RuntimeError(f'MT5 {label} unavailable')
    return tuple(clock.normalize_row(x._asdict() if hasattr(x, '_asdict') else vars(x)) for x in values)


def _historical_fx(sdk, clock, matching, ms):
    for symbol, base, quote in matching:
        try:
            first = _bound(clock, (ms-MAX_FX_AGE_MS)//1000*1000)
            last = _bound(clock, ((ms+999)//1000)*1000)
        except ClockConversionError:
            return None
        ticks = sdk.copy_ticks_range(symbol, first, last, sdk.COPY_TICKS_INFO)
        if ticks is None:
            continue
        latest = None
        for item in ticks:
            try:
                stamp = round(clock.to_utc(int(item['time_msc'])/1000)*1000)
            except ClockConversionError:
                return None
            bid, ask = float(item['bid']), float(item['ask'])
            if 0 <= ms-stamp <= MAX_FX_AGE_MS and 0 < bid <= ask < math.inf:
                if latest is None or stamp >= latest.utc_ms:
                    latest = Quote(symbol, base, quote, bid, ask, stamp)
        if latest is not None:
            return latest
    return None


def _value_exposure(sdk, clock, row, observed_at, *, pending):
    volume = row.get('volume_current' if pending else 'volume')
    price, stop, side = row.get('price_open'), row.get('sl'), row.get('type')
    if not all(positive(x) for x in (volume, price, stop)):
        return None, None
    if pending:
        side = {2: 0, 3: 1, 4: 0, 5: 1}.get(side)  # stop-limit has no unambiguous entry here
        basis = 'pending_requested_entry_to_stop'
    else:
        tick = sdk.symbol_info_tick(row['symbol'])
        if tick is None:
            return None, None
        now = observed_at()
        try:
            stamp = round(clock.to_utc(tick.time_msc/1000)*1000)
        except ClockConversionError:
            return None, None
        if not (0 <= now-stamp <= MAX_FX_AGE_MS and positive(tick.bid) and positive(tick.ask) and tick.bid <= tick.ask):
            return None, None
        if side == 0 and stop < tick.bid:
            price = max(price, tick.bid)
        elif side == 1 and stop > tick.ask:
            price = min(price, tick.ask)
        else:
            return None, None
        basis = 'larger_of_fill_or_mark_downside_to_stop'
    if not ((side == 0 and price > stop) or (side == 1 and price < stop)):
        return None, None
    pnl = sdk.order_calc_profit(side, row['symbol'], volume, price, stop)
    return (-pnl, basis) if type(pnl) in (float, int) and math.isfinite(pnl) and pnl < 0 else (None, None)


def read_snapshot(sdk, registry: Registry, now_utc_ms: int, *, quote_clock_ms=None) -> Snapshot:
    before = _account(sdk, registry)
    if registry.since_ms > now_utc_ms:
        raise ValueError('registry start is in the future')
    clock = BrokerClock(registry.timezone, registry.server)
    quote_clock_ms = quote_clock_ms or (lambda: now_utc_ms)
    clock.verify_server(before.server)
    first = _bound(clock, registry.since_ms//1000*1000)
    last = _bound(clock, ((now_utc_ms+999)//1000)*1000)
    positions = _rows(sdk.positions_get(), clock, 'positions')
    pending = _rows(sdk.orders_get(), clock, 'pending orders')
    deals = _rows(sdk.history_deals_get(first, last), clock, 'history deals')
    deals = tuple(row for row in deals if row['time_msc'] <= now_utc_ms)
    orders = _rows(sdk.history_orders_get(first, last), clock, 'history orders')
    known_ids = {d.get('position_id') for d in deals if d.get('entry') == 0 and owner(d, registry)}
    by_name = {}
    watched = sorted({d['symbol'] for d in deals if owner(d, registry)} | set(registry.conversion_symbols))
    for symbol in watched:
        item = sdk.symbol_info(symbol)
        if item is not None and item.name == symbol:
            by_name[symbol] = item
    contracts = {s: Contract(x.currency_profit, x.trade_contract_size, x.trade_calc_mode)
                 for s, x in by_name.items()}
    conversions = {}
    for d in deals:
        if (d.get('entry') != 0 or not owner(d, registry) or d['symbol'] not in contracts or
                not registry.since_ms <= d['time_msc'] <= now_utc_ms):
            continue
        currency = contracts[d['symbol']].profit_currency
        if currency != before.currency:
            matching = [(s, by_name[s].currency_base, by_name[s].currency_profit)
                        for s in registry.conversion_symbols if s in by_name and
                        by_name[s].trade_calc_mode in (0, 5) and
                        {by_name[s].currency_base, by_name[s].currency_profit} == {currency, before.currency}]
            q = _historical_fx(sdk, clock, matching, d['time_msc'])
            if q is not None:
                conversions[d['ticket']] = q
    for is_order, items in ((False, positions), (True, pending)):
        for row in items:
            if owner(row, registry) or (not is_order and row['identifier'] in known_ids):
                row['risk_amount'], row['risk_basis'] = _value_exposure(sdk, clock, row, quote_clock_ms, pending=is_order)
    after = _account(sdk, registry)
    if (before.currency, before.margin_mode) != (after.currency, after.margin_mode):
        raise RuntimeError('MT5 account context changed during snapshot')
    if not isinstance(after.currency, str) or not after.currency or not math.isfinite(after.equity):
        raise RuntimeError('MT5 currency or equity unavailable')
    # A successful SDK range query by itself does not attest that history is complete.
    return Snapshot(now_utc_ms, after.currency, after.equity,
                    after.margin_mode == sdk.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
                    deals, orders, positions, pending, contracts, conversions)
