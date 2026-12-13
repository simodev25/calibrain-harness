"""10 expériences et contrôles négatifs. Aucune connexion ni persistance produit."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
from scipy import signal
from quant_audit import (SEED, Bar, check_grid, compare_plan, corr, correlation_breaks,
                         independent, normalize, q, reference_pairs, save, _make_plans)

N, STEP = 2400, 300
STOP = (N+1)*STEP+30
rng = np.random.default_rng(SEED)
x, noise, ctrl, factor = rng.normal(size=(4, N))


def delay(a, k=2):
    return np.r_[np.zeros(k), a[:-k]]


def ar(a):
    return signal.lfilter([np.sqrt(1-.97**2)], [1., -.97], a)


def bars(r, offset=0):
    prices = np.exp(np.r_[0., .001*r.cumsum()])*100
    return [Bar(t-STEP,t,t+5,t+5,c,c,c,c) for i,c in enumerate(prices)
            for t in [(i+1)*STEP+offset]]


def run(a, b, offset=0, control=ctrl):
    seq = {"A": bars(a), "B": bars(b, offset), "C": bars(control)}
    panel = q.features(seq, 5)
    ref = {s: independent(v, STEP) for s,v in seq.items()}
    close = {s:{r.end:r.close for r in v} for s,v in seq.items()}
    subset = {s:panel[s] for s in "AB"}
    tests = check_grid(subset, ref, close, 5, STOP+offset)
    plans, grid = _make_plans(panel, SimpleNamespace(minutes=5, budget=12, control_policy=(), start=0, stop=STOP), [])
    output = {"grid": tests, "plans": [r["rule"] for r in plans],
              "breaks":correlation_breaks(subset, 5, now=STOP)}
    for src,dst in ("AB","BA"):
        pairs = reference_pairs(ref,close,src,dst,STEP,1,1)
        item = {"r2":corr(pairs), "early":corr(pairs[:400]), "late":corr(pairs[-400:]),
                "r0":corr(reference_pairs(ref,close,src,dst,STEP,0)),
                "r1":corr(reference_pairs(ref,close,src,dst,STEP,1))}
        for model in ("linear","quadratic"):
            rule = q.Rule((src,),dst,5,1,1,model=model)
            item[model] = compare_plan(panel,ref,close,rule,["C"],0,STOP)
            item[model]["selected"] = rule.document() in output["plans"]
        output[src+dst] = item
    print(*(str(round(v,5)) if v is not None else "-" for d in ("AB","BA") for v in
            [output[d]["r0"],output[d]["r1"],output[d]["r2"],
             *(output[d][m]["expanding"]["code"] for m in ("linear","quadratic"))]),
          output["AB"]["quadratic"]["selected"],flush=True)
    return output


def clocks():
    a,b = bars(x),bars(delay(x))
    t = a[100].end
    # La barre n°90 est reçue après la décision n°100. Son effet ne porte que sur le MAD.
    a[90] = replace(a[90],ingested=t+60)
    panel = q.features({"A":a,"B":b},5)
    rule = q.Rule(("A",),"B",5,1,1,(q.Condition("A","return_zscore",">",-20),))
    def contains(panel, rule, observed=True, stop=None):
        return any(r.decision == t+45 for r in q.rows_for(panel,rule,decision_delay=45,
                   observed=observed,outcome_stop=stop))
    plain = replace(rule,conditions=())
    gap = q.features({"A":a,"B":b[:101]+b[102:]},5)
    tests = {"late_history_observed":contains(panel,rule), "modeled":contains(panel,rule,False),
             "observed_return":contains(panel,plain), "missing_entry":contains(gap,plain),
             "stop_equal":contains(panel,plain,stop=t+605), "stop_after":contains(panel,plain,stop=t+606)}
    assert list(tests.values()) == [False, True, True, False, False, True]
    mutated = q.features({"B":b[:101]+bars(noise)[101:]},5)
    assert all(mutated["B"][s] == f for s,f in panel["B"].items() if s<=t)
    for v in (0,-1,float("nan")):
        try:
            normalize(dict(time=0,close_time=300,open=1,high=1,low=v,close=v),step=300,ingested=305)
        except ValueError:
            continue
        raise AssertionError(v)
    tests.update(prefix_invariant=True, invalid_prices_rejected=True)
    return tests


if __name__ == "__main__":
    d = delay(x)
    shape = np.linspace(1.,0.,N)
    hidden = factor+.1*x,delay(factor)+.1*noise
    experiments = {
        "independent":(x,noise), "simultaneous":(x,x+.1*noise), "positive":(x,d+.1*noise),
        "negative":(x,-d+.1*noise), "nonlinear":(x,delay(x*x-1)+.1*noise),
        "hidden":hidden, "fade":(x,shape*d+.3*noise),
        "flip":(x,np.where(shape>.5,d,-d)+.1*noise),
        "async":(x,d+.1*noise,17), "AR97":(ar(x),ar(noise))}
    extra = {"factor_observed":(*hidden,0,factor), "immediate":(x,delay(x,1)+.1*noise),
             "clock_2_bars":(x,x+.1*noise,600), "lag3":(x,delay(x,3)+.1*noise),
             "concurrent_flip":(x,np.where(np.arange(N)<N-192,x,-x)+.1*noise)}
    results = {"seed":SEED,"n":N,"clock_checks":clocks()}
    for name,args in {**experiments,**extra}.items():
        print(name,end=" ")
        results[name] = run(*args)
    save("synthetic",results)
