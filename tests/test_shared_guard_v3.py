"""Registry-driven shared stop guard (SBG3): native calculation and guard structure."""
from pathlib import Path
import shutil
import subprocess

import pytest

from ctb.portfolio_observer.shared_budget import neutral_units, unit_bounds

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ROOT/'mql5/Include/OpenCode'


def run_math(tmp_path, main):
    cxx = shutil.which('c++')
    if not cxx:
        pytest.skip('no C++ compiler for shared MQL5 calculation header')
    path = tmp_path/'risk.cpp'
    path.write_text('#include <cassert>\n#include <cmath>\n#include <cstdio>\n'
                    '#include "SharedStopBudgetMathV3.mqh"\n' + main, encoding='utf-8')
    binary = tmp_path/'risk'
    subprocess.run([cxx, '-std=c++11', '-Wall', '-Wextra', '-I', str(INCLUDE), str(path), '-o', str(binary)],
                   check=True, capture_output=True, text=True, timeout=15)
    return subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=8).stdout


def test_native_bounds_match_python_for_every_robot_count(tmp_path):
    out = run_math(tmp_path, r'''
    int main() {
        for(int n=0;n<=10;n++) {
            int low=-1,high=-1;
            const bool ok=SBGUnitBounds(n,low,high);
            std::printf("%d %d %d %d %d\n",n,(int)ok,SBGNeutralUnits(n),low,high);
        }
    }
    ''')
    for line in out.splitlines():
        n, ok, neutral, low, high = map(int, line.split())
        if 1 <= n <= 9:
            assert ok == 1 and neutral == neutral_units(n) and (low, high) == unit_bounds(n), line
        else:
            assert ok == 0 and neutral == 0, line


def test_room_accepts_shares_of_any_registered_count(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        assert(std::abs(SBGRoom(10000,0,0,800000)-80.0)<1e-9);
        assert(std::abs(SBGRoom(10000,0,0,4000000)-400.0)<1e-9);
        assert(std::abs(SBGRoom(10000,300,0,800000)-80.0)<1e-9);
        assert(std::abs(SBGRoom(10000,360,0,800000)-40.0)<1e-9);
        assert(SBGRoom(10000,0,0,0)==0);
        assert(SBGRoom(10000,0,0,4000001)==0);
    }
    ''')


def test_three_robot_volumes_are_unchanged(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        assert(std::abs(SBGVolume(10000,0,0,1333333,2.0,100,.01,.01)-1.33)<1e-8);
        assert(SBGVolume(10000,399.5,0,1333333,2.0,100,.01,.01)==0);
        assert(std::abs(SBGVolume(10000,264,0,1333333,2.0,100,.01,.01)-1.33)<1e-8);
        assert(std::abs(SBGVolume(10000,395,0,1333333,2.0,100,.01,.01)-.05)<1e-8);
        assert(std::abs(SBGVolume(10000,0,0,1333333,2.,100.,.01,.01,true)-.66)<1e-8);
        assert(std::abs(SBGVolume(10000,66,66,1333333,2.,100.,.01,.01,true)-.66)<1e-8);
        assert(SBGVolume(10000,0,0,1333333,2.,100.,.68,.01,true)==0);
        assert(SBGWorkingVolume(1.0,.4)==1.0 && SBGWorkingVolume(1.0,1.1)==0);
        assert(!SBGVolumeReconciled(1.0,.4,.4,0,.4) && SBGVolumeReconciled(1.0,1.0,1.0,.6,.4));
        assert(!SBGCompatibleStop(true,true,true) && SBGCompatibleStop(true,true,false));
        assert(SBGClockValid(1797977700000,1797977701000,1900) && !SBGClockValid(1797977700000,1797977699000,2000));
    }
    ''')


