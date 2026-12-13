from pathlib import Path
import os

import pytest


T = '2018.01.02 12:00:00'
U = '2022.01.03 09:00:00'
V = '2022.01.03 09:15:00'
START = (r'GOLD.pro,M15: testing of Experts\Market\Gold Beaver.ex5 from '
         '2018.01.01 00:00 to 2025.12.31 00:00 started with inputs:')
FINISH = r'test Experts\Market\Gold Beaver.ex5 on GOLD.pro,M15 thread finished'
SEAL = [('Gold Beaver (GOLD.pro,M15)', '2025.12.30 23:59:45   GBSTATS net=2002296.15 '
         'balDD%=6.09 eqDD%=6.44 balDDrel%=32.33 eqDDrel%=32.89 PF=1.780 trades=10472'),
        ('Tester', 'final balance 2012296.15 USD'), ('Tester', 'GOLD.pro,M15: 1 ticks. Test passed in 0:01.'),
        ('Tester', FINISH)]


def lines(events):
    return ''.join(f'CS\t0\t00:00:00.000\t{s}\t{m}\n' for s, m in events)


def test_select_only_unique_sealed_run(tmp_path):
    from research.ea_analysis.beaver.attribution import completed_run

    path = tmp_path / 'tester.log'
    incomplete = [('Tester', START), ('Tester', FINISH)]
    good = [('Tester', START), *SEAL]
    path.write_text(lines(incomplete + good + incomplete), encoding='utf-16')
    assert completed_run(path) == (3, 7)
    for events in [incomplete, good + good, good[:-1]]:
        path.write_text(lines(events), encoding='utf-16')
        with pytest.raises(ValueError, match='unique'):
            completed_run(path)


def test_run_fingerprint_ignores_appended_unrelated_runs(tmp_path):
    from research.ea_analysis.beaver.attribution import completed_run, run_digest
    from hashlib import sha256

    good = lines([('Tester', START), *SEAL])
    path = tmp_path / 'tester.log'
    for tail in ['', lines([('Tester', START), ('Tester', FINISH)])]:
        path.write_text(lines([('Tester', 'other')]) + good + tail, encoding='utf-16')
        assert run_digest(path, completed_run(path)) == sha256(good.encode('utf-8')).hexdigest()


@pytest.fixture
def example(tmp_path):
    from research.ea_analysis.beaver_reference import COLUMNS

    events = [
        ('Trade', f'{T}   market buy 0.04 GOLD.pro sl: 96.00 tp: 151.00 (100.00 / 100.05 / 100.00)'),
        ('Trades', f'{T}   deal #5 buy 0.04 GOLD.pro at 100.05 done (based on order #40)'),
        ('Trade', f'{T}   order [#41 buy stop 0.02 GOLD.pro at 101.00] triggered'),
        ('Trades', f'{T}   deal #6 buy 0.02 GOLD.pro at 101.00 done (based on order #41)'),
        ('Trade', f'{U}   position modified [#41 buy 0.02 GOLD.pro 101.00 sl: 103.25 tp: 115.00]'),
        ('Trade', f'{U}   stop loss triggered #41 buy 0.02 GOLD.pro 101.00 sl: 103.25 tp: 115.00 '
                  '[#44 sell 0.02 GOLD.pro at 103.25]'),
        ('Trades', f'{U}   deal #10 sell 0.02 GOLD.pro at 103.25 done (based on order #44)'),
        ('Trade', f'{V}   market sell 0.04 GOLD.pro, close #40 (102.05 / 102.10 / 102.05)'),
        ('Trades', f'{V}   deal #11 sell 0.04 GOLD.pro at 102.05 done (based on order #45)'),
    ]
    log = tmp_path / 'agent.log'
    log.write_text(lines(events), encoding='utf-16')
    rows = [('Expert:', 'Gold Beaver', 'Symbol:', 'GOLD.pro'), ('Period:', 'M15 (2018.01.01 - 2025.12.31)'),
            ('Currency:', 'USD', 'Initial Deposit:', '10000'), ('Total Trades:', 2, 'Total Deals:', 4),
            ('Total Net Profit:', '7.50', 'Profit Factor:', '16.00'), ('Gross Profit:', '8.00', 'Gross Loss:', '-0.50'),
            ('Equity Drawdown Relative:', '0.05%'), ('Orders',), COLUMNS['Orders'],
            (T,40,'GOLD.pro','buy','0.04 / 0.04',0,96,151,T,'filled',''),
            (T,41,'GOLD.pro','buy stop','0.02 / 0.02',101,99,115,T,'filled',''),
            (U,44,'GOLD.pro','sell','0.02 / 0.02',0,'','',U,'filled','sl 103.25'),
            (V,45,'GOLD.pro','sell','0.04 / 0.04',0,'','',V,'filled',''), ('Deals',), COLUMNS['Deals'],
            (T,1,'','balance','','','','',0,0,10000,10000,''),
            (T,5,'GOLD.pro','buy','in','.04','100.05',40,0,0,0,10000,''),
            (T,6,'GOLD.pro','buy','in','.02',101,41,0,0,0,10000,''),
            (U,10,'GOLD.pro','sell','out','.02','103.25',44,0,-5,'4.50','9999.50','sl 103.25'),
            (V,11,'GOLD.pro','sell','out','.04','102.05',45,0,0,8,'10007.50',''),
            ('',0,-5,'12.50','10007.50','')]
    html = tmp_path / 'native.htm'
    html.write_text(''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows), encoding='utf-16')
    return html, log, (1, len(events))


