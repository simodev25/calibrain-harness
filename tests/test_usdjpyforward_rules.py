"""Tokyo Nikkei v0.1 + filtre dollar : règles partagées et EA USDJPYForward."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
EA_DIR = ROOT/'mql5/Experts/OpenCode/USDJPYForward'
INCLUDE = ROOT/'mql5/Include/OpenCode'


def run_rules(tmp_path, main):
    cxx = shutil.which('c++')
    if not cxx:
        pytest.skip('no C++ compiler for the shared rule header')
    path = tmp_path/'rules.cpp'
    path.write_text('#include <cassert>\n#include <cmath>\n#include <cstdio>\n'
                    '#include "TokyoRules.mqh"\n' + main, encoding='utf-8')
    binary = tmp_path/'rules'
    subprocess.run([cxx, '-std=c++11', '-Wall', '-Wextra', '-I', str(EA_DIR), str(path), '-o', str(binary)],
                   check=True, capture_output=True, text=True, timeout=20)
    return subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=10).stdout


def test_tokyo_anchors_match_the_frozen_research_window(tmp_path):
    run_rules(tmp_path, r'''
    int main() {
        long lo,hi;
        // Hiver : 09:15 Tokyo = 01:15 serveur ; ete : 02:15 serveur ; ecart 15 minutes.
        assert(TokyoAnchors(TROrdinal(2026,1,5),lo,hi) && lo==(long)(TROrdinal(2026,1,5)+1*3600+15*60)*1000);
        assert(TokyoAnchors(TROrdinal(2026,7,1),lo,hi) && lo==(long)(TROrdinal(2026,7,1)+2*3600+15*60)*1000);
        assert(hi-lo==900000);
        // Week-end, feries du Cabinet, 1-3 janvier et 31 decembre : aucune fenetre.
        assert(!TokyoAnchors(TROrdinal(2026,1,4),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2026,5,6),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2026,1,2),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2026,12,31),lo,hi));
        // Un jour ouvre ordinaire reste ouvert.
        assert(TokyoAnchors(TROrdinal(2026,12,24),lo,hi));
    }
    ''')


def test_signal_requires_both_usdjpy_and_nikkei_agreement(tmp_path):
    run_rules(tmp_path, r'''
    int main() {
        assert(TokyoSignal(7,3)==1 && TokyoSignal(-7,-3)==-1);
        assert(TokyoSignal(7,-3)==0 && TokyoSignal(-7,3)==0);
        assert(TokyoSignal(0,3)==0 && TokyoSignal(7,0)==0 && TokyoSignal(0,0)==0);
    }
    ''')


def test_dollar_gate_alignment_rules(tmp_path):
    run_rules(tmp_path, r'''
    int main() {
        assert(TRAligned(10000,9000,9000));
        assert(TRAligned(10000,9000,7000));
        assert(!TRAligned(10000,10000,9000));      // pas strictement avant la borne
        assert(!TRAligned(10000,4999,5000));       // retard > 5 s
        assert(!TRAligned(10000,9000,6000));       // ecart EUR/GBP > 2 s
    }
    ''')


def test_dollar_residual_sign_and_rejects(tmp_path):
    run_rules(tmp_path, r'''
    int main() {
        double v=0;
        assert(TRResidual(150.0,150.3,1.10,1.1005,1.30,1.3005,v) && v>0);
        assert(TRResidual(150.3,150.0,1.1005,1.10,1.3005,1.30,v) && v<0);
        assert(TRResidual(150.0,150.3,1.10,1.099,1.30,1.299,v) && v>0);   // le dollar porte le mouvement
        assert(!TRResidual(0,150.3,1.10,1.10,1.30,1.30,v) && v==0);
        assert(!TRResidual(150.0,-1,1.10,1.10,1.30,1.30,v) && v==0);
    }
    ''')


def test_ea_keeps_the_guard_and_never_gates_exits():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert '#include <OpenCode/SharedStopBudgetV3.mqh>' in code
    assert 'InpSharedStopBudget' in code and 'g_shared_budget.Begin(' in code and 'g_shared_budget.Complete(' in code
    entry = code[code.index('g_shared_budget.Begin('):]
    assert entry.index('g_shared_budget.Begin(') < entry.index('PositionOpen')
    assert entry.index('g_shared_budget.Complete(') > entry.index('PositionOpen')
    # Les sorties ne dependent jamais du garde.
    close = code[code.index('void CloseDuePositions'):code.index('void OnTick')]
    assert 'g_shared_budget' not in close and 'PositionClose' in close
    # Un seul ordre par jour bancaire : la decision est prise une fois par jour.
    assert 'g_decided' in code


def test_ea_reuses_the_frozen_rules_and_calendar():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    for needle in ('TokyoAnchors(', 'TokyoSignal(', 'TRAligned(', 'TRResidual('):
        assert needle in code, needle
    assert (EA_DIR/'JapanHolidays.mqh').read_bytes() == \
           (ROOT/'mql5/releases/TokyoNikkei-v0.1-filtre-dollar/JapanHolidays.mqh').read_bytes()
    assert 'InpStopPips = 20' in code and 'InpHoldMinutes = 15' in code
    assert 'JP225.pro' in code and 'EURUSD.pro' in code and 'GBPUSD.pro' in code
    assert 'InpMagic = 2026122401' in code


def test_preset_matches_the_qualified_research_settings():
    preset = (ROOT/'mql5/Presets/USDJPYForward.set').read_text()
    settings = {row.split('=')[0]: row.split('||')[0].split('=')[1]
                for row in preset.splitlines() if row.startswith('Inp')}
    assert settings['InpRiskPercent'] == '0.50'
    assert settings['InpAllowChart'] == 'true'
    assert settings['InpSharedStopBudget'] == 'true'
    assert settings['InpMagic'] == '2026122401'
    assert settings['InpStopPips'] == '20' and settings['InpHoldMinutes'] == '15'


def test_holiday_calendar_covers_2027_and_refuses_beyond(tmp_path):
    run_rules(tmp_path, r'''
    int main() {
        long lo,hi;
        // 2027 : liste officielle du Cabinet, jour de remplacement du 22 mars compris.
        assert(!TokyoAnchors(TROrdinal(2027,1,11),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2027,2,11),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2027,3,22),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2027,5,4),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2027,11,23),lo,hi));
        assert(TokyoAnchors(TROrdinal(2027,1,12),lo,hi));
        assert(TokyoAnchors(TROrdinal(2027,3,23),lo,hi));
        // Hors couverture : refus, jamais de ferie suppose.
        assert(!TokyoAnchors(TROrdinal(2028,1,4),lo,hi));
        assert(!TokyoAnchors(TROrdinal(2027,12,31),lo,hi));
    }
    ''')


def test_ea_forces_the_guard_and_pins_the_demo_account():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'bool GuardRequired()' in code and 'InpSharedStopBudget || !IsTester()' in code
    assert code.count('if(GuardRequired())') == 3, code.count('if(GuardRequired())')
    # Le garde ne doit plus pouvoir etre contourne par un parametre sur graphique.
    assert 'if(InpSharedStopBudget)\n     {\n      lots=g_shared_budget.Begin(' not in code
    assert 'bool ChartAuthorised()' in code
    for needle in ('ACCOUNT_LOGIN)==62644067', 'OANDATMS-MT5', 'ACCOUNT_TRADE_MODE_DEMO',
                   'ACCOUNT_MARGIN_MODE_RETAIL_HEDGING', 'ACCOUNT_CURRENCY)=="EUR"',
                   'InpMagic==2026122401', 'InpRiskPercent<=0.50'):
        assert needle in code, needle
    # Les symboles de controle doivent etre exacts, pas seulement de meme devise.
    assert 'InpIndexSymbol=="JP225.pro"' in code
    assert 'InpControlEUR=="EURUSD.pro"' in code and 'InpControlGBP=="GBPUSD.pro"' in code
    assert 'if(!IsTester() && !ChartAuthorised())' in code or ('!ChartAuthorised()' in code and 'if(!IsTester())' in code)


def test_ea_derives_the_exit_from_broker_state_so_a_restart_cannot_lose_it():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'g_flat_ms' not in code
    assert 'void CloseDuePositions(const long now_ms)' in code
    assert 'PositionsTotal()' in code and 'PositionGetTicket(i)' in code
    assert 'POSITION_TIME_MSC' in code and 'POSITION_TIME' in code
    # La fermeture vise le ticket du robot, pas la premiere position du symbole.
    assert 'PositionClose((ulong)PositionGetInteger(POSITION_TICKET))' in code
    assert 'PositionSelect(_Symbol)' not in code
    assert 'int OwnPositions()' in code


def test_ea_consumes_the_session_once_per_tokyo_day():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'bool DayAlreadyTraded(const datetime day_start)' in code
    assert 'HistorySelect(day_start,TimeCurrent())' in code
    assert 'DEAL_ENTRY_IN' in code and 'DEAL_MAGIC' in code and 'DEAL_SYMBOL' in code
    # Refus si l'historique est illisible, et controle juste avant l'envoi.
    assert code.count('DayAlreadyTraded(g_seen_day)') >= 2


def test_ea_converts_the_notional_cap_into_the_account_currency():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'void RefreshNotionalRate()' in code and 'double NotionalCapLots()' in code
    assert 'eq*10/100000.0' not in code
    assert 'ACCOUNT_CURRENCY' in code and 'g_eurusd_bid' in code
    # Aucune lecture de cotation EUR/USD en compte USD : la reference reste bit a bit la meme.
    assert 'if(currency=="USD") { g_eurusd_bid=1.0; return; }' in code
    # Le taux du jour est lu hors de la fenetre : jamais pendant la decision.
    assert code.count('SymbolInfoTick(InpControlEUR,fx)') == 1
    decision = code[code.index('g_agreed++;'):code.index('g_sent++;')]
    assert 'SymbolInfoTick(InpControlEUR' not in decision
    assert 'RefreshNotionalRate();' in code
    # Le plafond nul doit fermer la porte, pas ouvrir.
    assert 'const double cap=NotionalCapLots();' in code
    assert 'if(cap<=0) return 0;' in code


def test_ea_revalidates_the_window_and_sets_the_deviation():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'g_trade.SetDeviationInPoints(20);' in code
    before_send = code[code.index('g_sent++;') - 700:code.index('g_sent++;')]
    assert 'TimeCurrent()*1000>g_signal_ms+5000' in before_send


def test_ea_reports_the_admitted_risk_for_the_bench():
    code = (EA_DIR/'USDJPYForward.mq5').read_text()
    assert 'NK_SENT side=%d entry=%.3f stop=%.3f lots=%.2f loss=%.2f equity=%.2f' in code


def load_verifier():
    import importlib.util
    spec = importlib.util.spec_from_file_location('verify_usdjpyforward', ROOT/'scripts/verify-usdjpyforward-native.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def journal_line(day, clock, text):
    return f'CS\t0\t{clock}\tUSDJPYForward (USDJPY.pro,M15)\t{day} {clock}   {text}'


def sent(day, clock, side, entry, stop, lots, loss, equity):
    return journal_line(day, clock, f'NK_SENT side={side} entry={entry:.3f} stop={stop:.3f} '
                                    f'lots={lots:.2f} loss={loss:.2f} equity={equity:.2f}')


def counts(day, clock, **values):
    order = ('observed', 'fx_gaps', 'jp_gaps', 'timing_gaps', 'agreed', 'keep', 'skip', 'missing',
             'unsynced', 'sent', 'opened', 'errors', 'close_errors', 'closed_races')
    return journal_line(day, clock, 'NK_COUNTS ' + ' '.join(f'{k}={values[k]}' for k in order))


def deal(day, clock, direction, volume, price, profit='0.00'):
    return (f'{day} {clock}', 'USDJPY.pro', 'buy', direction, volume, price, '0.00', '0.00', profit, '10000.00')


def clean_run():
    journal = '\n'.join([
        sent('2026.01.07', '01:30:01', 1, 155.123, 154.923, 0.39, 19.80, 10000.0),
        sent('2026.01.08', '01:30:02', -1, 155.400, 155.600, 0.39, 19.70, 10000.0),
        journal_line('2026.01.09', '01:30:01', 'SBG entrée refusée : aucun volume autorisé dans le budget restant'),
        counts('2026.12.23', '23:59:58', observed=242, fx_gaps=3, jp_gaps=0, timing_gaps=1, agreed=4, keep=3,
               skip=0, missing=1, unsynced=0, sent=2, opened=2, errors=0, close_errors=0, closed_races=0),
    ])
    rows = [deal('2026.01.07', '01:30:01', 'in', '0.39', '155.123'),
            deal('2026.01.07', '01:45:01', 'out', '0.39', '155.180', '2.00'),
            deal('2026.01.08', '01:30:02', 'in', '0.39', '155.400'),
            deal('2026.01.08', '01:45:03', 'out', '0.39', '155.350', '1.90')]
    return rows, journal


def test_guarded_run_audit_accepts_a_clean_run():
    module = load_verifier()
    rows, journal = clean_run()
    module.audit_guarded_run(rows, journal)


def test_guarded_run_audit_rejects_an_oversized_risk():
    module = load_verifier()
    rows, journal = clean_run()
    journal = journal.replace('loss=19.80', 'loss=120.00')
    with pytest.raises(AssertionError, match='risque'):
        module.audit_guarded_run(rows, journal)


def test_guarded_run_audit_rejects_a_wrong_stop_distance():
    module = load_verifier()
    rows, journal = clean_run()
    journal = journal.replace('stop=154.923', 'stop=155.000')
    with pytest.raises(AssertionError, match='stop'):
        module.audit_guarded_run(rows, journal)


def test_guarded_run_audit_rejects_a_lost_timed_exit():
    module = load_verifier()
    rows, journal = clean_run()
    rows = [rows[0], deal('2026.01.07', '02:10:01', 'out', '0.39', '155.180', '2.00'), rows[2], rows[3]]
    with pytest.raises(AssertionError, match='sortie'):
        module.audit_guarded_run(rows, journal)


def test_guarded_run_audit_rejects_an_unpaired_entry():
    module = load_verifier()
    rows, journal = clean_run()
    with pytest.raises(AssertionError, match='apparie'):
        module.audit_guarded_run(rows + [deal('2026.02.02', '01:30:01', 'in', '0.39', '150.000')], journal)


def test_verifier_separates_strict_data_from_the_exploratory_run():
    module = load_verifier()
    assert module.substitutions_allowed(False) is True   # essai exploratoire assume la substitution du mois courant
    assert module.substitutions_allowed(True) is False    # rejeu strict : toute substitution est une erreur
    source = (ROOT/'scripts/verify-usdjpyforward-native.py').read_text()
    assert '--strict-data' in source
    assert "out/'data-effective.sha256'" in source


def test_verifier_compares_the_dollar_filter_between_the_two_runs():
    module = load_verifier()
    reference = '\n'.join([
        journal_line('2026.01.07', '01:30:01', 'TR_DECISION keep side=1 anchors=1,2 ticks=1,2,3,4 mids=0 usd=0 residual=1'),
        journal_line('2026.01.08', '01:30:01', 'TR_DECISION skip side=-1 anchors=1,2 ticks=1,2,3,4 mids=0 usd=0 residual=-1'),
    ])
    guarded = reference + '\n' + journal_line('2026.01.07', '01:30:01',
                                              'TR_DECISION keep side=1 anchors=1,2 ticks=1,2,3,4 mids=0 usd=0 residual=1')
    assert module.retained_days(reference) == {('2026.01.07', '1')}
    assert module.retained_days(guarded) == module.retained_days(reference)
    assert module.retained_days(guarded + '\n' + journal_line(
        '2026.02.03', '01:30:01', 'TR_DECISION keep side=1 anchors=1,2 ticks=1,2,3,4 mids=0 usd=0 residual=1')) != \
        module.retained_days(reference)
