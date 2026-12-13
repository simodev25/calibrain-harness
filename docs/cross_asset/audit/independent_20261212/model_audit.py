"""Rejeu de développement uniquement. Exécuter avec -B, sans -O, depuis calibrain-harness."""
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sqlite3
import sys

os.environ["CTB_ENV_FILE"] = os.devnull
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
import numpy as np
import scipy
from scipy.optimize import minimize
from scipy.special import softmax, log_softmax
from ctb.cross_asset import quant as q, ablation
from ctb.cross_asset.data import Bar
from ctb.evaluation.metrics import calibration, _brier, _logloss, _rps

if not __debug__:
    raise RuntimeError("Assertions obligatoires")
DAY, STEP, BAND = 86400, 300, .0002
START = int(datetime(2026, 10, 19, tzinfo=timezone.utc).timestamp())
G, FX, S, U = SYMBOLS = ("gold-cfd", "eurusd-pro", "silver-cfd", "us500-cfd")
CLASSES = ["DOWN", "FLAT", "UP"]
NAMES = ["frequency", "regime", "simple", "target", "common", "cross"]
E = ["historical", "target", "common", "full"]


def archive():
    base = ROOT / "data/xasset-evidence/2026-12-12"
    info, markets, metadata, panel = {}, set(), {}, {k: {} for k in SYMBOLS}
    with ExitStack() as stack:
        dbs = {}
        for path in sorted(base.glob("*.sqlite3")):
            for suffix in ("-wal", "-journal"):
                side = Path(str(path) + suffix)
                assert not side.exists() or side.stat().st_size == 0
            db = stack.enter_context(closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)))
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            tables = sorted(x for x, in db.execute("select name from sqlite_master where type='table'"))
            # Refus global avant toute lecture de barre, même pour les fichiers legacy frères.
            if "research_embargo" in tables:
                assert not db.execute("select 1 from research_embargo limit 1").fetchone()
            else:
                assert "research_seal_bindings" not in tables
                assert path.name in [f"xasset-{k}-2026-12-12.xasset.sqlite3" for k in ("llm", "poc")]
            dbs[path.name] = db
            info[path.name] = dict(tables=tables, embargo="empty" if "research_embargo" in tables else "legacy")
        assert len(dbs) == 3
        for name, db in dbs.items():
            markets.update(db.execute("select distinct market from instruments"))
            assert len(markets) == 1
            info[name].update(observations=db.execute("select count(*) from observations").fetchone()[0],
                              experiments=db.execute("select count(*) from research_experiments").fetchone()[0])
            if "m15-followup" in name:
                continue
            digest = sha256()
            for k in SYMBOLS:
                meta, = db.execute("select metadata from instruments where instrument=?", (k,)).fetchone()
                assert metadata.setdefault(k, meta) == meta
                rows = db.execute("select start,end,available,ingested,open,high,low,close "
                                  "from bars where market=? and minutes=5 and instrument=? order by start",
                                  (next(iter(markets))[0], k)).fetchall()
                digest.update(json.dumps([k, meta, rows]).encode())
                info[name][k] = [len(rows), rows[0][0], rows[-1][1], sum(r[3] <= r[1]+45 for r in rows)]
                for r in rows:
                    b = Bar(*r)
                    assert b.end-b.start == STEP and b.end % STEP == 0 and b.available == b.end+5
                    assert b.available <= b.ingested and math.isfinite(b.close) and b.close > 0
                    assert b.end not in panel[k]
                    panel[k][b.end] = b
            info[name]["selected_rows_sha256"] = digest.hexdigest()
    return panel, info


def cohort(panel, horizon):
    """Cohorte indépendante ; comparaison de chaque label et prédicteur commun avec E."""
    rule = q.Rule((S, U), G, 5, 1, horizon)
    feat = q.features({k: list(v.values()) for k, v in panel.items()}, 5)
    engine = {r.decision: r for r in q.rows_for(feat, rule, controls=(FX,))}
    assert not q.rows_for(feat, rule, controls=(FX,), observed=True, decision_delay=45)
    counts = dict(grid=0, target_ready=0, inputs_ready=0, label_ready=0)
    rows = []
    for t in sorted(panel[G]):
        oos = START+21*DAY <= t < START+56*DAY and t % 1200 == 0
        counts["grid"] += oos
        if not all(t-j*STEP in panel[G] for j in range(13)):
            continue
        counts["target_ready"] += oos
        if not all(t-j*STEP in panel[k] for k in SYMBOLS for j in (0, 1)):
            continue
        counts["inputs_ready"] += oos

        def ret(k, end):
            a, b = panel[k][end-STEP], panel[k][end]
            assert a.available < b.available <= t+5
            return math.log(b.close/a.close)

        hist = np.array([ret(G, t-i*STEP) for i in range(12)])
        fx, silver, us = [ret(k, t) for k in (FX, S, U)]
        session = t % DAY // (8*3600)
        x = [hist[0], abs(hist[0]), np.mean(abs(hist)), session == 1, session == 2,
             fx, abs(fx), silver, abs(silver), us, abs(us)]
        if not all(t+j*STEP in panel[G] for j in range(1, horizon+2)):
            continue
        lab = math.log(panel[G][t+(1+horizon)*STEP].close/panel[G][t+STEP].close)
        r = engine[t+5]
        assert r.entry == t+STEP and r.label_end == t+(horizon+1)*STEP+5
        assert np.allclose([r.target_ret, r.common, *r.sources, r.y], [x[0], fx, silver, us, lab],
                           rtol=0, atol=1e-14)
        assert (r.y > BAND)-(r.y < -BAND) == (lab > BAND)-(lab < -BAND)
        counts["label_ready"] += oos
        rows.append((r, x, 1 + (lab > BAND) - (lab < -BAND), session))
    return rows, counts


