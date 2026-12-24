from dataclasses import replace
from datetime import datetime
import json
from pathlib import Path
import subprocess
import struct
import sys
import time

import pytest

from ctb.portfolio_observer.execution_budget import BudgetReader, build_budget, encode_budget
from ctb.portfolio_observer.ledger import ClosedTrade, HistoryCoverage, Ledger, parse_registry
from ctb.portfolio_observer.policy import evaluate

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT/'tests/fixtures/forward-three.json'  # frozen three-robot registry; the live list may grow
NOW = int(datetime.fromisoformat('2027-01-11T12:00:00+01:00').timestamp()*1000)
WEEK = int(datetime.fromisoformat('2027-01-11T00:00:00+01:00').timestamp()*1000)
BROKER = NOW+3_600_000


def get_report(*, covered=False):
    reg = parse_registry(json.loads(CONFIG.read_text()))
    trades = tuple(ClosedTrade(name, i+offset*100, WEEK-i*10000-5, net, 100)
                   for offset, (name, net) in enumerate((('GoldForward', -50), ('EURUSDForward', 50),
                                                         ('GBPUSDForward', 0))) for i in range(1, 21))
    ledger = Ledger(10_000, 'EUR', trades, (), (), (), {})
    if covered:
        ledger = replace(ledger, history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    return reg, evaluate(reg, ledger, None, NOW)


def test_unattested_history_is_neutral_even_with_twenty_recorded_closes():
    reg, report = get_report()
    budget = build_budget(reg, report, NOW, broker_ms=BROKER)
    assert budget.mode == 'neutral'
    assert set(budget.targets.values()) == {666666}
    assert len(budget.targets) == 3 and sum(budget.targets.values()) == 1999998
    assert 'pause' not in encode_budget(budget)


def test_attested_scores_change_weights_without_increasing_shared_cap():
    reg, report = get_report(covered=True)
    budget = build_budget(reg, report, NOW, broker_ms=BROKER)
    assert budget.mode == 'scored'
    assert budget.targets[2026122010, 'GOLD.pro'] == 466666
    assert budget.targets[2026122007, 'EURUSD.pro'] == 866666
    assert sum(budget.targets.values()) <= 4000000


def test_reader_rejects_rewind_changed_sequence_unknown_and_truncated():
    reg, report = get_report()
    wire = encode_budget(build_budget(reg, report, NOW, broker_ms=BROKER))
    reader = BudgetReader()
    assert reader.accept(wire, NOW, 2026122007, 'EURUSD.pro', broker_now_ms=BROKER) == 666666
    assert reader.accept(wire, NOW+1, 2026122010, 'GOLD.pro', broker_now_ms=BROKER+1) == 666666
    for bad in (wire.replace(str(NOW), str(NOW-1)), wire.replace('62644067', '62644068'),
                wire.replace('666666', '900000', 1), wire.rsplit('END', 1)[0],
                wire.replace('GBPUSD.pro', 'AUDUSD.pro'), wire.replace('neutral', 'pause')):
        with pytest.raises(ValueError):
            reader.accept(bad, NOW+5, 2026122007, 'EURUSD.pro', broker_now_ms=BROKER+5)
    with pytest.raises(ValueError):
        reader.accept(wire, NOW+90001, 2026122007, 'EURUSD.pro', broker_now_ms=BROKER+90001)
    with pytest.raises(ValueError):
        reader.accept(wire, NOW, 123, 'EURUSD.pro', broker_now_ms=BROKER)


def test_publisher_stays_separate_from_dashboard_and_removes_stale_allowance(tmp_path):
    native = tmp_path/'native.json'
    now = time.time_ns()//1_000_000_000*1000
    native.write_text(json.dumps(dict(version=1, run_id='1-2-3-4', captured_utc_ms=now,
        server_now_ms=now+3600000, history_status='not_attested',
        account=dict(login=62644067, server='OANDATMS-MT5', mode='demo'), snapshot=dict(currency='EUR',
            equity=10000, hedging=True, deals=[], orders=[], positions=[], pending=[], contracts={}, conversions={},
            history_coverage=None))))
    command = [sys.executable, '-B', str(ROOT/'scripts/forward-risk-budget.py'), '--bridge-dir', str(tmp_path),
               '--config', str(CONFIG), '--once']
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert proc.returncode == 0, proc.stderr
    wire = tmp_path/'shared-stop-budget.tsv'
    assert wire.read_text().splitlines()[0].split('\t') == [
        'SBG2', '62644067', 'OANDATMS-MT5', 'EUR', str(now), '2000000', 'neutral', str(now+3600000)]
    assert not (tmp_path/'panel.tsv').exists()
    native.write_text('{')
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert proc.returncode == 2 and wire.read_text()=='DISABLED\n'


def test_publisher_missing_config_invalidates_old_allowance(tmp_path):
    wire = tmp_path/'shared-stop-budget.tsv'
    reg, report = get_report()
    wire.write_text(encode_budget(build_budget(reg, report, NOW, broker_ms=BROKER)))
    command = [sys.executable, '-B', str(ROOT/'scripts/forward-risk-budget.py'), '--bridge-dir', str(tmp_path),
               '--config', str(tmp_path/'missing.json'), '--once']
    proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert proc.returncode == 2 and wire.read_text() == 'DISABLED\n'


def test_fresh_wall_clock_cannot_revive_old_budget_in_new_reader():
    reg, report = get_report()
    server = NOW+3600000
    wire = encode_budget(build_budget(reg, report, NOW, broker_ms=server))
    assert BudgetReader().accept(wire, NOW+1000, 2026122007, 'EURUSD.pro', broker_now_ms=server+1000) == 666666
    with pytest.raises(ValueError):
        BudgetReader().accept(wire, NOW+1000, 2026122007, 'EURUSD.pro', broker_now_ms=server+91000)


def test_first_commissioning_cannot_recreate_an_existing_journal(tmp_path):
    now = time.time_ns()//1_000_000_000*1000
    capture = dict(version=1, run_id='1-2-3-4', captured_utc_ms=now, server_now_ms=now+3600000,
                   history_status='not_attested', account=dict(login=62644067, server='OANDATMS-MT5', mode='demo'),
                   snapshot=dict(currency='EUR', equity=10000, hedging=True, deals=[], orders=[],
                                 positions=[], pending=[], contracts={}, conversions={}, history_coverage=None))
    native = tmp_path/'native.json'
    journal = tmp_path/'shared-stop-journal.bin'
    command = [sys.executable, '-B', str(ROOT/'scripts/forward-risk-budget.py'), '--bridge-dir', str(tmp_path),
               '--initialize-journal']
    capture['snapshot']['pending'] = [dict(ticket=12, magic=2026122007, symbol='EURUSD.pro', type=4,
                                           price_open=1.09, sl=1.08, volume_current=.1)]
    native.write_text(json.dumps(capture))
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert rejected.returncode == 2 and not journal.exists()
    capture['snapshot']['pending'] = []
    native.write_text(json.dumps(capture))
    created = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert created.returncode == 0, created.stderr
    assert struct.unpack('<135q', journal.read_bytes()) == (202612230203,)+(0,)*134
    assert not (tmp_path/'shared-stop-budget.tsv').exists()
    journal.write_bytes(b'uncertain old record')
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert rejected.returncode == 2 and journal.read_bytes() == b'uncertain old record'
    journal.unlink()  # A lost journal is not permission to commission a second time.
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert rejected.returncode == 2 and not journal.exists()
