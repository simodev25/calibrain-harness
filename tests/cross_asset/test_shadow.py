from dataclasses import replace

import pytest

from ctb.cross_asset.data import Instrument
from ctb.cross_asset.quant import Rule
from ctb.cross_asset.research import Journal
from ctb.cross_asset.shadow import ShadowRunner, ShadowSpec, quote_stamp

from test_quant import bars


def fixture(tmp_path):
    store = Journal(tmp_path / "shadow.sqlite3").store
    names = {s: Instrument(s, "forex", "USD", s.upper(), "CFD") for s in ("aa", "bb", "cc")}
    rule = Rule(("aa",), "bb", 5, 1, 2)
    spec = ShadowSpec("evidence-1", 1, 200000, rule, ("cc",),
                      {"common": (0., [0., 0.], [1., 1.], [0., 0.]),
                       "full": (0., [0., 0., 0.], [1., 1., 1.], [0., 0., 2.]),
                       "residual_interval": {"n": 90, "low": -.001, "high": .002}})
    for symbol in names:
        store.ingest("market", names[symbol], 5, bars([.001] * 30))
    return store, names, spec


def test_shadow_issues_before_target_path_and_scores_only_when_it_is_observed(tmp_path):
    store, names, spec = fixture(tmp_path)
    engine = ShadowRunner(store)
    now = 9015
    assert engine.tick("market", 5, [spec], {"bb": 9013}, now=now) == "SHADOW_FORECAST"
    assert engine.tick("market", 5, [spec], {"bb": 9013}, now=now) == "SHADOW_FORECAST"
    report, = engine.predictions("market")
    assert report["status"] == "PENDING" and report["entry"] == 9300 and report["exit"] == 9900
    assert report["issued"] == 9015 and report["forecast_return"] == pytest.approx(.002)
    assert report["calibrated_probability"] is None
    assert report["empirical_return_interval"] == pytest.approx([.001, .004])
    through_exit = bars([.001] * 33)
    store.ingest("market", names["bb"], 5, through_exit[30:])
    engine.tick("market", 5, [], {}, now=9902)
    assert engine.predictions("market")[0]["status"] == "PENDING"
    engine.tick("market", 5, [], {}, now=9910)
    result, = engine.predictions("market")
    assert result["status"] == "SCORED"
    assert result["actual_return"] == pytest.approx(.002)
    assert engine.performance("market")[0]["mse_skill"] == pytest.approx(1.0)


def test_shadow_refuses_stale_quotes_and_does_not_score_late_backfill(tmp_path):
    store, names, spec = fixture(tmp_path)
    engine = ShadowRunner(store)
    assert engine.tick("market", 5, [spec], {"bb": 8900}, now=9015) == "DATA_STALE"
    assert engine.predictions("market") == []
    assert engine.tick("market", 5, [spec], {"bb": 9013}, now=9015) == "SHADOW_FORECAST"
    late = [replace(b, ingested=10000) for b in bars([.001] * 33)[30:]]
    store.ingest("market", names["bb"], 5, late)
    engine.tick("market", 5, [], {}, now=10001)
    result, = engine.predictions("market")
    assert result["status"] == "MISSING_PATH" and result["actual_return"] is None
    assert engine.performance("market")[0]["scored"] == 0


def test_shadow_abstains_when_frozen_models_disagree(tmp_path):
    store, _, spec = fixture(tmp_path)
    opposite = replace(spec, evidence_id="evidence-2", rule=Rule(("cc",), "bb", 5, 1, 2), controls=("aa",),
                       artifact={**spec.artifact, "full": (0., [0., 0., 0.], [1., 1., 1.], [0., 0., -2.])})
    engine = ShadowRunner(store)
    assert engine.tick("market", 5, [spec, opposite], {"bb": 9014}, now=9015) == "CONTRADICTORY_MODELS"
    assert engine.predictions("market") == []


