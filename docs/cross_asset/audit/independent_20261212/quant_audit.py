"""Reproduction hors ligne. Exécuter avec -B, depuis la racine du dépôt."""
import hashlib
import json
import math
import operator
import platform
import sqlite3
import sys
from contextlib import closing
from dataclasses import replace
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import scipy
from scipy import stats, signal

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT))
from ctb.cross_asset import quant as q
from ctb.cross_asset.data import Bar, normalize
from ctb.cross_asset.lead_lag import timing_diagnostics
from ctb.cross_asset.monitoring import correlation_breaks
from ctb.cross_asset.research import _make_plans, _challenge

SEED = 20261212
FILES = ["xasset-llm-2026-12-12", "xasset-poc-2026-12-12", "xasset-m15-followup-2026-12-12",
         "audit-xasset-h1-autumn", "audit-xasset-m5-dec", "audit-xasset-qualification-h1"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, value):
    (OUT / f"quant_{name}.json").write_text(json.dumps(value, indent=2, allow_nan=False,
        default=lambda x: x.item(), ensure_ascii=False) + "\n")


def independent(bars, step):
    """Calcul par segments réguliers ; indices = clôtures. Aucun appel à features."""
    out = {}
    for _, group in groupby(enumerate(bars), lambda p: p[1].end - step*p[0]):
        seq = [b for i, b in group]
        assert all(b.end-b.start == step and b.available == b.end+5 and b.close > 0 for b in seq)
        # Même primitive scalaire afin de ne pas rompre les ex aequo de rang par arrondi.
        r = np.diff([math.log(b.close) for b in seq])
        z = np.full(len(r), np.nan)
        if len(r) > 24:
            w = np.lib.stride_tricks.sliding_window_view(r, 25)[:, :24]
            scale = stats.median_abs_deviation(w, axis=1)*1.4826
            np.divide(r[24:]-np.median(w, axis=1), scale, where=scale > 0, out=z[24:])
        for i, b in enumerate(seq[1:]):
            out[b.end] = {"return": r[i], "acceleration": r[i]-r[i-1] if i else np.nan,
                          "return_zscore": z[i]}
    return out


def reference_pairs(ref, bars, a, b, step, k, h=0):
    if h:
        # Le chemin cible exige que chaque rendement intermédiaire existe.
        return [(v["return"], math.log(bars[b][t+(k+h)*step])-math.log(bars[b][t+k*step]))
                for t, v in ref[a].items() if all(t+i*step in ref[b] for i in range(k+h+1))]
    return [(v["return"], ref[b][t+k*step]["return"]) for t, v in ref[a].items() if t+k*step in ref[b]]


def corr(pairs, method="pearson"):
    if len(pairs) < 20:
        return None
    x, y = np.array(pairs).T
    if min(np.ptp(x), np.ptp(y)) == 0:
        return None
    return float((stats.pearsonr if method == "pearson" else stats.spearmanr)(x, y).statistic)


def err(a, b):
    if a is None or b is None:
        assert a is b, (a, b)
        return 0.
    return abs(a-b)


def check_grid(panel, ref, close, m, stop):
    tests = []
    def compare(row, family, k, h=0, method="pearson"):
        a, b = row["source"], row["target"]
        pairs = reference_pairs(ref, close, a, b, 60*m, k, h)
        expected = corr(pairs, method)
        assert len(pairs) == row["n"]
        tests.append(dict(test=family, source=a, target=b, k=k, h=h, n=len(pairs), scipy=expected,
                          code=row["correlation"], error=err(row["correlation"], expected)))
    for method in ("pearson", "spearman"):
        for row in q.simultaneous(panel, method=method):
            if row["source"] < row["target"]:
                compare(row, method, 0, method=method)
    for row in timing_diagnostics(panel, m, as_of=stop, observed=False):
        compare(row, "timing", row["reaction_bars"])
    for row in q.screen(panel, m):
        compare(row, "screen", row["lag_bars"], row["horizon_bars"])
    return tests


