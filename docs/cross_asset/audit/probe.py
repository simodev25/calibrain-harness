"""Reproducible local audit: real archive read-only, independent SciPy/NumPy reference, synthetic load."""
import argparse
from collections import Counter
from itertools import combinations
import json
import math
from pathlib import Path
import random
import resource
import sqlite3
import sys
import time
import warnings

import numpy as np
from scipy import stats
import scipy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from ctb.cross_asset.data import Bar
from ctb.cross_asset.quant import Rule, features, rows_for, screen, simultaneous, walk_forward
from ctb.cross_asset.research import _challenge


def generated(stream, *, offset=0, step=300):
    result, log_price = [], math.log(100)
    for i, value in enumerate(stream):
        old = log_price
        log_price += value
        a, b = math.exp(old), math.exp(log_price)
        t = offset + i * step
        result.append(Bar(t, t+step, t+step+5, t+step+7, a, max(a,b), min(a,b), b, 100, 0, 2))
    return result


def scenarios():
    n = 2200
    rng = np.random.default_rng(142)
    a, err, c = rng.normal(0,.002,(3,n))
    lag = np.r_[np.zeros(2), a[:-2]]
    fast = np.r_[0., a[:-1]]
    quadratic = lag**2 / .002 - .002
    decay = np.linspace(1, 0, n)
    changed = np.r_[np.ones(n//2), -np.ones(n//2)]
    shared = rng.normal(0,.002,n)
    delayed = np.r_[np.zeros(2), shared[:-2]]
    ar_a, ar_b = a.copy(), err.copy()
    for i in range(1,n):
        ar_a[i] += .93 * ar_a[i-1]
        ar_b[i] += .93 * ar_b[i-1]
    specs = {
        "independent": (a, err, c, 0), "simultaneous": (a, a+.1*err, c, 0),
        "positive_2bar": (a, lag+.1*err, c, 0), "negative_2bar": (a, -lag+.1*err, c, 0),
        "positive_first_bar": (a, fast+.1*err, c, 0), "nonlinear": (a, quadratic+.1*err, c, 0),
        "hidden_factor": (shared+.1*a, delayed+.1*err, c, 0),
        "observed_factor": (shared+.1*a, delayed+.1*err, shared, 0),
        "decay": (a, lag*decay+.3*err, c, 0), "sign_change": (a, lag*changed+.1*err, c, 0),
        "misaligned": (a, lag+.1*err, c, 17), "unrelated_AR93": (ar_a, ar_b, c, 0),
    }
    result = {}
    for name,(x,y,z,offset) in specs.items():
        panel = features({"aa": generated(x), "bb": generated(y, offset=offset), "cc": generated(z)},5)
        sync = next(r for r in simultaneous(panel) if (r["source"],r["target"])==("aa","bb"))
        grid = screen({k:panel[k] for k in ("aa","bb")},5,lags=(1,2,3),horizons=(1,))
        walk = {}
        for src,dst in (("aa","bb"),("bb","aa")):
            trials = [r for r in grid if r["source"]==src and r["correlation"] is not None]
            top = max(trials,key=lambda r:abs(r["correlation"])) if trials else None
            rule = Rule((src,),dst,5,1,1)
            evidence=walk_forward(rows_for(panel,rule,controls=("cc",)), start=0,stop=n*300+8,step=300)
            walk[src+"->"+dst]={"screen_top":top,"skill_lag1":evidence.get("mse_skill"),"n":evidence["n"],
                "ci":evidence.get("improvement_ci95"),"positive_folds":sum(f["mse_improvement"]>0 for f in evidence.get("folds",[]))}
        result[name]={"simultaneous_r":sync["correlation"],"two_directions":walk,
                      "scipy_first_bar_r":float(stats.pearsonr(x[:-1],y[1:]).statistic)}
    return result


def records(db, market, symbols, minutes, start, stop):
    return {s:[Bar(*r) for r in db.execute("SELECT start,end,available,ingested,open,high,low,close,tick_volume,real_volume,spread_points "
                "FROM bars WHERE market=? AND instrument=? AND minutes=? AND start>=? AND available<? ORDER BY start",
                (market,s,minutes,start,stop))] for s in symbols}


def reference_rows(series, rule, controls):
    """Independent explicit join and causal feature calculation, no ctb scoring helpers."""
    step=rule["minutes"]*60
    prices={s:{bar.end: math.log(bar.close) for bar in seq} for s,seq in series.items()}
    returns={s:{t:matrix[t]-matrix[t-step] for t in matrix if t-step in matrix} for s,matrix in prices.items()}
    target=rule["target"]
    sources=sorted(rule["sources"])
    out=[]
    for t in sorted(returns[target]):
        if any(t not in returns[s] for s in (*sources,*controls)):
            continue
        accepted=True
        missing=False
        for condition in rule["conditions"]:
            name,key,op,cut=(condition[k] for k in ("symbol","feature","operator","value"))
            f=returns[name][t]
            if key=="return_zscore":
                past=[returns[name].get(t-i*step) for i in range(1,25)]
                if any(v is None for v in past):
                    missing=True; break
                center=float(np.median(past)); mad=float(np.median(np.abs(np.asarray(past)-center)))
                if not mad:
                    missing=True; break
                f=(f-center)/(1.4826*mad)
            elif key=="acceleration":
                if t-step not in returns[name]:
                    missing=True; break
                f-=returns[name][t-step]
            accepted &= {">":f>cut,">=":f>=cut,"<":f<cut,"<=":f<=cut}[op]
        if not accepted or missing:
            continue
        lag=rule["lag_bars"]; end=lag+rule["horizon_bars"]
        if any(t+i*step not in prices[target] for i in range(1,end+1)):
            continue
        target_close=prices[target]
        inputs=[returns[target][t]]
        if controls:
            inputs.append(sum(returns[s][t] for s in controls)/len(controls))
        inputs.extend(returns[s][t] for s in sources)
        out.append((t+5,t+lag*step,t+end*step+5,inputs,target_close[t+end*step]-target_close[t+lag*step]))
    return out


def independent_ridge(train,test,width, residualize_from=None):
    y=np.asarray([r[-1] for r in train]); X=np.asarray([r[3][:width] for r in train]); Xtest=np.asarray([r[3][:width] for r in test])
    if not width:
        return np.full((len(test),),np.mean(y))
    m=X.mean(axis=0); sd=X.std(axis=0); sd[sd==0]=1
    design=(X-m)/sd
    standardized=(Xtest-m)/sd
    for i in range(width):
        if residualize_from is not None and i >= residualize_from:
            projector=np.linalg.lstsq(design[:,:i],design[:,i],rcond=1e-10)[0]
            design[:,i]-=design[:,:i]@projector
            standardized[:,i]-=standardized[:,:i]@projector
            if np.linalg.norm(design[:,i])<=1e-10*math.sqrt(len(y)):
                design[:,i]=0; standardized[:,i]=0
        elif any(np.array_equal(design[:,i],sign*design[:,j]) for j in range(i) for sign in (-1,1)):
            design[:,i]=0
    beta=np.linalg.solve(design.T@design+.01*len(y)*np.eye(width),design.T@(y-y.mean()))
    return y.mean()+standardized@beta


def replay(archive, *, after=False):
    reports=[]; correlation_errors=[]
    for file in sorted(archive.glob("xasset-*.json")):
        exported=json.loads(file.read_bytes()); protocol=exported["run"]["protocol"]; p=protocol
        db=sqlite3.connect(file.with_suffix(".xasset.sqlite3").resolve().as_uri()+"?mode=ro",uri=True)
        try:
            seq=records(db,p["market"],p["symbols"],p["minutes"],p["start"],p["stop"])
            spending=[]
            if db.execute("SELECT 1 FROM sqlite_schema WHERE name='research_proposals'").fetchone():
                spending=[list(r) for r in db.execute("SELECT model,state,cost_usd FROM research_proposals")]
        finally:
            db.close()
        per_asset={}
        for s,series in seq.items():
            per_asset[s]={"bars":len(series),"gaps":sum(b.start>a.end for a,b in zip(series,series[1:])),
                "invalid_ohlc":sum(not b.low<=min(b.open,b.close)<=max(b.open,b.close)<=b.high for b in series),
                "first":series[0].start if series else None,"last":series[-1].end if series else None,
                "bad_intervals":sum(b.end-b.start!=p["minutes"]*60 for b in series),
                "close_phases":dict(Counter(b.end%(60*p["minutes"]) for b in series))}
        synchronized=features({s:a[-1800:] for s,a in seq.items()},p["minutes"])
        working = features(seq, p["minutes"]) if after else None
        for method,fn in (("pearson",stats.pearsonr),("spearman",stats.spearmanr)):
            for row in simultaneous(synchronized,method=method):
                if row["source"]>=row["target"] or row["n"]<20:
                    continue
                a,b=(synchronized[row[k]] for k in ("source","target"))
                aligned=[(f.ret,b[t].ret) for t,f in a.items() if t in b and f.ret is not None and b[t].ret is not None]
                independent=fn(*zip(*aligned)).statistic
                if row["correlation"] is not None:
                    correlation_errors.append(abs(float(independent)-row["correlation"]))
        errors=[]; actual_counts=[]; rejected=0; new=[]
        for trial in exported["experiments"]:
            r=trial["rule"]; ctr=trial["controls"]; evidence=trial["evidence"]
            rejected += trial["decision"]=="REJECTED"
            reproducer=reference_rows(seq,r,ctr)
            width=(p["stop"]-p["start"])//10; step=r["minutes"]*60
            delta=[]; baseline=[]
            for fold in range(5,10):
                a=p["start"]+fold*width; b=p["stop"] if fold==9 else a+width
                train=[q for q in reproducer if q[0]<a and q[2]<a-step]
                test=[]; previous=-1
                for q in reproducer:
                    if a<=q[0] and q[2]<b and q[1]>=previous:
                        test.append(q);previous=q[2]
                if len(train)<60 or len(test)<12: continue
                actual=np.asarray([z[-1] for z in test]); baseline_width=2 if ctr else 1
                vol=(independent_ridge(train,test,baseline_width)-actual)**2
                pred=(independent_ridge(train,test,baseline_width+len(r["sources"]))-actual)**2
                baseline.extend(vol.tolist()); delta.extend(pred.tolist())
            actual_counts.append((len(delta),evidence["n"]))
            if delta and evidence.get("mse_skill") is not None:
                errors.append(abs((1-sum(delta)/sum(baseline))-evidence["mse_skill"]))
            if after:
                act = Rule.parse(r, set(seq))
                samples = rows_for(working,act,controls=tuple(ctr))
                args = {"start":p["start"],"stop":p["stop"],"step":step,"seed":p["seed"]}
                row = walk_forward(samples,**args)
                challenge = _challenge(row,walk_forward(samples,**args,expanding=False))
                delta2=[]; baseline2=[]
                for fold in range(5,10):
                    a=p["start"]+fold*(p["stop"]-p["start"])//10
                    b=p["start"]+(fold+1)*(p["stop"]-p["start"])//10
                    train=[q for q in reproducer if q[0]<a and q[2]<a-step]
                    test=[]; previous=-1
                    for q in reproducer:
                        if a<=q[0] and q[2]<b and q[1]>=previous:
                            test.append(q);previous=q[2]
                    if len(train)<60 or len(test)<12: continue
                    actual=np.asarray([z[-1] for z in test]); baseline_width=2 if ctr else 1
                    b_loss=(independent_ridge(train,test,baseline_width)-actual)**2
                    f_loss=(independent_ridge(train,test,baseline_width+len(r["sources"]),residualize_from=baseline_width)-actual)**2
                    delta2.extend(f_loss.tolist());baseline2.extend(b_loss.tolist())
                ref=(1-sum(delta2)/sum(baseline2)) if delta2 and sum(baseline2)>0 else None
                skill=row.get("mse_skill")
                new.append({"signature":trial["signature"],"archived_skill":evidence.get("mse_skill"),"corrected_skill":skill,
                            "scored":row["n"],"reference_scored":len(delta2),
                            "corrected_decision":"REJECTED" if challenge else "CANDIDATE",
                            "challenge":challenge,
                            "max_delta":abs(skill-ref) if skill is not None and ref is not None else None})
        reports.append({"file":file.name,"minutes":p["minutes"],"instruments":per_asset,"bars":sum(len(a) for a in seq.values()),
            "experiments":len(actual_counts),"rejected":rejected,"n_discrepancies":sum(a!=b for a,b in actual_counts),
            "max_skill_delta":max(errors,default=None),"proposal_costs":spending,
            "database_bytes":file.with_suffix(".xasset.sqlite3").stat().st_size,"corrected":new})
    return {"reports":reports,"scipy_pairs_by_method":len(correlation_errors),"max_abs_corr_delta":max(correlation_errors,default=None)}


def benchmark(*, large_scan=False):
    result=[]; rng=random.Random(955)
    for n in (10,50,100,250):
        data={f"a{i:03d}":generated([rng.gauss(0,.002) for _ in range(80)]) for i in range(n)}
        start=time.perf_counter(); cpu=time.process_time(); panel=features(data,5); feature_s=time.perf_counter()-start
        begin=time.perf_counter(); simultaneous(panel); corr_s=time.perf_counter()-begin
        discovery_s=None
        if n<=50 or large_scan:
            begin=time.perf_counter(); screen(panel,5,lags=(1,),horizons=(1,)); discovery_s=time.perf_counter()-begin
        result.append({"instruments":n,"bars_per_instrument":80,"features_s":feature_s,"pearson_matrix_s":corr_s,
            "one_lag_scan_s":discovery_s,"process_cpu_s":time.process_time()-cpu,"process_peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    return result


if __name__=="__main__":
    warnings.filterwarnings("ignore",category=stats.ConstantInputWarning)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives",type=Path,default=ROOT/"data/xasset-evidence/2026-12-12")
    parser.add_argument("--skip-load",action="store_true")
    parser.add_argument("--large-scan",action="store_true",help="include directional screening at 100 and 250 instruments")
    parser.add_argument("--after",action="store_true",help="replay corrected model on each archived rule and frozen cohort")
    args=parser.parse_args()
    print(json.dumps({"versions":{"numpy":np.__version__,"scipy":scipy.__version__},"archive":replay(args.archives,after=args.after),
        "synthetic":scenarios(),"load":[] if args.skip_load else benchmark(large_scan=args.large_scan)},indent=2,allow_nan=False))
