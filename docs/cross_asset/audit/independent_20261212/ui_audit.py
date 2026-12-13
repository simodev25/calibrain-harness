"""macOS : .venv/bin/python -B docs/cross_asset/audit/independent_20261212/ui_audit.py"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
RESULT = {"source": "Synthétique uniquement ; aucune connexion courtier, clé ou inférence."}


def build(tmp):
    web = tmp / "web-next"
    web.mkdir()
    src = ROOT / "web-next"
    files = ("app", "components", "lib", "public", "package.json", "package-lock.json",
             "tsconfig.json", "next.config.ts", "next-env.d.ts")
    subprocess.run(["cp", "-cR", "node_modules", *files, str(web)], cwd=src, check=True)
    RESULT["sha256"] = {name: hashlib.sha256((web / name).read_bytes()).hexdigest() for name in
                        ["components/XAsset.tsx", "components/XAssetReplay.tsx", "components/Terminal.tsx",
                         "app/globals.css", "package-lock.json"]}
    t = time.monotonic()
    subprocess.run(["npm", "run", "build"], cwd=web, check=True)
    RESULT["build_s"] = round(time.monotonic()-t, 2)
    assert (web / "out/index.html").is_file()
    os.environ["CTB_UI_DIR"] = str(web / "out")


def fixture(settings):
    from ctb.cross_asset.data import Bar, DEFAULT_INSTRUMENTS
    from ctb.cross_asset.research import Agent, Journal, Protocol
    from ctb.cross_asset.runtime import Runtime, database_path
    journal = Journal(database_path(settings))
    rt = Runtime(journal, DEFAULT_INSTRUMENTS)
    rt.start = lambda: None
    rt.market = "synthetic-ui-only"
    end = (int(time.time())-15)//300*300
    begin = end - 1200*300
    rng = random.Random(517)
    base = [rng.gauss(0, .002) for _ in range(1200)]
    series = {}
    for i, inst in enumerate(rt.universe[:5]):
        price, bars = 100., []
        for k, start in enumerate(range(begin, end, 300)):
            r = rng.gauss(0, .002)
            if i == 0:
                r = base[k] if k != 1199 else .07
            if i == 1:
                r = (.9 if k < 1008 else -.9)*base[k]+.2*r
            previous, price = price, price*(1+r)
            bars.append(Bar(start, start+300, start+305, start+307, previous,
                            max(previous, price), min(previous, price), price))
        if i == 4:
            bars = bars[:-12]
        journal.store.ingest(rt.market, inst, 5, bars)
        if i < 3:
            series[inst.instrument_id] = bars
    protocol = Protocol(rt.market, 5, begin, end, tuple(series), budget=2)
    job = journal.start("synthetic-browser-only", protocol)
    agent = Agent(journal)
    for _ in range(4):
        agent.advance(job, series)
    assert journal.run(job)["status"] == "COMPLETED"
    reused = journal.start("synthetic-second", Protocol(rt.market, 5, begin, end, tuple(series), budget=2, seed=43))
    for _ in range(4):
        agent.advance(reused, series)
    rt._persist_events(end+15)
    rt.breaks.observe(rt.market, tuple(series), 5, now=end+15)
    RESULT["fixture"] = {"market": rt.market, "seed": 517, "end": end, "job": job,
                         "events": len(rt.events()), "breaks": len(rt.breaks.events(rt.market, 5))}
    RESULT["fixture"]["reuse"] = reused
    return rt, job, end


async def audit(tmp, output):
    from aiohttp.test_utils import TestServer
    from playwright.async_api import async_playwright
    from ctb.config import Settings
    from ctb.cross_asset.runtime import Runtime
    from ctb.cross_asset.replay import ReplayArchive, register_replay
    from ctb.engine import Engine
    from ctb.server import make_app, NEXT_OUT
    import ui_checks
    assert NEXT_OUT == tmp / "web-next/out"
    s = Settings(db_path=tmp / "fixture.sqlite3", venue="mt5", symbols=["EURUSD.pro"])
    assert not s.kairos_api_key and not s.trading_enabled
    rt, job, end = fixture(s)
    engine = Engine(s)
    engine.start, engine.stop = AsyncMock(), AsyncMock()
    engine.kairos = SimpleNamespace(provider="fixture", spec=s.model_spec, model=s.model_id, configured=False)
    with patch.object(Runtime, "open", return_value=rt), patch("ctb.backtest.runtime.open_backtests",
                return_value=SimpleNamespace(close=AsyncMock())):
        app = make_app(engine)
        # Extension uniquement sur cette instance ; la navigation archive est activée dans le test.
        register_replay(app, ReplayArchive(rt.journal, rt.market, rt.universe), lambda: "")
        async with TestServer(app, host="127.0.0.1") as server, async_playwright() as pw:
            url = str(server.make_url("/"))
            assert server.port != 3000
            browser = await pw.chromium.launch(args=["--disable-background-networking"])
            RESULT["chromium"] = browser.version
            try:
                await ui_checks.run(browser, url, rt, job, end, output, RESULT)
            finally:
                await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--verify-fresh-controls", action="store_true")
    opts = parser.parse_args()
    output = opts.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    RESULT["verify_fresh_controls"] = opts.verify_fresh_controls
    with tempfile.TemporaryDirectory(prefix="ui-xasset-", dir=Path(tempfile.gettempdir())/"opencode") as d:
        tmp = Path(d)
        clean = {k: os.environ[k] for k in ("PATH", "LANG", "PLAYWRIGHT_BROWSERS_PATH") if k in os.environ}
        clean.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path.home()/"Library/Caches/ms-playwright"))
        os.environ.clear()
        os.environ.update(clean, HOME=d, TMPDIR=d, CTB_HOME=d, CTB_ENV_FILE=str(tmp/"absent.env"),
                          CTB_TRADING_ENABLED="0", CTB_XASSET_LLM_ENABLED="0", NEXT_TELEMETRY_DISABLED="1",
                          npm_config_offline="true", OPENBLAS_NUM_THREADS="1")
        os.chdir(tmp)
        build(tmp)
        RESULT["completed"] = False
        try:
            asyncio.run(audit(tmp, output))
            RESULT["completed"] = True
        finally:
            (output/"ui_results.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2)+"\n")
        print("Résultats :", output/"ui_results.json")
