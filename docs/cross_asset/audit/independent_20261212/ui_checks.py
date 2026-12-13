"""Scénarios Chromium du lanceur ui_audit.py. Données de test exclusivement."""
import asyncio
import time
from urllib.parse import urlsplit
from playwright.async_api import expect

BASE = "api/cross-asset/v1/"


def populated(rt, end):
    # Présentation seulement : la lecture du coffre est remplacée, pas de validation ni d'inférence.
    rt.mode, rt.vault = "SHADOW", "synthetic-only"
    rt.shadow_status, rt.shadow_at = "SHADOW_FORECAST", int(time.time())
    rt.relationships = lambda: [{
        "id": "a"*64, "version": 1, "state": "VALIDATED", "expires": end+86400,
        "rule": {"sources": ["eurusd-pro"], "target": "gbpusd-pro", "minutes": 5,
                 "lag_bars": 2, "horizon_bars": 1, "conditions": [{"symbol": "eurusd-pro",
                 "feature": "ret", "operator": ">", "value": .002}]},
        "evidence": {"n": 123, "q_by": .012, "skill": .2, "evidence_id": "synthetic-ui"},
        "active": False}]
    with rt.journal.store.connect() as db:
        db.execute("INSERT INTO shadow_predictions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   ("test", rt.market, 5, "a"*64, "synthetic-ui", 1, "gbpusd-pro",
                    end-1200, end-1190, end-600, end-300, .002, .001))
        db.execute("INSERT INTO shadow_intervals VALUES('test',-.001,.003,30)")
        db.execute("INSERT INTO shadow_outcomes VALUES('test',?,'SCORED',.0025)", (end-295,))


