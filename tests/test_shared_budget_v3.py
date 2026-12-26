"""Registry-driven shared stop budget (SBG3): units, wire format and reader."""
from datetime import datetime
from dataclasses import replace
import json
from pathlib import Path

import pytest

from ctb.portfolio_observer import execution_budget as sbg2
from ctb.portfolio_observer.ledger import ClosedTrade, HistoryCoverage, Ledger, parse_registry
from ctb.portfolio_observer.policy import evaluate
from ctb.portfolio_observer.shared_budget import (BudgetReader, BudgetScope, CAP_UNITS, build_budget, encode_budget,
                                                  members, neutral_units, unit_bounds)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/'tests/fixtures/forward-three.json').read_text())  # frozen three-robot registry
NOW = int(datetime.fromisoformat('2027-01-11T12:00:00+01:00').timestamp()*1000)
WEEK = int(datetime.fromisoformat('2027-01-11T00:00:00+01:00').timestamp()*1000)
BROKER = NOW+3_600_000
EXTRA = [('USDJPYForward', 2026122401, 'USDJPY.pro', ['USD', 'JPY']),
         ('AUDUSDForward', 2026122402, 'AUDUSD.pro', ['AUD', 'USD']),
         ('USDCADForward', 2026122403, 'USDCAD.pro', ['USD', 'CAD']),
         ('NZDUSDForward', 2026122404, 'NZDUSD.pro', ['NZD', 'USD']),
         ('USDCHFForward', 2026122405, 'USDCHF.pro', ['USD', 'CHF']),
         ('EURJPYForward', 2026122406, 'EURJPY.pro', ['EUR', 'JPY'])]


def registry(n=3, extra=()):
    raw = dict(CONFIG)
    rows = list(CONFIG['robots'])
    rows += [dict(name=a, magic=b, symbols=[c], currencies=d) for a, b, c, d in EXTRA[:n-3]]
    rows += list(extra)
    raw['robots'] = rows
    return parse_registry(raw)


