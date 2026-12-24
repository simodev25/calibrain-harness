import asyncio
import json
import importlib.util
from datetime import datetime
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from test_portfolio_observer_ledger import config


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts/portfolio-observer.py'


def run(*args):
    return subprocess.run([sys.executable, '-B', str(CLI), *map(str, args)],
                          capture_output=True, text=True, timeout=10)


def test_fixture_cli_supports_fourth_robot_and_journals_attribution(tmp_path):
    c = config()
    c['robots'].append({'name': 'Fourth', 'magic': 42, 'symbols': ['USDJPY.pro'], 'currencies': ['USD', 'JPY']})
    cfg, sample, out = (tmp_path / name for name in ('config.json', 'fixture.json', 'report.jsonl'))
    cfg.write_text(json.dumps(c))
    sample.write_text(json.dumps({'utc_ms': 1797957120000, 'currency': 'EUR', 'equity': 10000,
        'hedging': True, 'deals': [{'ticket': 3, 'entry': 0, 'type': 0, 'symbol': 'USDJPY.pro', 'order': 1, 'price': 150,
                                    'magic': 42, 'volume': 1, 'position_id': 2, 'time_msc': 1797957119000}],
        'orders': [], 'pending': [], 'contracts': {}, 'conversions': {},
        'positions': [{'ticket': 1, 'identifier': 2, 'magic': 42, 'symbol': 'USDJPY.pro', 'type': 0, 'volume': 1},
                      {'ticket': 993, 'identifier': 998, 'magic': 0, 'symbol': 'OUTSIDE.pro', 'type': 1, 'volume': 0.1}]}))
    proc = run('--config', cfg, '--fixture', sample, '--no-calendar', '--output', out)
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report == json.loads(out.read_text())
    assert report['source'] == 'fixture' and report['observation_only']
    assert report['recommendations']['Fourth']['budgets']['4.00']['risk_amount'] == 100
    assert report['positions_observed'][0]['robot_id'] == 'Fourth'
    assert report['unattributed']['open_positions'] == 1
    assert 'OUTSIDE' not in proc.stdout


def test_cli_has_no_direct_mode_that_can_start_mt5():
    proc = run('--no-calendar')
    assert proc.returncode != 0
    report = json.loads(proc.stdout)
    assert report['observation_only'] and report['status'] == 'unavailable'
    assert 'sans lancement' in report['reason']
    assert 'positions_observed' not in report


def test_file_input_rejects_wrong_demo_identity(tmp_path):
    sample = tmp_path / 'wrong.json'
    sample.write_text(json.dumps({'account': {'login': 62644067, 'server': 'OANDATMS-MT5', 'mode': 'real'}}))
    proc = run('--snapshot', sample, '--no-calendar')
    assert proc.returncode != 0 and 'démo' in json.loads(proc.stdout)['reason']


