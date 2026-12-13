"""Run the actual XASSET service and broker bridge on loopback, with no trading engine started."""
import asyncio
from dataclasses import replace
import os
from pathlib import Path
import sys
import tempfile
from time import monotonic
from unittest.mock import AsyncMock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from aiohttp.test_utils import TestClient, TestServer
from ctb.config import load_settings
from ctb.engine import Engine
from ctb.server import make_app


async def main():
    settings=load_settings()
    assert settings.venue=="mt5"
    os.environ.update(CTB_XASSET_MODE="SHADOW",CTB_XASSET_MINUTES="5",CTB_XASSET_LLM_ENABLED="0",
                      CTB_XASSET_LOCAL_CONTROL="0",CTB_XASSET_AUTO_DAYS="0",CTB_XASSET_TREASURY="0")
    os.environ.pop("CTB_XASSET_VALIDATION_VAULT",None)
    os.environ.pop("CTB_XASSET_INSTRUMENTS",None)
    with tempfile.TemporaryDirectory(prefix="calibrain-xasset-smoke-") as tmp:
        engine=Engine(replace(settings,db_path=Path(tmp)/"isolated.sqlite3"))
        engine.start,engine.stop=AsyncMock(),AsyncMock()  # The real XASSET task runs; the order subsystem does not.
        async with TestClient(TestServer(make_app(engine))) as client:
            start=monotonic(); requests=0
            while monotonic()-start<35:
                requests+=1
                r=await client.get("/api/cross-asset/v1/overview")
                p=await r.json()
                if p.get("market") is not None:
                    break
                await asyncio.sleep(.2)
            assert p["mode"]=="SHADOW" and p["market"] and not p["controls"]
            assert p["collection"]["broker_timezone"]
            for name in ("data-quality","correlations","predictions","ablation","relationships"):
                t=monotonic(); r=await client.get("/api/cross-asset/v1/"+name); body=await r.json(); requests+=1
                assert r.status==200
                if name=="predictions": assert body["items"]==[] and body["status"]=="INSUFFICIENT_EVIDENCE"
                if name=="ablation": assert body["status"]=="BLOCKED"
                if name=="relationships": assert body["status"]=="REGISTRY_NOT_CONFIGURED"
                print(name, "rows", len(body.get("items",[])),"elapsed_ms", round(1000*(monotonic()-t),2))
            print("Startup and HTTP checks",round(monotonic()-start,3),"seconds; requests",requests)


if __name__=="__main__": asyncio.run(main())