def report(reg, nets, *, covered=True):
    trades = tuple(ClosedTrade(name, i+k*100, WEEK-i*10000-5, net, 100)
                   for k, (name, net) in enumerate(nets.items()) for i in range(1, 21))
    ledger = Ledger(10_000, 'EUR', trades, (), (), (), {})
    if covered:
        ledger = replace(ledger, history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    return evaluate(reg, ledger, None, NOW)


@pytest.mark.parametrize('n, low, neutral, high', [(1, 3_600_000, 4_000_000, 4_400_000),
                                                   (3, 933_333, 1_333_333, 1_733_333),
                                                   (4, 700_000, 1_000_000, 1_300_000), (5, 560_000, 800_000, 1_040_000),
                                                   (7, 400_000, 571_428, 742_857),
                                                   (8, 350_000, 500_000, 650_000)])
def test_unit_bounds_follow_the_robot_count(n, low, neutral, high):
    assert unit_bounds(n) == (low, high) and neutral_units(n) == neutral


@pytest.mark.parametrize('n', (0, 10))
def test_robot_count_outside_one_to_nine_is_refused(n):
    with pytest.raises(ValueError):
        unit_bounds(n)
    with pytest.raises(ValueError):
        neutral_units(n)


@pytest.mark.parametrize('covered', (False, True))
def test_scored_mode_stays_neutral_at_three_valid_closures(covered):
    """Décision du principal (24/12) : le seuil scored passe a 10 clôtures valides,
    confirmé sur deux années indépendantes (+133 € en 2026, +35 € en 2025).
    3 clôtures ne suffisent pas — la variante a 3 a perdu deux fois (test conservé)."""
    reg = registry(4, extra=[{'name': 'DE30Forward', 'magic': 2026122407,
                              'symbols': ['DE30.pro'], 'currencies': ['EUR']}])
    nets = {'GoldForward': -20.0, 'EURUSDForward': 20.0, 'GBPUSDForward': 0.0,
            'USDJPYForward': 0.0, 'DE30Forward': 0.0}
    trades = tuple(ClosedTrade(name, 5000+k, WEEK-1000-5*k, net, 100.0)
                   for k in range(3) for name, net in nets.items())
    ledger = Ledger(10_000, 'EUR', trades, (), (), (), {})
    if covered:
        ledger = replace(ledger, history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    rep = evaluate(reg, ledger, None, NOW)
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER)
    assert budget.mode == 'neutral'
    assert list(budget.targets.values()) == [800_000]*5


@pytest.mark.parametrize('covered', (False, True))
def test_scored_mode_activates_at_ten_valid_closures(covered):
    """Le mode scored s'active a 10 clôtures valides (seuil par défaut depuis le 24/12)."""
    reg = registry(4, extra=[{'name': 'DE30Forward', 'magic': 2026122407,
                              'symbols': ['DE30.pro'], 'currencies': ['EUR']}])
    nets = {'GoldForward': -20.0, 'EURUSDForward': 20.0, 'GBPUSDForward': 0.0,
            'USDJPYForward': 0.0, 'DE30Forward': 0.0}
    trades = tuple(ClosedTrade(name, 5000+k, WEEK-1000-5*k, net, 100.0)
                   for k in range(10) for name, net in nets.items())
    ledger = Ledger(10_000, 'EUR', trades, (), (), (), {})
    if covered:
        ledger = replace(ledger, history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    rep = evaluate(reg, ledger, None, NOW)
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER)
    if not covered:
        assert budget.mode == 'neutral'
        return
    assert budget.mode == 'scored', budget.mode
    # Gold perdant -> part basse (2 800 000/5) ; EURUSD gagnant -> part haute
    # (800 000 + 1 200 000/5) ; les trois neutres restent a 800 000.
    assert budget.targets[(2026122010, 'GOLD.pro')] == 560_000
    assert budget.targets[(2026122007, 'EURUSD.pro')] == 1_040_000
    assert budget.targets[(2026122407, 'DE30.pro')] == 800_000
    assert sum(budget.targets.values()) == 4_000_000


@pytest.mark.parametrize('covered', (False, True))
def test_demo_registry_lists_the_five_scoped_forward_robots(covered):
    reg = parse_registry(json.loads((ROOT/'configs/portfolio-observer.demo.json').read_text(encoding='utf-8')))
    owners = members(reg)
    assert list(owners) == [(2026122010, 'GOLD.pro'), (2026122007, 'EURUSD.pro'),
                            (2026122108, 'GBPUSD.pro'), (2026122401, 'USDJPY.pro'),
                            (2026122407, 'DE30.pro')]
    assert set(owners.values()) == {'GoldForward', 'EURUSDForward', 'GBPUSDForward',
                                    'USDJPYForward', 'DE30Forward'}
    rep = report(reg, {name: 0 for name in owners.values()}, covered=covered)
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER)
    assert list(budget.targets.values()) == [800_000]*5 and budget.mode == 'neutral'


def test_seven_robots_loser_gets_exactly_the_lower_bound():
    reg = registry(7)
    nets = {r.name: 0 for r in reg.robots}
    nets['GoldForward'] = -50
    budget = build_budget(reg, report(reg, nets), NOW, broker_ms=BROKER)
    assert budget.targets[2026122010, 'GOLD.pro'] == 400_000
    assert set(v for k, v in budget.targets.items() if k[1] != 'GOLD.pro') == {571_428} and budget.mode == 'scored'


def test_four_robot_registry_round_trips_through_sbg3():
    reg = registry(4)
    budget = build_budget(reg, report(reg, {}, covered=False), NOW, broker_ms=BROKER)
    wire = encode_budget(budget)
    lines = wire.splitlines()
    assert lines[0].split('\t') == ['SBG3', '62644067', 'OANDATMS-MT5', 'EUR', str(NOW), '4000000', 'neutral',
                                    str(BROKER), '4']
    assert lines[1:] == ['2026122010\tGOLD.pro\t1000000', '2026122007\tEURUSD.pro\t1000000',
                         '2026122108\tGBPUSD.pro\t1000000', '2026122401\tUSDJPY.pro\t1000000', 'END']
    assert BudgetReader(members(reg)).accept(wire, NOW, 2026122401, 'USDJPY.pro', broker_now_ms=BROKER) == 1_000_000


