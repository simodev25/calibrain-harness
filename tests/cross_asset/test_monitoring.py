import random

from ctb.cross_asset.data import Instrument
from ctb.cross_asset.monitoring import BreakMonitor, correlation_breaks
from ctb.cross_asset.research import Journal
from ctb.cross_asset.quant import features

from test_quant import bars


def test_correlation_break_is_observational_and_detects_a_sign_flip():
    rng = random.Random(77)
    move = [rng.gauss(0, .003) for _ in range(1000)]
    shift = [v + rng.gauss(0, .0002) if i < 800 else -v + rng.gauss(0, .0002) for i, v in enumerate(move)]
    panel = features({"aa": bars(move), "bb": bars(shift)}, 5)
    row, = correlation_breaks(panel, 5, now=300015)
    assert row["state"] == "BREAK_OBSERVATION"
    assert row["reference_r"] > .95 and row["recent_r"] < -.95
    assert row["delta_ci95"][1] < 0
    assert row["reference_end"] < row["recent_start"]


def test_correlations_abstain_on_stale_inputs_and_do_not_create_paired_rows():
    rng = random.Random(17)
    candles = bars([rng.gauss(0, .003) for _ in range(1000)])
    assert not correlation_breaks(features({"aa": candles, "bb": candles[:-20]}, 5), 5, now=300015)
    quality = correlation_breaks(features({"aa": candles, "bb": candles[::3]}, 5), 5, now=299715)
    assert not quality


def test_break_monitor_records_once_and_hides_a_reserved_window(tmp_path):
    import sqlite3
    from ctb.cross_asset.validation import embargo_window

    rng = random.Random(77)
    move = [rng.gauss(0, .003) for _ in range(1000)]
    shift = [v + rng.gauss(0, .0002) if i < 800 else -v + rng.gauss(0, .0002) for i, v in enumerate(move)]
    journal = Journal(tmp_path / "pair.sqlite3")
    for symbol, seq in (("aa", move), ("bb", shift)):
        journal.store.ingest("demo", Instrument(symbol, "forex", "USD", symbol.upper(), "CFD"), 5, bars(seq))
    monitor = BreakMonitor(journal.store)
    monitor.observe("demo", ("aa", "bb"), 5, now=300015)
    monitor.observe("demo", ("aa", "bb"), 5, now=300025)
    found, = monitor.events("demo", 5)
    assert found["observed_at"] == 300015
    embargo_window(journal.path, "demo", 298800, 302000)
    assert monitor.events("demo", 5) == []
    with sqlite3.connect(journal.path) as db:
        assert db.execute("SELECT count(*) FROM correlation_breaks").fetchone() == (1,)
