import json
import os
from collections import Counter
from hashlib import sha256

import pytest


def row(*cells):
    return '<tr>' + '\n'.join(f'<td>{v}</td>' for v in cells) + '</tr>\n'


def report():
    placed = '2018.01.02 08:00:00'
    filled = '2018.01.02 09:15:40'
    sell = '2022.01.02 09:15:59'
    a, b, c = '2018.01.02 10:10:00', '2022.01.02 08:10:00', '2022.01.02 10:10:00'
    return ''.join([
        '<html><table>', row('Expert:', '<b>Gold Beaver</b>'), row('Symbol:', 'GOLD.pro'),
        row('Period:', 'M15 (2018.01.01 - 2025.12.31)'), row('Currency:', 'USD'),
        row('Initial Deposit:', '10&nbsp;000.00'), row('Gross Profit:', '11.00', 'Gross Loss:', '-6.00'),
        row('Profit Factor:', '1.83', 'Total Net Profit:', '5.00'),
        row('Total Trades:', '3', 'Total Deals:', '6'),
        row('Equity Drawdown Maximal:', '9.99 (0.10%)', 'Equity Drawdown Relative:', '0.20% (8.30)'),
        '</table><table><tr><th colspan="13"><b>Orders</b></th></tr>',
        row('Open Time', 'Order', 'Symbol', 'Type', 'Volume', 'Price', 'S / L', 'T / P', 'Time', 'State', 'Comment'),
        row(placed, 40, 'GOLD.pro', 'buy stop', '.02 / .02', '100', '98', '105', filled, 'filled', ''),
        row(placed, 38, 'GOLD.pro', 'sell stop', '.03 / 0', '96', '99', '90', filled, 'canceled', ''),
        row('2018.01.02 08:00:20', 41, 'GOLD.pro', 'sell stop', '.03 / 0', '95', '99', '90', filled, 'canceled', ''),
        row(placed, 39, 'GOLD.pro', 'buy stop', '.05 / .05', '101', '98', '106', filled, 'filled', ''),
        row(a, 42, 'GOLD.pro', 'sell', '.02 / .02', '0.00', '', '', a, 'filled', 'sl 107.50'),
        row(b, 45, 'GOLD.pro', 'sell', '.05 / .05', '0.00', '', '', b, 'filled', ''),
        row(sell, 46, 'GOLD.pro', 'sell', '.01 / .01', '0.00', '106', '', sell, 'filled', ''),
        row(c, 49, 'GOLD.pro', 'buy', '.01 / .01', '0.00', '', '', c, 'filled', 'sl 106'),
        row(''), '<tr><th>Deals</th></tr>',
        row('Time', 'Deal', 'Symbol', 'Type', 'Direction', 'Volume', 'Price', 'Order', 'Commission',
            'Swap', 'Profit', 'Balance', 'Comment'),
        row('2018.01.01 00:00:00', 1, '', 'balance', '', '', '', '', '0', '0', '10000', '10000', ''),
        row(filled, 2, 'GOLD.pro', 'buy', 'in', '.02', '100.50', 40, '0', '0', '0', '10000', ''),
        row(a, 5, 'GOLD.pro', 'sell', 'out', '.02', '107.50', 42, '-1', '-2', '14', '10011', 'sl 107.50'),
        row(filled, 3, 'GOLD.pro', 'buy', 'in', '.05', '101.25', 39, '0', '0', '0', '10011', ''),
        row(b, 6, 'GOLD.pro', 'sell', 'out', '.05', '100.45', 45, '-.6', '-.4', '-4', '10006', ''),
        row(sell, 7, 'GOLD.pro', 'sell', 'in', '.01', '105', 46, '0', '0', '0', '10006', ''),
        row(c, 8, 'GOLD.pro', 'buy', 'out', '.01', '106', 49, '0', '0', '-1', '10005', 'sl 106'),
        row('', '-1.60', '-2.40', '9.00', '10005.00', ''), row(''), '</table></html>',
    ])


@pytest.fixture
def extract(tmp_path):
    def run(edit=None):
        from research.ea_analysis.beaver_reference import load_reference

        text = report()
        if edit:
            old, new = edit
            assert old in text
            text = text.replace(old, new, 1)
        path = tmp_path / 'arbitrary-name.htm'
        path.write_text(text, encoding='utf-16')
        return load_reference(path)
    return run


def test_join_uses_order_id_and_execution_minute_preserving_multiplicity(extract):
    s, entries = extract()
    assert isinstance(entries, Counter)
    assert entries == Counter({(25248075, 1): 2, (27351915, -1): 1})
    assert s['entry_order_types'] == {'buy stop': 2, 'sell': 1}
    assert s['by_year']['2018']['entries'] == 2
    assert s['by_year']['2018']['exits'] == 1
    assert s['by_year']['2022']['entries'] == 1
    assert s['by_year']['2022']['exits'] == 2
    assert json.loads(json.dumps(s, allow_nan=False)) == s