def test_four_robot_scores_use_the_four_robot_range():
    reg = registry(4)
    rep = report(reg, {'GoldForward': -50, 'EURUSDForward': 50, 'GBPUSDForward': 0, 'USDJPYForward': 0})
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER)
    assert budget.targets[2026122010, 'GOLD.pro'] == 700_000 and budget.targets[2026122007, 'EURUSD.pro'] == 1_300_000
    assert sum(budget.targets.values()) <= CAP_UNITS


def test_invalid_registries_are_refused():
    with pytest.raises(ValueError):
        members(registry(9, extra=[dict(name='Extra', magic=2026122499, symbols=['XAGUSD.pro'], currencies=['USD'])]))
    with pytest.raises(ValueError):
        members(registry(3, extra=[dict(name='Two', magic=2026122499, symbols=['AUDUSD.pro', 'NZDUSD.pro'],
                                        currencies=['USD'])]))
    with pytest.raises(ValueError):
        members(registry(3, extra=[dict(name='Short', magic=202612249, symbols=['AUDUSD.pro'], currencies=['USD'])]))
    with pytest.raises(ValueError):
        registry(3, extra=[dict(name='Copy', magic=2026122010, symbols=['GOLD.pro'], currencies=['USD'])])


def test_same_magic_on_two_symbols_is_accepted():
    reg = registry(3, extra=[dict(name='GoldSilver', magic=2026122010, symbols=['SILVER.pro'], currencies=['USD'])])
    assert list(members(reg))[-1] == (2026122010, 'SILVER.pro') and len(members(reg)) == 4


def test_reader_refuses_count_mismatch_bounds_duplicate_unknown_order_neutrality_cap_stale_and_sbg2():
    reg = registry(4)
    wire = encode_budget(build_budget(reg, report(reg, {}, covered=False), NOW, broker_ms=BROKER))
    rows = wire.splitlines()
    gold, eur, gbp, jpy = rows[1:5]
    scored = rows[0].replace('neutral', 'scored')
    bad = ['\n'.join([rows[0], gold, eur, gbp, 'END'])+'\n',
           '\n'.join([scored, gold, eur, gbp, jpy.replace('1000000', '699999'), 'END'])+'\n',
           '\n'.join([rows[0], gold, gold, gbp, jpy, 'END'])+'\n',
           wire.replace('USDJPY.pro', 'AUDUSD.pro'),
           '\n'.join([rows[0], eur, gold, gbp, jpy, 'END'])+'\n',
           '\n'.join([rows[0], gold, eur, gbp, jpy.replace('1000000', '800000'), 'END'])+'\n',
           '\n'.join([scored, gold.replace('1000000', '1300000'), eur.replace('1000000', '1300000'),
                      gbp, jpy, 'END'])+'\n',
           wire.replace('SBG3', 'SBG2'), wire.rsplit('END', 1)[0]]
    for text in bad:
        with pytest.raises(ValueError):
            BudgetReader(members(reg)).accept(text, NOW, 2026122401, 'USDJPY.pro', broker_now_ms=BROKER)
    with pytest.raises(ValueError):
        BudgetReader(members(reg)).accept(wire, NOW+90_001, 2026122401, 'USDJPY.pro', broker_now_ms=BROKER)
    with pytest.raises(ValueError):
        BudgetReader(members(reg)).accept(wire, NOW, 2026122499, 'USDJPY.pro', broker_now_ms=BROKER)
    reader = BudgetReader(members(reg))
    assert reader.accept(wire, NOW, 2026122401, 'USDJPY.pro', broker_now_ms=BROKER) == 1_000_000
    with pytest.raises(ValueError):
        reader.accept(wire.replace(str(NOW), str(NOW-1), 1), NOW, 2026122401, 'USDJPY.pro', broker_now_ms=BROKER)


