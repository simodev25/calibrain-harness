from dataclasses import replace
import random

import pytest

from ctb.cross_asset.quant import Condition, Rule
from ctb.cross_asset.research import Agent, Journal, Protocol, adjusted_by

from test_quant import bars


def test_agent_persists_protocol_and_resumes_without_repeating_attempts(tmp_path):
    p = Protocol("demo", 5, 0, 480006, ("aa", "bb", "cc"), budget=4)
    random_ = random.Random(26)
    stream = [random_.gauss(0, .003) for _ in range(1600)]
    series = {"aa": bars(stream), "bb": bars([0, 0] + stream[:-2]),
              "cc": bars([random_.gauss(0, .003) for _ in stream])}
    path = tmp_path / "xa.sqlite3"
    journal = Journal(path)
    run = journal.start("request-1", p)
    assert journal.start("request-1", p) == run
    agent = Agent(journal)
    agent.advance(run, series)
    assert journal.run(run)["stage"] == "EXPERIMENT"
    agent.advance(run, series)
    assert len(journal.experiments(run)) == 1
    assert journal.command(run, "pause") == "PAUSED"
    Agent(Journal(path)).advance(run, series)
    assert len(journal.experiments(run)) == 1
    assert journal.command(run, "resume") == "RUNNING"
    for _ in range(8):
        Agent(Journal(path)).advance(run, series)
    assert journal.run(run)["status"] == "COMPLETED"
    attempts = journal.experiments(run)
    assert len(attempts) == 4 == len({x["signature"] for x in attempts})
    assert all(x["decision"] in {"REJECTED", "CANDIDATE"} for x in attempts)
    assert journal.relationships() == []
    assert max(x["evidence"]["n"] for x in attempts) > 0


def test_data_change_during_resume_abstains_instead_of_changing_protocol(tmp_path):
    p = Protocol("demo", 5, 0, 480006, ("aa", "bb"), budget=2)
    full = bars([.001, -.003] * 800)
    journal = Journal(tmp_path / "xa.sqlite3")
    run = journal.start("test", p)
    Agent(journal).advance(run, {"aa": full, "bb": full})
    Agent(journal).advance(run, {"aa": full[:-1], "bb": full})
    assert journal.run(run)["status"] == "FAILED"
    assert journal.experiments(run) == []


def test_by_counts_all_preregistered_tests_including_rejected_ones():
    assert adjusted_by([.01, .04, 1]) == [.055, .11, 1]


def test_job_lease_prevents_second_worker_claim(tmp_path):
    journal = Journal(tmp_path / "xa.sqlite3")
    run = journal.start("test", Protocol("demo", 5, 0, 100000, ("aa", "bb"), budget=2))
    assert journal.claim(run, "worker1", now=10)
    assert not Journal(journal.path).claim(run, "worker2", now=11)
    assert Journal(journal.path).claim(run, "worker2", now=400)
    journal.release(run, "worker1")
    assert not journal.claim(run, "worker3", now=401)


def test_pause_resume_revokes_work_in_flight(tmp_path):
    import time

    journal = Journal(tmp_path / "xa.sqlite3")
    run = journal.start("test", Protocol("demo", 5, 0, 100000, ("aa", "bb"), budget=2))
    now = int(time.time())
    assert journal.claim(run, "worker1", now=now)
    journal.command(run, "pause")
    journal.command(run, "resume")
    journal.plan(run, "worker1", {"worker": 1}, [])
    assert journal.run(run)["stage"] == "OBSERVE"
    assert journal.claim(run, "worker2", now=now)


