"""Rejeu local : .venv/bin/python -B docs/cross_asset/audit/independent_20261212/agent_probe.py"""
import asyncio
from collections import Counter
from contextlib import closing
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind"}:
        raise RuntimeError("offline audit")


sys.addaudithook(offline)
from ctb.cross_asset.quant import Rule, features, rows_for
from ctb.cross_asset.research import Agent, Journal, Protocol
from ctb.cross_asset.runtime import Runtime, study_series
from ctb.cross_asset.scheduling import schedule_completed_window

DATA = ROOT / "data/xasset-evidence/2026-12-12"
OLD = ROOT / "data/xasset-audit-evidence/2026-12-12"
LLM = DATA / "xasset-llm-2026-12-12.xasset.sqlite3"
M15 = DATA / "xasset-m15-followup-2026-12-12.xasset.sqlite3"
DAY = 86400


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_db(path):
    wal = Path(str(path) + "-wal")
    assert not wal.exists() or not wal.stat().st_size
    return closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True))


def archive(path):
    with read_db(path) as db:
        run, started, model, state, rules, cost = db.execute("SELECT * FROM research_proposals").fetchone()
        protocol, manifest = (json.loads(x) for x in db.execute(
            "SELECT protocol,manifest FROM research_runs WHERE id=?", (run,)).fetchone())
        old = json.loads(path.with_name(path.name.replace(".xasset.sqlite3", ".json")).read_text())
        assert old["run"]["id"] == run
        items = []
        for raw in json.loads(rules):
            rule = Rule.parse(raw, set(protocol["symbols"]))
            matches = [e for e in old["experiments"] if e["signature"] == rule.signature]
            row = db.execute("SELECT decision,evidence FROM research_experiments WHERE run=? AND signature=?",
                             (run, rule.signature)).fetchone()
            assert bool(matches) == bool(row)
            item = dict(signature=rule.signature, rule=raw, executed=bool(row))
            if row:
                e = json.loads(row[1])
                assert matches[0]["origin"] == "model-proposal" and e == matches[0]["evidence"]
                item.update(decision=row[0], n=e["n"], skill=e.get("mse_skill"), reasons=e["challenge"])
            items.append(item)
        return dict(path=str(path.relative_to(ROOT)), sha256=digest(path), id=run, started=started, model=model,
                    state=state, reported_usd=cost, budget=protocol["budget"], code=manifest["code_sha256"],
                    data=manifest["data_sha256"], proposals=items,
                    log=db.execute("SELECT action,state FROM research_audit WHERE run=? ORDER BY id", (run,)).fetchall())


def copy_public(path, dbpath):
    assert path in (LLM, M15) and not dbpath.exists()
    j = Journal(dbpath)
    with read_db(path) as src, j.store.connect() as db:
        if src.execute("SELECT 1 FROM sqlite_master WHERE name='research_embargo'").fetchone():
            assert not src.execute("SELECT 1 FROM research_embargo").fetchone()
        p = Protocol(**json.loads(src.execute("SELECT protocol FROM research_runs").fetchone()[0]))
        db.executemany("INSERT INTO instruments VALUES (?,?,?)", src.execute("SELECT * FROM instruments"))
        db.executemany("INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", src.execute("SELECT * FROM bars"))
        assert db.execute("SELECT count(*) FROM research_runs").fetchone()[0] == 0
    return j, p


def execute(j, run, suggestions=(), runtime=False, cut=False):
    state = j.run(run)
    p = Protocol(**state["protocol"])
    a = Agent(j)
    rt = Runtime(j, (), minutes=p.minutes) if runtime else None
    if rt:
        rt.market = p.market
    data = study_series(j, p)
    steps = []
    for _ in range(p.budget + 4):
        state = j.run(run)
        n = len(j.experiments(run))
        steps.append([state["status"], state["stage"], n])
        if state["status"] != "RUNNING":
            break
        if cut and n == 2:
            j.command(run, "pause")
            a.advance(run, data)
            assert len(j.experiments(run)) == 2
            break
        if rt:
            asyncio.run(rt._work_once(None))
        else:
            a.advance(run, data, suggestions=suggestions)
    else:
        raise AssertionError("budget exceeded")
    return steps