def test_old_and_new_readers_refuse_each_other():
    reg = registry()
    rep = report(reg, {}, covered=False)
    with pytest.raises(ValueError):
        sbg2.BudgetReader().accept(encode_budget(build_budget(reg, rep, NOW, broker_ms=BROKER)),
                                   NOW, 2026122007, 'EURUSD.pro', broker_now_ms=BROKER)
    with pytest.raises(ValueError):
        BudgetReader(members(reg)).accept(sbg2.encode_budget(sbg2.build_budget(reg, rep, NOW, broker_ms=BROKER)),
                                          NOW, 2026122007, 'EURUSD.pro', broker_now_ms=BROKER)


import struct
import subprocess
import sys
import time

SCRIPT = ROOT/'scripts/shared-risk-budget.py'
FIXTURE = ROOT/'tests/fixtures/forward-three.json'


def native_export(path, *, pending=(), now=None):
    now = time.time_ns()//1_000_000_000*1000 if now is None else now
    path.write_text(json.dumps(dict(version=1, run_id='1-2-3-4', captured_utc_ms=now, server_now_ms=now+3600000,
        history_status='not_attested', account=dict(login=62644067, server='OANDATMS-MT5', mode='demo'),
        snapshot=dict(currency='EUR', equity=10000, hedging=True, deals=[], orders=[], positions=[],
                      pending=list(pending), contracts={}, conversions={}, history_coverage=None))))
    return now


def publish(bridge, *extra):
    return subprocess.run([sys.executable, '-B', str(SCRIPT), '--bridge-dir', str(bridge), *extra],
                          capture_output=True, text=True, timeout=15)


def test_v3_publisher_follows_the_registry_and_leaves_sbg2_files_alone(tmp_path):
    now = native_export(tmp_path/'native.json')
    (tmp_path/'shared-stop-budget.tsv').write_text('SBG2 sentinel\n')
    proc = publish(tmp_path, '--once', '--config', str(FIXTURE))
    assert proc.returncode == 0, proc.stderr
    lines = (tmp_path/'shared-stop-budget-v3.tsv').read_text().splitlines()
    assert lines[0].split('\t') == ['SBG3', '62644067', 'OANDATMS-MT5', 'EUR', str(now), '4000000', 'neutral',
                                    str(now+3600000), '3']
    assert [l.split('\t')[2] for l in lines[1:4]] == ['1333333']*3 and lines[4] == 'END'
    assert (tmp_path/'shared-stop-budget.tsv').read_text() == 'SBG2 sentinel\n'
    assert not (tmp_path/'panel.tsv').exists()
    config = tmp_path/'four.json'
    raw = dict(CONFIG)
    raw['robots'] = CONFIG['robots']+[dict(name='USDJPYForward', magic=2026122401, symbols=['USDJPY.pro'],
                                           currencies=['USD', 'JPY'])]
    config.write_text(json.dumps(raw))
    proc = publish(tmp_path, '--once', '--config', str(config))
    assert proc.returncode == 0, proc.stderr
    lines = (tmp_path/'shared-stop-budget-v3.tsv').read_text().splitlines()
    assert lines[0].endswith('\t4') and lines[4] == '2026122401\tUSDJPY.pro\t1000000' and lines[5] == 'END'


