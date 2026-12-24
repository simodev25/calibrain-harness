from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
import time

import pytest

from ctb.portfolio_observer.dashboard import decode_native_export, render_panel
from ctb.portfolio_observer.ledger import parse_registry, reconcile
from ctb.portfolio_observer.policy import evaluate
from ctb.portfolio_observer.snapshot_file import decode_snapshot

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'tests/fixtures/forward-three.json'  # frozen three-robot registry; the live list may grow
ACCOUNT = {'login': 62644067, 'server': 'OANDATMS-MT5', 'mode': 'demo'}


def ms(s):
    return int(datetime.fromisoformat(s).timestamp()*1000)


NOW = ms('2026-12-22T16:01:00+00:00')


def source(stamp=NOW):
    return dict(version=1, account=ACCOUNT, run_id='1-2-3-4', captured_utc_ms=stamp, server_now_ms=stamp+3_600_000,
                history_status='not_attested', snapshot=dict(currency='EUR', equity=10000, hedging=True,
                deals=[], orders=[], positions=[], pending=[], contracts={}, conversions={}, history_coverage=None))


def registry():
    return parse_registry(json.loads(REGISTRY.read_text()))


def test_native_wall_time_and_observed_risk_use_fresh_bid_ask():
    data = source()
    raw = ms('2026-12-22T17:00:00+00:00')
    snap = data['snapshot']
    snap['contracts'] = {'EURUSD.pro': {'profit_currency': 'USD', 'size': 100000, 'mode': 0}}
    snap['deals'] = [dict(ticket=1, order=1, entry=0, type=1, position_id=1, symbol='EURUSD.pro',
                          magic=2026122007, time_msc=raw, volume=1, price=1.25)]
    snap['positions'] = [dict(ticket=1, identifier=1, symbol='EURUSD.pro', magic=2026122007, type=1,
                              volume=1, price_open=1.25, sl=1.251)]
    snap['quotes'] = {'EURUSD.pro': dict(base='EUR', quote='USD', bid=1.25, ask=1.2501,
                                        time_msc=raw+55_000)}
    snap['conversions'] = {'1': dict(symbol='EURUSD.pro', base='EUR', quote='USD', bid=1.25, ask=1.2501,
                                    utc_ms=raw-50)}
    result = decode_native_export(json.dumps(data), registry(), NOW)
    assert result.deals[0]['time_msc'] == ms('2026-12-22T16:00:00+00:00')
    assert result.conversions[1].utc_ms == ms('2026-12-22T16:00:00+00:00')-50
    assert reconcile(result, registry()).positions[0]['risk_amount'] == pytest.approx(80)
    assert result.history_coverage is None
    snap['quotes']['EURUSD.pro']['time_msc'] = raw-1000
    assert decode_native_export(json.dumps(data), registry(), NOW).positions[0]['risk_amount'] is None


@pytest.mark.parametrize('bad', [{'version': 2}, {'captured_utc_ms': NOW-120001}, {'captured_utc_ms': NOW+1},
    {'account': ACCOUNT | {'mode': 'real'}}, {'account': ACCOUNT | {'server': 'Other'}},
    {'server_now_ms': ms('2026-10-25T02:30:00+00:00')}, {'history_status': 'unavailable'}])
def test_invalid_native_envelope_is_not_an_empty_account(bad):
    with pytest.raises((ValueError, PermissionError)):
        decode_native_export(json.dumps(source() | bad), registry(), NOW)


def test_native_cannot_attest_coverage_just_from_historyselect():
    data = source()
    data['snapshot']['history_coverage'] = dict(from_utc_ms=registry().since_ms,
                                                through_utc_ms=NOW, complete=True)
    with pytest.raises(ValueError, match='attest'):
        decode_native_export(json.dumps(data), registry(), NOW)


def test_native_mql_datetime_run_id_survives_the_panel_round_trip():
    run_id = '2070201927-133389162503875-2026.12.22 21:25:52-737976651'
    reg = registry()
    data = decode_native_export(json.dumps(source() | {'run_id': run_id}), reg, NOW)
    report = evaluate(reg, reconcile(data, reg), None, NOW)
    report.update(status='observed', run_id=run_id)
    header = render_panel(report, reg, NOW).splitlines()[0].split('\t')
    assert header[4] == 'observed' and header[9] == run_id


def test_native_rejects_deal_at_exclusive_server_cutoff_and_duplicate_orders():
    data = source()
    snap = data['snapshot']
    snap['deals'] = [dict(ticket=1, order=1, entry=0, type=1, position_id=1, symbol='EURUSD.pro',
                          magic=2026122007, time_msc=data['server_now_ms'], volume=1, price=1.25)]
    with pytest.raises(ValueError, match='borne'):
        decode_native_export(json.dumps(data), registry(), NOW)
    snap['deals'] = []
    order = dict(ticket=7, symbol='EURUSD.pro', magic=2026122007, type=2, volume_current=1, sl=1)
    snap['pending'] = [order, order]
    with pytest.raises(ValueError, match='dupliqué'):
        decode_native_export(json.dumps(data), registry(), NOW)


