"""Tests du filtre JEV : extraction des candidats depuis le rapport testeur et règle figée."""
import importlib.util
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/'tests/fixtures/eurusdforward-nov2026-report.htm'


def load_module():
    import sys
    spec = importlib.util.spec_from_file_location('jev_gate_test', ROOT/'scripts/jev_gate_test.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules['jev_gate_test'] = module
    spec.loader.exec_module(module)
    return module


def test_parse_orders_extracts_the_six_november_candidates():
    m = load_module()
    candidates = m.parse_orders(FIXTURE.read_text(encoding='utf-16', errors='replace'))
    assert len(candidates) == 6, candidates
    filled = [c for c in candidates if c.filled]
    assert len(filled) == 2
    by_ticket_order = {c.entry: c for c in candidates}
    # ordre n°2 : buy stop posé 17:00:00, rempli 17:12:32
    long_first = by_ticket_order[1.12019]
    assert long_first.side == 'long' and long_first.filled
    assert long_first.sl == 1.11908 and long_first.tp == 1.12186
    assert long_first.decided_cet == '2026.11.09 17:12:32'
    assert long_first.horizon_min == 333  # 17:12:32 -> 22:45 (cap 16:45 NY), arrondi au supérieur
    # ordre n°8 : buy stop rempli 17:40:21
    long_second = by_ticket_order[1.09568]
    assert long_second.side == 'long' and long_second.filled
    assert long_second.sl == 1.09364 and long_second.tp == 1.09874
    assert long_second.horizon_min == 305


def test_parse_orders_keeps_unfilled_candidates_without_a_fill_time():
    m = load_module()
    candidates = m.parse_orders(FIXTURE.read_text(encoding='utf-16', errors='replace'))
    unfilled = [c for c in candidates if not c.filled]
    assert len(unfilled) == 4  # 1 annulé OCO (short) + 3 expirés
    assert all(c.decided_cet == c.placed_cet for c in unfilled)
    canceled_short = [c for c in unfilled if c.side == 'short' and c.entry == 1.11891]
    assert len(canceled_short) == 1
    assert canceled_short[0].sl == 1.12002 and canceled_short[0].tp == 1.11725
    assert canceled_short[0].horizon_min == 345  # posé 17:00:00 -> 22:45


def test_parse_orders_ignores_exit_orders_and_balance_row():
    m = load_module()
    candidates = m.parse_orders(FIXTURE.read_text(encoding='utf-16', errors='replace'))
    # les sorties market (« sell » à 0.00000) et la ligne « balance » ne sont pas des candidats
    assert all(c.entry > 0 for c in candidates)
    assert all('stop' in c.kind for c in candidates)


def test_sl_tp_bp_computed_from_the_state_last_price():
    m = load_module()
    sl_bp, tp_bp = m.sl_tp_bp(last_price=1.12019, sl=1.11908, tp=1.12186)
    assert sl_bp == 9.91  # (1.12019-1.11908)/1.12019 en bp, arrondi 2 décimales
    assert tp_bp == 14.91


def test_validates_reads_the_order_side_and_requires_strictly_positive_edge():
    """Schéma réel de ctb.kairos.parse : le bracket expose 'probs' (probe.json du 24/12)."""
    m = load_module()
    parsed = {'long_bracket': {'choice': 'target_first', 'probs': {'target_first': 0.55, 'stop_first': 0.30, 'neither': 0.15},
                               'confidence': 0.7},
              'short_bracket': {'choice': 'stop_first', 'probs': {'target_first': 0.30, 'stop_first': 0.55, 'neither': 0.15},
                                'confidence': 0.7}}
    assert m.validates(parsed, 'long') is True
    assert m.validates(parsed, 'short') is False
    tie = {'long_bracket': {'probs': {'target_first': 0.45, 'stop_first': 0.45, 'neither': 0.10}}}
    assert m.validates(tie, 'long') is False  # égalité : pas de validation
    missing = {'short_bracket': {'probs': {'target_first': 0.6, 'stop_first': 0.2, 'neither': 0.2}}}
    assert m.validates(missing, 'long') is False  # côté absent : refus, jamais de validation par défaut


def test_jev_116_is_registered_for_the_client():
    """Le constructeur de SystemOneClient exige spec == get(spec.model) : register_jev_116
    ajoute le modèle au runtime — le jeu exact du registre (contrat du harnais, 1.14/1.13)
    reste inchangé hors de cette fonction."""
    import sys
    sys.path.insert(0, str(ROOT))
    import ctb.models as cm
    m = load_module()
    with pytest.raises(ValueError):
        cm.get('typesafe/jev-1.16')  # hors registre sans enregistrement
    spec = m.register_jev_116()
    assert cm.get('typesafe/jev-1.16') is spec
    assert spec.model == 'typesafe/jev-1.16'
    assert spec.key_env == 'OPENROUTER_API_KEY'
    assert spec.label == 'Jev 1.16'
    del cm.MODELS['typesafe/jev-1.16']  # nettoyage : le registre du harnais reste 1.14/1.13


def _mini_bars():
    # 3 barres M1 synthétiques (UTC-ish, format CSV de l'exporteur)
    return ("time,open,high,low,close,tick_volume,spread_points\n"
            "2026.11.09 17:10:00,1.12000,1.12010,1.11990,1.11995,10,15\n"
            "2026.11.09 17:11:00,1.11995,1.12030,1.11990,1.12025,12,15\n"
            "2026.11.09 17:12:00,1.12025,1.12040,1.12010,1.12019,9,15\n").splitlines()


def test_load_bars_reads_the_exporter_csv():
    m = load_module()
    bars = m.load_bars(_mini_bars())
    assert len(bars) == 3
    assert bars[0].open == 1.12000 and bars[-1].close == 1.12019
    assert bars[1].spread_points == 15


def test_build_fx_state_uses_the_last_closed_bar_at_as_of():
    m = load_module()
    bars = m.load_bars(_mini_bars())
    # à 17:12:32 la barre M1 17:12 est en formation : le dernier M1 clôturé est 17:11
    state = m.build_fx_state(bars, as_of_cet=datetime(2026, 11, 9, 17, 12, 32))
    assert state['last_price'] == 1.12025
    assert state['instrument'].startswith('EURUSD.pro')
    assert state['session'] in ('asia', 'london', 'new_york', 'off_hours')
    assert 'm15' in state['recent'] and len(state['recent']['m15']) >= 1
    assert state['volatility']['atr15_pips'] > 0


def test_state_has_no_borrowed_anchor_even_when_the_question_references_one():
    """La question cite « historical_base_rates » : l'état CORRIGÉ (v2) répond par une
    note d'absence d'ancre — les fréquences d'autres études fuient des issues postérieures
    et contredisent le texte ANCHOR. (Remplace le test v1 qui épinglait l'ancre empruntée.)"""
    m = load_module()
    bars = m.load_bars(_mini_bars())
    state = m.build_fx_state(bars, as_of_cet=datetime(2026, 11, 9, 17, 12, 32),
                             trade_plan={'side': 'long', 'entry': 1.12019, 'sl': 1.11908,
                                         'tp': 1.12186, 'horizon_min': 333})
    assert 'historical_base_rates' not in state
    assert 'no historical base rates' in state['anchor_note']
    assert state['trade_plan'] == {'side': 'long', 'entry': 1.12019, 'sl': 1.11908,
                                   'tp': 1.12186, 'horizon_min': 333}


def test_summarize_crosses_candidates_answers_and_deals():
    m = load_module()
    cands = [m.Candidate('2026.11.09 17:00:00', '2026.11.09 17:12:32', 'buy stop', 'long', 1.1, 1.09, 1.11, True, 333),
             m.Candidate('2026.11.25 17:00:00', '2026.11.25 17:40:21', 'buy stop', 'long', 1.2, 1.19, 1.21, True, 305),
             m.Candidate('2026.11.10 17:00:00', '2026.11.10 17:00:00', 'sell stop', 'short', 1.15, 1.16, 1.14, False, 345)]
    answers = [{'candidate': {'decided_cet': '2026.11.09 17:12:32'}, 'verdict': False},
               {'candidate': {'decided_cet': '2026.11.25 17:40:21'}, 'verdict': True}]
    deals = [('2026.11.09 17:12:32', '', '', 'in', '1', '', '', '', '', ''),
             ('2026.11.09 20:38:34', '', '', 'out', '1', '', '0', '0', '133.28', ''),
             ('2026.11.25 17:40:21', '', '', 'in', '1', '', '', '', '', ''),
             ('2026.11.25 18:20:14', '', '', 'out', '1', '', '0', '0', '-50.00', '')]
    s = m.summarize(cands, answers, deals)
    assert s['unfiltered_net'] == 83.28
    assert s['filtered_net'] == -50.00  # le refus du 09/11 retire son gain ; le validé du 25/11 reste
    assert s['refuses'] == [('2026.11.09 17:12:32', 133.28)]
    assert s['n_filled'] == 2 and s['n_candidates'] == 3 and s['n_unfilled'] == 1


def test_state_v2_has_no_borrowed_anchor_and_unknown_zero_spread():
    """Corrections de la relecture : pas de fréquences empruntées (fuite d'issues postérieures
    + contradiction avec le texte ANCHOR) ; un spread de 0 (artefact du testeur) est inconnu."""
    m = load_module()
    bars = m.load_bars(_mini_bars())
    state = m.build_fx_state(bars, as_of_cet=datetime(2026, 11, 9, 17, 12, 32),
                             trade_plan={'side': 'long'})
    assert 'historical_base_rates' not in state
    assert state['trade_plan'] == {'side': 'long'}
    zero = [m.Bar(b.start, b.open, b.high, b.low, b.close, b.tick_volume, 0) for b in bars]
    state0 = m.build_fx_state(zero, as_of_cet=datetime(2026, 11, 9, 17, 12, 32))
    assert state0['spread_pips'] is None  # inconnu, pas une mesure


def test_state_refuses_a_stale_series_instead_of_silently_using_it():
    """Garde d'antiquité : au-delà de 30 min depuis la dernière barre clôturée, l'état est refusé
    (la panne de la sonde n°1 doit être impossible à reproduire en silence)."""
    m = load_module()
    bars = m.load_bars(_mini_bars())
    assert m.build_fx_state(bars, as_of_cet=datetime(2026, 11, 9, 17, 12, 32)) is not None
    assert m.build_fx_state(bars, as_of_cet=datetime(2026, 11, 9, 18, 0, 0)) is None


def test_summarize_never_counts_an_unanswered_fill_as_a_refusal():
    """Un trade rempli sans réponse archivée est 'unanswered' : exclu du total filtré et
    signalé par complete=False — une boucle interrompue ne peut pas ressembler à un refus."""
    m = load_module()
    cands = [m.Candidate('2026.11.09 17:00:00', '2026.11.09 17:12:32', 'buy stop', 'long', 1.1, 1.09, 1.11, True, 333),
             m.Candidate('2026.11.25 17:00:00', '2026.11.25 17:40:21', 'buy stop', 'long', 1.2, 1.19, 1.21, True, 305)]
    answers = [{'candidate': {'decided_cet': '2026.11.25 17:40:21'}, 'verdict': True}]
    deals = [('2026.11.09 17:12:32', '', '', 'in', '1', '', '', '', '', ''),
             ('2026.11.09 20:38:34', '', '', 'out', '1', '', '0', '0', '133.28', ''),
             ('2026.11.25 17:40:21', '', '', 'in', '1', '', '', '', '', ''),
             ('2026.11.25 18:20:14', '', '', 'out', '1', '', '0', '0', '-50.00', '')]
    s = m.summarize(cands, answers, deals)
    assert s['unanswered'] == ['2026.11.09 17:12:32']
    assert s['refuses'] == []
    assert s['taken'] == [('2026.11.25 17:40:21', -50.00)]
    assert s['filtered_net'] == -50.00
    assert s['complete'] is False