def test_v3_publisher_disables_only_its_own_file_on_any_error(tmp_path):
    native_export(tmp_path/'native.json')
    (tmp_path/'shared-stop-budget.tsv').write_text('SBG2 sentinel\n')
    bad = tmp_path/'bad.json'
    raw = dict(CONFIG)
    raw['robots'] = CONFIG['robots']+[dict(name='Two', magic=2026122499, symbols=['AUDUSD.pro', 'NZDUSD.pro'],
                                           currencies=['USD'])]
    bad.write_text(json.dumps(raw))
    for extra in (('--config', str(bad)), ('--config', str(tmp_path/'missing.json'))):
        proc = publish(tmp_path, '--once', *extra)
        assert proc.returncode == 2 and (tmp_path/'shared-stop-budget-v3.tsv').read_text() == 'DISABLED\n'
    (tmp_path/'native.json').write_text('{')
    proc = publish(tmp_path, '--once')
    assert proc.returncode == 2 and (tmp_path/'shared-stop-budget-v3.tsv').read_text() == 'DISABLED\n'
    assert (tmp_path/'shared-stop-budget.tsv').read_text() == 'SBG2 sentinel\n'


def test_v3_commissioning_is_separate_from_sbg2_and_never_repeats(tmp_path):
    bridge = tmp_path/'dashboard-v1'
    bridge.mkdir()
    (bridge/'shared-stop-journal.bin').write_bytes(b'sbg2 journal')
    old_marker = tmp_path/'dashboard-v1.shared-stop-62644067-commissioned.bin'
    old_marker.write_bytes(b'sbg2 marker')
    native_export(bridge/'native.json', pending=[dict(ticket=12, magic=2026122007, symbol='EURUSD.pro', type=4,
                                                      price_open=1.09, sl=1.08, volume_current=.1)])
    journal = bridge/'shared-stop-journal-v3.bin'
    marker = tmp_path/'dashboard-v1.shared-stop-v3-62644067-commissioned.bin'
    assert publish(bridge, '--initialize-journal').returncode == 2 and not journal.exists() and not marker.exists()
    native_export(bridge/'native.json')
    created = publish(bridge, '--initialize-journal')
    assert created.returncode == 0, created.stderr
    assert struct.unpack('<134q', journal.read_bytes()) == (202612240301,)+(0,)*133
    assert struct.unpack('<q', marker.read_bytes()) == (202612240301,)
    assert (bridge/'shared-stop-journal.bin').read_bytes() == b'sbg2 journal' and old_marker.read_bytes() == b'sbg2 marker'
    assert not (bridge/'shared-stop-budget-v3.tsv').exists()
    journal.write_bytes(b'uncertain old record')
    assert publish(bridge, '--initialize-journal').returncode == 2 and journal.read_bytes() == b'uncertain old record'
    journal.unlink()
    assert publish(bridge, '--initialize-journal').returncode == 2 and not journal.exists()


def publisher_now(tmp_path):
    return json.loads((tmp_path/'native.json').read_text())['captured_utc_ms']