def capture(j, run, steps):
    state = j.run(run)
    m = state["manifest"]
    attempts = j.experiments(run)
    p = state["protocol"]
    assert len(attempts) <= p["budget"]
    for e in attempts:
        assert e["decision"] in {"REJECTED", "CANDIDATE"}
        proof = e["evidence"]
        assert not proof["independent"] and proof["calibrated_probability"] is proof["validation_evidence_id"] is None
        for wf in (proof, proof["rolling"]):
            assert all(f["last_train_label"] < f["from"] - 60*p["minutes"] and f["from"] >= m["discovery_end"]
                       for f in wf.get("folds", []))
    for_plan = lambda e: tuple(e["rule"]["sources"]) + (e["rule"]["target"],)
    stats = dict(bars=sum(m["bar_counts"].values()), grid=m["screen_trials"], prior=m["prior_rule_signatures"],
                 revisits=m["plan_revisits"], plans=len(j.plans(run)), decisions=Counter(e["decision"] for e in attempts),
                 origins=Counter(e["origin"] for e in attempts), distinct_edges=len(set(map(for_plan, attempts))),
                 targets=Counter(e["rule"]["target"] for e in attempts), scored=sum(e["evidence"]["n"] > 0 for e in attempts),
                 challenges=Counter(c for e in attempts for c in e["evidence"]["challenge"]),
                 positive_skill=sum((e["evidence"].get("mse_skill") or 0) > 0 for e in attempts))
    return dict(stats=stats, steps=steps, audit=j.audit(run), run=state, experiments=attempts)


def compare(first, second):
    left = {e["signature"]: e for e in first["experiments"]}
    shared = []
    for b in second["experiments"]:
        a = left.get(b["signature"])
        if not a or a["controls"] != b["controls"]:
            continue
        x, y = a["evidence"], b["evidence"]
        shared.append(dict(signature=a["signature"], reused="reused_from" in b, equal=x == y,
                           folds_equal=x.get("folds") == y.get("folds"), ci_a=x.get("improvement_ci95"),
                           ci_b=y.get("improvement_ci95"), decision=[a["decision"], b["decision"]]))
    return shared


def probes(j, p):
    out = {}
    source = p.symbols[0]
    c = dict(symbol=source, feature="return", operator=">", value=0)
    raw = Rule((source,), p.symbols[1], 5, 1, 1).document()
    impossible = dict(raw, conditions=[c, dict(c, operator="<=")])
    for name, changes in dict(extra={"code": "ignored"}, probability={"calibrated_probability": 1},
                              active={"status": "ACTIVE"}, unknown={"target": "absent"}, self_target={"target": source},
                              timeframe={"minutes": 13}, zero_lag={"lag_bars": 0}, horizon={"horizon_bars": 1000},
                              bad_feature={"conditions": [dict(c, feature="future")]},
                              nan={"conditions": [dict(c, value=float("nan"))]}, size={"conditions": [c]*4},
                              OR={"any": [c]}, NOT={"not": c}, regime={"regime": "high"},
                              session={"sessions": ["US"]}, direction={"direction": "UP"}, contradiction=impossible).items():
        try:
            Rule.parse({**raw, **changes}, set(p.symbols))
            out[name] = "accepted"
        except ValueError:
            out[name] = "rejected"
    def sig(terms):
        return Rule.parse(dict(raw, conditions=terms), set(p.symbols)).signature
    out["duplicate_normalized"] = sig([c]) == sig([c, dict(c, value=-0.0)])
    out["redundant_bound_normalized"] = sig([c]) == sig([c, dict(c, value=-.01)])
    run = j.start("dsl", replace(p, budget=4))
    result = capture(j, run, execute(j, run, [impossible]))
    if out["contradiction"] == "accepted":
        rule = Rule.parse(impossible, set(p.symbols))
        rows = rows_for(features(study_series(j, p), p.minutes), rule)
        out["contradictory_paths_before_control"] = [len(rows), sum(x.active for x in rows)]
        assert any(e["signature"] == rule.signature and not e["evidence"]["n"] for e in result["experiments"])
    else:
        assert not any(e["origin"] == "model-proposal" for e in result["experiments"])
    try:
        j.record(run, "audit", Rule.parse(raw, set(p.symbols)).signature, {}, "ACTIVE")
    except PermissionError:
        out["promotion"] = "denied"
    return out, result


