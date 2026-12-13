import pytest

from research.ea_analysis.scraper_gold import ledger_audit


def test_lot_uses_realized_costs_in_log_order_not_report_balance_column():
    seed = {'Type': 'balance', 'Balance': '10 000.00'}
    trade = {'Deal': '2', 'Time': '2026.01.01 01:00:00', 'Type': 'sell', 'Order': '9',
             'Symbol': 'GOLD.pro', 'Volume': '0.1', 'Price': '2000.00',
             'Profit': '70.00', 'Commission': '0.00', 'Swap': '30.00', 'Balance': '10 000.00'}
    events = [
        {'kind': 'place_stop', 'time': '2026.01.01 00:00:00', 'data': {'lot': '0.100'}},
        {'kind': 'deal', 'time': trade['Time'], 'data': {
            'deal': 2, 'order': 9, 'side': 'sell', 'sym': 'GOLD.pro', 'px': 2000, 'lot': '.1'}},
        {'kind': 'place_stop', 'time': '2026.01.01 01:00:00', 'data': {'lot': '0.101'}},
    ]
    r = ledger_audit.audit(events, {'deals': [trade, seed], 'footer_totals': ['', '', '', '10 100.00']})
    assert r['placements'] == 2 and r['matches']['truncated_net'] == 2
    assert r['matches']['truncated_report_balance'] == 1
    with pytest.raises(ValueError, match='deal 2'):
        ledger_audit.audit(events, {'deals': [dict(trade, Order='90'), seed],
                                    'footer_totals': ['', '', '', '10 100.00']})

    numbered = [dict(e, seq=i) for i, e in enumerate(events, 1)]
    with pytest.raises(ValueError, match='séquence'):
        ledger_audit.audit([numbered[0], numbered[2], numbered[1]], {
            'deals': [trade, seed], 'footer_totals': ['', '', '', '10 100.00'],
        })
