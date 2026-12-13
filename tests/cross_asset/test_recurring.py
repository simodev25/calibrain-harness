import asyncio
from dataclasses import replace
import time

from ctb.cross_asset.data import Instrument
from ctb.cross_asset.research import Journal, Protocol
from ctb.cross_asset.runtime import Runtime
from ctb.cross_asset.scheduling import schedule_completed_window
from ctb.cross_asset.validation import embargo_window

from test_quant import bars

STEP, DAY = 300, 86400


def add(journal, instruments, start, days):
    total = days * DAY // STEP
    series = bars([.001, -.001] * ((total + 1)//2))[:total]
    for inst in instruments:
        journal.store.ingest("demo", inst, 5, [replace(b, start=b.start+start, end=b.end+start,
                               available=b.available+start, ingested=b.ingested+start) for b in series])


def test_scheduler_is_idempotent_and_never_bypasses_operator_pause_or_blackout(tmp_path):
    journal = Journal(tmp_path / "research.sqlite3")
    instruments = (Instrument("aa", "forex", "USD", "AA", "CFD"), Instrument("bb", "forex", "USD", "BB", "CFD"))
    add(journal, instruments, 0, 28)
    args = (journal, "demo", tuple(i.instrument_id for i in instruments), 5, 14)
    state = schedule_completed_window(*args, now=14*DAY+50)
    assert state["status"] == "SCHEDULED"
    assert schedule_completed_window(*args, now=14*DAY+500)["id"] == state["id"]
    journal.command(state["id"], "pause")
    assert schedule_completed_window(*args, now=28*DAY+50)["status"] == "OUTSTANDING_CAMPAIGN"
    journal.command(state["id"], "cancel")
    embargo_window(journal.path, "demo", 14*DAY, 28*DAY)
    assert schedule_completed_window(*args, now=28*DAY+50)["status"] == "RESERVED_HOLDOUT"
    assert len(journal.runs()) == 1


def test_scheduler_waits_for_actual_data(tmp_path):
    journal = Journal(tmp_path / "research.sqlite3")
    assert schedule_completed_window(journal, "demo", ("aa", "bb"), 5, 14, now=14*DAY+50)["status"] == "INSUFFICIENT_COVERAGE"
    assert journal.runs() == []


def test_scheduler_distinguishes_existing_paused_and_cancelled_window(tmp_path):
    journal = Journal(tmp_path / "research.sqlite3")
    instruments = tuple(Instrument(s, "forex", "USD", s.upper(), "CFD") for s in ("aa", "bb"))
    add(journal, instruments, 0, 7)
    args = (journal, "demo", ("aa", "bb"), 5, 7)
    now = 7*DAY+10
    started = schedule_completed_window(*args, now=now)
    key = started["id"]
    journal.command(key, "pause")
    assert schedule_completed_window(*args, now=now+10) == {**started, "status":"PAUSED"}
    journal.command(key, "cancel")
    assert schedule_completed_window(*args, now=now+20) == {**started, "status":"CANCELLED"}
    assert len(journal.runs()) == 1


def test_leased_head_of_queue_does_not_starve_another_campaign(tmp_path):
    journal = Journal(tmp_path / "research.sqlite3")
    instruments = tuple(Instrument(s, "forex", "USD", s.upper(), "CFD") for s in ("aa", "bb"))
    for inst in instruments:
        journal.store.ingest("demo", inst, 5, bars([.001,-.002] * 190))
    runtime = Runtime(journal, instruments)
    runtime.market = "demo"
    protocol = Protocol("demo", 5, 0, 380*STEP, ("aa", "bb"), budget=1)
    first = journal.start("busy", protocol)
    later = journal.start("next", replace(protocol, seed=43))
    assert journal.claim(first, "already-running", now=int(time.time()))
    asyncio.run(runtime._work_once(None))
    assert journal.run(first)["stage"] == "OBSERVE"
    assert journal.run(later)["stage"] == "EXPERIMENT"
