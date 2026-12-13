"""Depuis calibrain-harness : .venv/bin/python -IB docs/cross_asset/audit/independent_20261212/perf_bench.py
JSON sur stdout ; aucun journal persistant, serveur, fournisseur ou paramètre de compte.
"""
import asyncio
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import resource
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time

HERE = Path(__file__).resolve()
ROOT = HERE.parents[4]
SEED, START, STEP, M = 20261212, 1767571200, 300, "perf_synthetic"
SIZES = (10, 16, 50, 100, 250)
RSS_CAP, CPU_CAP = 320, 100


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
                 (1024**2 if sys.platform == "darwin" else 1024), 3)


def guard(folder):
    def audit(event, args):
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto",
                     "subprocess.Popen", "os.system"}:
            raise PermissionError(event)
        if event == "sqlite3.connect" and Path(args[0]).resolve().parent != folder:
            raise PermissionError("SQLite hors répertoire temporaire")

    def watchdog():
        while True:
            if rss() > RSS_CAP:
                os._exit(77)
            time.sleep(.05)

    sys.addaudithook(audit)
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_CAP, CPU_CAP))
    os.nice(8)
    threading.Thread(target=watchdog, daemon=True).start()


def bench(out, key, fn, repeat=1, check=None):
    wall, cpu = [], []
    for i in range(repeat):
        w, c = time.perf_counter_ns(), time.process_time_ns()
        value = fn(i)
        cpu.append(round((time.process_time_ns()-c)/1e6, 5))
        wall.append(round((time.perf_counter_ns()-w)/1e6, 5))
        if check:
            check(value)
        if i+1 < repeat:
            del value
    out[key] = dict(wall_ms=wall, cpu_ms=cpu, median_ms=statistics.median(wall),
                    median_cpu_ms=statistics.median(cpu), peak_so_far_mib=rss())
    return value


def size(path):
    return sum(f.stat().st_size for f in path.parent.glob(path.name+"*"))


def generate(insts, bars):
    from ctb.cross_asset.data import Bar
    series = {}
    for ix, inst in enumerate(insts):
        rng = random.Random(SEED+ix)
        price = 100.
        seq = []
        for t in range(START, START+bars*STEP, STEP):
            old, price = price, price*math.exp(rng.gauss(0, .002))
            seq.append(Bar(t, t+STEP, t+STEP+5, t+STEP+10, old, max(old,price), min(old,price), price))
        series[inst.instrument_id] = seq
    return series


def ingest(out, journal, insts, series):
    def insert(_):
        return sum(journal.store.ingest(M, inst, 5, series[inst.instrument_id]) for inst in insts)
    out["empty_bytes"] = size(journal.path)
    out["inserted"] = bench(out, "ingest", insert)
    assert out["inserted"] == sum(map(len, series.values()))
    out["bars_bytes"] = size(journal.path)
    assert bench(out, "replay", insert) == 0


def kernels(n, insts, folder):
    from ctb.cross_asset.lead_lag import timing_diagnostics
    from ctb.cross_asset.quant import features, screen, simultaneous
    from ctb.cross_asset.research import Journal
    out = {"bars_per_asset": 80}
    series = generate(insts, 80)
    journal = Journal(folder/"bars.sqlite")
    ingest(out, journal, insts, series)
    panel = bench(out, "features", lambda _: features(series, 5), 3)
    end = START+80*STEP+10
    pairs = n*(n-1)
    for name, fn, rows, counts, reps in [
        ("pearson", lambda _: simultaneous(panel), n*n, {79}, 3),
        ("timing", lambda _: timing_diagnostics(panel, 5, as_of=end), 3*pairs, {78,79}, 3),
        ("screen11", lambda _: screen(panel, 5, lags=(1,), horizons=(1,)), pairs, {77}, 3),
        ("screen_grid", lambda _: screen(panel, 5), 4*pairs, {73,75,77}, 1),
    ]:
        def verify(result):
            assert len(result) == rows and {r["n"] for r in result} == counts
            assert all(math.isfinite(r["correlation"]) for r in result)
        result = bench(out, name, fn, reps, verify)
        out[name].update(rows=len(result), sample_n=sorted(counts))
        del result
    out["shadow_one"] = shadow(journal, tuple(series), 1)
    return out


