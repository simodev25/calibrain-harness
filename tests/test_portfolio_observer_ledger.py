from dataclasses import replace

import pytest

from ctb.portfolio_observer.ledger import (
    Contract, Entry, Quote, Snapshot, initial_risk, parse_registry, reconcile,
)


def config():
    return {'login': 62644067, 'server': 'OANDATMS-MT5', 'timezone': 'Europe/Warsaw',
            'since': '2026-12-20T00:00:00+00:00', 'conversion_symbols': ['EURUSD.pro'],
            'robots': [{'name': 'Gold', 'magic': 1, 'symbols': ['GOLD.pro'], 'currencies': ['USD']},
                       {'name': 'EUR', 'magic': 2, 'symbols': ['EURUSD.pro'], 'currencies': ['USD', 'EUR']},
                       {'name': 'GBP', 'magic': 3, 'symbols': ['GBPUSD.pro'], 'currencies': ['GBP', 'USD']}]}


def test_registry_fourth_robot_and_conflicting_key():
    raw = config()
    raw['robots'].append({'name': 'Fourth', 'magic': 4, 'symbols': ['GBPUSD.pro', 'EURUSD.pro'],
                          'currencies': ['USD', 'EUR', 'GBP']})
    assert parse_registry(raw).owners[4, 'EURUSD.pro'] == 'Fourth'
    raw['robots'][-1]['magic'] = 2
    with pytest.raises(ValueError, match='duplicate'):
        parse_registry(raw)


def test_pinned_demo_and_empty_registry():
    raw = config()
    with pytest.raises(ValueError):
        parse_registry(raw | {'login': 42})
    with pytest.raises(ValueError):
        parse_registry(raw | {'robots': []})


def test_initial_risk_uses_bid_for_inverse_conversion_and_never_uses_future():
    e = Entry('EURUSD.pro', 0, 1, 1.25, 1.249, 1000, 'EUR')
    contract = Contract('USD', 100000, 0)
    q = Quote('EURUSD.pro', 'EUR', 'USD', 1.25, 1.26, 999)
    assert initial_risk(e, contract, q) == pytest.approx(80)
    assert initial_risk(e, contract, replace(q, utc_ms=1001)) is None
    assert initial_risk(replace(e, stop=0), contract, q) is None
    assert initial_risk(e, replace(contract, mode=99), q) is None


def test_direct_conversion_buys_the_loss_currency_at_ask():
    e = Entry('USDCHF.pro', 0, 1, 1.25, 1.249, 1000, 'EUR')
    q = Quote('CHFEUR.pro', 'CHF', 'EUR', 0.79, 0.80, 999)
    assert initial_risk(e, Contract('CHF', 100000, 0), q) == pytest.approx(80)


def test_linear_mode_cfd_supported():
    e = Entry('GOLD.pro', 0, 1, 2000, 1999, 1000, 'USD')
    assert initial_risk(e, Contract('USD', 100, 2), None) == 100


def trade_fixture():
    registry = parse_registry(config())
    t = registry.since_ms + 1000
    common = dict(position_id=5, symbol='EURUSD.pro', volume=1.0, fee=0, profit=0,
                  swap=0, commission=-1.0, price=1.25)
    buy = common | dict(ticket=10, type=0, entry=0, magic=2, order=100, time_msc=t)
    sell = common | dict(ticket=11, type=1, entry=1, magic=0, order=101, time_msc=t+1,
                         profit=100, swap=-3, fee=-2)
    order = dict(ticket=100, symbol='EURUSD.pro', position_id=5, magic=2, sl=1.249)
    fx = Quote('EURUSD.pro', 'EUR', 'USD', 1.25, 1.26, t)
    return registry, Snapshot(t+100, 'EUR', 10000, True, (buy, sell), (order,), (), (),
                              {'EURUSD.pro': Contract('USD', 100000, 0)}, {10: fx})


def test_close_with_different_magic_is_joined_and_duplicate_not_counted():
    reg, snap = trade_fixture()
    trade, = reconcile(replace(snap, deals=snap.deals + (snap.deals[-1],)), reg).closed
    assert (trade.robot_id, trade.position_id, trade.net) == ('EUR', 5, 93)
    assert trade.initial_risk == pytest.approx(80)
    assert trade.risk_source['conversion_symbol'] == 'EURUSD.pro'


