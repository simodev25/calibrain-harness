"""Tests du comparateur journal EA ↔ natif (rapport d'écarts Combo approximatif)."""
from research.ea_analysis.beaver.gt_extract import Trade


def _trade(magic, side, t, px):
    return Trade(pos_id=0, magic=magic, side=side, open_time=t, open_px=px,
                 volume=0.12, close_time=0, close_px=0, reason='sl', net=0.0)


def test_branch_of():
    from research.ea_analysis.beaver.combo_gap import branch_of
    assert branch_of(987) == 'UBS' and branch_of(989) == 'UBS'
    assert branch_of(945) == 'Hoggy' and branch_of(959) == 'Hoggy'
    assert branch_of(962) == 'Titan' and branch_of(963) == 'Titan'
    assert branch_of(909) == '909'


def test_match_entries_pairs_by_magic_side_price_time():
    from research.ea_analysis.beaver.combo_gap import Record, match_entries
    native = [Record(945, -1, 1000, 360000)]
    ea = [Record(945, -1, 1060, 360050)]     # même magic/sens, +60 s, +50 c
    res = match_entries(native, ea, tol_s=120, tol_c=200)
    assert res['matched'] == 1 and not res['missing'] and not res['extra']


def test_match_entries_flags_extra_and_missing():
    from research.ea_analysis.beaver.combo_gap import Record, match_entries
    native = [Record(945, -1, 1000, 360000)]
    ea = [Record(946, -1, 1000, 360000)]     # autre magic -> extra
    res = match_entries(native, ea, tol_s=120, tol_c=200)
    assert res['matched'] == 0
    assert res['missing'] == [(945, -1, 1000, 360000)]
    assert res['extra'] == [(946, -1, 1000, 360000)]


def test_match_entries_price_out_of_tolerance_is_not_matched():
    from research.ea_analysis.beaver.combo_gap import Record, match_entries
    native = [Record(945, -1, 1000, 360000)]
    ea = [Record(945, -1, 1000, 360600)]     # +6 $ -> hors tolérance 2 $
    res = match_entries(native, ea, tol_s=120, tol_c=200)
    assert res['matched'] == 0 and res['extra']
