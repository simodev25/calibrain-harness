"""Sensibilité du criblage et des ruptures, sans journal ni services."""
import numpy as np
from scipy import stats
from quant_audit import q, save, correlation_breaks, _make_plans, _challenge
from quant_synthetic import bars, ar, delay, STEP, N, STOP, x, noise, ctrl
from ctb.cross_asset.research import Protocol


def build(a,b,c):
    return q.features({s: bars(v) for s,v in zip("abc",(a,b,c))},5)


def explore(seed):
    a,z,c = np.random.default_rng(seed).standard_normal((3,N))
    panel = build(a,delay(a*a-1)+.1*z,c)
    plans, _ = _make_plans(panel, Protocol("test",5,0,STOP,tuple("abc")), [])
    direct = q.Rule(("a",),"b",5,1,1,model="quadratic")
    rows = q.rows_for(panel,direct,controls=("c",))
    skill = q.walk_forward(rows,start=0,stop=STOP,step=STEP)["mse_skill"]
    return {"seed":seed, "skill":skill, "selected":any(r["signature"]==direct.signature for r in plans),
            "any_correct_pair_quadratic":any(r["rule"].get("model")=="quadratic" and
                r["rule"]["sources"]==["a"] and r["rule"]["target"]=="b" for r in plans)}


def breaks(seed):
    a,b = np.random.default_rng(seed).standard_normal((2,620))
    out = {"seed":seed}
    for mode,u,v in [("iid",a,b),("AR97",ar(a),ar(b))]:
        panel = q.features({"a":bars(u),"b":bars(v)},5)
        out[mode] = correlation_breaks(panel,5,now=621*STEP+10)
    return out


def lag_and_reverse():
    out = {}
    for k in (2,3):
        panel = build(x,delay(x,k)+.1*noise,ctrl)
        plans, grid = _make_plans(panel,Protocol("test",5,0,STOP,tuple("abc")),[])
        for src,dst in ("ab","ba"):
            rule = q.Rule((src,),dst,5,k-1,1)
            rows = q.rows_for(panel,rule,controls=("c",))
            e,f = [q.walk_forward(rows,start=0,stop=STOP,step=STEP,expanding=exp) for exp in (True,False)]
            out[str(k)+src+dst] = {"selected":any(p["signature"]==rule.signature for p in plans),
                "exploratory_challenge":_challenge(e,f), "expanding":e,"rolling":f,
                "r":stats.pearsonr([r.sources[0] for r in rows],[r.y for r in rows]).statistic,
                "prefix_grid":[v for v in grid if v["source"]==src and v["target"]==dst]}
    return out


if __name__ == "__main__":
    results = lag_and_reverse()
    trials = [explore(s) for s in range(31000,31032)]
    null = [breaks(s) for s in range(81000,81128)]
    save("stress",{"lag":results,"screen":trials,"null":null})
    print({k:(r["selected"],r["r"],r["expanding"]["mse_skill"],r["exploratory_challenge"]) for k,r in results.items()})
    print("screen",sum(r["selected"] for r in trials),sum(r["any_correct_pair_quadratic"] for r in trials),
          min(r["skill"] for r in trials))
    print({mode:sum(bool(r[mode]) for r in null) for mode in ("iid","AR97")})