def publisher(tmp_path, config, snapshot=None):
    import importlib.util
    spec = importlib.util.spec_from_file_location('publisher_v3', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Publisher(tmp_path, config, snapshot)


def test_v3_publisher_reloads_the_registry_at_every_cycle(tmp_path):
    base = time.time_ns()//1_000_000_000*1000
    native_export(tmp_path/'native.json', now=base-60_000)
    config = tmp_path/'list.json'
    config.write_text(json.dumps(CONFIG))
    pub = publisher(tmp_path, config)
    assert pub.publish_once() == 0
    wire = (tmp_path/'shared-stop-budget-v3.tsv').read_text().splitlines()
    assert wire[0].endswith('\t3') and wire[1].endswith('\t1333333')
    raw = dict(CONFIG)
    raw['robots'] = CONFIG['robots'] + [dict(name='USDJPYForward', magic=2026122401, symbols=['USDJPY.pro'],
                                             currencies=['USD', 'JPY'])]
    config.write_text(json.dumps(raw))
    # The demo export advances between cycles; a new table at the same stamp is refused by design.
    native_export(tmp_path/'native.json', now=base-30_000)
    assert pub.publish_once() == 0
    wire = (tmp_path/'shared-stop-budget-v3.tsv').read_text().splitlines()
    assert wire[0].endswith('\t4') and wire[4] == '2026122401\tUSDJPY.pro\t1000000'
    assert wire[1] == '2026122010\tGOLD.pro\t1000000'


def test_v3_publisher_recovers_after_an_invalid_list(tmp_path):
    native_export(tmp_path/'native.json')
    config = tmp_path/'list.json'
    config.write_text(json.dumps(CONFIG))
    pub = publisher(tmp_path, config)
    assert pub.publish_once() == 0
    raw = dict(CONFIG)
    raw['robots'] = CONFIG['robots'] + [dict(name='Two', magic=2026122499, symbols=['AUDUSD.pro', 'NZDUSD.pro'],
                                             currencies=['USD'])]
    config.write_text(json.dumps(raw))
    assert pub.publish_once() == 2 and (tmp_path/'shared-stop-budget-v3.tsv').read_text() == 'DISABLED\n'
    config.write_text(json.dumps(CONFIG))
    assert pub.publish_once() == 0
    assert (tmp_path/'shared-stop-budget-v3.tsv').read_text().splitlines()[0].endswith('\t3')


def test_v3_reader_snapshot_survives_a_registry_change(tmp_path):
    now = native_export(tmp_path/'native.json')
    config = tmp_path/'list.json'
    config.write_text(json.dumps(CONFIG))
    pub = publisher(tmp_path, config)
    assert pub.publish_once() == 0
    raw = dict(CONFIG)
    raw['robots'] = CONFIG['robots'] + [dict(name='USDJPYForward', magic=2026122401, symbols=['USDJPY.pro'],
                                             currencies=['USD', 'JPY'])]
    config.write_text(json.dumps(raw))
    native_export(tmp_path/'native.json', now=now-60_000)
    assert pub.publish_once() == 2 and (tmp_path/'shared-stop-budget-v3.tsv').read_text() == 'DISABLED\n'


def test_live_demo_registry_is_valid_for_the_shared_budget():
    live = json.loads((ROOT/'configs/portfolio-observer.demo.json').read_text())
    reg = parse_registry(live)
    table = members(reg)
    assert 1 <= len(table) <= 8 and len(table) == len(reg.robots)
    assert {r.name for r in reg.robots} >= {'GoldForward', 'EURUSDForward', 'GBPUSDForward'}


FTMO_ID = (1515681600, 'FTMO-Demo', 'FTMO/US-DST')
FTMO_SCOPE = BudgetScope(1515681600, 'FTMO-Demo', 'USD')


def _ftmo_registry(rows):
    return parse_registry({'login': 1515681600, 'server': 'FTMO-Demo', 'timezone': 'FTMO/US-DST',
                           'since': '2026-12-25T00:00:00+02:00', 'conversion_symbols': ['EURUSD'],
                           'robots': rows}, expected=FTMO_ID)


def test_members_accept_multiple_magics():
    reg = _ftmo_registry([{'name': 'F', 'magic': 2026122010, 'symbols': ['XAUUSD'], 'currencies': ['USD']},
                          {'name': 'B', 'magics': [2026123001, 2026123002, 2026123003],
                           'symbols': ['XAUUSD'], 'currencies': ['USD']}])
    got = members(reg, scope=FTMO_SCOPE)
    assert list(got) == [(2026122010, 'XAUUSD'), (2026123001, 'XAUUSD'),
                         (2026123002, 'XAUUSD'), (2026123003, 'XAUUSD')]


def test_members_rejects_short_magic_in_multi_robot():
    reg = _ftmo_registry([{'name': 'B', 'magics': [987], 'symbols': ['XAUUSD'], 'currencies': ['USD']}])
    with pytest.raises(ValueError, match='10 chiffres'):
        members(reg, scope=FTMO_SCOPE)


FTMO25 = BudgetScope(1515681600, 'FTMO-Demo', 'USD', max_robots=25)
FTMO8PCT = BudgetScope(1515681600, 'FTMO-Demo', 'USD', max_robots=25, cap_units=8_000_000)


def _rows(n, base=2027_12_30_00):
    return [dict(name=f'ManArmry{k:02d}', magic=base + k, symbols=[f'PAIR{k:02d}USD'],
                 currencies=['USD']) for k in range(1, n + 1)]


def test_scope_capacity_extends_the_member_limit():
    """Le plafond devient une propriété du scope : 9 par défaut, 25 déclaré pour FTMO."""
    reg = _ftmo_registry(_rows(10))
    with pytest.raises(ValueError):
        members(reg)
    owners = members(reg, scope=FTMO25)
    assert len(owners) == 10


def test_ftmo_capacity_accepts_twenty_five_owners_with_two_digit_wire():
    """Option 1 (26/12) : 25 propriétaires, plafond 4 000 000 inchangé, fil à deux chiffres."""
    reg = _ftmo_registry(_rows(25))
    owners = members(reg, scope=FTMO25)
    assert len(owners) == 25
    assert neutral_units(25, 25) == 160_000 and unit_bounds(25, 25) == (112_000, 208_000)
    trades = tuple(ClosedTrade(f'ManArmry{k:02d}', 7000 + j * 40 + k, WEEK - j * 10_000 - 5, 0.0, 100.0)
                   for k in range(1, 26) for j in range(1, 21))
    ledger = replace(Ledger(10_000, 'USD', trades, (), (), (), {}),
                     history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    rep = evaluate(reg, ledger, None, NOW)
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER, scope=FTMO25)
    assert budget.mode == 'neutral' and len(budget.targets) == 25
    assert set(budget.targets.values()) == {160_000}
    wire = encode_budget(budget, scope=FTMO25)
    assert wire.splitlines()[0].split('\t')[8] == '25'
    (magic, symbol), _ = next(iter(owners.items()))
    assert BudgetReader(owners, scope=FTMO25).accept(wire, NOW, magic, symbol, broker_now_ms=BROKER) == 160_000


def test_scope_ceiling_refuses_twenty_six_owners():
    with pytest.raises(ValueError):
        members(_ftmo_registry(_rows(26)), scope=FTMO25)
    with pytest.raises(ValueError):
        neutral_units(26, 25)
    with pytest.raises(ValueError):
        unit_bounds(0, 25)


def test_scope_cap_units_overrides_the_shared_cap():
    """Plafond FTMO 8 % (26/12) : 333 333 par identifiant sur 24, fil 8000000 ; OANDA inchangé."""
    reg = _ftmo_registry(_rows(24))
    owners = members(reg, scope=FTMO8PCT)
    assert neutral_units(24, 25, 8_000_000) == 333_333
    assert neutral_units(24, 25) == 166_666                     # OANDA : plafond global inchangé
    trades = tuple(ClosedTrade(f'ManArmry{k:02d}', 7000 + j * 40 + k, WEEK - j * 10_000 - 5, 0.0, 100.0)
                   for k in range(1, 25) for j in range(1, 21))
    ledger = replace(Ledger(10_000, 'USD', trades, (), (), (), {}),
                     history_coverage=HistoryCoverage(reg.since_ms, NOW, True))
    rep = evaluate(reg, ledger, None, NOW, reference_budget_pct=8.0)
    budget = build_budget(reg, rep, NOW, broker_ms=BROKER, scope=FTMO8PCT)
    assert budget.mode == 'neutral' and set(budget.targets.values()) == {333_333}
    assert sum(budget.targets.values()) <= 8_000_000
    wire = encode_budget(budget, scope=FTMO8PCT)
    assert wire.splitlines()[0].split('\t')[5] == '8000000'
    (magic, symbol), _ = next(iter(owners.items()))
    assert BudgetReader(owners, scope=FTMO8PCT).accept(wire, NOW, magic, symbol, broker_now_ms=BROKER) == 333_333
    # Un fil 4 000 000 est refusé par un lecteur configuré 8 000 000 (et inversement).
    with pytest.raises(ValueError):
        BudgetReader(owners, scope=FTMO8PCT).accept(encode_budget(
            replace(budget, cap_units=4_000_000, targets={k: 166_666 for k in budget.targets}), scope=FTMO8PCT),
            NOW, magic, symbol, broker_now_ms=BROKER)
