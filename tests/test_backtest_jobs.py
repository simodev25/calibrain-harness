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


def test_model_switch_keeps_current_run_and_refreshes_new_previews(tmp_path):
    from ctb.backtest.provider import CallInput, Tariff

    async def run():
        a, b = "typesafe/jev-1.14", "typesafe/jev-1.13"

        class Provider:
            available = True

            def __init__(self, model, cap):
                self.tariff = Tariff(model, cap, "fixture", {"only": ["TypeSafe"]})

            async def ask(self, payload):
                return CallOutcome("ok", charge_microusd=self.tariff.max_microusd,
                                   metadata={"model": self.tariff.model})

        async def worker(svc, work):
            ordinal = svc.journal.get(work["id"])["usage"]["attempts"]
            await svc.answer(work["id"], ordinal, CallInput({}, {}))
            svc.journal.finish(work["id"], "stopped")

        db = BacktestJournal(tmp_path / "jobs.db")
        providers = {a: Provider(a, 10), b: Provider(b, 12)}
        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), None,
                               provider_for=lambda manifest: providers.get(manifest.get("model")), worker=worker, delay_s=0)
        pa = await svc.preview(dataset().request, manifest={"model": a})
        pb = await svc.preview(dataset().request, manifest={"model": b})
        assert pa["launchable"] and pb["launchable"]
        for preview, model, cap in ((pb, b, 12), (pa, a, 10)):
            job = await svc.launch(preview["id"], model, Budget(2, 2 * cap))
            await svc.task
            result = db.call(job["id"], 0)["outcome"]
            assert (result["metadata"]["model"], result["charge_microusd"]) == (model, cap)
        providers[a].tariff = Tariff(a, 10, "fixture", {"only": ["Different"]})
        with pytest.raises(JobError, match="price_unavailable"):
            await svc.resume(job["id"])
        assert db.get(job["id"])["usage"]["attempts"] == 1
        providers[a] = Provider(a, 10)
        await svc.resume(job["id"])
        await svc.task
        assert db.get(job["id"])["usage"]["attempts"] == 2
        assert db.call(job["id"], 1)["outcome"]["metadata"]["model"] == a
        old = db.save_preview(dataset(), 10, manifest={"model": a})
        with pytest.raises(JobError, match="price_unavailable"):
            await svc.launch(old["id"], "legacy", Budget(2, 20))
        await svc.close()
    asyncio.run(run())


def test_m1_preview_separates_candidate_count_from_server_cost_bound(tmp_path):
    from dataclasses import replace

    from ctb.backtest.history import DAY, MINUTE
    from ctb.backtest.provider import Tariff

    async def run():
        class Fake:
            available = True
            tariff = Tariff("typesafe/jev-1.14", 1_100, "fixture")

        base = dataset()
        start = base.request.period.start_ms
        request = replace(base.request, period=Period(start, start + 7 * DAY), timeframe="1")
        dense = replace(base, request=request, candidates=tuple(start+i*MINUTE for i in range(10_080))).sealed()
        svc = BacktestService(BacktestJournal(tmp_path / "jobs.db"), lambda _: asyncio.sleep(0, result=dense), Fake())
        p = await svc.preview(request, manifest={"model": Fake.tariff.model})
        assert p["calls"] == 10_080 and p["max_calls"] == 10_000
        assert p["estimate_max_microusd"] == p["max_cost_microusd"] == 10_000_000
        await svc.close()
    asyncio.run(run())
