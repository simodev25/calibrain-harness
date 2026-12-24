from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = ROOT/'mql5/Include/OpenCode'


def test_native_lot_floor_retains_budget_for_both_live_eur_stops(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        // EUR account 10k, 0.666666% share, 100 EUR risk per lot.
        double first=SBGVolume(10000,0,0,666666,1.0,100,.01,.01);
        assert(std::abs(first-.66)<1e-8);
        // First stop and both other robots are still reserved. Never raise to minimum lot.
        assert(SBGVolume(10000,198,66,666666,1.0,100,.01,.01)==0);
        // Confirming removal of EUR's first stop frees the risk; unchanged other legs still count.
        assert(std::abs(SBGVolume(10000,132,0,666666,1.0,100,.01,.01)-.66)<1e-8);
        // Unrelated positions can use the global budget even when this robot has no risk.
        assert(std::abs(SBGVolume(10000,195,0,666666,1.0,100,.01,.01)-.05)<1e-8);
        assert(SBGVolume(10000,195,0,666666,1.0,100,.1,.1)==0);
        assert(SBGVolume(10000,0,0,666666,1.0,0,.01,.01)==0);
    }
    ''')


def test_partial_pending_keeps_initial_volume_until_all_fills_are_accounted_for(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        assert(SBGWorkingVolume(1.0,.4)==1.0);
        assert(SBGWorkingVolume(1.0,0)==1.0);
        assert(SBGWorkingVolume(1.0,1.1)==0);
        // The order disappeared; history expects 1 lot, but only 0.4 is visible.
        assert(!SBGVolumeReconciled(1.0,.4,.4,0,.4));
        // History has caught up but the live position still has only the first fill.
        assert(!SBGVolumeReconciled(1.0,1.0,1.0,0,.4));
        assert(SBGVolumeReconciled(1.0,1.0,1.0,.6,.4));
        assert(SBGVolumeReconciled(1.0,1.0,1.0,1.0,0));
    }
    ''')


def test_eur_can_arm_both_sides_without_the_first_taking_the_whole_share(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        assert(std::abs(SBGVolume(10000,0,0,666666,1.,100.,.01,.01,true)-.33)<1e-8);
        assert(std::abs(SBGVolume(10000,33,33,666666,1.,100.,.01,.01,true)-.33)<1e-8);
        assert(std::abs(SBGVolume(10000,195,33,666666,1.,100.,.01,.01,true)-.05)<1e-8);
        assert(SBGVolume(10000,0,0,666666,1.,100.,.34,.01,true)==0);
    }
    ''')


def test_a_same_side_stop_is_never_an_available_slot(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        assert(!SBGCompatibleStop(true,true,true));
        assert(!SBGCompatibleStop(true,false,false));
        assert(SBGCompatibleStop(true,true,false));
        assert(!SBGCompatibleStop(false,true,false));
    }
    ''')


def test_clock_rewind_does_not_extend_running_guard_allocation(tmp_path):
    run_math(tmp_path, r'''
    int main() {
        constexpr long start=1797977700000;
        assert(SBGClockValid(start,start+1000,1900));
        assert(!SBGClockValid(start,start-1000,2000));
        assert(!SBGClockValid(start,start+3000,6000));
    }
    ''')


def run_math(tmp_path, main):
    cxx = shutil.which('c++')
    if not cxx:
        pytest.skip('no C++ compiler for shared MQL5 calculation header')
    path = tmp_path/'risk.cpp'
    path.write_text(r'''
    #include <cassert>
    #include <cmath>
    #include "SharedStopBudgetMath.mqh"
    ''' + main, encoding='utf-8')
    binary = tmp_path/'risk'
    subprocess.run([cxx,'-std=c++11','-I',str(INCLUDE),str(path),'-o',str(binary)],
                   check=True, capture_output=True, text=True, timeout=15)
    subprocess.run([str(binary)], check=True, timeout=8)


@pytest.mark.parametrize(('expert','send'), [('GoldForward','g_trade.PositionOpen'), ('EURUSDForward','g_trade.BuyStop'),
                                               ('GBPUSDForward','g_trade.Buy(')])
def test_ea_dispatch_boundaries_require_lock_before_send_and_default_to_legacy(expert, send):
    code = (ROOT/f'mql5/Experts/OpenCode/{expert}/{expert}.mq5').read_text()
    candidate = code.index('g_shared_budget.Begin(')
    assert 'InpSharedStopBudget=false' in code and candidate < code.index(send, candidate)
    assert code.index('g_shared_budget.Complete(', candidate) > code.index(send, candidate)
    assert code.count('g_shared_budget.Begin(')==1
    init = code[code.index('int OnInit()'):code.index('return INIT_SUCCEEDED;', code.index('int OnInit()'))]
    assert 'if(InpSharedStopBudget) SBGLogConfigured(' in init


def test_native_journal_refuses_uncertain_reentry_and_never_uses_shared_files():
    code = (INCLUDE/'SharedStopBudget.mqh').read_text()
    assert 'FILE_COMMON' not in code and 'FILE_SHARE_WRITE' not in code
    begin = code.split('double Begin(',1)[1].split('void Complete(',1)[0]
    assert 'MarkUncertain()' in begin and 'journal.Uncertain()' in begin
    assert 'Flush' in code and 'MQLInfoInteger(MQL_TESTER)' in code