def samples(ref, close, rule, controls):
    """Reconstruit décision, entrée, disponibilité du label, masque, valeurs et label."""
    op = {">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le}
    sources = sorted(rule["sources"])
    b = rule["target"]
    k, h, step = rule["lag_bars"], rule["horizon_bars"], 60*rule["minutes"]
    common = set.intersection(*(set(ref[s]) for s in [b, *sources, *controls]))
    out = []
    for t in sorted(common):
        if not all(t+i*step in ref[b] for i in range(1, k+h+1)):
            continue
        conditions = [(ref[c["symbol"]][t][c["feature"]], c) for c in rule["conditions"]]
        if any(np.isnan(v) for v, _ in conditions):
            continue
        active = all(op[c["operator"]](v, c["value"]) for v, c in conditions)
        entry = t+k*step
        end = entry+h*step
        base = [ref[b][t]["return"]]
        if controls:
            base.append(sum(ref[s][t]["return"] for s in controls)/len(controls))
        extra = [ref[s][t]["return"] for s in sources]
        if rule.get("model") == "quadratic":
            base += [v*v for v in base]
            extra += [v*v for v in extra]
        out.append([t+5, entry, end+5, active, *base, *extra, math.log(close[b][end]/close[b][entry])])
    return np.array(out)


def independent_score(data, width, start, stop, step, expanding):
    losses, counts = [], []
    if len(data):
        data = data[data[:, 3] == 1]
    for j in range(5, 10):
        if not len(data):
            break
        cuts = [start+i*(stop-start)//10 for i in range(11)]
        lo, hi = cuts[j:j+2]
        train = data[(data[:, 0] >= (start if expanding else cuts[j-5])) & (data[:, 2] < lo-step)]
        eligible = data[(data[:, 0] >= lo) & (data[:, 2] < hi)]
        indices = []
        i = 0
        while i < len(eligible):
            indices.append(i)
            i = np.searchsorted(eligible[:, 1], eligible[i, 2])
        test = eligible[indices]
        if len(train) < 60 or len(test) < 12:
            continue
        counts.append([len(train), len(test)])
        X = train[:, 4:-1]
        Z = (np.vstack([X, test[:, 4:-1]])-X.mean(0))/np.where(X.std(0) > 0, X.std(0), 1)
        n = len(X)
        # Projection simultanée sur le sous-espace précédent par SVD, puis ridge
        # sous forme de moindres carrés augmentés, sans résoudre les équations normales.
        W = Z.copy()
        for col in range(width, Z.shape[1]):
            coef = np.linalg.lstsq(Z[:n, :col], Z[:n, col], rcond=None)[0]
            W[:, col] -= Z[:, :col] @ coef
        mu = train[:, -1].mean()
        def loss(d):
            A = np.vstack([W[:n, :d], np.eye(d)*np.sqrt(n*.01)])
            beta = np.linalg.lstsq(A, np.r_[train[:, -1]-mu, np.zeros(d)], rcond=None)[0]
            return (test[:, -1]-mu-W[n:, :d] @ beta)**2
        losses.append(np.array([loss(width), loss(W.shape[1])]))
    if not losses:
        return counts, None
    base, full = np.hstack(losses).mean(1)
    return counts, 1-full/base if base else None


def compare_plan(panel, ref, close, rule, ctrl, start, stop):
    step = rule.minutes*60
    actual = q.rows_for(panel, rule, controls=tuple(ctrl))
    data = samples(ref, close, rule.document(), ctrl)
    assert len(actual) == len(data)
    if actual:
        np.testing.assert_array_equal([[r.decision, r.entry, r.label_end, r.active] for r in actual], data[:, :4])
        np.testing.assert_allclose([r.y for r in actual], data[:, -1], rtol=0, atol=3e-15)
    result = {"rows": len(actual), "active": sum(r.active for r in actual)}
    evaluations = []
    for expanding in (True, False):
        e = q.walk_forward(actual, start=start, stop=stop, step=step, expanding=expanding)
        evaluations.append(e)
        counts, expected = independent_score(data, (1+bool(ctrl))*(1+(rule.model=="quadratic")),
                                              start, stop, step, expanding)
        assert counts == [[f["train_n"], f["test_n"]] for f in e.get("folds", [])]
        result["expanding" if expanding else "rolling"] = dict(
            n=e["n"], folds=counts, numpy=expected, code=e.get("mse_skill"),
            error=err(e.get("mse_skill"), expected), gain_vs_linear=e.get("nonlinear_incremental_skill"),
            ci_mse=e.get("improvement_ci95"))
    result["challenge"] = _challenge(*evaluations)
    return result


def archive(name):
    folder = "xasset-audit-evidence" if name.startswith("audit-") else "xasset-evidence"
    file = ROOT/"data"/folder/"2026-12-12"/(name+".xasset.sqlite3")
    wal = Path(str(file)+"-wal")
    assert not wal.exists() or not wal.stat().st_size
    sha = digest(file)
    with closing(sqlite3.connect(file.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        [(run, protocol, manifest)] = db.execute("SELECT id,protocol,manifest FROM research_runs WHERE status='COMPLETED'")
        p, manifest = json.loads(protocol), json.loads(manifest)
        guard = db.execute("SELECT count(*) FROM sqlite_master WHERE name='research_embargo'").fetchone()[0]
        cond = (" AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=bars.market"
                " AND e.begins<=bars.end AND e.ends>bars.start)") if guard else ""
        m, start, stop = p["minutes"], p["start"], p["stop"]
        series = {s: [Bar(*row) for row in db.execute(
            "SELECT start,end,available,ingested,open,high,low,close,tick_volume,real_volume,spread_points "
            "FROM bars WHERE market=? AND instrument=? AND minutes=? AND start>=? AND available<?"
            +cond+" ORDER BY start", (p["market"], s, m, start, stop))] for s in p["symbols"]}
        assert {s: len(v) for s,v in series.items()} == manifest["bar_counts"]
        plans = list(db.execute("SELECT plan,evidence,p.signature FROM research_plans p JOIN research_experiments e "
                                "USING(run,signature) WHERE run=? ORDER BY ordinal", (run,)))
    assert digest(file) == sha
    panel = q.features(series, m)
    ref = {s: independent(seq, m*60) for s, seq in series.items()}
    close = {s: {b.end:b.close for b in seq} for s, seq in series.items()}
    errors = {}
    for key, attr in (("return", "ret"), ("acceleration", "acceleration"), ("return_zscore", "return_zscore")):
        valid = [(s,t) for s in ref for t in ref[s] if np.isfinite(ref[s][t][key])]
        assert len(valid) == sum(getattr(f,attr) is not None for items in panel.values() for f in items.values())
        errors[key] = dict(n=len(valid), max_abs=max(err(ref[s][t][key], getattr(panel[s][t],attr)) for s,t in valid))
    tests = check_grid(panel, ref, close, m, stop)
    scores = []
    for raw, past, signature in plans:
        plan = json.loads(raw)
        rule = q.Rule.parse(plan["rule"], set(panel))
        scores.append(dict(signature=signature, rule=plan["rule"], controls=plan["controls"],
                           archived_skill=json.loads(past).get("mse_skill"),
                           **compare_plan(panel, ref, close, rule, plan["controls"], start, stop)))
    result = dict(file=str(file.relative_to(ROOT)), sha256=sha, embargo_table=bool(guard),
                  minutes=m, start=start, stop=stop, counts=manifest["bar_counts"], features=errors,
                  broken_intervals=sum(len(series[s])-1-len(ref[s]) for s in ref), tests=tests, plans=scores)
    print(name, len(tests), len(scores), flush=True)
    return result


if __name__ == "__main__":
    archives = [archive(name) for name in FILES]
    save("archives", archives)
    tests = [t for a in archives for t in a["tests"]]
    plans = [p for a in archives for p in a["plans"]]
    summary = {"versions": [platform.python_version(), np.__version__, scipy.__version__],
               "sources": {str(p.relative_to(ROOT)):digest(p) for p in
                           [ROOT/"ctb/quant.py", *sorted((ROOT/"ctb/cross_asset").glob("*.py"))]},
               "bars": sum(sum(a["counts"].values()) for a in archives),
               "breaks": sum(a["broken_intervals"] for a in archives),
               "features": {key:sum(a["features"][key]["n"] for a in archives) for key in archives[0]["features"]},
               "plans": len(plans), "conditions": sum(bool(p["rule"]["conditions"]) for p in plans),
               "candidates": sum(not p["challenge"] for p in plans)}
    for typ in ("pearson", "spearman", "timing", "screen"):
        sub = [t for t in tests if t["test"] == typ]
        summary[typ] = {"n":len(sub), "max_abs":max(t["error"] for t in sub)}
    for mode in ("expanding", "rolling"):
        sub = [p[mode] for p in plans if p[mode]["numpy"] is not None]
        summary[mode] = {"n":len(sub), "max_abs":max(t["error"] for t in sub)}
    save("summary", summary)
    print({k:v for k,v in summary.items() if k != "sources"})