def logistic(x, y, test):
    mu, sd = x.mean(axis=0), x.std(axis=0)
    z = lambda a: np.column_stack((np.ones(len(a)), (a-mu)/np.where(sd > 0, sd, 1)))
    train = z(x)

    def objective(w):
        w = w.reshape(-1, 3)
        logp = log_softmax(train @ w, axis=1)
        grad = train.T @ (np.exp(logp)-y) / len(y)
        grad[1:] += .01*w[1:]
        return -(y*logp).sum()/len(y)+.005*(w[1:]**2).sum(), grad.ravel()

    fit = minimize(objective, np.zeros(3*train.shape[1]), method="L-BFGS-B", jac=True)
    assert fit.success
    return softmax(z(test) @ fit.x.reshape(-1, 3), axis=1)


def folds(rows):
    x = np.asarray([a[1] for a in rows])
    y = np.eye(3)[[a[2] for a in rows]]
    splits, outputs = [], []
    for week in range(3, 8):
        lo = START+week*7*DAY
        train = [i for i, (r, *_) in enumerate(rows) if r.label_end < lo-13*STEP]
        test = [i for i, (r, *_) in enumerate(rows) if lo <= r.decision and
                r.label_end < lo+7*DAY and (r.decision-5) % 1200 == 0]
        tr = [rows[i][0] for i in train]
        assert tr[-1].label_end < rows[test[0]][0].decision-13*STEP
        threshold = np.median(x[train, 2])
        high = x[:, 2] > threshold
        freq = lambda a: (a.sum(axis=0)+1)/(len(a)+3)
        rates = np.array([freq(y[train][high[train] == b]) for b in [False, True]])
        probs = [np.tile(freq(y[train]), (len(test), 1)), rates[high[test].astype(int)]]
        probs += [logistic(x[train, :k], y[train], x[test, :k]) for k in (1, 5, 7, 11)]
        fit = {m: q._fit(tr, m) for m in E}
        splits.append(dict(start=lo, train=len(tr), test=len(test), last_train_available=tr[-1].label_end,
                           first_decision=rows[test[0]][0].decision, regime_threshold=threshold))
        for j, i in enumerate(test):
            r, _, k, session = rows[i]
            outputs.append((r, k, session, int(high[i]), week, [p[j] for p in probs],
                            [q._forecast(fit[m], r, m) for m in E]))
    assert all(a[0].label_end < b[0].entry for a, b in zip(outputs, outputs[1:]))
    return outputs, splits


def paired(days, loss):
    """Gain apparié, rééchantillonnage de jours UTC entiers, effectif indicatif par variance."""
    _, ids = np.unique(days, return_inverse=True)
    sums, n = np.bincount(ids, weights=loss), np.bincount(ids)
    idx = np.random.default_rng(20261212).integers(len(n), size=(4999, len(n)))
    draws = sums[idx].sum(1)/n[idx].sum(1)
    return dict(gain=loss.mean(), days=len(n), ci95=np.quantile(draws, [.025, .975]).tolist(),
                p_gain=float((1 + np.sum(draws-loss.mean() >= loss.mean()))/5000),
                n_eff_variance=min(len(loss), loss.var()/draws.var()) if draws.var() else None)


