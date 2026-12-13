"""Per-instrument live position sizing: valid volumes, gold unchanged."""
import pytest

from ctb.instrument import ECONOMICS, volume_for


def test_gold_volume_is_unchanged_by_the_per_instrument_rule():
    # The native gold convention: engine lot 100 -> 0.1 lot, factor 1.0.
    assert volume_for("GOLD.pro", 100, 1.0) == 0.1
    assert volume_for("GOLD.pro", 150, 1.0) == 0.15


def test_sol_volume_respects_its_coarse_step():
    # SOLUSD only trades in steps of 2.0; a raw 247 must land on the grid.
    vol = volume_for("SOLUSD", 100, 24.7)
    assert vol >= ECONOMICS["SOLUSD"]["volume_min"]
    assert (vol / ECONOMICS["SOLUSD"]["volume_step"]).is_integer()


def test_every_live_symbol_can_be_sized_and_passes_its_minimum():
    for symbol, factor in (("ETHUSD", 1.12), ("BTCUSD", 0.042), ("SOLUSD", 24.7),
                           ("US100.pro", 0.224), ("US500.pro", 1.2)):
        vol = volume_for(symbol, 100, factor)
        step = ECONOMICS[symbol]["volume_step"]
        assert vol >= ECONOMICS[symbol]["volume_min"], (symbol, vol)
        assert round(vol / step) * step == pytest.approx(vol, abs=1e-6), (symbol, vol)


def test_unknown_symbol_keeps_the_gold_convention():
    assert volume_for("NOTLISTED.pro", 100, 1.0) == 0.1
