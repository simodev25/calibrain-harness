"""A2 : audit local des issues manquantes ; aucune acquisition, aucun entraînement."""
import csv
import json
import math
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random

import joblib
import sklearn

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / 'data/analyses/2026-12-06-forex-local-15m'
sys.path.insert(0, str(SRC))
import data_15m as orig
from model_15m import probs

CL = orig.CLASSES
REFS = ('heure', 'global')
TARGET = 0.002


def loss(p, i):
    return math.fsum((a - int(j == i)) ** 2 for j, a in enumerate(p))


def compact(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def catalog():
    manifest = orig.read('frozen.json')
    score = orig.read('scores.json')
    assert orig.sha(SRC/'frozen.json') == score['frozen_sha256']
    assert orig.sha(SRC/'test.json.gz') == score['test_sha256']
    assert all(orig.sha(SRC/name) == value for name, value in manifest['inputs'].items())
    assert manifest['selection'] == 'arbres' and manifest['sklearn'] == sklearn.__version__
    assert manifest['classes'] == list(CL) and manifest['features'] == list(orig.FEATURES)
    test = orig.read('test.json.gz')
    assert (test['scope'], test['point']) == (manifest['scope'], manifest['point'])
    old = {r['at']: r for r in orig.read('predictions.json')}
    scheduled = orig.scheduled('test')
    assert min(scheduled) > manifest['last_validation_mature']
    original_rows, original_counts = orig.make_rows(test, 'test')
    assert original_counts == score['test'] and list(old) == [r['at'] for r in original_rows]
    rows = []
    for day in test['days']:
        assert not day['errors']
        book = dict(day['bars']); ticks = day['ticks']; stamps = [q[0] for q in ticks]
        start = day['day'] + 7*orig.HOUR; stop = day['day'] + 16*orig.HOUR
        shots = {t: orig.snapshot(t, ticks, test['point'], stamps) for t in range(start, stop+1, orig.Q)}
        for t in range(start, stop, orig.Q):
            mark, en, ex = shots[t]['mark'], shots[t]['fill'], shots[t+orig.Q]['fill']
            bars = sum(v in book for v in range(t-16*orig.Q, t+1, orig.Q))
            for q, a, b in ((mark,t-5000,t-1),(en,t+500,t+2500),(ex,t+orig.Q+500,t+orig.Q+2500)):
                if q:
                    assert a <= q[0] <= b
                else:
                    # On this export the quote is absent, not present but rejected as invalid.
                    k = bisect_left(stamps, a)
                    assert k == len(stamps) or stamps[k] > b
            x = orig.features(book, t, mark)
            outcome = orig.label(en, ex)
            y = outcome['y'] if outcome is not None else None
            if en and ex:
                # Independent integer inequalities after 2 bp on each side.
                buy = 9998*ex[1] > 10002*en[2]; sell = 9998*en[1] > 10002*ex[2]
                assert not (buy and sell) and y == ('achat' if buy else 'vente' if sell else 'aucun')
            h = str(orig.utc(t).hour)
            ref = manifest['reference']
            rows.append(dict(at=t, utc=orig.utc(t).isoformat(), week=orig.week(t), hour=h,
                             bars=bars, mark_ms=mark[0] if mark else None,
                             entry_ms=en[0] if en else None, exit_ms=ex[0] if ex else None,
                             x=x, y=y, p1=None, heure=ref['heure'][h], global_ref=ref['global']))
    assert [r['at'] for r in rows] == list(scheduled)
    paired = [r for r in rows if r['x'] is not None]
    model = joblib.load(SRC/'candidates.joblib')[manifest['selection']]
    for r, p in zip(paired, probs(model, paired), strict=True):
        assert all(0 <= v <= 1 for v in p) and abs(sum(p)-1) < 1e-12
        r['p1'] = p
    maxdiff = 0
    for r in rows:
        assert (r['at'] in old) == (r['p1'] is not None and r['y'] is not None)
        if r['at'] in old:
            o = old[r['at']]
            assert (r['y'], r['entry_ms'], r['exit_ms']) == (o['y'], o['entry_at'], o['exit_at'])
            assert list(r['x']) == o['x'] and [r['heure'],r['global_ref']] == [o['p']['heure'],o['p']['global']]
            maxdiff = max(maxdiff, max(abs(a-b) for a,b in zip(r['p1'],o['p']['candidat'],strict=True)))
    assert maxdiff < 1e-12
    hashes = {name: orig.sha(SRC/name) for name in ('frozen.json','candidates.joblib','test.json.gz',
              'train.json.gz','validation.json.gz','predictions.json','scores.json','data_15m.py','model_15m.py')}
    return rows, score, hashes, maxdiff


def one_row(r, key):
    p0 = r['heure' if key == 'heure' else 'global_ref']; p1 = r['p1']
    ys = range(3) if r['y'] is None else [CL.index(r['y'])]
    if p1 is None:
        # Not a forecast: valid only for ANY hypothetical simplex-valued extension.
        return None, min(loss(p0,i)-2 for i in ys), max(loss(p0,i) for i in ys)
    delta = [loss(p0,i)-loss(p1,i) for i in range(3)]
    for i, v in enumerate(delta):
        affine = math.fsum([a*a-b*b for a,b in zip(p0,p1)] + [-2*(p0[i]-p1[i])])
        assert abs(v-affine) < 1e-14
    return delta, min(delta[i] for i in ys), max(delta[i] for i in ys)


def weekly_bounds(rows, key):
    w = defaultdict(list)
    for r in rows:
        if r['p1'] is not None:
            w[r['week']].append(r['bounds'][key][1:])
    block = [[len(v), math.fsum(x[0] for x in v), math.fsum(x[1] for x in v)] for _,v in sorted(w.items())]
    rng = Random(23); draws = [[],[]]
    for _ in range(5000):
        sample = rng.choices(block, k=len(block)); n = sum(x[0] for x in sample)
        for k in range(2):
            draws[k].append(math.fsum(x[k+1] for x in sample)/n)
    return [[sorted(a)[125], sorted(a)[4874]] for a in draws]


def summarize(rows, key, score):
    obs = [r for r in rows if r['p1'] is not None and r['y'] is not None]
    mis = [r for r in rows if r['p1'] is not None and r['y'] is None]
    nop = [r for r in rows if r['p1'] is None]
    summ = math.fsum(r['bounds'][key][1] for r in obs)
    n = len(obs)+len(mis); m = len(mis)
    assert abs(summ/len(obs) - score['comparisons'][key]['gain']) < 1e-12
    delta = [r['bounds'][key][0] for r in mis]
    a,b = (math.fsum(r['bounds'][key][k] for r in mis) for k in (1,2))
    hourly = defaultdict(Counter)
    for r in obs:
        hourly[r['hour']][r['y']] += 1
    # MNAR envelope: for each unknown window allow class weights within a ratio Gamma,
    # relative to the observed frequencies at its hour. Fractional linear extrema at box vertices.
    byhour = [[hourly[r['hour']][c]/hourly[r['hour']].total() for c in CL] for r in mis]
    assert all(min(p)>0 for p in byhour)

    def gamma_interval(g):
        vs = list(product((1.,g),repeat=3)); low=[]; high=[]
        for d,p in zip(delta,byhour,strict=True):
            avg = [math.fsum(di*pi*wi for di,pi,wi in zip(d,p,w))/math.fsum(pi*wi for pi,wi in zip(p,w)) for w in vs]
            low.append(min(avg)); high.append(max(avg))
        return [(summ+math.fsum(v))/n for v in (low,high)]

    def gamma_tip(target):
        if (summ+a)/n >= target: return None
        if gamma_interval(1)[0] <= target: return 1.
        lo,hi = 1.,2.
        while gamma_interval(hi)[0] > target: hi*=2
        for _ in range(45):
            mid=(lo+hi)/2
            if gamma_interval(mid)[0] <= target: hi=mid
            else: lo=mid
        return hi

    def min_adverse(target):
        # For exactly k adverse (negative gain) labels, minimize the sum over the others also.
        nonneg = [min(v for v in d if v>=0) for d in delta]
        drops = sorted((u-min(d) for u,d in zip(nonneg,delta)),reverse=True)
        assert all(min(d)<0 for d in delta)
        for k in range(m+1):
            if (summ+math.fsum(nonneg)-math.fsum(drops[:k]))/n <= target:
                return k
        return None

    wa, wb = (math.fsum(r['bounds'][key][k] for r in nop) for k in (1,2))
    return dict(observed_sum=summ, observed_gain=summ/len(obs), missing_mean_bounds=[a/m,b/m],
                predicted_bounds=[(summ+a)/n,(summ+b)/n], endpoint_weekly_CI=weekly_bounds(rows,key),
                unpredicted_extension_mean_bounds=[wa/len(nop),wb/len(nop)],
                extension_bounds=[(summ+a+wa)/len(rows),(summ+b+wb)/len(rows)],
                universal_only_predicted=[(summ-2*m)/n,(summ+2*m)/n],
                universal_only_all=[(summ-2*(m+len(nop)))/len(rows),(summ+2*(m+len(nop)))/len(rows)],
                missing_mean_to_tie=-summ/m,missing_mean_to_floor=(TARGET*n-summ)/m,
                min_adverse_to_tie=min_adverse(0),min_adverse_to_floor=min_adverse(TARGET),
                mean_bounds_all_unknown_issues_same={c:(summ+math.fsum(d[i] for d in delta))/n for i,c in enumerate(CL)},
                gamma={str(g):gamma_interval(g) for g in (1,2,3,5,10)},
                gamma_to_tie=gamma_tip(0),gamma_to_floor=gamma_tip(TARGET))


def main():
    rows,score,hashes,err = catalog()
    counts=Counter(); fails=Counter(); nolast=Counter(); partial_y=Counter(); weeks=defaultdict(Counter)
    csvrows=[]
    for r in rows:
        p=r['p1'] is not None; y=r['y'] is not None
        status=('paire' if p else 'sans_p1')+('_observee' if y else '_sans_label')
        fill=('oui' if r['entry_ms'] else 'non')+'/'+('oui' if r['exit_ms'] else 'non')
        counts[status]+=1; fails[status+' '+fill]+=1; weeks[r['week']][status]+=1
        if not p:
            nolast[f"{r['bars']} Last/17, mark={'oui' if r['mark_ms'] else 'non'}"]+=1
            partial_y[r['y'] or '?']+=1
        r['bounds']={k:one_row(r,k) for k in REFS}
        if not (p and y):
            o={'utc':r['utc'],'statut':status,'Last_sur_17':r['bars'],'mark_ms':r['mark_ms'],
               'entree_ms':r['entry_ms'],'sortie_ms':r['exit_ms'],'issue':r['y'],
               'p1':compact(r['p1']) if p else '', 'p0_heure':compact(r['heure']),
               'p0_global':compact(r['global_ref'])}
            for k,(d,lo,hi) in r['bounds'].items():
                o[f'delta_{k}_par_classe']=compact(d) if p else ''
                o[f'borne_inf_{k}']=lo; o[f'borne_sup_{k}']=hi
            csvrows.append(o)
    with (HERE/'fenetres_exclues.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(csvrows[0]),lineterminator='\n'); w.writeheader(); w.writerows(csvrows)
    result=dict(classes=CL,planned=len(rows),counts=counts,fills_entry_exit=fails,
                reasons_no_p1=nolast,known_labels_no_p1=partial_y,weekly=weeks,
                max_abs_probability_diff_1300=err,input_sha256=hashes,
                refs={k:summarize(rows,k,score) for k in REFS})
    (HERE/'summary.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    print(json.dumps(result['refs'],indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