def shadow(journal, names, targets):
    from ctb.cross_asset.quant import Rule
    from ctb.cross_asset.sessions import SessionCalendar
    from ctb.cross_asset.shadow import ShadowRunner, ShadowSpec
    runner = ShadowRunner(journal.store)
    end = START+80*STEP
    # Targets and their aliased predecessors must all be open in the fixture.
    scheduled = {*names[:targets], *names[-2:]}
    calendar = SessionCalendar.parse(dict(version=1, basis="UTC", provenance="fixture",
        instruments={s:[[START,end]] for s in sorted(scheduled)}))
    artifact = {"full": [0., [0.]*3, [1.]*3, [.1, .2, .3]],
                "common": [0., [0.]*2, [1.]*2, [.1, .2]],
                "residual_interval": {"n": 100, "low": -.005, "high": .005}}
    specs = [ShadowSpec("fixture", 1, end, Rule((names[i-1],), name, 5, 1, 1),
                        (names[i-2],), artifact) for i,name in enumerate(names[:targets])]
    out = {"targets":targets, "before_bytes":size(journal.path)}
    for i in range(20):
        now = START+(30+2*i)*STEP+10
        quotes = dict.fromkeys(names[:targets], now)
        def tick(at, rules, ticks):
            return runner.tick(M, 5, rules, ticks, now=at, clock=lambda:at,
                               calendar=calendar, require_calendar=True)
        for name, fn, expected in [
            ("empty", lambda _:tick(now, [], {}), "INSUFFICIENT_EVIDENCE"),
            ("emit", lambda _:tick(now, specs, quotes), "SHADOW_FORECAST"),
            ("settle", lambda _:tick(now+2*STEP, [], {}), "INSUFFICIENT_EVIDENCE"),
        ]:
            point = {}
            assert bench(point, name, fn) == expected
            out.setdefault(name, []).append(point[name])
    for name in ("empty", "emit", "settle"):
        points = out[name]
        wall = [p["median_ms"] for p in points]
        cpu = [p["median_cpu_ms"] for p in points]
        out[name] = dict(wall_ms=wall, cpu_ms=cpu, median_ms=statistics.median(wall),
                         p95_ms=sorted(wall)[18], median_cpu_ms=statistics.median(cpu))
    with journal.store.connect() as db:
        out["issued_intervals_scored"] = db.execute(
            "SELECT count(*) FROM shadow_predictions JOIN shadow_intervals USING(id) "
            "JOIN shadow_outcomes USING(id) WHERE status='SCORED' AND issued<entry AND measured>=exit").fetchone()[0]
    assert out["issued_intervals_scored"] == targets*20
    out.update(after_bytes=size(journal.path), peak_so_far_mib=rss())
    return out


def local_collect(insts, folder):
    from ctb.cross_asset.data import MarketData, collect
    series = generate(insts, 80)
    raw = {inst.provider_symbol:[dict(time=b.start, close_time=b.end, open=b.open, high=b.high,
                                      low=b.low, close=b.close) for b in series[inst.instrument_id]] for inst in insts}
    class Fixture:
        async def account(self):
            return dict(mode="demo", read_only=True, account_id="perf", server="fixture")
        async def symbols(self):
            return [{"symbol":k} for k in raw]
        async def candles(self, symbol, tf, start, end):
            return [r for r in raw[symbol] if start <= r["time"]*1000 < end]
    out = {}
    end = START+80*STEP
    store = MarketData(folder/"collect.sqlite")
    for mode in ("full", "incremental"):
        result = bench(out, mode, lambda _:asyncio.run(collect(Fixture(), store, insts, 5, START, end,
                       incremental=mode=="incremental", clock=lambda:end+10)))
        items = list(result["instruments"].values())
        assert len(items)==len(insts) and all(x["status"]=="OK" and x["pages"]==1 for x in items)
        count = sum(x["inserted"] for x in items)
        assert count == (80*len(insts) if mode=="full" else 0)
        out[mode].update(pages=len(items), inserted=count)
    return out


