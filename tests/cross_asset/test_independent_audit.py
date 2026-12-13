"""Counterexamples from the independent XASSET audit, not market qualification."""
import asyncio
from dataclasses import replace
import random

import pytest

from ctb.cross_asset.data import DEFAULT_INSTRUMENTS, MarketData, normalize
from ctb.cross_asset.monitoring import correlation_breaks
from ctb.cross_asset.quant import Condition, Rule, features, simultaneous
from ctb.cross_asset.replay import explanation_context
from ctb.cross_asset.sessions import SessionCalendar
from ctb.cross_asset.shadow import ShadowRunner
from ctb.cross_asset.validation import EvidenceCheck, _planned_closes, _verdict, embargo_window
from test_quant import bars
from test_shadow import fixture


def test_typed_import_does_not_expose_a_future_close(tmp_path):
    store = MarketData(tmp_path / "market.sqlite3")
    inst = DEFAULT_INSTRUMENTS[0]
    first, future = bars([.01, -.02])
    with pytest.raises(ValueError):
        store.ingest("fixture", inst, 5, [first, replace(future, available=305, ingested=306)])
    assert not store.bars("fixture", inst.instrument_id, 5, 0, 306, observed=True)


def test_huge_broker_price_is_a_bad_row_not_an_uncaught_overflow():
    with pytest.raises(ValueError):
        normalize(dict(time=0, close_time=300, open=1., high=10**400, low=1., close=1.),
                  step=300, ingested=310)


def test_correlation_cutoff_is_not_permission_to_use_an_unpublished_close():
    raw = bars([.001, -.003] * 16)
    panel = features({"aa": raw, "bb": raw}, 5)
    assert simultaneous(panel, until=9600)[1]["n"] == 30
    assert simultaneous(panel, until=9605)[1]["n"] == 31


def test_breaks_respect_receipt_of_the_predecessor_used_for_a_return():
    rng = random.Random(724)
    x = [rng.gauss(0, .001) for _ in range(610)]
    y = x[:-192] + [-v for v in x[-192:]]
    a, b = bars(x), bars(y)
    now = a[-1].end + 15
    a[-2] = replace(a[-2], ingested=now + 1)
    panel = features({"aa": a, "bb": b}, 5)
    assert not correlation_breaks(panel, 5, now=now)
    assert len(correlation_breaks(panel, 5, now=now + 1)) == 1


@pytest.mark.parametrize("closed", ["aa", "cc"])
def test_shadow_uses_the_same_session_constraints_as_validation(tmp_path, closed):
    store, _, spec = fixture(tmp_path)
    cal = SessionCalendar("fixture", {k: ((0, 8700 if k == closed else 12000),) for k in ("aa","bb","cc")})
    assert 9000 not in _planned_closes(cal, spec.rule, spec.controls, 0, 12000)
    runner = ShadowRunner(store)
    assert runner.tick("market", 5, [spec], {"bb": 9013}, now=9015, calendar=cal,
                       require_calendar=True) == "MARKET_SCHEDULE_BLOCKED"
    assert runner.predictions("market") == []


def test_rule_refuses_empty_intersection_and_keeps_a_singleton():
    lower = Condition("aa", "return", ">=", 0)
    upper = Condition("aa", "return", "<", 0)
    with pytest.raises(ValueError):
        Rule(("aa",), "bb", 5, 1, 1, (lower, upper))
    assert Rule(("aa",), "bb", 5, 1, 1, (lower, replace(upper, operator="<=")))


def test_redundant_bounds_cannot_create_new_trials():
    looser = Condition("aa", "return", ">=", .01)
    strict = Condition("aa", "return", ">", .01)
    assert Rule(("aa",), "bb", 5, 1, 1, (looser, strict)).signature == Rule(
        ("aa",), "bb", 5, 1, 1, (strict,)).signature


def test_model_input_cannot_confuse_policy_qualification_with_selected_asset():
    fact = {"symbol":"GOLD.pro", "id":"gold-cfd", "status":"OBSERVED", "change_pct":.04879, "score":.705}
    context = explanation_context({"minutes":5, "symbol":"gold-cfd", "facts":[fact], "policy":"NOT_QUALIFIED"})
    assert context["selected"] == "GOLD.pro"
    assert "qualification" not in context and "NOT_QUALIFIED" not in str(context)
    assert context["shock_threshold_abs"] == 3.5


@pytest.mark.parametrize("changes", [
    dict(skill=1.2), dict(blocks=601),
    dict(reference_mse={"full":.99, "common":1., "target":1.1, "historical":1.2}),
    dict(stability={"q1":{"improvement_above_minimum":1., "blocks":30, "positive_blocks":31}}),
])
def test_incoherent_statistics_cannot_validate(changes):
    check = EvidenceCheck("synthetic", 600, .2, [.001,.002], .01, 30)
    with pytest.raises(ValueError):
        _verdict(replace(check, **changes), .01, .01)