def score(out, detailed=False):
    r, k, sess, high, week, p, pred = zip(*out)
    k, pred, p = np.array(k), np.array(pred), np.array(p)
    days = np.array([a.decision//DAY for a in r])
    assert np.isfinite(p).all() and (p > 0).all() and np.allclose(p.sum(2), 1)
    y = np.eye(3)[k]
    bs = ((p-y[:, None, :])**2).sum(2)
    err = (pred-np.array([a.y for a in r])[:, None])*10000
    mse = (err**2).mean(0)
    result = dict(n=len(k), class_counts=np.bincount(k, minlength=3).tolist(), models={}, engine={})
    for j, name in enumerate(NAMES):
        a = p[:, j]
        guess = a.argmax(1)
        signal = guess != 1
        ok = (guess == k) & signal
        rel = {c: calibration(a[:, i], k == i) for i, c in enumerate(CLASSES)}
        cm = np.bincount(3*k+guess, minlength=9).reshape(3, 3)
        div = lambda u, v: u/v if v else None
        m = dict(brier=bs[:, j].mean(), bss_freq=1-bs[:, j].mean()/bs[:, 0].mean(),
                 logloss=np.mean([_logloss(row, z) for row, z in zip(a, k)]),
                 rps=np.mean([_rps(row, z) for row, z in zip(a, k)]),
                 ece_macro=np.mean([v["ece"] for v in rel.values()]), accuracy=(guess == k).mean(),
                 coverage=signal.mean(), abstention=(~signal).mean(), precision=div(ok.sum(), signal.sum()),
                 recall=div(ok.sum(), (k != 1).sum()), confusion=cm.tolist())
        if detailed:
            assert np.allclose(bs[:, j], [_brier(row, z) for row, z in zip(a, k)])
            m.update(reliability=rel, per_class={c: dict(precision=div(cm[i,i], cm[:,i].sum()),
                       recall=div(cm[i,i], cm[i].sum())) for i, c in enumerate(CLASSES)})
        result["models"][name] = m
    for j, name in enumerate(E):
        result["engine"][name] = dict(mae_bp=abs(err[:, j]).mean(), rmse_bp=np.sqrt(mse[j]),
                                      mse_skill_common=1-mse[j]/mse[2],
                                      sign_accuracy=(np.sign(pred[:, j]) == np.sign([a.y for a in r])).mean())
    result["gain_vs_target"] = (bs[:, 3]-bs[:, 5]).mean()
    result["gain_vs_common"] = (bs[:, 4]-bs[:, 5]).mean()
    if detailed:
        result["cross_brier_gains"] = {name: paired(days, bs[:, j]-bs[:, 5]) for j,name in enumerate(NAMES[:-1])}
        result["engine_mse_gains_bp2"] = {name: paired(days, err[:,j]**2-err[:,3]**2) for j,name in enumerate(E[:-1])}
    return result


def replay(panel, h):
    rows, counts = cohort(panel, h)
    out, splits = folds(rows)
    assert counts["label_ready"] == len(out)
    groups = {}
    for index, labels in [(2, ["00-08", "08-16", "16-24"]), (3, ["low", "high"]),
                          (4, ["W4", "W5", "W6", "W7", "W8"])]:
        for value, label in enumerate(labels, start=3 if index == 4 else 0):
            groups[label] = score([a for a in out if a[index] == value])
    return dict(counts=counts, splits=splits, pooled=score(out, True), strata=groups,
                development=score([a for a in out if a[4] < 6], True),
                last_two_weeks=score([a for a in out if a[4] >= 6], True),
                decisions_sha256=sha256(json.dumps([a[0].decision for a in out]).encode()).hexdigest())


def scorer_checks():
    # Sondes de contrat sur la fixture du dépôt uniquement ; aucun score synthétique publié.
    sys.path.insert(0, str(ROOT/"tests/cross_asset"))
    from test_ablation import fixture
    protocol, outcomes, predictions = fixture()
    now = outcomes[-1]["available"]+1
    evaluate = lambda p: ablation.evaluate_ablation(protocol, outcomes, p, now=now)
    partial = evaluate([p for p in predictions if p["arm"] in "CD"])
    assert partial["status"] == "NO_MATCHED_SIX_ARM_COHORT"
    for p in predictions:
        p["context_enabled"] = False
        p["probs"] = [1/3]*3
    identical = evaluate(predictions)["status"]
    predictions[0]["published"] = protocol["schedule"][0]["entry"]
    try:
        evaluate(predictions)
    except ValueError:
        late = "rejected"
    else:
        late = "accepted"
    return dict(fixture_only=True, identical_no_context=identical, late=late, cd_only=partial["status"],
                readiness=ablation.readiness(shadow_scored=0))


def multiplicity(horizons):
    from scipy.stats import false_discovery_control
    family = {f"{h}m/{metric}/{base}": pair["p_gain"] for h, obj in horizons.items()
              for metric in ("cross_brier_gains", "engine_mse_gains_bp2")
              for base, pair in obj["pooled"][metric].items()}
    assert len(family) == 16
    p = list(family.values())
    return {key: dict(p_gain=v, q_BY=qv) for key,v,qv in
            zip(family, p, false_discovery_control(p, method="by"))}


if __name__ == "__main__":
    panel, files = archive()
    results = dict(archives=files, python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                   hashes={p.name: sha256(p.read_bytes()).hexdigest() for p in
                           map(Path, [__file__, q.__file__, ablation.__file__, sys.modules[calibration.__module__].__file__])},
                   contract=dict(target=G, common=FX, sources=[S,U], minutes=5, lag=1, neutral_band=BAND,
                                 order=CLASSES, primary_horizon_bars=1, exploratory_horizon_bars=3),
                   scorer=scorer_checks(), horizons={str(5*h): replay(panel, h) for h in (1,3)})
    results["exploratory_multiplicity"] = multiplicity(results["horizons"])
    (HERE/"model_results.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")