def main(folder):
    archives = [archive(path) for path in (LLM, M15, OLD / "audit-xasset-h1-autumn.xasset.sqlite3",
                                           OLD / "audit-xasset-m5-dec.xasset.sqlite3")]
    results = {}
    checks = {}
    j, full = copy_public(LLM, folder/"main.db")
    a = replace(full, symbols=full.symbols[:4], stop=full.start+14*DAY)
    b = replace(a, start=a.stop, stop=full.stop)
    def mission(name, db, protocol, suggestions=(), runtime=False):
        run = db.start(name, protocol)
        results[name] = capture(db, run, execute(db, run, suggestions, runtime))
    run = j.start("A", a)
    checks["idempotent"] = run == j.start("another", a)
    now = int(time.time())
    checks["lease_first_other_expired"] = [j.claim(run, who, now=now+t) for who, t in (("x", 0), ("y", 1), ("y", 301))]
    j.release(run, "y")
    child = subprocess.check_output([sys.executable, "-B", __file__, "pause", str(j.path), run], text=True)
    j = Journal(j.path)
    checks["restart"] = dict(child=json.loads(child), parent_pid=os.getpid(), status=j.run(run)["status"],
                             saved=len(j.experiments(run)), pending=len(j.plans(run, pending=True)))
    assert checks["restart"]["saved"] == 2 and checks["restart"]["status"] == "PAUSED"
    j.command(run, "resume")
    results["A"] = capture(j, run, execute(j, run, runtime=True))
    mission("B", j, b)
    mission("B_seed", j, replace(b, seed=888))
    mission("B_plus", j, replace(b, symbols=full.symbols))
    cold, _ = copy_public(LLM, folder/"cold.db")
    mission("B_cold", cold, b)
    for key in ("B_seed", "B_plus", "B_cold"):
        checks[key] = compare(results["B"], results[key])
    checks["dsl"], results["DSL"] = probes(j, a)
    replay, _ = copy_public(LLM, folder/"replay.db")
    mission("Replay", replay, full, [x["rule"] for x in archives[0]["proposals"]])
    assert results["Replay"]["run"]["manifest"]["data_sha256"] == archives[0]["data"]
    m, p = copy_public(M15, folder/"auto.db")
    def auto(symbols=p.symbols):
        return schedule_completed_window(m, p.market, symbols, p.minutes, 14, now=p.stop, budget=8)
    first = auto()
    run = first["id"]
    results["M15"] = capture(m, run, execute(m, run, runtime=True))
    checks["automatic"] = [first, auto(), auto(p.symbols[:2]), m.run(run)["status"]]
    q = replace(p, start=p.start, stop=p.start+7*DAY, budget=1)
    partial = m.start("drift", q)
    series = study_series(m, q)
    agent = Agent(m)
    agent.advance(partial, series)
    agent.advance(partial, {**series, q.symbols[0]: series[q.symbols[0]][:-1]})
    checks["drift"] = [m.run(partial)["status"], m.run(partial)["summary"], m.audit(partial)]
    cancel = m.start("cancel", replace(q, budget=2))
    agent.advance(cancel, series)
    m.command(cancel, "cancel")
    agent.advance(cancel, series)
    checks["cancel"] = [m.run(cancel)["status"], len(m.plans(cancel)), len(m.experiments(cancel)), m.audit(cancel)]
    mission("Empty", m, replace(q, start=p.start-DAY, stop=p.start))
    for old in archives:
        assert digest(ROOT/old["path"]) == old["sha256"]
    sources = {f.name: digest(f) for f in (ROOT/"ctb/cross_asset").glob("*.py")}
    summary = dict(python=sys.version, script=digest(Path(__file__)), sources=sources,
                   archives=archives, checks=checks, missions={k: dict(**v["stats"], id=v["run"]["id"],
                       summary=v["run"]["summary"], status=v["run"]["status"]) for k,v in results.items()})
    for name, obj in (("agent_runs", results), ("agent_summary", summary)):
        (HERE/f"{name}.json").write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False)+"\n")
    print(json.dumps(summary["missions"], ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with tempfile.TemporaryDirectory(dir=HERE, prefix="agent_tmp_") as tmp:
            main(Path(tmp))
    else:
        _, mode, path, run = sys.argv
        assert mode == "pause" and Path(path).resolve().parent.parent == HERE
        assert Path(path).parent.name.startswith("agent_tmp_") and Path(path).name == "main.db"
        print(json.dumps(dict(pid=os.getpid(), steps=execute(Journal(Path(path)), run, cut=True))))
