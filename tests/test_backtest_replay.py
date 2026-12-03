import asyncio

from ctb.backtest.journal import BacktestJournal, Budget
from ctb.backtest.provider import CallOutcome, Tariff
from ctb.backtest.replay import compare_rules, replay
from ctb.backtest.service import BacktestService
from test_backtest_jobs import dataset


def test_replay_does_not_forge_flat_model_decisions_or_pay_again_on_comparison(tmp_path):
    async def run():
        db = BacktestJournal(tmp_path / "jobs.db")
        class Fake:
            tariff = Tariff("typesafe/jev-1.14", 10, "fixture")
            available = True
            calls = 0

            async def ask(self, payload):
                self.calls += 1
                return CallOutcome("invalid", charge_microusd=5, error="shape")

        model = Fake()
        def context(data, at, s, **kwargs):
            return {"as_of": at}, {"sl_bp": 10., "tp_bp": 15., "horizon_min": 2, "price": 100.}

        async def worker(svc, job):
            await replay(svc, job, context_builder=context)

        svc = BacktestService(db, lambda _: asyncio.sleep(0, result=dataset()), model, worker=worker, delay_s=0)
        p = await svc.preview(dataset().request, manifest={"model": model.tariff.model})
        job = await svc.launch(p["id"], "one", Budget(2, 20))
        await svc.task
        report = db.get(job["id"])["report"]
        assert report["processed"] == 2 and report["model_errors"] == 2
        assert all(row["action"] is None for row in db.steps(job["id"]))
        assert compare_rules(db, job["id"])["status"] == "partial"
        assert model.calls == 2
        await svc.close()
    asyncio.run(run())