def test_expanded_m5_grid_screens_long_horizons_and_leaves_room_for_deepseek(tmp_path):
    rng = random.Random(19)
    series = {s: bars([rng.gauss(0,.002) for _ in range(1400)]) for s in ("aa","bb","cc")}
    journal = Journal(tmp_path / "grid.sqlite3")
    p = Protocol("archive-fixture", 5, 0, 420006, tuple(series), budget=12, research_grid="m5-extended-v1")
    run = journal.start("expanded", p)
    rule = Rule(("aa","bb"), "cc", 5, 1, 8)
    Agent(journal).advance(run,series,suggestions=[rule.document()])
    state = journal.run(run)
    assert state["protocol"]["research_grid"] == "m5-extended-v1"
    scores = state["manifest"]["screen_results"]
    assert len(scores) == 6 * 20
    ab = {(x["lag_bars"], x["horizon_bars"]) for x in scores if (x["source"],x["target"]) == ("aa","bb")}
    assert ab == {(lag,h) for lag in (1,3,6,12) for h in (1,3,6,12,24)}
    plans = journal.plans(run)
    assert len(plans)==len({x["signature"] for x in plans})==12
    assert {x["rule"]["horizon_bars"] for x in plans if x["origin"]=="screen"} >= {6,12,24}
    assert any(x["origin"]=="model-proposal" and x["signature"]==rule.signature for x in plans)

    # A whole change in evaluation-era prices must not alter the shortlist,
    # for either short labels or paths up to three hours long.
    data = {**series, "aa":series["aa"][:701] + bars([.01]*1400)[701:]}
    other = journal.start("later-only", replace(p,seed=43))
    Agent(journal).advance(other,data,suggestions=[rule.document()])
    replay = journal.run(other)["manifest"]
    assert replay["data_sha256"] != state["manifest"]["data_sha256"]
    assert replay["screen_results"] == scores
    assert journal.plans(other) == plans


def test_extended_grid_cannot_alias_an_old_campaign(tmp_path):
    journal = Journal(tmp_path / "grid.sqlite3")
    p = Protocol("archive-fixture", 5, 0, 100000, ("aa","bb"))
    old = journal.start("standard", p)
    assert "research_grid" not in journal.run(old)["protocol"]
    wide = replace(p,research_grid="m5-extended-v1")
    new = journal.start("expanded",wide)
    assert new != old and journal.start("same-expanded-again",wide)==new
    with pytest.raises(ValueError):
        replace(wide,minutes=15)
    with pytest.raises(ValueError):
        replace(p,research_grid="invented")


def test_archive_proposal_preview_counts_only_discovery_and_does_not_gate(tmp_path):
    p = Protocol("archive-fixture", 5, 0, 60_010, ("aa", "bb"), budget=8)
    series = {"aa": bars([.001 if i in (3, 4, 7, 97) else -.001 for i in range(1, 201)]),
              "bb": bars([.001, -.001] * 100)}
    rule = Rule(("aa",), "bb", 5, 1, 2, (Condition("aa", "return", ">", 0),))
    empty = replace(rule, conditions=(Condition("aa", "return", ">", .01),))
    suggestions = [rule.document(), empty.document()]
    journal = Journal(tmp_path / "coverage.sqlite3")
    agent = Agent(journal)
    run = journal.start("archive-coverage", p)
    agent.advance(run, series, suggestions=suggestions, preview_coverage=True)
    plans = {x["signature"]: x for x in journal.plans(run)}
    # Closes 3 and 7 qualify, 4 overlaps 3, 97's outcome is available
    # on the exact cutoff (30005), not strictly before.
    assert plans[rule.signature]["discovery_coverage"] == {"nonoverlapping_n": 2, "min_scored": 200}
    assert plans[empty.signature]["discovery_coverage"] == {"nonoverlapping_n": 0, "min_scored": 200}
    assert journal.experiments(run) == []

    changed = {**series, "aa": series["aa"][:100] + bars([.013] * 200)[100:]}
    second = journal.start("different-future", replace(p, seed=43))
    agent.advance(second, changed, suggestions=suggestions, preview_coverage=True)
    assert journal.run(second)["manifest"]["data_sha256"] != journal.run(run)["manifest"]["data_sha256"]
    assert journal.plans(second) == journal.plans(run)

    other = journal.start("without-preview", replace(p, seed=44))
    agent.advance(other, series, suggestions=suggestions)
    assert all("discovery_coverage" not in x for x in journal.plans(other))
    for _ in range(4):
        agent.advance(run, series, preview_coverage=True)
    assert journal.run(run)["status"] == "COMPLETED"
    assert {x["signature"] for x in journal.experiments(run)} == {rule.signature, empty.signature}
