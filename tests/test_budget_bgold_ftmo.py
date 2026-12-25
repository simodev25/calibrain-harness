"""Budget SBG3 FTMO à 8 membres : 5 Forward + BGoldUbsForward (3 magics)."""
import pytest

from ctb.portfolio_observer.ledger import parse_registry
from ctb.portfolio_observer.shared_budget import (BudgetScope, CAP_UNITS, MAX_ROBOTS, build_budget, encode_budget,
                                                  members, neutral_units)

ID = (1515681600, 'FTMO-Demo', 'FTMO/US-DST')
SCOPE = BudgetScope(1515681600, 'FTMO-Demo', 'USD')

FORWARDS = [('GoldForward', 2026122010, 'XAUUSD', ['USD']),
            ('EURUSDForward', 2026122007, 'EURUSD', ['EUR', 'USD']),
            ('GBPUSDForward', 2026122108, 'GBPUSD', ['GBP', 'USD']),
            ('USDJPYForward', 2026122401, 'USDJPY', ['USD', 'JPY']),
            ('DE30Forward', 2026122407, 'GER40.cash', ['EUR'])]


def _registry(extra):
    rows = [{'name': n, 'magic': m, 'symbols': [s], 'currencies': c} for n, m, s, c in FORWARDS]
    rows.extend(extra)
    return parse_registry({'login': 1515681600, 'server': 'FTMO-Demo', 'timezone': 'FTMO/US-DST',
                           'since': '2026-12-25T00:00:00+02:00', 'conversion_symbols': ['EURUSD'],
                           'robots': rows}, expected=ID)


BGOLD = {'name': 'BGoldUbsForward', 'magics': [2026123001, 2026123002, 2026123003],
         'symbols': ['XAUUSD'], 'currencies': ['USD']}


def test_ftmo_eight_members_neutral_budget():
    reg = _registry([BGOLD])
    assert len(members(reg, scope=SCOPE)) == 8 == MAX_ROBOTS
    issued = 1_798_200_000_000
    report = {'observation_only': True, 'currency': 'USD', 'as_of_utc_ms': issued,
              'history': {'status': 'not_covered'}}
    budget = build_budget(reg, report, issued, broker_ms=issued + 1000, scope=SCOPE)
    assert set(budget.targets.values()) == {neutral_units(8)}
    assert sum(budget.targets.values()) == CAP_UNITS
    lines = encode_budget(budget, scope=SCOPE).splitlines()
    assert lines[0].split('\t')[8] == '8'
    assert len(lines) == 1 + 8 + 1  # entete + 8 membres + END


def test_ninth_member_is_refused():
    reg = _registry([BGOLD, {'name': 'X', 'magic': 2026123099, 'symbols': ['XAUUSD'],
                             'currencies': ['USD']}])
    with pytest.raises(ValueError):
        members(reg, scope=SCOPE)