def test_join_crossed_closes_and_distinguish_lock_from_cash(example):
    from research.ea_analysis.beaver.attribution import joined_positions, period

    positions = joined_positions(*example)
    p = period(positions)
    assert p['total']['native']['net'] == 7.50
    assert p['total']['fixed']['net'] == 1.75
    assert p['by_signature']['market 4.00/51.00']['native']['net'] == 8
    stop = p['by_signature']['stop 2.00/14.00']
    assert (stop['fixed']['net'], stop['native']['net_share_pct']) == (-.25, pytest.approx(-100/15))
    assert p['by_exit']['sl_above_cost']['native']['net'] == -.50
    assert p['trailing']['all']['modified_positions'] == 1
    assert p['by_family_first_edit']['stop | later']['native']['net'] == -.50
    assert p['exact_quote_or_order']['market 4.00/51.00'] == [1, 8, 0, 2, 0]
    assert p['exact_execution']['market 4.05/50.95'] == [1, 8, 0, 2, 0]


def test_gross_price_identity_even_if_native_net_is_unchanged(example):
    from research.ea_analysis.beaver.attribution import joined_positions

    html, log, bounds = example
    data = html.read_text(encoding='utf-16').replace('<td>-5</td><td>4.50', '<td>-6</td><td>5.50')
    html.write_text(data, encoding='utf-16')
    with pytest.raises(ValueError, match='price P&L'):
        joined_positions(html, log, bounds)


@pytest.mark.parametrize(('old','new'), [('#10 sell','#12 sell'), ('close #40','close #41'),
    ('modified [#41','modified [#42'), ('sl: 103.25 tp: 115.00]', 'sl: 103.24 tp: 115.00]'),
    ('at 103.25 done', 'at 103.26 done')])
def test_reject_inconsistent_ids_prices_and_trailing_state(example, old, new):
    from research.ea_analysis.beaver.attribution import joined_positions

    html, log, bounds = example
    log.write_text(log.read_text(encoding='utf-16').replace(old, new), encoding='utf-16')
    with pytest.raises(ValueError):
        joined_positions(html, log, bounds)


@pytest.mark.skipif(not os.getenv('BEAVER_REFERENCE_HTML') or not os.getenv('BEAVER_AGENT_LOG'),
                    reason='optional original report and journal')
def test_native_partitions_conserve_gross_cash_and_periods():
    from research.ea_analysis.beaver.attribution import analyze

    s = analyze(Path(os.environ['BEAVER_REFERENCE_HTML']), Path(os.environ['BEAVER_AGENT_LOG']))
    for window, trades, pf in [('2018-2021',6381,1.5083618299), ('2022-2025',4091,1.8295910296),
                               ('2018-2025',10472,1.6345781698)]:
        w = s['periods'][window]
        total = w['total']
        assert total['n'] == trades and total['fixed']['pf'] == pytest.approx(pf, abs=1e-9)
        for partition in ['by_family','by_signature','by_exit','by_family_exit','by_signature_exit',
                          'by_management_exit','by_family_first_edit']:
            for unit in ['native','fixed']:
                for measure in ['gross_profit','gross_loss','net']:
                    assert sum(v[unit][measure] for v in w[partition].values()) == pytest.approx(total[unit][measure], abs=1e-6)
        for name in ['exact_quote_or_order','exact_execution']:
            assert [sum(col) for col in zip(*w[name].values())] == pytest.approx([
                trades, total['native']['gross_profit'], total['native']['gross_loss'],
                total['fixed']['gross_profit'], total['fixed']['gross_loss']], abs=1e-6)
    t = s['periods']['2018-2025']['total']['native']
    assert (t['gross_profit'], t['gross_loss'], t['net']) == (4569460.63, -2567164.48, 2002296.15)
