"""Audit local uniquement. Depuis calibrain-harness : .venv/bin/python -B docs/cross_asset/audit/independent_20261212/challenge_replay.py"""
import argparse
import os
import sys
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
import json
import math
import random
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
os.environ.update(CTB_ENV_FILE=os.devnull, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
sys.path[:0] = [str(ROOT), str(ROOT / "tests/cross_asset")]


def offline(event, args):
    if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "subprocess.Popen", "os.system"}:
        raise RuntimeError(f"Audit hors ligne : {event} interdit")


sys.addaudithook(offline)
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ctb.backtest.history import canonical
from ctb.cross_asset import quant as q, research as r, validation as v, release, shadow
from ctb.cross_asset.data import Instrument
from ctb.cross_asset.sessions import SessionCalendar
from ctb.cross_asset.runtime import Runtime
from test_quant import bars
from test_shadow import fixture

STEP = 300
RULE = q.Rule(("aa",), "bb", 5, 1, 1)
TESTS = ["test_" + name + ".py" for name in (
    "quant", "research", "correction_research", "validation", "inference_qualification",
    "qualification", "validator_isolation", "shadow", "monitoring", "provenance")]


def refusal(fn):
    try:
        fn()
    except (ValueError, PermissionError) as err:
        return str(err)
    raise AssertionError("Refus attendu")


def price_series(seed, n, sign=1):
    rng = random.Random(seed)
    x = [rng.gauss(0, .003) for _ in range(n)]
    y = [0, 0] + [sign * z + rng.gauss(0, .0003) for z in x[:-2]]
    z = [rng.gauss(0, .003) for _ in x]
    return dict(zip(("aa", "bb", "cc"), map(bars, (x, y, z))))


def verdict(check):
    return {"n": check.n, "skill": check.skill, "IC95": check.improvement_ci95,
            "p": check.p, "blocs": check.blocks, "MSE": check.reference_mse,
            "etat_unitaire": v._verdict(check, check.p, check.p)}