def test_net_exit_cash_and_executed_volume_drive_fixed_lot_pf(extract):
    s, _ = extract()
    assert s['initial_deposit_usd'] == 10000 and s['native_trades'] == 3
    assert s['native_pf'] == 1.83 and s['native_net_usd'] == 5
    assert s['native_equity_dd_relative_pct'] == .20
    assert s['native_pf_fixed_lot'] == pytest.approx(2.75)
    assert s['native_net_fixed_lot_usd'] == pytest.approx(3.5)
    assert s['by_year']['2018']['net_fixed_lot_usd'] == pytest.approx(5.5)
    assert s['by_year']['2022']['net_fixed_lot_usd'] == pytest.approx(-2)
    assert s['entry_commission_usd'] == s['entry_swap_usd'] == 0


def test_blind_windows_use_exit_year_and_recompute_both_pfs_from_cashflows(extract):
    s, _ = extract()
    windows = s['periods']
    # The second stop was opened in 2018 but realized its loss in 2022.
    assert windows['2018-2021'] == {'trades': 1, 'pf_native': None, 'pf_fixed_lot': None}
    assert windows['2022-2025'] == {'trades': 2, 'pf_native': 0, 'pf_fixed_lot': 0}
    assert windows['2018-2025'] == {'trades': 3, 'pf_native': pytest.approx(11 / 6), 'pf_fixed_lot': 2.75}


def test_stop_groups_are_by_exact_second_and_execution_is_distinct_from_placement(extract):
    s, _ = extract()
    placed = s['stop_placements']
    assert placed['orders'] == 4 and placed['opposite_side_seconds'] == 1
    assert placed['same_side_exactly_two_groups'] == 1
    assert placed['same_side_nonoverlapping_pairs'] == 1
    assert placed['exact_two_price_gap_median'] == 1
    filled = s['stop_entry_fills']
    assert filled['orders'] == 2 and filled['opposite_side_seconds'] == 0
    assert filled['same_side_exactly_two_groups'] == 1


def test_observed_protections_use_fill_price_side_and_ignore_absent_levels(extract):
    s, _ = extract()
    stop = s['entry_protections']['buy stop']
    assert stop['sl_distance_median'] == 2.875
    assert stop['tp_distance_median'] == 4.625
    market = s['entry_protections']['sell']
    assert market['sl_distance_median'] == 1
    assert market['tp_count'] == 0 and market['tp_distance_median'] is None
    assert s['exit_reasons'] == {'sl': 2, 'unlabeled': 1}
    assert s['profitable_sl_exits'] == 1
    assert s['by_year']['2018']['entry_lot_median'] == pytest.approx(.035)


@pytest.mark.parametrize(('old', 'new', 'error'), [
    ('Gold Beaver</b>', 'Other EA</b>', 'Expert'), ('2018.01.01 -', '2017.01.01 -', 'Period'),
    ('>USD<', '>EUR<', 'Currency'), ('<td>GOLD.pro</td>', '<td>XAUUSD</td>', 'Symbol'),
    ('10&nbsp;000.00', '20 000.00', 'deposit'), ('>1.83<', '>1.95<', 'Profit Factor'),
    ('>Total Trades:</td>\n<td>3<', '>Total Trades:</td>\n<td>4<', 'Total Trades'),
    ('Total Net Profit:</td>\n<td>5.00', 'Total Net Profit:</td>\n<td>15.00', 'Total Net Profit'),
    ('100.50</td>\n<td>40', '100.50</td>\n<td>4000', 'order'),
    ('100.50</td>\n<td>40', '100.50</td>\n<td>38', 'order'),
    ('>40</td>\n<td>0</td>\n<td>0', '>40</td>\n<td>-1</td>\n<td>1', 'entry'),
    ('>Direction<', '>Other column<', 'Deals'),
])
def test_rejects_wrong_report_or_unreconciled_data(extract, old, new, error):
    with pytest.raises(ValueError, match=error):
        extract((old, new))


@pytest.mark.skipif(not os.getenv('BEAVER_REFERENCE_HTML'), reason='optional original UTF-16 report')
def test_full_reference_matches_independent_ledger_and_all_entry_keys():
    """Optional reproducible local proof; fixtures above suffice without the user file."""
    from research.ea_analysis.beaver_reference import load_reference

    s, entries = load_reference(os.environ['BEAVER_REFERENCE_HTML'])
    assert (s['native_trades'], s['native_net_usd'], s['native_equity_dd_relative_pct']) == (10472, 2002296.15, 32.89)
    assert s['entry_order_types'] == {'buy': 1190, 'sell': 1065, 'buy stop': 4235, 'sell stop': 3982}
    serialized = ''.join(f'{m},{side},{count}\n' for (m, side), count in sorted(entries.items()))
    assert sha256(serialized.encode('ascii')).hexdigest() == '27703674bfdffaa0ec769439e23f281449d998e371b0629003c76d608f9d28f2'
    for window, trades, native, fixed in [('2018-2021', 6381, 1.6288490503, 1.5083618299),
                                         ('2022-2025', 4091, 1.7931940506, 1.8295910296),
                                         ('2018-2025', 10472, 1.7799641065, 1.6345781698)]:
        p = s['periods'][window]
        assert p['trades'] == trades
        assert p['pf_native'] == pytest.approx(native, abs=1e-9)
        assert p['pf_fixed_lot'] == pytest.approx(fixed, abs=1e-9)