def test_fresh_demo_snapshot_is_accepted_but_a_stale_one_is_not(tmp_path):
    sample = tmp_path / 'snapshot.json'
    data = json.loads((ROOT/'configs/portfolio-observer.fixture.json').read_text())
    data.update(account={'login': 62644067, 'server': 'OANDATMS-MT5', 'mode': 'demo'},
                utc_ms=time.time_ns()//1_000_000)
    sample.write_text(json.dumps(data))
    proc = run('--snapshot', sample, '--no-calendar')
    assert proc.returncode == 0, proc.stdout
    assert json.loads(proc.stdout)['source'] == 'local_demo_snapshot'
    data['utc_ms'] -= 121_000
    sample.write_text(json.dumps(data))
    proc = run('--snapshot', sample, '--no-calendar')
    assert proc.returncode != 0 and 'périmé' in json.loads(proc.stdout)['reason']


def test_calendar_session_rejects_wall_clock_rollback():
    spec = importlib.util.spec_from_file_location('observer_cli', CLI)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    calendar = cli.CalendarSource()
    assert calendar.clock_ok(1000, 10)
    assert calendar.clock_ok(1001, 11)
    assert not calendar.clock_ok(999, 13)


def sample_export(stamp):
    data = json.loads((ROOT/'configs/portfolio-observer.fixture.json').read_text())
    data.pop('history_coverage', None)
    return data | {'account': {'login': 62644067, 'server': 'OANDATMS-MT5', 'mode': 'demo'}, 'utc_ms': stamp,
                   'deals': [], 'orders': [], 'positions': [], 'pending': [], 'contracts': {}, 'conversions': {}}


@pytest.mark.parametrize('bad', [{'hedging': 'false'}, {'currency': None}, {'contracts': None},
                                 {'equity': float('nan')}, {'positions': [{}]}])
def test_invalid_exports_return_structured_unavailable(tmp_path, bad):
    sample = tmp_path / 'malformed.json'
    sample.write_text(json.dumps(sample_export(time.time_ns()//1_000_000) | bad))
    proc = run('--snapshot', sample, '--no-calendar')
    assert proc.returncode == 2
    report = json.loads(proc.stdout)
    assert report['status'] == 'unavailable' and 'recommendations' not in report


def test_snapshot_does_not_count_risk_from_order_without_stop(tmp_path):
    sample = tmp_path / 'without-stop.json'
    data = sample_export(time.time_ns()//1_000_000)
    data['pending'] = [dict(ticket=1, magic=2026122007, symbol='EURUSD.pro', type=4, volume_current=1,
                            sl=0, risk_amount=30, risk_basis='pending_requested_entry_to_stop')]
    sample.write_text(json.dumps(data))
    proc = run('--snapshot', sample, '--no-calendar')
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result['pending_observed'][0]['risk_amount'] is None
    assert result['known_exposure']['pending']['complete_pct'] is None


def test_nan_in_report_does_not_escape_structured_error(monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location('observer_cli', CLI)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    # Individually finite inputs can still overflow when converted to a score in R.
    # Simulate that exceptional report, without changing file input validation.
    monkeypatch.setattr(cli, 'evaluate', lambda *args, **kw: {'score_R': float('inf')})
    path = ROOT/'configs/portfolio-observer.fixture.json'
    result = cli.main(['--fixture', str(path)])
    assert result == 2
    assert json.loads(capsys.readouterr().out)['status'] == 'unavailable'


def milliseconds(text):
    return int(datetime.fromisoformat(text).timestamp()*1000)


def test_follow_refuses_old_export_and_wall_clock_rollback(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location('observer_cli', CLI)
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    monday = milliseconds('2027-01-11T00:00:00+01:00')
    wall = [monday+1000]
    mono = [10.0]
    monkeypatch.setattr(cli, 'time', SimpleNamespace(time_ns=lambda: wall[0]*1_000_000,
                                                   monotonic=lambda: mono[0]))
    sample = tmp_path / 'snapshot.json'
    sample.write_text(json.dumps(sample_export(monday)))
    changes = iter([(monday+2000, monday-1000, 11.0), (monday-3000, monday-4000, 12.0)])

    class EndFollow(Exception):
        pass

    async def change_file(_):
        try:
            wall[0], stamp, mono[0] = next(changes)
        except StopIteration:
            raise EndFollow
        sample.write_text(json.dumps(sample_export(stamp)))

    monkeypatch.setattr(cli, 'asyncio', SimpleNamespace(sleep=change_file))
    args = SimpleNamespace(fixture=None, snapshot=sample, no_calendar=True, output=None, follow=True, interval=60)
    with pytest.raises(EndFollow):
        asyncio.run(cli._observe(args, cli.parse_registry(config())))
    reports = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [r['status'] for r in reports] == ['observed', 'unavailable', 'unavailable']
    assert 'antérieur' in reports[1]['reason'] and 'horloge' in reports[2]['reason']


@pytest.mark.parametrize(('coverage', 'expected_score'), [('missing', None), ('partial', None),
    ('late_start', None), ('early_end', None), ('complete', -0.5)])
def test_only_confirmed_history_coverage_allows_a_weekly_score(tmp_path, coverage, expected_score):
    start = milliseconds(config()['since'])
    monday = milliseconds('2027-01-11T00:00:00+01:00')
    cfg, sample = tmp_path/'registry.json', tmp_path/'sample.json'
    cfg.write_text(json.dumps(config()))
    data = sample_export(monday+1000)
    del data['account']
    data['currency'] = 'USD'
    data['contracts'] = {'GOLD.pro': {'profit_currency': 'USD', 'size': 100, 'mode': 2}}
    for i in range(20):
        stamp = monday-(20-i)*3000
        common = dict(position_id=i+1, symbol='GOLD.pro', volume=1, price=2000, fee=0, swap=0, commission=0)
        data['deals'].extend([common | dict(ticket=2*i+1, type=0, entry=0, order=100+i, magic=1,
                                           time_msc=stamp, profit=0),
                              common | dict(ticket=2*i+2, type=1, entry=1, order=0, magic=0,
                                           time_msc=stamp+1000, profit=-50)])
        data['orders'].append(dict(ticket=100+i, position_id=i+1, symbol='GOLD.pro', magic=1, sl=1999))
    if coverage != 'missing':
        data['history_coverage'] = dict(from_utc_ms=start+(1000 if coverage == 'late_start' else 0),
            through_utc_ms=monday-(10000 if coverage == 'early_end' else 1), complete=coverage != 'partial')
    sample.write_text(json.dumps(data))
    proc = run('--config', cfg, '--fixture', sample)
    assert proc.returncode == 0, proc.stdout
    result = json.loads(proc.stdout)
    assert result['recommendations']['Gold']['score_R'] == expected_score
    assert result['recommendations']['Gold']['action'] == ('reduce' if expected_score is not None else 'insufficient_data')
    assert result['reference_budget_pct'] == 4.0