def challenges():
    # Données directes à l'interface Sample : isolation du challenger vs le collecteur.
    n = 6400
    boundary = n // 2 * STEP
    stop = n * STEP
    args = dict(start=0, stop=stop, step=STEP, seed=89)
    cases = {}
    for mode in ("signal", "hasard", "peu", "train_seul", "inverse", "extreme", "copie",
                 "baseline_faible", "inversion_finale", "selection_128", "sans_controle"):
        rng = random.Random(6811)
        white = lambda: rng.gauss(0, .001)
        x, c, s, noise = [[white() for _ in range(n)] for _ in range(4)]
        if mode == "selection_128":
            # Sélection abusive sur le train seulement, test du gagnant sur le futur.
            s = max(([white() for _ in range(n)] for _ in range(128)),
                    key=lambda col: abs(sum(a*b for a, b in zip(col[:n//2], noise))))
        rows = []
        for i in range(n):
            t = i * STEP
            u = s[i]
            y = u + .15 * noise[i]
            if mode in ("hasard", "selection_128") or (mode == "train_seul" and i >= n//2):
                y = noise[i]
            if mode == "inverse" or (mode == "inversion_finale" and i >= 7*n//8):
                y = -y
            if mode == "extreme" and i >= n//2:
                u, y = (.35, .35) if i == 4800 else (u, noise[i])
            if mode == "copie":
                u, y = c[i], c[i] + .1*noise[i]
            if mode == "baseline_faible":
                y = x[i] + u + (1.5*c[i] if i < n//2 else 0)
            active = mode != "peu" or i < n//2 or i % 35 == 0
            rows.append(q.Sample(t+5, t+300, t+605, x[i], None if mode == "sans_controle" else c[i], (u,), active, y))
        wf = q.walk_forward(rows, **args)
        roll = q.walk_forward(rows, expanding=False, **args)
        assert all(f["last_train_label"] < f["from"] - STEP for f in wf.get("folds", []))
        result = cases[mode] = {"dev": wf.get("mse_skill"), "glissant": roll.get("mse_skill"),
                                "folds": wf["folds_scored"], "motifs": r._challenge(wf, roll)}
        if mode == "sans_controle":
            result["gel_refuse"] = refusal(lambda: v.freeze_models(rows, end=boundary, step=STEP))
            continue
        frozen = v.freeze_models(rows, end=boundary, step=STEP)
        score = v.score_models(mode, frozen, rows, begin=boundary, end=stop, step=STEP, seed=89)
        result.update(verdict(score))
        if mode == "signal":
            result["gel_identique_sans_futur"] = frozen == v.freeze_models(rows[:n//2], end=boundary, step=STEP)
            result["chevauchement_refuse"] = refusal(lambda: v.score_models(
                mode, frozen, rows, begin=frozen["last_training_label"]+STEP, end=stop, step=STEP, seed=89))
            sample = list(q._nonoverlap(row for row in rows if boundary <= row.decision and row.label_end < stop))
            # Diagnostic arithmétique, pas une simulation d'ordres ni une estimation de frais.
            gross = sum(math.copysign(1, q._forecast(frozen["full"], a, "full")) * a.y for a in sample)/len(sample)
            result["proxy_log_bp_signe"] = {"brut": gross*1e4, "moins_12bp": gross*1e4-12}
        if mode == "baseline_faible":
            result["dev_MSE"] = {k: val for k, val in wf.items() if k.startswith("mse_")}
    assert cases["signal"]["etat_unitaire"] == "VALIDATED" and cases["signal"]["gel_identique_sans_futur"]
    assert all(cases[k]["etat_unitaire"] != "VALIDATED" for k in cases if k not in ("signal", "inverse", "sans_controle"))
    return cases


def persistent_null():
    # Régime unique tiré une fois par trajectoire. Antithétiques : les écarts
    # de MSE + et - se compensent exactement sur chaque paire et chaque date.
    train = [q.Sample(t+5, t+300, t+605, 0., 0., (u,), True, 1.01*u)
             for i in range(3200) for t, u in [((i-3210)*STEP, (-1)**i*.001)]]
    frozen = v.freeze_models(train, end=0, step=STEP)
    out = []
    for seed in range(6):
        rng = random.Random(871+seed)
        for sign in (-1, 1):
            if sign == -1:
                deviations = [.00035 + rng.gauss(0, .00025) for _ in range(1600)]
                signs = rng.choices([-1, 1], k=1600)
            rows = [q.Sample(i*600+5, i*600+300, i*600+605, 0., 0., (.001*signs[i],), True, signs[i]*(.0005 + sign*d))
                    for i, d in enumerate(deviations)]
            proof = v.score_models("regime", frozen, rows, begin=0, end=1600*600, step=STEP, seed=seed)
            out.append({"paire": seed, "signe": sign, **verdict(proof)})
    delta = sum(a["MSE"]["common"] - a["MSE"]["full"] for a in out)/len(out)
    assert abs(delta) < 1e-18
    return {"gain_MSE_moyen": delta, "valides": sum(a["etat_unitaire"] == "VALIDATED" for a in out), "details": out}


def ingest(journal, base, raw):
    result = {}
    for name, seq in raw.items():
        result[name] = [replace(b, start=base+b.start, end=base+b.end, available=base+b.available,
                                ingested=base+b.ingested) for b in seq]
        journal.store.ingest("synthetic", Instrument(name, "forex", "USD", name.upper(), "CFD"), 5, result[name])
    return result


def sealed_test(tmp):
    j = r.Journal(tmp/"lab.xasset.sqlite3")
    begin = 2100000000
    size = 3200
    end = begin + size*STEP
    raw = ingest(j, 0, price_series(801, size))
    cal = SessionCalendar.parse({"version":1, "basis":"UTC", "provenance":"synthetic",
                                 "instruments":{s:[[begin, end]] for s in raw}})
    p = r.Protocol("synthetic", 5, 0, size*STEP+7, tuple(raw), budget=1,
                   control_policy={"bb":[["cc","contrôle indépendant synthétique"]]})
    run = j.start("lab", p)
    for _ in range(3):
        r.Agent(r.Journal(j.path)).advance(run, raw)
    assert j.run(run)["status"] == "COMPLETED" and j.experiments(run)[0]["decision"] == "CANDIDATE"
    vaults = [v.HoldoutVault(tmp/f"vault{i}.sqlite3") for i in range(2)]
    def seal(vault, stop):
        return v.seal_campaign(vault, j.path, run, begin, stop, calendar=cal, now=begin-100)
    key = seal(vaults[0], end)
    info = {"meme_coffre": refusal(lambda: seal(vaults[0], end-STEP)),
            "avant_terme": refusal(lambda: v.validate_campaign(vaults[0], j.path, key, now=end-1)),
            "blocage_recherche": refusal(lambda: j.start("overlap", replace(p, start=begin, stop=end))),
            "politique_marche": v.MARKET_POLICY_QUALIFIED}
    try:
        k2 = seal(vaults[1], end-STEP)
    except ValueError as exc:
        k2 = None
        info["deuxieme_coffre_refuse"] = str(exc)
    ingest(j, begin, price_series(38, size, -1))
    with j.store.connect() as db:
        info["reservations_meme_run"] = db.execute("SELECT COUNT(*) FROM research_seal_bindings").fetchone()[0]
    info["barres_publiques_reservees"] = len(j.store.bars("synthetic", "aa", 5, begin, end, public=True))
    first, = v.validate_campaign(vaults[0], j.path, key, now=end)
    scores = [first]
    if k2:
        scores.extend(v.validate_campaign(vaults[1], j.path, k2, now=end))
    info["scores"] = [{k: rec[k] for k in ("state", "n", "skill", "p", "active")} for rec in scores]
    assert first["state"] == "REJECTED" and first["skill"] < 0 and not any(rec["active"] for rec in scores)
    vault = v.HoldoutVault(vaults[0].path)
    info["cache_apres_reprise"] = vault.evaluate(key, lambda *_: pytest.fail("double lecture"), now=end+1) == [first]
    with patch("time.time", return_value=end+1):
        rt = Runtime(j, (), mode="RESEARCH", vault=vault.path)
        rt.market = "synthetic"
        info["champs_vue_research_rejet"] = sorted(rt.relationships()[0]["evidence"]) if rt.relationships() else []
    # Corruption locale simulée dans le coffre jetable ; jamais de base utilisateur.
    def write(doc):
        with vault._connect() as db:
            db.execute("UPDATE holdout_seals SET report=? WHERE id=?", (canonical([doc]), key))
    def read(now=end+1):
        return v.registered(vault.path, "synthetic", now=now, include_artifacts=True)[0]
    write({**first, "state":"VALIDATED"})
    info["etat_seul_refuse"] = refusal(read)
    forged = {**first, "state":"VALIDATED", "skill": 1.7, "improvement_ci95":[1., 2.],
              "p":.001, "p_holm":.001, "q_by":.001, "reference_mse":{"common":1., "full":-1.},
              "stability":{"q1":{"blocks":1, "positive_blocks":1, "improvement_above_minimum":1.}}}
    write(forged)
    if "deuxieme_coffre_refuse" in info:
        info["stats_modifiees"] = refusal(read)
        assert info["stats_modifiees"] != "ACCEPTED"
        write(first)
        return info
    fake = read()
    body = release.build_publication(vault.path, j.path, "synthetic", now=end+1, expires=end+60)
    signer = Ed25519PrivateKey.generate()
    specs = release.read_publication(release.sign_publication(body, signer), signer.public_key(), j.store,
                                     "synthetic", now=end+2)
    info["stats_modifiees"] = {"etat":fake["state"], "active":fake["active"], "skill": forged["skill"],
                              "mse": forged["reference_mse"], "trimestres":len(forged["stability"]),
                              "hash_barres_inchange":fake["evidence"]["holdout_sha256"] == first["holdout_sha256"],
                              "specs_signees_lues_en_memoire":len(specs), "apres_90j":read(end+v.EXPIRY_S)["state"]}
    write(first)
    return info


def clocks_and_costs():
    raw = price_series(81, 1800)
    def make_rows(data):
        return q.rows_for(q.features(data, 5), RULE, controls=("cc",), decision_delay=45, observed=True)
    original = make_rows(raw)
    wide = {s:[replace(b, spread_points=99999) for b in seq] for s, seq in raw.items()}
    late = list(raw["aa"])
    late[400] = replace(late[400], ingested=late[400].end+46)
    prefix = make_rows({s:seq[:900] for s, seq in raw.items()})
    no_future = prefix == [row for row in original if row.label_end <= 900*STEP+6]
    assert no_future and all(a.decision < a.entry < a.label_end for a in original)
    return {"prefixe_identique":no_future, "lignes_inchangees_spread_99999":make_rows(wide)==original,
            "decision_tardive_exclue":late[400].end+45 not in {a.decision for a in make_rows({**raw, "aa":late})}}


def shadow_replay(tmp):
    store, names, spec = fixture(tmp)
    engine = shadow.ShadowRunner(store)
    cal = SessionCalendar.parse({"version":1, "basis":"UTC", "provenance":"synthetic",
                                "instruments":{"bb":[[0, 200000]], "cc":[[0, 200000]], "aa":[[0, 3000]]}})
    res = {"source_fermee":engine.tick("market",5,[spec],{"bb":9013},now=9015,calendar=cal,require_calendar=True),
           "decision_admise_validation":9000 in v._planned_closes(cal,spec.rule,spec.controls,0,18000)}
    # Chaque prédiction possède les deux dernières barres, mais pas le début du chemin suivant.
    for i in range(1, 33):
        count = 30 + 6*i
        for symbol in names:
            store.ingest("market", names[symbol], 5, bars([.001]*count)[-2:])
        engine = shadow.ShadowRunner(r.Journal(store.path).store)
        status = engine.tick("market", 5, [spec], {"bb":count*STEP+13}, now=count*STEP+15)
    res.update(dernier_statut=status, suivi=engine.performance("market")[0], suspensions=len(engine.suspensions("market")))
    # Contrôle positif de la suspension sur observations disponibles, y compris au redémarrage.
    store, names, spec = fixture(tmp/"loss")
    spec = replace(spec, artifact={**spec.artifact, "full":(0., [0.]*3, [1.]*3, [0.,0.,10.])})
    for symbol in names:
        store.ingest("market", names[symbol], 5, bars([.001]*164)[30:])
    engine = shadow.ShadowRunner(store)
    for i in range(31):
        stamp = 9000+i*1200
        engine.tick("market", 5, [spec], {"bb":stamp+12}, now=stamp+15)
    engine = shadow.ShadowRunner(r.Journal(store.path).store)
    res["apres_pertes"] = {"bilan":engine.performance("market")[0],
        "ancienne_preuve":engine.tick("market",5,[spec],{"bb":stamp+12},now=stamp+15),
        "nouvelle_preuve":engine.tick("market",5,[replace(spec, version=2, evidence_id="other")],{"bb":stamp+12},now=stamp+15)}
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE/"challenge_after.json")
    output = parser.parse_args().out.resolve()
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory(prefix="challenge_tmp_", dir=HERE) as name:
        tmp = Path(name)
        tempfile.tempdir = str(tmp)
        args = ["-p", "no:cacheprovider", "--basetemp", str(tmp/"pytest"), "-q", "--tb=short"]
        rc = pytest.main(args + ["tests/cross_asset/"+f for f in TESTS])
        assert rc == 0
        report = {"python":sys.version.split()[0], "pytest":pytest.__version__, "tests":TESTS, "code_pytest":int(rc),
                  "sha256":{f.name:sha256(f.read_bytes()).hexdigest() for f in sorted((ROOT/"ctb/cross_asset").glob("*.py"))},
                  "challenger":challenges(), "nul_persistant":persistent_null(), "temps_couts":clocks_and_costs(),
                  "coffre":sealed_test(tmp), "shadow":shadow_replay(tmp)}
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
