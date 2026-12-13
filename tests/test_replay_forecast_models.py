import asyncio
from types import SimpleNamespace

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from ctb.backtest.routes import register_backtest_routes


def test_model_selector_reads_only_saved_brackets_and_keeps_candidate_separate(tmp_path):
    from ctb.backtest import replay_models as models
    from ctb.backtest.journal import BacktestJournal, Budget
    from ctb.backtest.provider import CallOutcome
    from dataclasses import replace
    from test_backtest_jobs import dataset

    async def verify():
        db = BacktestJournal(tmp_path / 'fixture.db')
        d = dataset()
        d = replace(d, request=replace(d.request, symbol='EURUSD.pro', timeframe='15')).sealed()
        preview = db.save_preview(d, 10, manifest={'model': 'typesafe/jev-1.14'})
        run = db.admit(preview['id'], 'one', Budget(1, 10))['id']
        q = {k: {'type':'choice', 'criteria':dict.fromkeys(('target_first','stop_first','neither'), 'text'),
                 'instructions':k} for k in ('long_bracket','short_bracket')}
        payload = {'state': {'price':1.08}, 'questions': {**q, 'direction': {'type':'noul'}}}
        prob = {'target_first':.5, 'stop_first':.3, 'neither':.2}
        db.reserve_call(run, 0, 10, payload)
        db.record_call(run, 0, CallOutcome('ok', parsed={k: {'probs':prob} for k in q}, charge_microusd=1))
        db.step(run,0,{'at_ms':d.candidates[0], 'action':'flat', 'outcomes':{'future':'private'}})
        db.finish(run, 'stopped')
        store = models.ReplayModels(tmp_path/'models')
        seen=[]
        async def infer(data):
            seen.append(data)
            return {'brackets':{k: {**prob, 'target_first':.4, 'stop_first':.4} for k in q}, 'truncated':True}
        store.infer=infer
        app=web.Application()
        register_backtest_routes(app,lambda:SimpleNamespace(journal=db),catalogue=lambda:[],replay_models=store)
        async with TestClient(TestServer(app)) as c:
            path=f'/api/backtests/runs/{run}/forecast/0'
            saved=await (await c.get(path)).json()
            assert saved['model']=='typesafe/jev-1.14' and saved['brackets']['long_bracket']==prob
            assert (await c.get(path+'?model=arbitrary')).status==400
            assert (await c.get(path.replace('forecast/0','forecast/1'))).status==404
            get_laya=lambda: c.get(path+'?model=laya-classic')
            assert (await (await get_laya()).json())['status']!='ready' and not seen
            out=await (await c.post(path,json={'model':'laya-classic'})).json()
            assert out['status']=='ready' and out['truncated'] and out['brackets']['short_bracket']['stop_first']==.4
            assert seen==[{'state':payload['state'],'questions':q}]
            assert (await (await get_laya()).json())['brackets']==out['brackets']
            await c.post(path,json={'model':'laya-classic'})
            assert len(seen)==1 and db.get(run)['usage']['attempts']==1
            assert len(db.list())==1 and db.call(run,0)['input']==payload
            other=replace(d,request=replace(d.request,symbol='GOLD.pro')).sealed()
            other_p=db.save_preview(other,10,manifest={'model':'typesafe/jev-1.14'})
            other_r=db.admit(other_p['id'],'two',Budget(1,10))['id']
            assert (await c.post(path.replace(run,other_r),json={'model':'laya-classic'})).status==400
        db.close()
    asyncio.run(verify())


def test_cache_key_distinguishes_the_order_of_choice_options(tmp_path):
    from ctb.backtest.replay_models import ReplayModels

    store = ReplayModels(tmp_path)
    keys = ('stop_first', 'target_first', 'neither')
    def payload(order):
        return {'state': {'price':1.08}, 'questions': {'long_bracket': {'criteria':dict.fromkeys(order,'outcome')}}}
    assert store.cache_file(payload(keys)) != store.cache_file(payload(reversed(keys)))


def test_cache_does_not_show_forecast_from_a_different_input(tmp_path):
    from ctb.backtest.replay_models import ReplayModels, BRACKETS

    store = ReplayModels(tmp_path)
    a, b = ({'state': {'price':px}, 'questions':{}} for px in (1.07, 1.09))
    prob = {'target_first':.4, 'stop_first':.5, 'neither':.1}
    store.save(a, {'brackets':{k: prob for k in BRACKETS},'truncated':False})
    store.cache_file(b).write_bytes(store.cache_file(a).read_bytes())
    assert asyncio.run(store.forecast(b,compute=False))['status'] != 'ready'


def test_classic_projection_retains_bracket_and_market_evidence_instead_of_glossary():
    from ctb.backtest.replay_models import bracket_input, compact_market_state, BRACKETS

    rate = {'neither':.5,'stop_first':.3,'target_first':.2}
    q = {k:{'type':'choice','criteria':dict.fromkeys(rate,'description'),'instructions':k} for k in BRACKETS}
    state = {'glossary': 'long technical glossary '*2000, 'last_price':1.098265,
             'trade_plan':{'max_holding_minutes':690, 'long_stop_pct_below_entry':.23,'long_target_pct_above_entry':.344},
             'historical_base_rates':{k:rate for k in BRACKETS},
             'trend_by_timeframe':{'15m':{'rsi14':70.4,'return_last_bar_pct':.065},'1h':{'rsi14':53.2}}}
    projected = bracket_input({'state':state,'questions':q})
    assert list(projected['questions']['long_bracket']['criteria']) == ['target_first','stop_first','neither']
    text = compact_market_state(projected['state'])
    assert 'glossary' not in text and '1.098265' in text and '690' in text and '0.344' in text
    assert '0.2/0.3/0.5' in text and '70.4' in text and '53.2' in text
