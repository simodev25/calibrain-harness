import asyncio
from dataclasses import replace

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestClient, TestServer
import pytest

from ctb.backtest.journal import BacktestJournal, Budget, JobError
from ctb.backtest.routes import register_backtest_routes
from ctb.backtest.runtime import open_backtests, runtime_manifest
from ctb.backtest.service import BacktestService
from ctb.config import Settings
from ctb.kairos.questions import build_questions
from test_backtest_jobs import dataset


def test_gpu_configuration_is_frozen_and_legacy_laya_keeps_its_cpu_tariff(tmp_path, monkeypatch):
    async def go():
        s = Settings(db_path=tmp_path / 'live.db')
        d = dataset()
        request = replace(d.request, symbol='EURUSD.pro', timeframe='15')
        monkeypatch.setenv('CTB_BACKTEST_LAYA_DEVICE', 'mps')
        gpu = runtime_manifest(s, request, None, model='laya-classic', calendar_mode='disabled')
        jev = runtime_manifest(s, request, None, model='jev', calendar_mode='disabled')
        assert gpu['laya_device'] == 'mps'
        assert 'laya_device' not in jev
        monkeypatch.setenv('CTB_BACKTEST_LAYA_DEVICE', 'cpu')
        async with ClientSession() as session:
            svc = open_backtests(s, session)
            try:
                # Resolve after the server setting changes: previews pin their own device.
                gpu_worker = svc._provider(gpu)
                legacy_worker = svc._provider({k: v for k, v in gpu.items() if k != 'laya_device'})
                assert gpu_worker.device == 'mps' and legacy_worker.device == 'cpu'
                assert gpu_worker.tariff.max_microusd == legacy_worker.tariff.max_microusd == 0
                assert gpu_worker.tariff.adapter != legacy_worker.tariff.adapter
                assert legacy_worker.tariff.adapter == 'laya-0.5.12-full-state-predict-long-v1'
                assert svc._provider(jev).tariff.model == s.model_id
            finally:
                await svc.close()
    asyncio.run(go())


def test_laya_preview_freezes_only_model_and_uses_zero_api_budget(tmp_path):
    from ctb.backtest.laya_provider import LayaProvider
    from ctb.backtest.replay_models import CHECKPOINT, ReplayModels
    from ctb.backtest.runtime import configured_tariff

    async def go():
        db = BacktestJournal(tmp_path/'sim.db')
        s = Settings(model_id='typesafe/jev-1.13')
        candidates = []
        local = LayaProvider(ReplayModels(tmp_path))
        class Ready(LayaProvider):
            available = True
        ready = Ready(local.store)
        async def importer(request):
            candidates.append(request); return replace(dataset(), request=request).sealed()
        async def worker(service, run):
            assert service.worker_provider is ready
            service.journal.finish(run['id'], 'completed')
        svc = BacktestService(db, importer, None, worker=worker,
                              provider_for=lambda m: ready if m.get('model') == CHECKPOINT else None)
        app=web.Application(); register_backtest_routes(app,lambda:svc,catalogue=lambda:['EURUSD.pro','GOLD.pro'],
            manifest=lambda r,c,**kw:runtime_manifest(s,r,c,**kw),clock=lambda:1796342400)
        body={'symbol':'EURUSD.pro','timeframe':'15','start':'2026-12-03','end':'2026-12-03','calendar_mode':'disabled'}
        async with TestClient(TestServer(app)) as c:
            for bad in ({'model':'oops'},{'model':None},{'model':'laya-classic','symbol':'GOLD.pro'}):
                assert (await c.post('/api/backtests/preview',json={**body,**bad})).status==400
            assert not candidates
            ref=await (await c.post('/api/backtests/preview',json=body)).json()
            p=await (await c.post('/api/backtests/preview',json={**body,'model':'laya-classic'})).json()
            assert p['model']==CHECKPOINT and p['launchable'] and p['estimate_max_microusd']==0
            assert ref['model']==s.model_id=='typesafe/jev-1.13'
            _,m,_=db.preview(p['id']); _,orig,_=db.preview(ref['id'])
            assert m['profile']==orig['profile'] and m['calendar_mode']==orig['calendar_mode'] and m['questions_version']==orig['questions_version']
            r=await c.post('/api/backtests/runs',json={'preview_id':p['id'],'idempotency_key':'local','max_calls':1,'max_cost_microusd':0})
            assert r.status==202; j=await r.json();await svc.task
            assert db.preview(j['preview_id'])[1]['model']==CHECKPOINT
            assert configured_tariff(s.model_id).max_microusd>0
            paid=db.save_preview(dataset(),11011)
            with pytest.raises(JobError,match='budget_below_one_call'):db.admit(paid['id'],'zero-paid',Budget(1,0))
        await svc.close()
    asyncio.run(go())


def test_laya_requires_all_own_answers_and_measured_latency(tmp_path):
    from ctb.backtest.laya_provider import LayaProvider
    from ctb.backtest.provider import CallInput
    from ctb.backtest.replay_models import CHECKPOINT, ReplayModels
    q=build_questions(23.,34.4,690)
    answers={}
    for k,v in q.items():
        if v['type']=='choice':
            labels=list(v['criteria']); answers[k]={'choice':labels[0],'probabilities':dict.fromkeys(labels,1/len(labels))}
        elif v['type']=='score': answers[k]={'score':2.,'probabilities':{'0':0.,'1':0.,'2':1.,'3':0.,'4':0.}}
        else: answers[k]={'noul':.7}
    class Fixture(LayaProvider):
        async def _request(self,payload):
            assert payload=={'state':{'full':'unmodified'},'questions':q}
            return {'answers':answers, 'usage':{'windows':3,'truncated':0}, 'latency_ms':420.0}
    async def go():
        local=Fixture(ReplayModels(tmp_path));payload=CallInput({'full':'unmodified'},q)
        out=await local.ask(payload)
        assert out.status=='ok' and set(out.parsed)==set(q) and out.metadata['model']==CHECKPOINT
        assert out.charge_microusd==0 and out.latency_ms==420 and out.parsed['big_move']['p']==.7
        answers['setup_quality']={'score':2.,'probabilities':{'0':0.,'1':0.,'2':1.}}
        assert (await local.ask(payload)).status=='invalid'
        answers['setup_quality']={'score':2.,'probabilities':{'0':0.,'1':0.,'2':1.,'3':0.,'4':0.}}
        del answers['direction']
        assert (await local.ask(payload)).status=='invalid'
    asyncio.run(go())