def test_four_robot_pending_stops_each_keep_half_of_the_share(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        // 0.50% of 10k = 50 EUR; two stops of 100 EUR per lot keep 25 EUR each.
        assert(std::abs(SBGVolume(10000,0,0,500000,1.,100.,.01,.01,true)-.25)<1e-8);
        assert(std::abs(SBGVolume(10000,25,25,500000,1.,100.,.01,.01,true)-.25)<1e-8);
        assert(SBGVolume(10000,50,50,500000,1.,100.,.01,.01,true)==0);
    }
    ''')


def guard_v3():
    return (INCLUDE/'SharedStopBudgetV3.mqh').read_text()


def test_pending_bracket_begins_with_the_split_flag():
    """Tripwire de déploiement : un EA à bracket pendings doit réclamer la moitié de part."""
    src = Path('/Users/mbensass/projetPreso/mt5/runs/mt5/2026-12-24-de30-sbg3-integration/src/DE30Forward.mq5').read_text()
    begin = src.split('void PlaceSide', 1)[1]
    assert 'g_trade.BuyStop' in begin and 'g_trade.SellStop' in begin, 'bracket pendings attendu'
    assert 'Begin((long)InpMagic,_Symbol,side,true,order.price,order.sl,lots)' in begin, \
        'wants_pending=true exigé pour un bracket à deux stops pendings (sinon seconde jambe refusée)'


def test_v3_guard_is_driven_by_the_allocation_table():
    import re
    code = guard_v3()
    assert '#include "SharedStopBudgetMathV3.mqh"' in code and '#define SBG3_MQH' in code
    for gone in ('SBGSlot', '466666', '666666', '"SBG2"', 'shared-stop-budget.tsv"', 'shared-stop-journal.bin"',
                 'shared-stop-owner-"', 'shared-stop-62644067-commissioned.bin'):
        assert gone not in code, gone
    assert not re.search(r'\b(gold|eur|gbp)\b', code)
    for needed in ('"SBG3"', 'shared-stop-budget-v3.tsv', 'shared-stop-journal-v3.bin',
                   'shared-stop-v3-62644067-commissioned.bin', 'shared-stop-owner-v3-', 'SBG_SEAL=202612240301',
                   'SBG_JOURNAL_HEADER=48', 'int SBGFind(', 'ulong SBGFingerprint(', 'SBGUnitBounds(',
                   'robot absent du registre', 'registry=SBG3'):
        assert needed in code, needed
    begin = code.split('double Begin(', 1)[1].split('void Complete(', 1)[0]
    assert ('reserve_split=(reserve_split_mode<0) ? wants_pending : (reserve_split_mode!=0);' in begin and
            'SBGFind(allocation,owner,instrument)' in begin)


def test_v3_guard_keeps_the_sbg2_safety_structure():
    code = guard_v3()
    assert 'FILE_COMMON' not in code and 'FILE_SHARE_WRITE' not in code
    begin = code.split('double Begin(', 1)[1].split('void Complete(', 1)[0]
    assert 'MarkUncertain()' in begin and 'journal.Uncertain()' in begin and 'SBGCommissioned()' in begin
    assert 'latest.stamp!=allocation.stamp' in begin and 'journal.Sequence(latest)' in begin
    assert 'Flush' in code and 'MQLInfoInteger(MQL_TESTER)' in code


def test_v3_qualification_covers_the_registry_cases():
    code = (ROOT/'mql5/tests/SharedStopBudgetV3Qualification.mq5').read_text()
    assert '#include <OpenCode/SharedStopBudgetV3.mqh>' in code
    for tag in ('three_robots', 'four_robots', 'five_robots', 'de30_neutral', 'absent_robot', 'four_robot_low_bound', 'below_four_robot_bound',
                'nine_rows', 'neutral_not_uniform', 'sbg2_refused', 'duplicate_row', 'over_cap',
                'same_stamp_other_table', 'v2_journal_refused', 'restart_keeps_uncertain', 'SBG_SELF_TEST_PASS v3'):
        assert tag in code, tag


def test_lab_copies_switch_only_the_guard_include():
    import importlib.util
    spec = importlib.util.spec_from_file_location('verify_v3', ROOT/'scripts/verify-shared-risk-v3-native.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for ea in ('GoldForward', 'EURUSDForward', 'GBPUSDForward'):
        original = (ROOT/f'mql5/Experts/OpenCode/{ea}/{ea}.mq5').read_text()
        copy = module.v3_source(ea)
        assert copy.count('#include <OpenCode/SharedStopBudgetV3.mqh>') == 1
        assert '#include <OpenCode/SharedStopBudget.mqh>' not in copy
        assert copy.replace('SharedStopBudgetV3.mqh', 'SharedStopBudget.mqh') == original
