"""Validate file exports before they reach the reconciler or the risk policy."""
import json
import math
import re

from .ledger import Contract, HistoryCoverage, Quote, Snapshot


def _ensure(condition, field):
    if not condition:
        raise ValueError(f'instantané invalide : {field}')


def _integer(value, minimum=0):
    return type(value) is int and value >= minimum


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _amount(value):
    return _number(value) and value >= 0


def _currency(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Z]{3}', value) is not None


def _symbol(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9._#+-]{1,63}', value) is not None


def _invalid_constant(value):
    raise ValueError(f'instantané invalide : nombre non fini ({value})')


def decode_snapshot(text, registry, *, trusted_demo_export, now_ms):
    data = json.loads(text, parse_constant=_invalid_constant)
    _ensure(isinstance(data, dict), 'objet attendu')
    if trusted_demo_export:
        identity = data.pop('account', None)
        if (not isinstance(identity, dict) or type(identity.get('login')) is not int or
                identity != {'login': registry.login, 'server': registry.server, 'mode': 'demo'}):
            raise PermissionError('identité du compte démo absente ou incorrecte dans l’instantané')

    stamp = data.get('utc_ms')
    _ensure(_integer(stamp, 1) and stamp < 253402300800000, 'utc_ms')
    if trusted_demo_export and not 0 <= now_ms - stamp <= 120_000:
        raise ValueError('instantané périmé ou daté dans le futur')
    _ensure(type(data.get('hedging')) is bool, 'hedging doit être un booléen')
    _ensure(_currency(data.get('currency')), 'devise du compte')
    _ensure(_number(data.get('equity')), 'équité non finie ou manquante')

    for label in ('deals', 'orders', 'positions', 'pending'):
        rows = data.get(label)
        _ensure(isinstance(rows, list), label)
        active_tickets = set()
        for i, row in enumerate(rows, 1):
            field = f'{label}[{i}]'
            _ensure(isinstance(row, dict) and _integer(row.get('ticket'), 1) and _integer(row.get('magic')), field)
            if label in ('positions', 'pending'):
                _ensure(row['ticket'] not in active_tickets, f'{field} : ticket actif dupliqué')
                active_tickets.add(row['ticket'])
            if label == 'deals':
                _ensure(_integer(row.get('type')) and _integer(row.get('position_id')) and
                        _integer(row.get('time_msc'), 1) and row['time_msc'] <= stamp, field)
                if row['type'] in (0, 1) or row['position_id']:
                    _ensure(_symbol(row.get('symbol')) and _integer(row.get('entry')) and
                            _integer(row.get('order')) and _amount(row.get('price')) and
                            _amount(row.get('volume')) and
                            (row['type'] not in (0, 1) or (row['volume'] > 0 and row['position_id'] > 0)), field)
                    for cost in ('profit', 'commission', 'swap', 'fee'):
                        _ensure(row.get(cost) is None or _number(row[cost]), f'{field}.{cost}')
            else:
                _ensure(_symbol(row.get('symbol')) and (row.get('sl') is None or _amount(row['sl'])), field)
                if label == 'orders':
                    _ensure(_integer(row.get('position_id')), field)
                else:
                    _ensure(row.get('risk_amount') is None or _amount(row['risk_amount']), f'{field}.risk_amount')
                    _ensure(row.get('risk_basis') is None or isinstance(row['risk_basis'], str), f'{field}.risk_basis')
                    if not row.get('sl') or (label == 'pending' and row.get('type') in (6, 7)):
                        row.update(risk_amount=None, risk_basis=None)
                    if label == 'positions':
                        _ensure(_integer(row.get('identifier'), 1) and _integer(row.get('type')) and
                                row['type'] in (0, 1) and _amount(row.get('volume')) and row['volume'] > 0, field)
                    else:
                        _ensure(_integer(row.get('type')) and _amount(row.get('volume_current')) and
                                row['volume_current'] > 0, field)

    _ensure(isinstance(data.get('contracts'), dict) and isinstance(data.get('conversions'), dict),
            'contracts et conversions doivent être des objets')
    contracts, conversions = {}, {}
    for symbol, row in data['contracts'].items():
        _ensure(_symbol(symbol) and isinstance(row, dict), 'contrat')
        contract = Contract(**row)
        _ensure(_currency(contract.profit_currency) and _amount(contract.size) and contract.size > 0 and
                _integer(contract.mode), f'contrat {symbol}')
        contracts[symbol] = contract
    for ticket, row in data['conversions'].items():
        _ensure(re.fullmatch(r'[1-9][0-9]*', ticket) and isinstance(row, dict), 'conversion')
        quote = Quote(**row)
        _ensure(_symbol(quote.symbol) and _currency(quote.base) and _currency(quote.quote) and quote.base != quote.quote and
                _amount(quote.bid) and _amount(quote.ask) and 0 < quote.bid <= quote.ask and
                _integer(quote.utc_ms, 1) and quote.utc_ms <= stamp, f'conversion {ticket}')
        conversions[int(ticket)] = quote

    coverage = data.get('history_coverage')
    if coverage is not None:
        _ensure(isinstance(coverage, dict), 'history_coverage')
        coverage = HistoryCoverage(**coverage)
        _ensure(_integer(coverage.from_utc_ms, 1) and _integer(coverage.through_utc_ms, 1) and
                coverage.from_utc_ms <= coverage.through_utc_ms <= stamp and type(coverage.complete) is bool,
                'bornes ou statut history_coverage')
    return Snapshot(**(data | dict(contracts=contracts, conversions=conversions, history_coverage=coverage)))