def test_probe_timeout_records_reason_and_recovers_before_next_m5(tmp_path, monkeypatch):
    from ctb.cross_asset.demo_pilot import DemoPilot
    from ctb.cross_asset.research import Journal

    class DroppedBridge:
        connected = True

        async def call(self, name):
            raise TimeoutError("do not expose transport details")

        async def stop(self):
            self.connected = False

    pilot = DemoPilot(None, Journal(tmp_path / "pilot.sqlite3"), expected_market="fixture")
    pilot._source, pilot.market, pilot.next_collect = DroppedBridge(), "fixture", 1300
    monkeypatch.setattr("ctb.cross_asset.demo_pilot.time.time", lambda: 1000)
    asyncio.run(pilot._probe_quotes())
    assert pilot._source is None and pilot.market is None
    assert 1000 < pilot.next_collect <= 1030
    assert pilot.collection == {"status":"SOURCE_UNAVAILABLE", "reason":"QUOTE_PROBE_TIMEOUT"}


def test_a_second_vault_cannot_reserve_overlapping_bars(tmp_path):
    from ctb.cross_asset.research import Journal

    journal = Journal(tmp_path / "paired.sqlite3")
    embargo_window(journal.path, "fixture", 2000, 3000, seal="first", now=1000)
    embargo_window(journal.path, "fixture", 2000, 3000, seal="first", now=1100)
    with pytest.raises(ValueError, match="overlap"):
        embargo_window(journal.path, "fixture", 2000, 2700, seal="second", now=1200)
    with journal.store.connect() as db:
        assert db.execute("SELECT seal,reserved FROM research_seal_bindings").fetchall() == [("first", 1000)]


def test_research_mode_does_not_load_holdout_for_model_selection(tmp_path):
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.runtime import Runtime, register_routes, BASE
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer

    rt = Runtime(Journal(tmp_path / "research.sqlite3"), (), mode="RESEARCH", vault=tmp_path / "not-readable.sqlite3")
    rt.market = "fixture"

    async def check():
        app = web.Application()
        register_routes(app, lambda: rt)
        async with TestClient(TestServer(app)) as cli:
            for path in ("/relationships", "/graph"):
                assert await (await cli.get(BASE+path)).json() == {"items":[], "status":"DEVELOPMENT_ONLY"}

    asyncio.run(check())


def test_a_model_that_only_beats_the_common_baseline_is_not_a_candidate():
    from ctb.cross_asset.research import _challenge

    scores = dict(n=300, folds_scored=5, folds=[{"mse_improvement":.1}]*5,
                  comparison="target_and_common", mse_skill=.2, improvement_ci95=[.1,.2],
                  mse_common=2., mse_full=1.6, mse_target_only=1., mse_historical=3.)
    assert "NO_INCREMENTAL_SKILL_VS_OTHER_BASELINES" in _challenge(scores,scores)
    assert not _challenge({**scores,"mse_target_only":1.8},{**scores,"mse_target_only":1.8})


def test_statistical_trial_is_not_resampled_after_adding_an_unused_series(tmp_path):
    from ctb.cross_asset.research import Agent, Journal, Protocol

    rng = random.Random(17)
    x = [rng.gauss(0,.004) for _ in range(1400)]
    sample = {"aa":bars(x),"bb":bars([0.,0.]+x[:-2]),"cc":bars([rng.gauss(0,.002) for _ in x])}
    journal = Journal(tmp_path / "provenance.sqlite3")
    protocol = Protocol("fixture", 5, 0, 420006, tuple(sample), budget=1)

    def mission(key, data):
        run = journal.start(key, replace(protocol, symbols=tuple(data)))
        for _ in range(3):
            Agent(journal).advance(run, data)
        return journal.run(run), journal.experiments(run)[0]

    first, original = mission("original",sample)
    second, again = mission("larger",{**sample,"zz":bars([.001,-.002])})
    assert first["manifest"]["data_sha256"] != second["manifest"]["data_sha256"]
    assert again["signature"] == original["signature"]
    assert again["reused_from"]["run"] == first["id"]


def test_quality_counter_excludes_feature_warmup(tmp_path):
    from ctb.cross_asset.research import Journal
    from ctb.cross_asset.runtime import observation

    inst = DEFAULT_INSTRUMENTS[0]
    j = Journal(tmp_path / "window.sqlite3")
    seq = bars([.001,-.002] * 90)
    j.store.ingest("fixture", inst, 5, seq)
    stats = observation(j, "fixture", (inst,), 5, seq[-1].ingested, window=80)
    assert stats["quality"][0]["bars_in_window"] == 80
    assert stats["quality"][0]["timely_bars_in_window"] == 80
    assert stats["correlations"][0]["n"] == 80
