"""Read-only register and reconciliation of normalized MT5 records."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
import math
import re

LOGIN, SERVER, ZONE = 62644067, 'OANDATMS-MT5', 'Europe/Warsaw'
LINEAR_MODES = frozenset({0, 2, 3, 4, 5})  # Forex/CFD; not futures tick-value or bonds
MAX_FX_AGE_MS = 60_000


@dataclass(frozen=True)
class Robot:
    name: str
    currencies: tuple[str, ...]


@dataclass(frozen=True)
class Registry:
    login: int
    server: str
    timezone: str
    since_ms: int
    conversion_symbols: tuple[str, ...]
    robots: tuple[Robot, ...]
    owners: dict[tuple[int, str], str]


def parse_registry(raw: dict, *, expected: tuple[int, str, str] = (LOGIN, SERVER, ZONE)) -> Registry:
    if not isinstance(raw, dict) or (raw.get('login'), raw.get('server'), raw.get('timezone')) != expected:
        raise ValueError('registry must pin the expected demo account and server clock')

    def items(value, pattern, *, allow_empty=False):
        if (not isinstance(value, list) or not (value or allow_empty) or
                not all(isinstance(s, str) and re.fullmatch(pattern, s) for s in value) or
                len(set(value)) != len(value)):
            raise ValueError('invalid or duplicate registry list')
        return tuple(value)

    try:
        since = datetime.fromisoformat(raw.get('since', ''))
    except (ValueError, TypeError) as exc:
        raise ValueError('invalid registry start') from exc
    if since.utcoffset() is None or since.timestamp() <= 0:
        raise ValueError('registry start requires an explicit timezone')
    symbol_pattern = r'[A-Za-z0-9._#+-]{1,63}'
    fx = items(raw.get('conversion_symbols', []), symbol_pattern, allow_empty=True)
    if not isinstance(raw.get('robots'), list) or not raw['robots']:
        raise ValueError('registry needs at least one robot')
    robots, owners = {}, {}
    for row in raw['robots']:
        if not isinstance(row, dict):
            raise ValueError('invalid robot')
        name = row.get('name')
        if 'magic' in row and 'magics' in row:
            raise ValueError('magic et magics sont exclusifs')
        magics = row.get('magics') if 'magics' in row else [row.get('magic')]
        if (not isinstance(name, str) or not name.strip() or name.strip() != name or
                len(name) > 80 or not name.isprintable() or not isinstance(magics, list) or not magics or
                any(type(m) is not int or m <= 0 for m in magics) or len(set(magics)) != len(magics)):
            raise ValueError('invalid name or magic')
        if name in robots:
            raise ValueError('duplicate robot name')
        symbols = items(row.get('symbols'), symbol_pattern)
        robots[name] = Robot(name, items(row.get('currencies'), r'[A-Z]{3}'))
        for magic in magics:
            for symbol in symbols:
                if (magic, symbol) in owners:
                    raise ValueError(f'duplicate robot key: {magic}/{symbol}')
                owners[magic, symbol] = name
    return Registry(*expected, int(since.timestamp() * 1000), fx, tuple(robots.values()), owners)


@dataclass(frozen=True)
class Contract:
    profit_currency: str
    size: float
    mode: int


@dataclass(frozen=True)
class Entry:
    symbol: str
    side: int
    volume: float
    price: float
    stop: float
    utc_ms: int
    account_currency: str


@dataclass(frozen=True)
class Quote:
    symbol: str
    base: str
    quote: str
    bid: float
    ask: float
    utc_ms: int


@dataclass(frozen=True)
class HistoryCoverage:
    from_utc_ms: int
    through_utc_ms: int
    complete: bool


@dataclass(frozen=True)
class Snapshot:
    utc_ms: int
    currency: str
    equity: float
    hedging: bool
    deals: tuple[dict, ...]
    orders: tuple[dict, ...]
    positions: tuple[dict, ...]
    pending: tuple[dict, ...]
    contracts: dict[str, Contract]
    conversions: dict[int, Quote]  # entry deal ticket
    history_coverage: HistoryCoverage | None = None  # declaration from a trusted exporter only


@dataclass(frozen=True)
class ClosedTrade:
    robot_id: str
    position_id: int
    closed_utc_ms: int
    net: float
    initial_risk: float | None
    risk_source: dict | None = None


@dataclass(frozen=True)
class Issue:
    robot_id: str
    utc_ms: int
    reason: str


@dataclass(frozen=True)
class Ledger:
    equity: float
    currency: str
    closed: tuple[ClosedTrade, ...]
    issues: tuple[Issue, ...]
    positions: tuple[dict, ...]
    pending: tuple[dict, ...]
    unattributed: dict[str, int]
    history_coverage: HistoryCoverage | None = None


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def initial_risk(entry: Entry, contract: Contract, conversion: Quote | None) -> float | None:
    """Estimate the cost to buy the loss currency at an already visible quote."""
    if (contract.mode not in LINEAR_MODES or entry.side not in (0, 1) or
            not all(positive(x) for x in (entry.volume, entry.price, entry.stop, contract.size)) or
            not contract.profit_currency or not entry.account_currency):
        return None
    distance = (entry.price - entry.stop) * (1 if entry.side == 0 else -1)
    if distance <= 0:
        return None
    amount = distance * entry.volume * contract.size
    if contract.profit_currency != entry.account_currency:
        q = conversion
        if (q is None or not 0 <= entry.utc_ms - q.utc_ms <= MAX_FX_AGE_MS or
                not positive(q.bid) or not positive(q.ask) or q.ask < q.bid):
            return None
        pair = contract.profit_currency, entry.account_currency
        if pair == (q.base, q.quote):
            amount *= q.ask
        elif pair == (q.quote, q.base):
            amount /= q.bid
        else:
            return None
    return amount if positive(amount) else None


def owner(row: dict, registry: Registry) -> str | None:
    return registry.owners.get((row.get('magic'), row.get('symbol')))


def _unique(rows, entity):
    result = {}
    for row in rows:
        ticket = row['ticket']
        if ticket in result and row != result[ticket]:
            raise ValueError(f'conflicting {entity} {ticket}')
        result[ticket] = row
    return result


def reconcile(snapshot: Snapshot, registry: Registry) -> Ledger:
    deals = _unique(snapshot.deals, 'deal')
    orders = _unique(snapshot.orders, 'order')
    groups = defaultdict(list)
    symbol_owners = defaultdict(set)
    for (_, symbol), name in registry.owners.items():
        symbol_owners[symbol].add(name)
    for row in deals.values():
        if row.get('position_id') and registry.since_ms <= row['time_msc'] <= snapshot.utc_ms:
            groups[row['position_id']].append(row)

    observed_open = {p['identifier']: p for p in snapshot.positions}
    if len(observed_open) != len(snapshot.positions):
        raise ValueError('duplicate observed position identifier')
    closed, issues, unattributed, verified_owners = [], [], 0, {}
    for pid, rows in groups.items():
        rows.sort(key=lambda r: (r['time_msc'], r['ticket']))
        opening, *exits = rows
        name = owner(opening, registry) if opening['entry'] == 0 else None
        when = rows[-1]['time_msc']
        order = orders.get(opening.get('order'))
        if name is None:
            unattributed += 1
            if opening['entry'] != 0:
                # The closing robot may not own the original entry, even when its magic is known.
                hints = set().union(*(symbol_owners[r['symbol']] for r in rows))
                issues.extend(Issue(n, when, 'sortie sans entrée vérifiable') for n in sorted(hints))
            continue
        if (not snapshot.hedging or opening['type'] not in (0, 1) or
                (order and (owner(order, registry) != name or order.get('position_id') != pid or
                            order.get('symbol') != opening['symbol'])) or
                not positive(opening['volume']) or any(r['entry'] not in (1, 3) or
                r['type'] != 1 - opening['type'] or r['symbol'] != opening['symbol'] or
                not positive(r['volume']) for r in exits)):
            issues.append(Issue(name, when, 'origine ou cycle de position non vérifiable'))
            unattributed += 1
            continue
        volume = math.fsum(r['volume'] for r in exits)
        full = math.isclose(volume, opening['volume'], abs_tol=1e-8, rel_tol=0)
        current = observed_open.get(pid)
        if not full or current is not None:
            if (full or current is None or volume > opening['volume'] or current['symbol'] != opening['symbol'] or
                    type(current.get('type')) is not int or current['type'] != opening['type'] or
                    not positive(current.get('volume')) or not math.isclose(
                        current['volume'], opening['volume'] - volume, abs_tol=1e-8, rel_tol=0)):
                issues.append(Issue(name, when, 'clôture ou volume non rapproché'))
            else:
                verified_owners[pid] = (name, opening['symbol'])
            continue
        values = [r.get(k) for r in rows for k in ('profit', 'commission', 'swap', 'fee')]
        if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
            issues.append(Issue(name, when, 'P&L ou frais incomplets'))
            continue
        size = snapshot.contracts.get(opening['symbol'])
        q = snapshot.conversions.get(opening['ticket'])
        risk = source = None
        if (order and size and owner(order, registry) == name and
                (order.get('position_id'), order.get('symbol')) == (pid, opening['symbol'])):
            entry = Entry(opening['symbol'], opening['type'], opening['volume'], opening['price'],
                          order.get('sl'), opening['time_msc'], snapshot.currency)
            risk = initial_risk(entry, size, q)
            if risk is not None:
                source = {'method': 'historical_order_stop_and_linear_contract_estimate',
                          'order_ticket': order['ticket'], 'initial_stop': entry.stop,
                          'profit_currency': size.profit_currency,
                          'conversion_symbol': q.symbol if q and size.profit_currency != snapshot.currency else None,
                          'conversion_utc_ms': q.utc_ms if q and size.profit_currency != snapshot.currency else None,
                          'conversion_bid': q.bid if q and size.profit_currency != snapshot.currency else None,
                          'conversion_ask': q.ask if q and size.profit_currency != snapshot.currency else None}
        closed.append(ClosedTrade(name, pid, when, math.fsum(values), risk, source))

    def exposure(rows, positions):
        selected = []
        for row in rows:
            if positions:
                matched = verified_owners.get(row.get('identifier'))
                name = matched[0] if matched and matched[1] == row['symbol'] else None
            else:
                name = owner(row, registry)
            if name is not None:
                selected.append({'robot_id': name, 'ticket': row['ticket'], 'symbol': row['symbol'],
                                 'risk_amount': row.get('risk_amount'), 'risk_basis': row.get('risk_basis')})
        return tuple(selected)

    pos, pend = exposure(snapshot.positions, True), exposure(snapshot.pending, False)
    return Ledger(snapshot.equity, snapshot.currency,
                  tuple(sorted(closed, key=lambda x: (x.closed_utc_ms, x.position_id))), tuple(issues), pos, pend,
                  {'history_positions': unattributed, 'open_positions': len(snapshot.positions) - len(pos),
                   'pending_orders': len(snapshot.pending) - len(pend)}, snapshot.history_coverage)
