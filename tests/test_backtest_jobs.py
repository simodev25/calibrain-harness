import asyncio

import pytest

from ctb.backtest.history import Dataset, HistoryRequest, Period
from ctb.backtest.journal import BacktestJournal, Budget, JobError
from ctb.backtest.provider import CallOutcome
from ctb.backtest.service import BacktestService


def dataset():
    return Dataset(HistoryRequest("TEST.pro", Period(1796256000000, 1796342400000), "5"),
                   "demo", "UTC", .01, {}, candidates=(1796292000000, 1796292300000)).sealed()


def test_preview_is_not_a_paid_call_and_unpriced_launch_is_blocked(tmp_path):
    async def run():
        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), None)
        p = await svc.preview(dataset().request)
        assert p["calls"] == 2 and p["blockers"] == ["price_unavailable"]
        with pytest.raises(JobError, match="price_unavailable"):
            await svc.launch(p["id"], "same", Budget(2, 100))
        assert db.list() == []
        await svc.close()
    asyncio.run(run())


def test_preview_does_not_authorize_a_different_model_than_the_worker(tmp_path):
    async def run():
        from ctb.backtest.provider import Tariff

        class Provider:
            tariff = Tariff("typesafe/jev-1.14", 10, "fixture")
            available = True

        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), Provider(), worker=lambda *_: None)
        p = await svc.preview(dataset().request, manifest={"model": "typesafe/jev-1.13"})
        assert not p["launchable"] and p["blockers"] == ["model_manifest_mismatch"]
        with pytest.raises(JobError, match="model_manifest_mismatch"):
            await svc.launch(p["id"], "one", Budget(2, 20))
        assert db.list() == []
        await svc.close()
    asyncio.run(run())


def test_duplicate_launch_stale_preview_and_atomic_budget(tmp_path):
    db = BacktestJournal(tmp_path / "jobs.db", clock=lambda: 100)
    p = db.save_preview(dataset(), 60, ttl_s=10)
    r = db.admit(p["id"], "one", Budget(2, 100))
    assert db.admit(p["id"], "one", Budget(2, 100))["id"] == r["id"]
    with pytest.raises(JobError, match="idempotency_conflict"):
        db.admit(p["id"], "one", Budget(1, 100))
    assert db.reserve_call(r["id"], 0, 60)
    db.record_call(r["id"], 0, CallOutcome("ok", charge_microusd=60))
    assert not db.reserve_call(r["id"], 1, 60)
    db.finish(r["id"], "budget_reached")
    db.clock = lambda: 111
    with pytest.raises(JobError, match="preview_expired"):
        db.admit(p["id"], "two", Budget(2, 100))
    db.close()


def test_restart_preserves_uncertain_charge_and_does_not_repeat_ordinal(tmp_path):
    path = tmp_path / "jobs.db"
    db = BacktestJournal(path)
    p = db.save_preview(dataset(), 60)
    r = db.admit(p["id"], "one", Budget(2, 120))
    assert db.reserve_call(r["id"], 0, 60)
    db.close()
    db = BacktestJournal(path)
    assert db.get(r["id"])["status"] == "interrupted"
    db.resume(r["id"])
    assert not db.reserve_call(r["id"], 0, 60)
    db.stop(r["id"])
    assert not db.reserve_call(r["id"], 1, 60)
    assert db.calls(r["id"])[0]["uncertain_microusd"] == 60
    db.close()


def test_stop_finishes_inflight_call_without_sending_the_next(tmp_path):
    async def run():
        from ctb.backtest.provider import CallInput, Tariff

        entered, release = asyncio.Event(), asyncio.Event()

        class Provider:
            tariff = Tariff("typesafe/jev-1.14", 10, "fixture")
            available = True

            async def ask(self, payload):
                entered.set()
                await release.wait()
                return CallOutcome("ok", charge_microusd=10)

        async def worker(svc, job):
            for i in range(2):
                reply = await svc.answer(job["id"], i, CallInput({"ordinal": i}, {}))
                if reply is None:
                    svc.journal.finish(job["id"], "stopped")
                    return

        db = BacktestJournal(tmp_path / "jobs.db")
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), Provider(),
                              worker=worker, delay_s=0)
        p = await svc.preview(dataset().request)
        job = await svc.launch(p["id"], "one", Budget(2, 20))
        await asyncio.wait_for(entered.wait(), 1)
        svc.stop(job["id"])
        release.set()
        await asyncio.wait_for(svc.task, 1)
        assert db.get(job["id"])["status"] == "stopped"
        assert [x["ordinal"] for x in db.calls(job["id"])] == [0]
        assert db.calls(job["id"])[0]["outcome"]["status"] == "ok"
        await svc.close()
    asyncio.run(run())


def test_recorded_price_breach_freezes_run_even_if_budget_remains(tmp_path):
    p = tmp_path / "jobs.db"
    db = BacktestJournal(p)
    estimate = db.save_preview(dataset(), 10)
    run = db.admit(estimate["id"], "one", Budget(2, 100))
    ident = run["id"]
    assert db.reserve_call(ident, 0, 10)
    db.record_call(ident, 0, CallOutcome("ok", charge_microusd=11))
    db.close()
    db = BacktestJournal(p)
    assert db.get(ident)["status"] == "price_bound_exceeded"
    with pytest.raises(JobError, match="not_resumable"):
        db.resume(ident)
    assert not db.reserve_call(ident, 1, 10)
    db.close()