def test_sustained_paired_loss_suspends_only_the_current_evidence_version(tmp_path):
    store, names, spec = fixture(tmp_path)
    spec = replace(spec, artifact={**spec.artifact, "full": (0., [0., 0., 0.], [1., 1., 1.], [0., 0., 10.])})
    engine = ShadowRunner(store)
    for symbol in names:
        store.ingest("market", names[symbol], 5, bars([.001] * 157)[30:])
    for i in range(31):
        stamp = 9000 + i*1200
        engine.tick("market", 5, [spec], {"bb": stamp+12}, now=stamp+15)
    old, = engine.performance("market")
    assert old["scored"] == 30 and old["issued"] == 30 and old["degraded"]
    fresh = replace(spec, evidence_id="evidence-2", version=2)
    assert engine.tick("market", 5, [fresh], {"bb": stamp+12}, now=stamp+15) == "SHADOW_FORECAST"


def test_quote_requires_fresh_and_non_crossed_bid_ask():
    q = {"symbol": "GOLD.pro", "bid": 100, "ask": 100.2, "stale": False, "time_ms": 100250}
    assert quote_stamp(q, "GOLD.pro", 102.0) == 100
    assert quote_stamp(q, "GOLD.pro", 121.0) is None
    assert quote_stamp({**q, "ask": 99.9}, "GOLD.pro", 102.0) is None
    assert quote_stamp(q, "GOLD.pro", 100.0) is None
    assert quote_stamp([], "GOLD.pro", 102.0) is None


def test_slow_transaction_cannot_record_a_prediction_with_its_old_timestamp(tmp_path):
    store, _, spec = fixture(tmp_path)
    engine = ShadowRunner(store)
    assert engine.tick("market", 5, [spec], {"bb": 9013}, now=9015, clock=lambda: 9300) == "DATA_STALE"
    assert engine.predictions("market") == []
    assert engine.tick("market", 5, [spec], {"bb": 9013}, now=9015, clock=lambda: 9017) == "SHADOW_FORECAST"
    assert engine.predictions("market")[0]["issued"] == 9017


@pytest.mark.parametrize("missing,blocked", [(6,False), (7,True)])
def test_shadow_suspends_only_old_evidence_on_persistent_missing_maturities(tmp_path, missing, blocked):
    store, names, spec = fixture(tmp_path)
    engine = ShadowRunner(store)
    series = bars([.001]*157)
    for name in ("aa", "cc"):
        store.ingest("market", names[name], 5, series[30:])
    # The first candle of selected outcome paths never arrives. A subsequent
    # decision still has its two preceding closes and is usable.
    gaps = {30+i*4 for i in range(missing)}
    store.ingest("market", names["bb"], 5, [b for i,b in enumerate(series[30:],30) if i not in gaps])
    for i in range(30):
        stamp = 9000 + i*1200
        assert engine.tick("market", 5, [spec], {"bb":stamp+12}, now=stamp+15) == "SHADOW_FORECAST"
    engine = ShadowRunner(Journal(store.path).store)
    stamp += 1200
    assert engine.tick("market", 5, [spec], {"bb":stamp+12}, now=stamp+15) == (
        "INSUFFICIENT_COVERAGE" if blocked else "SHADOW_FORECAST")
    if blocked:
        assert engine.suspensions("market") == {(spec.rule.signature,spec.evidence_id):"SHADOW_COVERAGE_DEGRADATION"}
        fresh = replace(spec, evidence_id="evidence-2", version=2)
        assert engine.tick("market", 5, [fresh], {"bb":stamp+12}, now=stamp+15) == "SHADOW_FORECAST"
    else:
        assert not engine.suspensions("market")


def test_shadow_rechecks_coverage_already_recorded_before_restart(tmp_path):
    store, _, spec = fixture(tmp_path)
    ShadowRunner(store)
    with store.connect() as db:
        for i in range(30):
            key = f"old-{i}"
            db.execute("INSERT INTO shadow_predictions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (key,"market",5,spec.rule.signature,spec.evidence_id,spec.version,"bb",
                        i,i+1,i+100,i+200,0.,0.))
            db.execute("INSERT INTO shadow_outcomes VALUES (?,?,?,?)", (key,i+245,"MISSING_PATH",None))
    restarted = ShadowRunner(Journal(store.path).store)
    assert restarted.tick("market", 5, [spec], {"bb":9013}, now=9015) == "INSUFFICIENT_COVERAGE"
    assert len(restarted.predictions("market")) == 30
