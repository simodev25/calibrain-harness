"""Frozen synthetic qualification battery, not a market backtest or tuning target."""
from __future__ import annotations

import json
import math
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from ctb.cross_asset.quant import Sample
from ctb.cross_asset.validation import _verdict, score_models

SEED = 822_120
TRIALS = 32
BASELINE = 0.
FORECAST = .001
NEUTRAL = .0005  # Exactly equal squared-error risk when E[y]=NEUTRAL.
PROFILES = ("independent", "seasonal", "heteroscedastic", "rare_outliers", "regime_persistence",
            "constant_true", "noisy_true")


def rows_for_profile(profile, rng):
    state = rng.gauss(0,.0005)
    phase = rng.randrange(16)
    polarity = rng.choice((-1,1))
    for cell in range(64):
        state = .93*state + math.sqrt(1-.93**2)*rng.gauss(0,.0005)
        for offset in range(8):
            n = cell*64+3+offset*7
            t = n*60
            shock = rng.gauss(0,.001)
            if profile == "seasonal":
                shock = .0009*math.sin(math.tau*(cell+phase)/16)+.3*shock
            elif profile == "heteroscedastic":
                shock *= .2 if (cell+phase)%16 < 8 else 1.8
            elif profile == "rare_outliers":
                shock = shock*.25 + (rng.choice((-1,1))*.012 if rng.random() < .01 else 0)
            elif profile == "regime_persistence":
                shock = state + shock*.1
            elif profile == "constant_true":
                shock *= .25
            elif profile == "noisy_true":
                shock = shock*.75 + state*.25 + polarity*.00005*math.sin(math.tau*cell/32)
            bias = .00028 if profile.endswith("_true") else 0.
            yield Sample(t,t+60,t+120,0.,0.,(0.,),True,NEUTRAL+bias+shock)


def run(seed=SEED):
    start = time.perf_counter()
    result = {}
    frozen = {"last_training_label":-300,"common":(BASELINE,[],[],[]),"full":(FORECAST,[],[],[])}
    for index, profile in enumerate(PROFILES):
        counts = {"VALIDATED":0,"INSUFFICIENT_EVIDENCE":0,"REJECTED":0}
        total_scored = 0
        for i in range(TRIALS):
            rng = random.Random(seed+index*1000+i)
            proof = score_models("synthetic",frozen,list(rows_for_profile(profile,rng)),begin=0,end=64*64*60,step=60,seed=19)
            counts[_verdict(proof,proof.p,proof.p)] += 1
            total_scored += proof.n
        result[profile] = {"truth":"POSITIVE_SKILL" if profile.endswith("_true") else "ZERO_SKILL",
                           "scored_windows":total_scored, **counts}
    return {"scope":"SYNTHETIC_FIXED_FORECASTS_NOT_EMPIRICAL_QUALIFICATION", "seed":seed,"trials_per_profile":TRIALS,
            "nuisance":"Known forecast means, multiple deterministic data-generating processes; no market data or tuning",
            "profiles":result,"wall_s":time.perf_counter()-start}


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=SEED)
    print(json.dumps(run(p.parse_args().seed),indent=2,allow_nan=False))
