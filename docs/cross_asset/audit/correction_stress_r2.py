"""Run the frozen R2 paired methods/power study; requires offline audit NumPy/SciPy."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys
import time

import numpy as np
from scipy.special import ndtr, stdtr
from scipy.signal import lfilter
from scipy.stats import beta

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from ctb.cross_asset.feasibility import cohort_budget

SIZES=(128,512,1024,1536,2048,3072,4096)
NULLS=("iid","seasonal","heteroscedastic","t3","outliers","ar94","ar98","scheduled_closure","missing_sessions","family_null")
EFFECTS=("useful_5_pct","moderate_15_pct","family_useful_5_pct")
PROFILES=(*NULLS,*EFFECTS)
METHODS=("hac6_isolated","fixed_long_batches")
EFFECT_MIN=.001
ALPHA=.05
DEV_SEED,EVAL_SEED=561_027_001,781_923_717


def useful_shift(skill):
    # Numerically stable smaller root; E[ΔMSE]/E[MSE_base] with sigma=.001.
    a=2*.001-skill*.001
    return 2*skill*(.0005**2+.001**2)/(a+sqrt(a*a-4*skill**2*(.0005**2+.001**2)))


def make_panels(profile,n,seed,offset,take):
    rng=np.random.default_rng(np.random.SeedSequence([seed,PROFILES.index(profile),n,offset]))
    multi=profile.startswith("family_")
    k=5 if multi else 1
    clock=np.arange(n)
    noise=rng.normal(0,.001,(take,k,n,8))
    scheduled=np.ones((take,n),dtype=bool)
    observed=scheduled.copy()
    if profile=="seasonal":
        phase=rng.integers(0,16,(take,1))
        noise=.4*noise+.0009*np.sin(2*np.pi*(clock+phase)/16)[:,None,:,None]
    elif profile=="heteroscedastic":
        phase=rng.integers(0,16,(take,1))
        noise*=np.where((clock+phase)%16<8,.2,1.8)[:,None,:,None]
    elif profile=="t3":
        noise=rng.standard_t(3,noise.shape)*(.001/sqrt(3))
    elif profile=="outliers":
        noise=.32*noise+np.where(rng.random(noise.shape)<.01,rng.choice([-.012,.012],noise.shape),0.)
    elif profile in ("ar94","ar98"):
        rho=.94 if profile=="ar94" else .98
        innovations=rng.normal(0,.0005*sqrt(1-rho**2),(take,n))
        condition=rng.normal(0,rho*.0005,(take,1))
        state,_=lfilter([1],[1,-rho],innovations,zi=condition,axis=1)
        noise=.1*noise+state[:,None,:,None]
    elif profile=="scheduled_closure":
        # 112 blocks is five approximate UTC weekdays out of 157 blocks/week.
        phase=rng.integers(0,157,(take,1))
        scheduled=(clock+phase)%157<112
        observed=scheduled.copy()
    elif profile=="missing_sessions":
        observed=rng.random((take,n))>=.14  # Unexpected loss: no silent filling.
    if multi:
        noise=sqrt(.65)*rng.normal(0,.001,(take,1,n,8))+sqrt(.35)*noise
    targets=.0005+noise
    if profile in EFFECTS:
        targets[:,0]+=useful_shift(.15 if profile==EFFECTS[1] else .05)
    baseline=np.sum(targets*targets,axis=-1)
    full=np.sum((targets-.001)**2,axis=-1)
    counts=np.broadcast_to((observed*8)[:,None,:],baseline.shape).copy()
    scores=((1-EFFECT_MIN)*baseline-full)*observed[:,None,:]
    return scores,counts,np.any(scheduled & ~observed,axis=1)


def _stability(scores,counts):
    n=scores.shape[-1]
    stable=np.ones(scores.shape[:-1],dtype=bool)
    for quarter in range(4):
        a,b=quarter*n//4,(quarter+1)*n//4
        part=scores[...,a:b]
        stable &= (part.sum(axis=-1)>0) & ((part>0).sum(axis=-1)*2>(counts[...,a:b]>0).sum(axis=-1))
    return stable


def _hac(scores,counts):
    total=counts.sum(axis=-1)
    net=scores.sum(axis=-1)
    center=scores-counts*np.divide(net,total,out=np.zeros_like(net),where=total>0)[...,None]
    variance=np.sum(center*center,axis=-1)
    robust=variance.copy()
    for lag in range(1,7):
        robust+=2*(1-lag/7)*np.sum(center[...,lag:]*center[...,:-lag],axis=-1)
    variance=np.maximum(robust,variance)
    stat=np.divide(net,np.sqrt(variance),out=np.zeros_like(net),where=variance>0)
    supported=(variance>0)&(total>=200)&((counts>0).sum(axis=-1)>=24)
    return ndtr(-stat),supported


def batch_variant(scores,counts,width,ddof=1):
    n=scores.shape[-1]
    groups=n//width
    if groups<16 or n%width:
        return np.ones(scores.shape[:-1]),np.zeros(scores.shape[:-1],dtype=bool)
    dims=(*scores.shape[:-1],groups,width)
    x=scores.reshape(dims).sum(axis=-1)
    w=counts.reshape(dims).sum(axis=-1)
    active=w>0
    m=active.sum(axis=-1)
    W=w.sum(axis=-1)
    net=x.sum(axis=-1)
    center=x-w*np.divide(net,W,out=np.zeros_like(net),where=W>0)[...,None]
    ratio=np.divide(m,m-ddof,out=np.ones_like(net),where=m>ddof)
    variance=np.sum(center*center,axis=-1)*ratio
    sum_w2=np.sum(w*w,axis=-1)
    kish=np.divide(W*W,sum_w2,out=np.zeros_like(net),where=sum_w2>0)
    supported=(m>=16)&(variance>0)&(kish>=.8*m)&(np.max(w,axis=-1)*m<=2*W)
    stat=np.divide(net,np.sqrt(variance),out=np.zeros_like(net),where=variance>0)
    return stdtr(np.maximum(m-1,1),-stat),supported


def _infer(method,scores,counts,unexpected):
    if method==METHODS[0]:
        p,supported=_hac(scores,counts)
    else:
        a,sa=batch_variant(scores,counts,64)
        b,sb=batch_variant(scores,counts,128)
        p,supported=np.maximum(a,b),sa&sb
    supported &= ~unexpected[:,None]
    # Multiplicity on all eligible p-values, with abstentions p=1. Unstable fits
    # still count in the family, then fail the additional evidence check.
    p=np.where(supported,p,1.)
    m=p.shape[-1]; indices=np.argsort(p,axis=-1); ordered=np.take_along_axis(p,indices,axis=-1)
    by=np.minimum.accumulate((ordered*m*sum(1/i for i in range(1,m+1))/np.arange(1,m+1))[...,::-1],axis=-1)[...,::-1]
    holm=np.maximum.accumulate(ordered*np.arange(m,0,-1),axis=-1)
    selective=np.take_along_axis((by<=ALPHA)&(holm<=ALPHA),np.argsort(indices,axis=-1),axis=-1)
    return selective & supported & _stability(scores,counts), supported


def run_at(n,seed,trials):
    result={}
    for profile in PROFILES:
        data={m:{"false":0,"true":0,"no_support":0,"decision_count_sum":0} for m in METHODS}
        for offset in range(0,trials,24):
            take=min(trials-offset,24)
            scores,counts,unexpected=make_panels(profile,n,seed,offset,take)
            for m in METHODS:
                yes,supported=_infer(m,scores,counts,unexpected)
                d=data[m]
                if profile in EFFECTS:
                    d["true"]+=int(yes[:,0].sum())
                    d["false"]+=int(yes[:,1:].any(axis=1).sum())
                else:
                    d["false"]+=int(yes.any(axis=1).sum())
                d["no_support"]+=int((~supported[:,0]).sum())
                d["decision_count_sum"]+=int(counts[:,0].sum())
        for d in data.values():
            d.update(false_rate=d["false"]/trials,true_rate=d["true"]/trials,mean_decisions=d["decision_count_sum"]/trials)
            if profile in NULLS or profile==EFFECTS[-1]:
                f=d["false"]
                d["false_upper_cp95_simultaneous"]=1. if f==trials else float(beta.ppf(1-.05/(len(NULLS)+1),f+1,trials-f))
            if profile in EFFECTS:
                t=d["true"]
                d["true_lower_cp95"]=0. if not t else float(beta.ppf(.05,t,trials-t+1))
        result[profile]=data
    return result


def passes_dev(result):
    method=METHODS[-1]
    return (all(result[p][method]["false_rate"]<=.05 for p in (*NULLS,EFFECTS[-1])) and
            all(result[p][method]["true_rate"]>=.8 for p in (EFFECTS[0],EFFECTS[-1])))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",required=True,choices=("development","evaluation"))
    p.add_argument("--development-file",type=Path)
    args=p.parse_args()
    spec=sha256(Path(__file__).with_name("CORRECTION_INFERENCE_SPEC_R2.md").read_bytes()).hexdigest()
    t=time.monotonic()
    if args.stage=="development":
        profiles={str(n):run_at(n,DEV_SEED,192) for n in SIZES}
        candidate=next((n for n in SIZES if passes_dev(profiles[str(n)])),None)
        doc={"seed":DEV_SEED,"trials":192,"selected_blocks":candidate,"diagnostic_blocks":candidate or SIZES[-1],"profiles":profiles}
    else:
        if not args.development_file:
            p.error("Frozen independent development document required")
        raw=args.development_file.read_bytes()
        dev=json.loads(raw)
        if dev.get("protocol_sha256")!=spec or dev.get("stage")!="development" or dev.get("seed")!=DEV_SEED:
            p.error("Development evidence differs from frozen R2 protocol")
        chosen=dev["selected_blocks"]
        n=dev["diagnostic_blocks"]
        if n not in SIZES or chosen not in (None,n) or n!=(chosen or SIZES[-1]):
            p.error("Unregistered choice of evaluation size")
        r=run_at(n,EVAL_SEED,1000)
        method=METHODS[-1]
        gates={p:r[p][method]["false_upper_cp95_simultaneous"]<=.075 for p in (*NULLS,EFFECTS[-1])}
        power={p:r[p][method]["true_lower_cp95"]>=.8 for p in (EFFECTS[0],EFFECTS[-1])}
        doc={"seed":EVAL_SEED,"trials":1000,"selected_blocks":chosen,"evaluated_blocks":n,
             "development_sha256":sha256(raw).hexdigest(),"profiles":r,"size_gates":gates,"power_gates":power,
             "synthetic_gate_passed":chosen is not None and all(gates.values()) and all(power.values()),
             "market_activation_authorized":False,
             "budget":cohort_budget(required_blocks=n,step_seconds=60,block_bars=64,decisions_per_block=8)}
    print(json.dumps({"scope":"SYNTHETIC_R2_NOT_MARKET", "stage":args.stage,"protocol_sha256":spec,
                      **doc,"duration_seconds":round(time.monotonic()-t,3)},indent=2,allow_nan=False))


if __name__=="__main__": main()
