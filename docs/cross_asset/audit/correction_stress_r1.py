"""Run the frozen R1 paired evaluation (SciPy is an audit-only dependency)."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.stats import beta

from ctb.cross_asset.quant import Sample
from ctb.cross_asset.validation import BOOTSTRAP_DRAWS, POLICY_VERSION, _bootstrap_means, _verdict, score_models

NULLS = ("iid","seasonal","heteroscedastic","student3","outliers","persistent","missing_sessions")
ALTERNATIVES = ("useful_5_pct","moderate_15_pct")
COUNTS = ("VALIDATED","REJECTED","INSUFFICIENT_EVIDENCE")
BEGIN, END, STEP = 0, 128*64*60, 60
FROZEN = {"last_training_label":-300,"common":(0.,[],[],[]),"full":(.001,[],[],[])}


@lru_cache(maxsize=40)
def _weights(n, seed):
    rng=random.Random(seed)
    return np.asarray([np.bincount(rng.choices(range(n),k=n),minlength=n) for _ in range(BOOTSTRAP_DRAWS)],dtype=float)


def fast_bootstrap_means(groups,seed):
    group=np.asarray(groups,dtype=float)
    totals=np.einsum("ij,jk->ik",_weights(len(groups),seed),group,optimize=False)
    return zip((totals[:,0]/totals[:,2]).tolist(),(totals[:,1]/totals[:,2]).tolist())


def verify_bootstrap_equivalence():
    for n in (6,43,128,256):
        groups=[(math.sin(i),1+math.cos(i),i%11+1) for i in range(n)]
        baseline=np.asarray(list(_bootstrap_means(groups,19)))
        actual=np.asarray(list(fast_bootstrap_means(groups,19)))
        np.testing.assert_allclose(actual,baseline,atol=1e-13,rtol=0)


def verify_verdict_equivalence():
    for name in (*NULLS,*ALTERNATIVES):
        samples=list(_panel(name,random.Random(317021)))
        for policy in ("xasset-prospective-4",POLICY_VERSION):
            args=dict(begin=BEGIN,end=END,step=STEP,seed=19,policy=policy)
            direct=score_models("check",FROZEN,samples,**args)
            vector=score_models("check",FROZEN,samples,bootstrap=fast_bootstrap_means,**args)
            assert direct.n==vector.n and direct.p==vector.p and direct.skill==vector.skill
            assert _verdict(direct,direct.p,direct.p)==_verdict(vector,vector.p,vector.p)


def _bias(skill):
    # Solve (2 × .001 × bias) / (sigma² + (.0005+bias)²) = target skill.
    low, high = 0., .0005
    for _ in range(50):
        x = (low+high)/2
        if .002*x/(.001**2+(.0005+x)**2) >= skill:
            high = x
        else:
            low = x
    return (low+high)/2


def _panel(scenario, rng):
    phase = rng.randrange(16)
    latent = rng.gauss(0,.0005)
    effect = _bias(.05 if scenario==ALTERNATIVES[0] else .15) if scenario in ALTERNATIVES else 0.
    for cell in range(128):
        latent = .94*latent+math.sqrt(1-.94**2)*rng.gauss(0,.0005)
        omitted = scenario=="missing_sessions" and rng.random()<.14
        for offset in range(8):
            t=(cell*64+3+offset*7)*60
            e=rng.gauss(0,.001)
            if scenario=="seasonal":
                e=.4*e+.0009*math.sin(math.tau*(cell+phase)/16)
            elif scenario=="heteroscedastic":
                e *= .2 if (cell+phase)%16<8 else 1.8
            elif scenario=="student3":
                e /= math.sqrt(sum(rng.gauss(0,1)**2 for _ in range(3)))
            elif scenario=="outliers":
                e=e*.32+(rng.choice((-1,1))*.012 if rng.random()<.01 else 0.)
            elif scenario=="persistent":
                e=.1*e+latent
            if not omitted:
                yield Sample(t,t+60,t+120,0.,0.,(0.,),True,.0005+effect+e)


def _run_cell(item, seed):
    profile, ix = item
    pos=(*NULLS,*ALTERNATIVES).index(profile)
    rows = list(_panel(profile,random.Random(seed+pos*100_000+ix)))
    result = []
    # The bootstrap draws and cohort are identical between policies. Cross-family
    # multiplicity is applied to the Monte Carlo confidence bounds at aggregation.
    for policy in ("xasset-prospective-4",POLICY_VERSION):
        p = score_models("single-family-member",FROZEN,rows,begin=BEGIN,end=END,step=STEP,seed=19,policy=policy,
                         bootstrap=fast_bootstrap_means)
        result.append((_verdict(p,p.p,p.p),p.n))
    return profile,result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("development","evaluation"), required=True)
    parser.add_argument("--workers", type=int, default=6)
    args=parser.parse_args()
    if not 1<=args.workers<=12:
        parser.error("Use 1–12 local workers")
    start=time.monotonic()
    verify_bootstrap_equivalence()
    verify_verdict_equivalence()
    seed,trials=(317021,32) if args.stage=="development" else (1904161,1000)
    scenarios={p:{name:{"counts":dict.fromkeys(COUNTS,0),"scored_total":0} for name in (
        "xasset-prospective-4",POLICY_VERSION)} for p in (*NULLS,*ALTERNATIVES)}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for p,cells in pool.map(partial(_run_cell,seed=seed),((p,i) for p in scenarios for i in range(trials)),chunksize=8):
            for name,(verdict,n) in zip(scenarios[p],cells):
                scenarios[p][name]["counts"][verdict]+=1
                scenarios[p][name]["scored_total"]+=n
    for p, results in scenarios.items():
        for row in results.values():
            k=row["counts"]["VALIDATED"]
            row["rate"]=k/trials
            row["mean_scored"]=row["scored_total"]/trials
            if p in NULLS:
                row["simultaneous_upper_cp95"]=1. if k==trials else float(beta.ppf(1-.05/len(NULLS),k+1,trials-k))
                row["criterion_met"]=row["simultaneous_upper_cp95"]<=.075
            else:
                row["lower_cp95"]=0. if not k else float(beta.ppf(.05,k,trials-k+1))
                row["criterion_met"]=row["lower_cp95"]>=.8
    spec = Path(__file__).with_name("CORRECTION_INFERENCE_SPEC_R1.md")
    print(json.dumps({"scope":"SYNTHETIC_R1_ONLY","stage":args.stage,"trial_seed":seed,"replications":trials,
                      "bootstrap_engine":"numpy_weighted_equivalent_verified_against_runtime",
                      "protocol_sha256":sha256(spec.read_bytes()).hexdigest(),"profiles":scenarios,
                      "qualified":args.stage=="evaluation" and all(scenarios[p][POLICY_VERSION]["criterion_met"]
                          for p in (*NULLS,ALTERNATIVES[0])),"duration_seconds":round(time.monotonic()-start,3)},indent=2,allow_nan=False))


if __name__=="__main__": main()
