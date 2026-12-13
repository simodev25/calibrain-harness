"""Contre-épreuve après A/B : accroître la probabilité d'une revisite sur trois instruments."""
from agent_probe import (HERE, DAY, LLM, Agent, Protocol, Runtime, asyncio, capture, copy_public, digest,
                         execute, json, Path, replace, study_series, tempfile, time)


def main(folder):
    j, p = copy_public(LLM, folder/"memory.db")
    a = replace(p, symbols=p.symbols[:3], stop=p.start+14*DAY, budget=24)
    b = replace(a, start=a.stop, stop=p.stop)
    cold, _ = copy_public(LLM, folder/"control.db")
    results = {}
    for key, db, protocol in [("prior", j, a), ("warm", j, b), ("cold", cold, b)]:
        run = db.start(key, protocol)
        results[key] = capture(db, run, execute(db, run))
    def screen(key):
        return [dict(signature=e["signature"], corr=e["screen"]["correlation"], prior=e["prior_development"])
                for e in results[key]["experiments"] if e["origin"] == "screen"]
    warm, control = screen("warm"), screen("cold")
    def ids(xs):
        return [x["signature"] for x in xs]
    comparison = dict(warm=warm, cold=control, distinct_positions=sum(x != y for x,y in zip(ids(warm),ids(control))),
                      removed=sorted(set(ids(control))-set(ids(warm))), added=sorted(set(ids(warm))-set(ids(control))))
    queue = {}
    for budget in (0, 1, 32, 33):
        try:
            Protocol(a.market, a.minutes, a.start, a.stop, a.symbols, budget)
            queue[budget] = "accepted"
        except ValueError:
            queue[budget] = "refused"
    runs = [j.start("q"+str(n), replace(b, budget=n)) for n in range(1,9)]
    try:
        j.start("q9", replace(b,budget=9))
    except ValueError as exc:
        queue["ninth"] = str(exc)
    rt = Runtime(j, (), minutes=b.minutes)
    rt.market = b.market
    assert j.claim(runs[0], "held", now=int(time.time()))
    for _ in range(2):
        asyncio.run(rt._work_once(None))
    queue["held_2_ticks"] = [j.run(r)["stage"] for r in runs]
    j.release(runs[0], "held")
    asyncio.run(rt._work_once(None))
    queue["released_1_tick"] = [j.run(r)["stage"] for r in runs]
    for r in runs:
        j.command(r, "cancel")
    out = dict(script=digest(Path(__file__)), queue=queue, comparison=comparison, results=results)
    (HERE/"agent_memory.json").write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")
    print(queue, {k:v for k,v in comparison.items() if k not in ("warm","cold")})
    print({k:v["stats"] for k,v in results.items()})


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=HERE, prefix="agent_tmp_") as folder:
        main(Path(folder))
