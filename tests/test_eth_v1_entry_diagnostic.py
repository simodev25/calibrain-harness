import pytest

from ctb.eth_pilot_signal import Quote


def event(kind, side=1, **fields):
    return {"arm": "range", "kind": kind, "ms": 1000, "ref": "one",
            "session": "00–08", "side": side, **fields}


@pytest.mark.parametrize(("side", "entry", "final", "liquidation"), [
    (1, 100.1, (100.3, 100.5), 100.3),
    (-1, 99.9, (99.5, 99.7), 99.7),
])
def test_fixed_horizon_uses_original_fill_and_liquidation_side(side, entry, final, liquidation):
    from research.ea_analysis.scraper_gold.eth_v1_entry_diagnostic import EntryDiagnostic

    audit = EntryDiagnostic()
    audit.observe(Quote(1000, 99.9, 100.1),
                  [event("armed", side, risk=1, level=100), event("entry", side, price=entry)])
    adverse = (98.9, 99.1) if side == 1 else (101.0, 101.2)
    audit.observe(Quote(21_000, *adverse), [event("stop", side, net_r=-1.2)])
    audit.observe(Quote(41_000, *adverse), [])
    audit.observe(Quote(61_000, *final), [])
    result = audit.report()["range"]["horizons"]["1"]
    net = side * (liquidation - entry) - (liquidation + entry) / 20_000
    assert result["n"] == 1
    assert result["net_r"] == pytest.approx(net)
    assert result["paired_shadow_r"] == -1.2
    assert result["stopped_then_profitable"] == 1
    assert result["median_mae_r"] == pytest.approx(side * (entry - adverse[0 if side == 1 else 1]))


def test_quote_gap_makes_counterfactual_unknown_and_never_uses_resume_quote():
    from research.ea_analysis.scraper_gold.eth_v1_entry_diagnostic import EntryDiagnostic

    audit = EntryDiagnostic()
    audit.observe(Quote(1000, 99.9, 100.1),
                  [event("armed", risk=1, level=100), event("entry", price=100.1)])
    audit.observe(Quote(61_000, 109, 110), [])
    report = audit.report()["range"]
    assert report["entries"] == 1
    assert all(x["n"] == 0 and x["missing"] == 1 and x["net_r"] is None
               for x in report["horizons"].values())


def test_fixed_horizon_never_uses_an_old_quote_or_one_past_the_tolerance():
    from research.ea_analysis.scraper_gold.eth_v1_entry_diagnostic import EntryDiagnostic

    audit = EntryDiagnostic()
    audit.observe(Quote(1000, 99.9, 100.1),
                  [event("armed", risk=1, level=100), event("entry", price=100.1)])
    for ms in (21_000, 41_000, 60_999, 66_001):
        audit.observe(Quote(ms, 101, 101.1), [])
    x = audit.report()["range"]["horizons"]["1"]
    assert x["n"] == 0 and x["missing"] == 1