def test_projection_supports_fourth_robot_and_sanitizes_cells():
    config = json.loads(REGISTRY.read_text())
    config['robots'].append(dict(name='Réservé', magic=77, symbols=['GOLD.pro'], currencies=['USD']))
    config['robots'].append(dict(name='Robot A', magic=78, symbols=['GOLD.pro'], currencies=['USD']))
    config['robots'].append(dict(name='Robot  A', magic=79, symbols=['GOLD.pro'], currencies=['USD']))
    reg = parse_registry(config)
    data = decode_native_export(json.dumps(source()), reg, NOW)
    report = evaluate(reg, reconcile(data, reg), None, NOW)
    report.update(status='observed', run_id='1-2-3-4')
    report['calendar']['Réservé']['status'] = 'healthy'
    report['calendar']['Réservé']['active_events'] = [{'title': 'Inflation\taccélère\nmaintenant', 'country': 'USD'}]
    rows = [line.split('\t') for line in render_panel(report, reg, NOW).splitlines()]
    assert rows[0][:8] == ['PO_DASHBOARD_V1', '62644067', 'OANDATMS-MT5', str(NOW), 'observed', '3', '6', '2']
    assert rows[0][9] == '1-2-3-4'
    assert {'Robot A', 'Robot  A'} <= {row[1] for row in rows if row[0] == 'robot'}
    assert ['alert', 'USD · Inflation accélère maintenant', 'warning'] in rows
    assert ['alert', 'Calendrier incomplet ou indisponible', 'warning'] in rows
    assert rows[-1] == ['end']
    assert any(row[:2] == ['robot', 'Réservé'] and row[-2:] == ['0 clôture · score en attente', 'warning'] for row in rows)


def test_score_placeholders_report_observed_counts_without_claiming_review_validity():
    fixture = json.loads((ROOT/'configs/portfolio-observer.fixture.json').read_text())
    reg = registry()
    # This fixture has one EUR/USD closure, but today's lookback has no scored result.
    fixture['history_coverage'] = None
    snap = decode_snapshot(json.dumps(fixture), reg, trusted_demo_export=False, now_ms=fixture['utc_ms'])
    report = evaluate(reg, reconcile(snap, reg), None, snap.utc_ms)
    report.update(status='observed', run_id='1-2-3-4')
    lines = [line.split('\t') for line in render_panel(report, reg, snap.utc_ms).splitlines()]
    actions = {r[1]: r[-2] for r in lines if r[0] == 'robot'}
    assert actions == {'GoldForward': '0 clôture · score en attente',
                       'EURUSDForward': '1 clôture · score en attente',
                       'GBPUSDForward': '0 clôture · score en attente'}
    assert '20 clôtures valides par robot' in lines[0][8]
    assert 'historique à vérifier' in lines[0][8]