async def run(browser, url, rt, job, end, here, out):
    p = await browser.new_page(viewport={"width": 1440, "height": 900}, service_workers="block")
    p.set_default_timeout(4500)
    out.update(page_errors=[], blocked=[], actions=[], layout={}, timings_ms={}, faults={})
    p.on("pageerror", lambda e: out["page_errors"].append(str(e)))
    faults, archive, delayed = set(), False, False
    expires_at = None
    pending, release = asyncio.Event(), asyncio.Event()
    async def route(r):
        req = r.request
        path = urlsplit(req.url).path.lstrip("/")
        if not req.url.startswith(url) or (req.method != "GET" and not path.startswith(
                (BASE+"research/runs", BASE+"replay/explain"))):
            out["blocked"].append(path)
            return await r.abort()
        if archive and path == "api/overview":
            reply = await r.fetch()
            return await r.fulfill(response=reply, json={**await reply.json(), "session_mode": "xasset_archive_preview"})
        if path.startswith(BASE):
            part = path[len(BASE):]
            if part in faults:
                return await r.fulfill(status=503, json={"error": "fixture 503"})
            if part == "overview" and expires_at is not None:
                reply = await r.fetch()
                feed = {"status":"FRESH_DEMO_QUOTES", "fresh":2, "stale":1, "expires_at":expires_at}
                return await r.fulfill(response=reply, json={**await reply.json(), "pilot_feed":feed})
            if delayed and part == "macro":
                pending.set()
                await release.wait()
        await r.continue_()
    await p.route("**/*", route)
    main = p.locator("main.xasset")
    btn = lambda name: p.get_by_role("button", name=name, exact=True)
    panel = lambda name: main.locator("section").filter(has=p.locator("h2", has_text=name))
    heat = main.locator(".xasset-heatmap")
    quality = panel("Market overview").locator("tbody tr")
    now = time.monotonic
    ms = lambda start: round((now()-start)*1000, 1)
    async def enter(command=False):
        await p.goto(url)
        await btn("XASSET").wait_for()
        t = now()
        if command:
            await p.locator("#cmd").fill("XASSET")
            await p.locator("#cmd").press("Enter")
        else:
            await btn("XASSET").click()
        await main.wait_for()
        return t

    async def capture(name):
        await p.evaluate("window.scrollTo(0,0)")
        await p.mouse.move(0, 0)
        await p.screenshot(path=here/f"ui_{name}.png", full_page=True, animations="disabled")

    async def select(name, value, query):
        t = now()
        async with p.expect_response(lambda r: BASE+"correlations?" in r.url and query in r.url) as resp:
            await main.get_by_label(name).select_option(value)
        result = await (await resp.value).json()
        await p.evaluate("() => new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))")
        out["timings_ms"][query+"_response_plus_2_frames"] = ms(t)
        return result

    print("Navigation, matrice et qualité", flush=True)
    async with p.expect_response("**/data-quality?*") as qa, p.expect_response("**/correlations?*") as corr:
        start = await enter()
    await heat.locator("td small").first.wait_for()
    out["timings_ms"]["click_to_matrix"] = ms(start)
    data = (await (await qa.value).json())["items"]
    mat = (await (await corr.value).json())["items"]
    out["initial"] = dict(headings=await main.locator("h2,h3").all_inner_texts(),
                          quality=await quality.all_inner_texts(), bars_api=[x["bars_in_window"] for x in data],
                          states_api=[x["state"] for x in data], matrix_n=mat[0]["n"],
                          shocks=await panel("Market shocks").inner_text(), breaks=await panel("Correlation breaks").inner_text(),
                          vault=await panel("Independent").inner_text(), shadow=await panel("Shadow").inner_text(),
                          model=await panel("Model comparison").inner_text())
    assert all(x["state"] in text and x["provider_symbol"] in text and str(x["bars_in_window"])+" /" in text
               for x, text in zip(data, out["initial"]["quality"], strict=True))
    assert await heat.locator("td small").all_inner_texts() == [f"n={x['n']}" for x in mat]
    out["timings_ms"]["initial_resource"] = await p.evaluate("""() => performance.getEntriesByType('resource')
      .filter(x=>x.name.includes('/cross-asset/')).map(x=>[x.name.split('/v1/')[1],Math.round(x.duration*10)/10])""")
    await expect(btn("Start research")).to_have_count(0)
    out["readonly_post"] = (await p.request.post(url+BASE+"research/runs", data={})).status
    out["bad_minutes"] = (await p.request.get(url+BASE+"correlations?minutes=7")).status
    await capture("desktop")
    await p.get_by_label("Asset class").select_option("metals")
    out["metals"] = {"rows": await quality.count(), "cells": await heat.locator("td").count(),
                     "shocks": await panel("Market shocks").inner_text(), "breaks": await panel("Correlation breaks").inner_text()}
    await p.get_by_label("Asset class").select_option("")
    alt = await select("Correlation", "spearman", "method=spearman")
    await expect(heat.locator("td strong").nth(1)).to_have_text(f"{alt['items'][1]['correlation']:+.2f}")
    win = await select("Window", "80", "window=80&minutes=5")
    await expect(heat.locator("td small").first).to_have_text(f"n={win['items'][0]['n']}")
    out["window80"] = {"quality": await quality.first.inner_text(), "cell": await heat.locator("td").first.inner_text(),
                       "spearman": alt["items"][1], "pearson": mat[1]}
    delayed = True
    async with p.expect_response("**/correlations?*minutes=15") as changed:
        await main.get_by_label("Timeframe").select_option("15")
    await asyncio.wait_for(pending.wait(), 3)
    out["delayed"] = {"selection": await main.get_by_label("Timeframe").input_value(),
                      "api_n": (await (await changed.value).json())["items"][0]["n"],
                      "display": await heat.locator("td").first.inner_text(),
                      "alert": await main.locator("[role=alert]").all_inner_texts()}
    release.set()
    delayed = False
    await expect(heat.locator("td small").first).to_have_text("n=0")
    out["m15"] = {"quality": await quality.first.inner_text(), "shocks": await panel("Market shocks").inner_text(),
                  "breaks": await panel("Correlation breaks").inner_text()}
    await select("Timeframe", "5", "minutes=5")
    await expect(heat.locator("td small").first).not_to_have_text("n=0")
    print("Campagnes, lisibilité", flush=True)
    await p.get_by_label("Campaign").select_option(job)
    await p.get_by_label("Decision").wait_for()
    research = panel("Research agent")
    for text in ("Data and code manifest", "Campaign journal"):
        await research.locator("summary", has_text=text).click()
    await research.locator("td summary").first.click()
    out["history"] = await research.inner_text()
    for width in (1440, 1024, 390):
        await p.set_viewport_size({"width":width, "height":844})
        out["layout"][width] = await main.evaluate("""m=>({
          doc:document.documentElement.scrollWidth, viewport:innerWidth, main:m.offsetWidth,
          nav:[...document.querySelectorAll('button')].find(x=>x.innerText==='XASSET')?.getBoundingClientRect().right,
          cells:getComputedStyle(m.querySelector('td')).fontSize, n:getComputedStyle(m.querySelector('small')).fontSize,
          scroll:[...m.querySelectorAll('.xasset-scroll')].map(x=>[x.closest('section').querySelector('h2').innerText,x.clientWidth,x.scrollWidth]),
          overflow:[...m.querySelectorAll('section')].filter(s=>s.scrollWidth>s.clientWidth).map(s=>s.querySelector('h2').innerText)
        })""")
        if width == 390:
            await capture("narrow")
    await p.set_viewport_size({"width":1440, "height":900})
    out["decision"] = {}
    for val in ("CANDIDATE", "REJECTED", "PENDING", ""):
        await p.get_by_label("Decision").select_option(val)
        out["decision"][val or "all"] = await research.locator("tbody tr").count()
    second = out["fixture"]["reuse"]
    await p.get_by_label("Campaign").select_option(second)
    await expect(research).to_contain_text("attempted")
    out["reuse"] = {"journal": rt.journal.run(second)["summary"], "ui": await research.inner_text()}
    await p.locator("#cmd").fill("HELP")
    await p.locator("#cmd").press("Enter")
    out["help_lists_xasset"] = "XASSET" in await p.locator("dialog[open]").inner_text()
    print("Contrôles via le journal local", flush=True)
    rt.allow_control = True
    await enter(command=True)
    await expect(btn("Start research")).to_be_enabled()
    budget = p.get_by_label("Experiment budget")
    await budget.fill("33")
    await btn("Start research").click()
    out["budget_33_invalid"] = await budget.evaluate("n=>n.validity.rangeOverflow")
    await budget.fill("2")
    rt.allow_control = False
    await btn("Start research").click()
    await expect(research).to_contain_text("local operator")
    out["revoked"] = await research.locator("[role=status]").inner_text()
    rt.allow_control = True
    for name in ("Start research", "Start research", "pause", "resume", "cancel"):
        t = now()
        async with p.expect_response(lambda r:r.request.method=="POST" and BASE+"research/runs" in r.url) as reply:
            await btn(name).click()
        response = await reply.value
        payload = await response.json()
        key = payload["id"]
        row = rt.journal.run(key)
        await expect(research).to_contain_text(row["status"]+" · "+row["stage"])
        out["actions"].append([name, response.status, key, row["status"], ms(t)])
    await research.locator("summary", has_text="Campaign journal").click()
    out["journal"] = {"api_db":rt.journal.audit(key), "ui":await research.inner_text()}
    print("Défaillances, rafraîchissement, états", flush=True)
    faults.update(["predictions","performance","events","breaks","macro","graph","correlations"])
    await main.get_by_label("Window").select_option("320")
    await main.locator("[role=alert]").wait_for()
    out["faults"]["multi"] = await main.inner_text()
    await expect(panel("Market shocks")).to_contain_text("Shock history unavailable")
    await expect(panel("Correlation breaks")).to_contain_text("Correlation break history unavailable")
    await expect(panel("Shadow forecasts")).to_contain_text("Forecast history unavailable")
    await capture("faults")
    faults.clear()
    start = now()
    await expect(main.locator("[role=alert]")).to_have_count(0, timeout=10000)
    out["timings_ms"]["auto_recovery"] = ms(start)
    faults.add("overview")
    await main.get_by_label("Timeframe").select_option("60")
    await expect(main.locator("[role=alert]")).to_contain_text("fixture 503")
    out["faults"]["overview"] = {"alert":await main.locator("[role=alert]").inner_text(),
                                "controls":await btn("Start research").is_enabled(),
                                "frame":await main.get_by_label("Timeframe").input_value(),
                                "cell":await heat.locator("td").first.inner_text()}
    if out.get("verify_fresh_controls"):
        await expect(btn("Start research")).to_be_disabled()
    faults.clear()
    if out.get("verify_fresh_controls"):
        await expect(btn("Start research")).to_be_enabled(timeout=10000)
    out["modes"] = {}
    for mode in ("DISABLED", "UNAVAILABLE"):
        rt.mode = mode
        await enter()
        out["modes"][mode] = await main.inner_text()
    rt.mode, rt.market = "RESEARCH", None
    await enter()
    await expect(btn("Start research")).to_be_disabled()
    await panel("Model comparison").wait_for()
    out["modes"]["no_source"] = await main.inner_text()
    rt.market = out["fixture"]["market"]
    populated(rt, end)
    await enter()
    await panel("Independent").locator("summary").click()
    out["shadow_fixture"] = {"registry":await panel("Independent").inner_text(),
                             "table": await panel("Shadow forecasts").inner_text(), "controls":await btn("Start research").count()}
    await p.get_by_label("Asset class").select_option("metals")
    out["shadow_fixture"]["metals"] = await panel("Independent").inner_text()
    await p.get_by_label("Asset class").select_option("")
    faults.update(["predictions","performance","graph"])
    await main.get_by_label("Window").select_option("80")
    await main.locator("[role=alert]").wait_for()
    out["shadow_fixture"]["failed"] = await panel("Shadow forecasts").inner_text()
    faults.clear()
    print("Replay isolé, sans clé", flush=True)
    archive = True
    await p.goto(url)
    await btn("Replay XASSET").click()
    await expect(btn("Charger le replay")).to_be_enabled()
    await btn("Charger le replay").click()
    clock = p.get_by_label("Horloge du replay")
    await clock.wait_for()
    clocks = [await clock.inner_text()]
    await btn("+1 bougie").click()
    await expect(clock).not_to_have_text(clocks[-1])
    clocks.append(await clock.inner_text())
    await btn("Lecture").click()
    await expect(clock).not_to_have_text(clocks[-1])
    await btn("Pause").click()
    clocks.append(await clock.inner_text())
    async with p.expect_response("**/replay/explain") as explanation:
        await btn("Expliquer avec DeepSeek").click()
    await expect(main).to_contain_text("DeepSeek est indisponible")
    out["replay"] = {"clocks":clocks, "explain":await (await explanation.value).json(),
                     "max_close":await main.locator("[data-close]").evaluate_all("n=>Math.max(...n.map(x=>+x.dataset.close))")}
    await p.get_by_role("combobox", name="Paire").select_option("gbpusd-pro")
    await expect(btn("+1 bougie")).to_have_count(0)
    await btn("Charger le replay").click()
    await expect(main).to_contain_text("GBPUSD.pro")
    last = await p.get_by_label("Date de départ (UTC)").get_attribute("max")
    await p.get_by_label("Date de départ (UTC)").fill(last)
    await btn("Charger le replay").click()
    await expect(main).to_contain_text("Fin des archives pour cette paire")
    await expect(btn("+1 bougie")).to_be_disabled()
    if out.get("verify_fresh_controls"):
        expires_at = time.time() + 2.5
    await btn("Observations").click()
    await p.get_by_label("Campaign").wait_for()
    if out.get("verify_fresh_controls"):
        await expect(main.get_by_text("Live MT5 demo quotes", exact=False)).to_be_visible()
        await expect(main.get_by_text("MT5 demo quote sample expired", exact=False)).to_be_visible()
        out["poll_free_expiry"] = True
    await p.close()