def mission(insts, folder):
    from ctb.cross_asset.research import Agent, Journal, Protocol
    from ctb.cross_asset.runtime import observation, study_series
    out = {"bars_per_asset":1152}
    journal = Journal(folder/"research.sqlite")
    series = generate(insts, 1152)
    ingest(out, journal, insts, series)
    end = START+1152*STEP+10
    for timing in (False, True):
        obs = bench(out, "snapshot_timing" if timing else "snapshot", lambda _:observation(
            journal, M, insts, 5, end, window=1000, include_timing=timing), 3)
        assert len(obs["correlations"])==len(insts)**2 and all(r["n"]==1000 for r in obs["correlations"])
        if timing:
            out["timing_n"] = sorted({r["n"] for r in obs["timing"]})
    p = Protocol(M, 5, START, end, tuple(series), budget=8)
    agent = Agent(journal)
    run = bench(out, "start", lambda _:journal.start("perf", p))
    steps = []
    for i in range(10):
        point = {}
        data = bench(point, "read", lambda _:study_series(journal, p))
        bench(point, "advance", lambda _:agent.advance(run, data))
        steps.append(point)
        del data
    state = journal.run(run)
    assert state["status"]=="COMPLETED" and state["summary"]["attempted"]==8
    trials = journal.experiments(run)
    out.update(steps=steps, summary=state["summary"], grid=state["manifest"]["screen_trials"],
               data_sha256=state["manifest"]["data_sha256"], code_sha256=state["manifest"]["code_sha256"],
               trials=[(t["origin"], t["evidence"]["n"], t["evidence"]["rolling"]["n"]) for t in trials],
               mission_bytes=size(journal.path))
    assert any(t[1] and t[2] for t in out["trials"])
    for metric in ("median_ms","median_cpu_ms"):
        sums = [s["read"][metric]+s["advance"][metric] for s in steps]
        out["sum_"+metric] = dict(total=out["start"][metric]+sum(sums), reads=sum(s["read"][metric] for s in steps),
                                  plan=sums[0], trials=sum(sums[1:-1]), finish=sums[-1])
    out["shadow_all"] = shadow(journal, tuple(series), len(insts))
    return out


def worker(n, folder):
    guard(folder)
    sys.path.insert(0, str(ROOT))
    from ctb.cross_asset.data import Instrument, instruments_from_json
    from ctb.cross_asset.research import Protocol
    insts = tuple(Instrument(f"x{i:03}", "forex", "USD", f"FAKE{i:03}", "CFD") for i in range(n))
    out = dict(instruments=n)
    for key, fn in [
        ("config",lambda: instruments_from_json(json.dumps([asdict(i) for i in insts]))),
        ("protocol",lambda: Protocol(M,5,START,START+1152*STEP+10,tuple(i.instrument_id for i in insts))),
    ]:
        try:
            fn()
            out[key] = "OK"
        except ValueError as exc:
            out[key] = str(exc)
        assert (out[key]=="OK") == (n<=16)
    out["kernels"] = kernels(n, insts, folder)
    if n<=16:
        out["collect"] = local_collect(insts, folder)
        out["mission"] = mission(insts, folder)
    out.update(peak_mib=rss(), process_cpu_s=time.process_time())
    return out


def fingerprints():
    files = sorted((ROOT/"ctb/cross_asset").glob("*.py")) + [
        ROOT/"ctb/quant.py", ROOT/"ctb/backtest/history.py", HERE, HERE.parents[1]/"AGENT_EVIDENCE.json"]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    meta = dict(utc=datetime.now(timezone.utc).isoformat(), system=platform.system(), os=platform.release(),
                arch=platform.machine(), python=sys.version, sqlite=sqlite3.sqlite_version, sha256=fingerprints(),
                seed=SEED, start=START, step_s=STEP, max_cpu_seconds_per_worker=CPU_CAP, rss_watch_mib=RSS_CAP,
                timeout_s=150, cases=[])
    for n in SIZES:
        with tempfile.TemporaryDirectory(prefix="perf_xasset_") as folder:
            env = dict(PATH="/usr/bin:/bin", HOME=folder, TMPDIR=folder, OPENBLAS_NUM_THREADS="1",
                       OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")
            run = subprocess.run([sys.executable, "-IB", str(HERE), str(n)], cwd=folder, env=env,
                                 timeout=150, check=True, stdout=subprocess.PIPE)
            meta["cases"].append(json.loads(run.stdout))
    assert fingerprints()==meta["sha256"]
    print(json.dumps(meta, indent=2, allow_nan=False))


if __name__=="__main__":
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise SystemExit("Exécuter avec python -IB sans -O")
    if len(sys.argv)==1:
        main()
    else:
        n = int(sys.argv[1])
        folder = Path.cwd().resolve()
        assert n in SIZES and folder.name.startswith("perf_xasset_") and not list(folder.iterdir())
        print(json.dumps(worker(n,folder), allow_nan=False))