def test_cli_replaces_active_panel_with_unavailable_when_export_becomes_partial(tmp_path):
    native = tmp_path / 'native.json'
    native.write_text(json.dumps(source(time.time_ns()//1_000_000)))
    command = [sys.executable, '-B', str(ROOT/'scripts/portfolio-dashboard.py'), '--bridge-dir', str(tmp_path),
               '--once', '--no-calendar']
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert proc.returncode == 0, proc.stderr
    panel = tmp_path / 'panel.tsv'
    assert '\tobserved\t' in panel.read_text()
    native.write_text('{')
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    rows = panel.read_text().splitlines()
    assert proc.returncode == 2 and rows[-1] == 'end' and len(rows) == 2
    assert '\tunavailable\t0\t0\t0\t' in rows[0]
    native.write_text('['*2000+'0'+']'*2000)
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert proc.returncode == 2 and '\tunavailable\t0\t0\t0\t' in panel.read_text()
    assert 'Traceback' not in proc.stderr


def risk_source(stamp=NOW):
    data = source(stamp)
    server = data['server_now_ms']
    data['snapshot'].update(
        contracts={'EURUSD.pro': {'profit_currency': 'USD', 'size': 100000, 'mode': 0}},
        quotes={'EURUSD.pro': dict(base='EUR', quote='USD', bid=1.25, ask=1.25002, time_msc=server-1_000)},
        deals=[dict(ticket=1, order=1, entry=0, type=0, position_id=1, symbol='EURUSD.pro',
                    magic=2026122007, time_msc=server-2_000, volume=1, price=1.25)],
        positions=[dict(ticket=1, identifier=1, symbol='EURUSD.pro', magic=2026122007, type=0,
                        volume=1, price_open=1.25, sl=1.249625)],
        pending=[dict(ticket=7, symbol='EURUSD.pro', magic=2026122007, type=4, volume_current=1,
                      price_open=1.251, sl=1.25075)],
    )
    return data


def v2_rows(data):
    reg = registry()
    report = evaluate(reg, reconcile(decode_native_export(json.dumps(data), reg, NOW), reg), None, NOW)
    rows = [s.split('\t') for s in render_panel(dict(report, status='observed', run_id='1-2-3-4'),
                                                reg, NOW, version=2).splitlines()]
    assert rows[0][0] == 'PO_DASHBOARD_V2'
    return {r[1]: r for r in rows if r[0] == 'robot'}


def test_v2_per_robot_includes_positions_and_pending():
    rows = v2_rows(risk_source())
    assert rows['EURUSDForward'][2:4] == ['1', '1']
    assert rows['EURUSDForward'][9:] == ['50,00 €', '0,50 %']
    assert rows['EURUSDForward'][5] == '0,667 % neutre'
    assert rows['GoldForward'][9:] == rows['GBPUSDForward'][9:] == ['0,00 €', '0,00 %']


@pytest.mark.parametrize('missing', ['stop', 'unattributed', 'equity'])
def test_v2_unknown_exposure_never_uses_zero(missing):
    data = risk_source()
    snap = data['snapshot']
    if missing == 'stop':
        snap['positions'][0]['sl'] = 0
    elif missing == 'unattributed':
        snap['pending'][0]['magic'] = 11
    else:
        snap['equity'] = 0
    rows = v2_rows(data)
    assert rows['EURUSDForward'][9:] == ['Inconnu', '—']
    if missing == 'stop':
        assert rows['GoldForward'][9:] == ['0,00 €', '0,00 %']
    else:
        assert rows['GoldForward'][9:] == ['Inconnu', '—']


def test_v2_tiny_positive_risk_is_not_printed_as_zero():
    data = risk_source()
    snap = data['snapshot']
    snap['positions'][0]['volume'] = snap['deals'][0]['volume'] = .00001
    snap['pending'].clear()
    assert v2_rows(data)['EURUSDForward'][9:] == ['<0,01 €', '<0,01 %']


def test_v2_cli_invalidates_stale_frame(tmp_path):
    native = tmp_path/'native.json'
    panel = tmp_path/'panel.tsv'
    now = time.time_ns()//1_000_000
    command = [sys.executable, '-B', str(ROOT/'scripts/portfolio-dashboard.py'), '--bridge-dir', str(tmp_path),
               '--once', '--no-calendar', '--panel-version', '2']
    native.write_text(json.dumps(risk_source(now)))
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert '\t50,00 €\t0,50 %\n' in panel.read_text()
    native.write_text(json.dumps(risk_source(now-121_000)))
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    rows = panel.read_text().splitlines()
    assert result.returncode == 2 and len(rows) == 2 and rows[-1] == 'end'
    assert rows[0].startswith('PO_DASHBOARD_V2\t') and '\tunavailable\t0\t0\t0\t' in rows[0]


def load_dashboard_service():
    import importlib.util
    spec = importlib.util.spec_from_file_location('vigie_service', ROOT/'scripts/portfolio-dashboard.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_panel_follows_a_robot_added_after_startup(tmp_path):
    """La liste est relue a chaque cycle : un robot ajoute apparait sans redemarrage."""
    import asyncio
    from types import SimpleNamespace
    module = load_dashboard_service()
    three = json.loads(REGISTRY.read_text())
    four = dict(three)
    four['robots'] = three['robots'] + [{'name': 'USDJPYForward', 'magic': 2026122401,
                                         'symbols': ['USDJPY.pro'], 'currencies': ['USD', 'JPY']}]
    config = tmp_path/'list.json'
    config.write_text(json.dumps(four))
    now = time.time_ns()//1_000_000
    data = source(now)
    data['server_now_ms'] = now
    (tmp_path/'native.json').write_text(json.dumps(data))
    args = SimpleNamespace(bridge_dir=tmp_path, config=config, no_calendar=True, panel_version=2,
                           follow=False, interval=30)
    # Le service a demarre avec la liste a trois robots ; le cycle doit lire la nouvelle.
    assert asyncio.run(module.follow(args, registry())) == 0
    rows = [line.split('\t') for line in (tmp_path/'panel.tsv').read_text().splitlines()]
    assert rows[0][4] == 'observed', rows[0]
    names = [row[1] for row in rows if row[0] == 'robot']
    assert names == ['GoldForward', 'EURUSDForward', 'GBPUSDForward', 'USDJPYForward'], names
    assert all(row[5].startswith('0,500') for row in rows if row[0] == 'robot')


def test_panel_reports_unavailable_when_the_list_becomes_invalid(tmp_path):
    import asyncio
    from types import SimpleNamespace
    module = load_dashboard_service()
    config = tmp_path/'list.json'
    config.write_text('{"robots": []}')
    now = time.time_ns()//1_000_000
    data = source(now)
    data['server_now_ms'] = now
    (tmp_path/'native.json').write_text(json.dumps(data))
    args = SimpleNamespace(bridge_dir=tmp_path, config=config, no_calendar=True, panel_version=2,
                           follow=False, interval=30)
    assert asyncio.run(module.follow(args, registry())) == 2
    assert (tmp_path/'panel.tsv').read_text().splitlines()[0].split('\t')[4] == 'unavailable'
