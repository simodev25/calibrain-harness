"""Bounded 16-instrument loopback XASSET load, with no trading/provider credentials."""
import asyncio
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import resource
import sys
import tempfile
import time

from aiohttp import ClientTimeout, web
from aiohttp.test_utils import TestClient, TestServer

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from ctb.cross_asset.data import Bar, Instrument
from ctb.cross_asset.research import Journal
from ctb.cross_asset.runtime import Runtime, register_routes

ROUTES=("overview","data-quality","correlations","timing")


def rss_mib():
    n=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return n/(1024 if sys.platform.startswith("linux") else 1024**2)


def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]


async def main():
    profile=Path(__file__).with_name("CORRECTION_LOAD_PROFILE_R1.md")
    with tempfile.TemporaryDirectory(prefix="xasset-load-r1-") as d:
        journal=Journal(Path(d)/"synthetic.sqlite3")
        universe=tuple(Instrument(f"audit{i:02d}","forex","USD",f"FAKE{i:02d}","CFD") for i in range(16))
        rnd=random.Random(317021)
        end=int(time.time())//300*300-300
        for inst in universe:
            price=1.
            bars=[]
            for t in range(end-300_000,end,300):
                before,price=price,price*math.exp(rnd.gauss(0,.002))
                bars.append(Bar(t,t+300,t+305,t+310,before,max(before,price),min(before,price),price))
            journal.store.ingest("synthetic-only",inst,5,bars)
        runtime=Runtime(journal,universe)
        runtime.market="synthetic-only"
        app=web.Application(); register_routes(app,lambda:runtime)
        measured=defaultdict(list); sizes=defaultdict(list); errors=[]
        start=time.perf_counter(); cpu=time.process_time(); mem=rss_mib()
        async with TestClient(TestServer(app),timeout=ClientTimeout(total=10)) as client:
            async def caller(ix):
                for j in range(20):
                    name=ROUTES[(j+ix)%len(ROUTES)]
                    start_request=time.perf_counter()
                    try:
                        async with client.get(f"/api/cross-asset/v1/{name}?window=1000") as response:
                            payload=await response.read()
                            if response.status!=200:
                                errors.append({"route":name,"status":response.status})
                            else:
                                sizes[name].append(len(payload))
                    except (TimeoutError,OSError) as exc:
                        errors.append({"route":name,"error":type(exc).__name__})
                    finally:
                        measured[name].append(1000*(time.perf_counter()-start_request))
            await asyncio.gather(*(caller(i) for i in range(8)))
        memory=rss_mib()-mem
        p=p95([ms for values in measured.values() for ms in values])
        details={n:{"requests":len(measured[n]),"p95_ms":round(p95(measured[n]),3),"max_response_bytes":max(sizes[n],default=0)}
                 for n in ROUTES}
        print(json.dumps({"profile":"LOCAL_SYNTHETIC_ONLY_16_INSTRUMENTS","profile_sha256":sha256(profile.read_bytes()).hexdigest(),
                          "requests":sum(len(v) for v in measured.values()),"errors":errors,"p95_ms":round(p,3),"endpoints":details,
                          "wall_s":round(time.perf_counter()-start,3),"cpu_s":round(time.process_time()-cpu,3),
                          "increase_peak_rss_mib":round(memory,3),"journal_bytes":sum(f.stat().st_size for f in Path(d).glob("synthetic.sqlite3*")),
                          "passed":not errors and p<=1000 and memory<=256 and all(v["p95_ms"]<=1500 for v in details.values())},
                         indent=2,allow_nan=False))


if __name__=="__main__": asyncio.run(main())
