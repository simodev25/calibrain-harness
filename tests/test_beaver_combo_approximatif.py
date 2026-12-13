"""Modèle de référence Python du Combo approximatif (miroir testable du MQL5).

Les fixtures viennent des exemples natifs déjà consignés :
- lot natif = solde réalisé × 0,0000116, au centième (BRANCHES.md §Règles communes) ;
- budget d'admission max(résa achat, résa vente + besoin) ≤ marge libre
  (COMBO_RECHERCHE_ETAT.md, exemple 2026.06.01 11:33:20) ;
- retrait 95 % : plus haut prix demandé, égalité → plus grand ticket
  (LOGIQUE_DECISION.md, exemple 2026.12.02 14:44:45).
"""
import pytest


# ---------------------------------------------------------------- Task 1 : marge

def test_lot_natif_rounds_to_centi():
    from research.ea_analysis.beaver.combo_model import lot_natif
    # 10 000 × 0,0000116 = 0,116 -> 0,12 au centième
    assert lot_natif(10000.0) == 0.12
    assert lot_natif(9999.89) == 0.12
    # 5 000 × 0,0000116 = 0,058 -> 0,06
    assert lot_natif(5000.0) == 0.06


def test_admit_refuses_when_budget_exceeded():
    from research.ea_analysis.beaver.combo_model import admit
    # 2026.06.01 11:33:20 : max(8269.11, 7861.71+2693.72)=10555.43 > 9999.89 -> refus
    assert admit(res_buy=8269.11, res_sell=7861.71, side=-1, need=2693.72,
                 free=9999.89) is False
    # sous le budget -> admis
    assert admit(res_buy=8269.11, res_sell=1861.71, side=-1, need=2693.72,
                 free=9999.89) is True


def test_admission_order_is_magic_ascending():
    from research.ea_analysis.beaver.combo_model import admission_order
    reqs = [dict(magic=989, need=700.0), dict(magic=945, need=700.0),
            dict(magic=962, need=700.0)]
    assert [r['magic'] for r in admission_order(reqs)] == [945, 962, 989]


def test_sweep_removes_highest_price_then_biggest_ticket():
    from research.ea_analysis.beaver.combo_model import sweep
    # 2026.12.02 14:44:45 : #27 3571.99, #28 3572.99, #29 3571.99 (toutes ventes)
    # -> #28 d'abord (prix le plus haut), puis #29 (égalité de prix, plus grand ticket).
    # Marges telles qu'un seul retrait ne ramène pas le côté sous 95 % de la marge libre.
    pend = [dict(ticket=27, magic=988, side=-1, price=3571.99, margin=5000.0),
            dict(ticket=28, magic=989, side=-1, price=3572.99, margin=5000.0),
            dict(ticket=29, magic=987, side=-1, price=3571.99, margin=5000.0)]
    removed = sweep(pend, free=10000.0, threshold=0.95)
    assert [r['ticket'] for r in removed] == [28, 29]


def test_sweep_stops_when_side_within_budget():
    from research.ea_analysis.beaver.combo_model import sweep
    pend = [dict(ticket=1, magic=988, side=-1, price=3600.0, margin=1000.0)]
    assert sweep(pend, free=10000.0, threshold=0.95) == []


# ---------------------------------------------------------------- Task 2 : UBS

def test_ubs_level_is_opposite_extreme_inset():
    from research.ea_analysis.beaver.combo_model import ubs_level
    # 96 M15 : le plus haut = 4000, le plus bas = 3900
    highs = [4000.0] + [3950.0] * 95
    lows = [3900.0] + [3950.0] * 95
    assert ubs_level(highs, lows, side=1, offset=200) == 3998.0   # achat : haut - 2 $
    assert ubs_level(highs, lows, side=-1, offset=100) == 3901.0  # vente : bas + 1 $


def test_ubs_level_only_uses_last_96_bars():
    from research.ea_analysis.beaver.combo_model import ubs_level
    highs = [9999.0] + [4000.0] + [3950.0] * 95   # le 9999 est hors fenêtre
    lows = [1.0] + [3900.0] + [3950.0] * 95
    assert ubs_level(highs, lows, side=1, offset=200) == 3998.0


def test_ubs_bracket_is_300_1000():
    from research.ea_analysis.beaver.combo_model import UBS_SL, UBS_TP
    assert (UBS_SL, UBS_TP) == (300, 1000)


def test_ubs_trail_and_market_close():
    from research.ea_analysis.beaver.combo_model import ubs_trail, ubs_market_close
    # achat : extrême favorable 4010, recul 0,80 $ -> stop candidat 4009,20
    assert ubs_trail(side=1, peak=4010.0, dist=0.80) == 4009.20
    # vente : extrême favorable 3990 -> stop candidat 3990,80
    assert ubs_trail(side=-1, peak=3990.0, dist=0.80) == 3990.80
    # clôture marché si le stop candidat est déjà dépassé
    assert ubs_market_close(side=1, price=4008.0, cand=4009.20) is True
    assert ubs_market_close(side=1, price=4009.5, cand=4009.20) is False


# ------------------------------------------------------------ Task 3 : Hoggy

def test_hoggy_bracket_table():
    from research.ea_analysis.beaver.combo_model import hoggy_bracket
    # signatures confirmées (BRANCHES.md / DECOMPOSITION_SCALPERS.md), en centimes
    assert hoggy_bracket(945) == (190, 1500)
    assert hoggy_bracket(947) == (220, 1400)
    assert hoggy_bracket(949) == (230, 1400)
    assert hoggy_bracket(950) == (180, 1600)
    assert hoggy_bracket(952) == (210, 1300)
    assert hoggy_bracket(953) == (180, 1600)   # jumelle de 950
    assert hoggy_bracket(951) == (200, 1500)   # jumelle de 959
    assert hoggy_bracket(959) == (200, 1500)


def test_hoggy_level_picks_nearest_pivot_and_insets_by_sl():
    from research.ea_analysis.beaver.combo_model import hoggy_level
    # achat : exec 3 600,00 $ ; deux sommets confirmés 3 605,00 et 3 603,00 ; SL 190 c
    lvl = hoggy_level([360500, 360300], exec_c=360000, side=1, sl_c=190)
    assert lvl == 360110                       # 3 603,00 - 1,90 $


def test_hoggy_level_rejects_pivot_out_of_band():
    from research.ea_analysis.beaver.combo_model import hoggy_level
    assert hoggy_level([370000], exec_c=360000, side=1, sl_c=190, band_c=675) is None


def test_hoggy_level_requires_level_ahead_of_executable():
    from research.ea_analysis.beaver.combo_model import hoggy_level
    # vente : exec 3 600,00 $ ; un plus-bas 3 595,00 -> niveau 3 596,90 (devant le bid)
    assert hoggy_level([359500], exec_c=360000, side=-1, sl_c=190) == 359690
    # un plus-bas 3 603,00 donnerait un niveau du mauvais côté -> refusé
    assert hoggy_level([360300], exec_c=360000, side=-1, sl_c=190) is None


# ---------------------------------------------------------------- Task 4 : 909

def test_magic_909_init_trade():
    from research.ea_analysis.beaver.combo_model import init_909
    t = init_909()
    assert t['magic'] == 909 and t['side'] == 1 and t['lot'] == 0.01
    assert t['sl_c'] == 108 and t['tp_c'] == 0


