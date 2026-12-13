import random

from ctb.cross_asset.quant import Rule, features, rows_for, walk_forward
from ctb.cross_asset.research import Agent, Journal, Protocol

from test_quant import bars


def test_quadratic_effect_is_recovered_without_claiming_causation():
    rng=random.Random(170)
    leader=[rng.gauss(0,.002) for _ in range(1800)]
    follower=[0.,0.]+[.003*((x/.002)**2-1)+rng.gauss(0,.0003) for x in leader[:-2]]
    control=[rng.gauss(0,.002) for _ in leader]
    panel=features({"aa":bars(leader),"bb":bars(follower),"cc":bars(control)},5)
    linear=rows_for(panel,Rule(("aa",),"bb",5,1,1),controls=("cc",))
    nonlinear=rows_for(panel,Rule(("aa",),"bb",5,1,1,model="quadratic"),controls=("cc",))
    args={"start":0,"stop":1800*300+8,"step":300,"seed":42}
    assert walk_forward(linear,**args)["mse_skill"]<.10
    assert walk_forward(nonlinear,**args)["mse_skill"]>.80


def test_nonlinear_common_factor_is_not_credited_to_the_source():
    rng=random.Random(170)
    factor=[rng.gauss(0,.002) for _ in range(1800)]
    follower=[0.,0.]+[.003*((x/.002)**2-1)+rng.gauss(0,.0003) for x in factor[:-2]]
    panel=features({"aa":bars(factor),"bb":bars(follower),"cc":bars(factor)},5)
    nonlinear=rows_for(panel,Rule(("aa",),"bb",5,1,1,model="quadratic"),controls=("cc",))
    verdict=walk_forward(nonlinear,start=0,stop=1800*300+8,step=300,seed=42)
    assert abs(verdict["mse_skill"]) < 1e-9


def test_restart_does_not_repeat_same_frozen_trial_but_accepts_new_snapshot(tmp_path):
    key=tmp_path/"research.sqlite3"
    rng=random.Random(993)
    first=[rng.gauss(0,.002) for _ in range(1600)]
    source={"aa":bars(first),"bb":bars([0.,0.]+first[:-2]),"cc":bars([rng.gauss(0,.002) for _ in first])}
    a=Protocol("demo",5,0,1600*300+6,tuple(source),budget=1,seed=42)
    b=Protocol("demo",5,0,1600*300+6,tuple(source),budget=1,seed=99)
    def replay(p, name, series):
        j=Journal(key); run=j.start(name,p)
        for _ in range(3):
            Agent(Journal(key)).advance(run,series)
        assert j.run(run)["stage"]=="LEARN"
        row,=j.experiments(run)
        return run,row
    initial,record=replay(a,"first",source)
    again,reused=replay(b,"resume",source)
    assert initial!=again and reused["reused_from"]["run"]==initial
    assert record["evidence"]==reused["evidence"]
    later=Protocol("demo",5,500_000,750_000,tuple(source),budget=1)
    prior=Journal(key).prior_evidence(later)
    assert prior[record["signature"]]["count"]==1  # A cached row is not a second supporting experiment.
    changed={**source,"cc":bars([rng.gauss(0,.002) for _ in first])}
    rule=Protocol("demo",5,0,1600*300+6,tuple(source),budget=1,seed=107)
    _,fresh=replay(rule,"new-bars",changed)
    assert "reused_from" not in fresh