def test_incomplete_closed_trade_with_no_original_stop_remains_in_ledger():
    reg, snap = trade_fixture()
    trade, = reconcile(replace(snap, orders=()), reg).closed
    assert trade.net == 93 and trade.initial_risk is None


def test_partial_is_not_closed_until_remaining_volume_is_closed():
    reg, snap = trade_fixture()
    start, exit_ = snap.deals
    partial = exit_ | {'volume': 0.4}
    assert reconcile(replace(snap, deals=(start, partial)), reg).closed == ()
    end = exit_ | {'volume': 0.6, 'ticket': 12, 'time_msc': exit_['time_msc']+1}
    trade, = reconcile(replace(snap, deals=(start, partial, end)), reg).closed
    assert trade.closed_utc_ms == end['time_msc']


def test_reversal_and_missing_entry_are_not_scored():
    reg, snap = trade_fixture()
    a, b = snap.deals
    cases = [(a, b | {'entry': 2}), (b | {'magic': 2},)]
    for deals in cases:
        ledger = reconcile(replace(snap, deals=deals), reg)
        assert ledger.closed == () and ledger.issues[0].robot_id == 'EUR'
    assert reconcile(replace(snap, hedging=False), reg).closed == ()


def test_conflicting_duplicate_is_not_consumed_as_valid_history():
    reg, snap = trade_fixture()
    corrupted = snap.deals + (snap.deals[-1] | {'profit': 99},)
    with pytest.raises(ValueError, match='conflicting deal'):
        reconcile(replace(snap, deals=corrupted), reg)


def test_other_registered_magic_closing_does_not_change_owner():
    raw = config()
    raw['robots'].append({'name': 'Closer', 'magic': 4, 'symbols': ['EURUSD.pro'], 'currencies': ['USD']})
    reg = parse_registry(raw)
    _, snap = trade_fixture()
    a, b = snap.deals
    close_order = snap.orders[0] | {'magic': 4, 'ticket': 101}
    trade, = reconcile(replace(snap, deals=(a, b | {'magic': 4}),
                               orders=snap.orders + (close_order,)), reg).closed
    assert trade.robot_id == 'EUR' and trade.net == 93


def test_open_magic_without_reconciled_origin_is_not_attributed():
    reg, snap = trade_fixture()
    position = dict(ticket=1, identifier=5, magic=2, symbol='EURUSD.pro', risk_amount=80)
    result = reconcile(replace(snap, deals=(), orders=(), positions=(position,)), reg)
    assert result.positions == () and result.unattributed['open_positions'] == 1


def test_orphan_magic_zero_exit_blocks_applicable_robot_score():
    reg, snap = trade_fixture()
    _, exit_ = snap.deals
    result = reconcile(replace(snap, deals=(exit_,), orders=()), reg)
    issue, = result.issues
    assert (issue.robot_id, issue.utc_ms) == ('EUR', exit_['time_msc'])


def test_orphan_exit_magic_cannot_narrow_possible_owners():
    raw = config()
    raw['robots'].append({'name': 'Closer', 'magic': 4, 'symbols': ['EURUSD.pro'], 'currencies': ['USD']})
    reg = parse_registry(raw)
    _, snap = trade_fixture()
    _, exit_ = snap.deals
    closer = snap.orders[0] | {'magic': 4, 'ticket': 101}
    result = reconcile(replace(snap, deals=(exit_ | {'magic': 4},), orders=(closer,)), reg)
    assert {issue.robot_id for issue in result.issues} == {'EUR', 'Closer'}


@pytest.mark.parametrize(('side', 'volume', 'attributed'), [(0, 0.6, True), (0, 2, False), (1, 0.6, False)])
def test_open_exposure_requires_correct_side_and_remaining_volume(side, volume, attributed):
    reg, snap = trade_fixture()
    opened, closed = snap.deals
    position = dict(ticket=90, identifier=5, magic=2, symbol='EURUSD.pro', type=side, volume=volume, risk_amount=48)
    result = reconcile(replace(snap, deals=(opened, closed | {'volume': 0.4}), positions=(position,)), reg)
    assert not result.closed
    assert result.unattributed['open_positions'] == (0 if attributed else 1)
    assert bool(result.positions) == attributed
