"""Browser acceptance on the local archive preview. No paid requests by default."""
import argparse
import asyncio
from datetime import datetime

from playwright.async_api import async_playwright, expect

ARCHIVE = "http://127.0.0.1:8812"


async def check(*, paid=False):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page(viewport={"width": 1190, "height": 920})
            explain_posts = []
            browser_errors = []
            page.on("pageerror", lambda error: browser_errors.append(str(error)))

            async def observe(route):
                explain_posts.append(route.request.post_data_json)
                if paid:
                    await route.continue_()
                else:
                    await route.fulfill(json={"status": "EXPLAINED", "text": "Commentaire de vérification locale."})

            await page.route("**/replay/explain", observe)
            await page.goto(ARCHIVE)
            await page.get_by_role("button", name="Replay XASSET").click()
            await expect(page.get_by_role("heading", name="Replay explicatif XASSET", exact=False)).to_be_visible()
            start = page.get_by_label("Date de départ (UTC)")
            await expect(page.get_by_role("button", name="Charger le replay")).to_be_enabled()
            await expect(start).not_to_have_value("")
            await start.fill("2026-12-10T09:00")
            await page.get_by_role("button", name="Charger le replay").click()
            clock = page.get_by_label("Horloge du replay")
            await expect(clock).to_have_text("2026-12-10 09:00:05 UTC")
            chart = page.get_by_role("img", name="Bougies déjà disponibles", exact=False)
            await expect(chart).to_be_visible()
            current = int(datetime.fromisoformat("2026-12-10T09:00:00+00:00").timestamp())

            async def check_chart(end):
                closes = await chart.locator("[data-close]").evaluate_all("nodes => nodes.map(n => Number(n.dataset.close))")
                assert closes and max(closes) == end, (closes, end)

            await check_chart(current)
            await page.get_by_role("button", name="+1 bougie", exact=True).click()
            await expect(clock).to_have_text("2026-12-10 09:05:05 UTC")
            await expect(chart).to_be_visible()
            await check_chart(current + 300)
            await page.get_by_role("button", name="Lecture", exact=True).click()
            await expect(clock).not_to_have_text("2026-12-10 09:05:05 UTC")
            await page.get_by_role("button", name="Pause", exact=True).click()
            await expect(chart).to_be_visible()
            assert not explain_posts, explain_posts

            await page.get_by_role("button", name="Expliquer avec DeepSeek").click()
            await expect(page.get_by_text("Commentaire DeepSeek", exact=True)).to_be_visible(timeout=42_000)
            assert len(explain_posts) == 1 and set(explain_posts[0]) == {"symbol", "at"}
            await page.get_by_role("button", name="+1 bougie", exact=True).click()
            await expect(page.get_by_text("Commentaire DeepSeek", exact=True)).to_have_count(0)

            await page.get_by_role("combobox", name="Paire", exact=True).select_option("gbpusd-pro")
            await expect(page.get_by_role("button", name="Expliquer avec DeepSeek")).to_have_count(0)
            await expect(page.get_by_role("button", name="+1 bougie", exact=True)).to_have_count(0)
            await page.get_by_role("button", name="Charger le replay").click()
            await expect(page.get_by_role("img", name="Bougies déjà disponibles : GBPUSD.pro, M5")).to_be_visible()

            await start.fill("2026-12-05T14:00")
            await page.get_by_role("button", name="Charger le replay").click()
            await expect(page.get_by_text("Aucune bougie disponible à cet instant", exact=False)).to_be_visible()
            await expect(page.get_by_role("button", name="Expliquer avec DeepSeek")).to_be_disabled()
            assert len(explain_posts) == 1 and not browser_errors, (explain_posts, browser_errors)
            await page.get_by_role("button", name="Observations", exact=True).click()
            await expect(page.get_by_label("Campaign")).to_be_visible()

            # Exercise the new form without sending a campaign or a paid call.
            research_posts = []
            campaign = page.get_by_label("Campaign")
            options = await campaign.locator("option").all_text_contents()
            assert any("637708ef" in label for label in options)
            run_id = "f"*32
            rule = {"sources":["eurusd-pro"],"target":"gbpusd-pro","minutes":5,"lag_bars":1,
                    "horizon_bars":3,"conditions":[]}
            hyp = {"signature":"test","origin":"model-proposal","controls":[],"rule":rule,
                   "discovery_coverage":{"nonoverlapping_n":17,"min_scored":200}}
            run = {"id":run_id,"status":"RUNNING","stage":"EXPERIMENT","protocol":{
                "start":current-300,"stop":current+5,"minutes":5,"budget":12},"summary":None}
            experiments = []
            await page.route(f"**/research/runs/{run_id}", lambda route: route.fulfill(json={
                "run":run,"hypotheses":[hyp],"experiments":experiments,"audit":[]}))

            async def simulate_launch(route):
                if route.request.method == "POST":
                    research_posts.append(route.request.post_data_json)
                    await route.fulfill(status=202, json={"id":run_id})
                else:
                    response = await route.fetch()
                    payload = await response.json()
                    await route.fulfill(response=response,json={"items":[run,*payload["items"]]})

            await page.route("**/research/runs", simulate_launch)
            await expect(page.get_by_text("Archive disponible :", exact=False)).to_be_visible()
            await page.get_by_label("Jours d’archive").fill("")
            await page.get_by_role("button", name="Analyser toute l’archive").click()
            await expect(campaign).to_have_value(run_id)
            assert len(research_posts) == 1
            assert {k:v for k,v in research_posts[0].items() if k != "request_key"} == {"scope":"archive","budget":12}
            await expect(page.get_by_role("cell", name="PENDING", exact=True)).to_be_visible()
            preflight = page.get_by_text("Couverture indicative : 17 cas sans chevauchement sur la première moitié", exact=False)
            await expect(preflight).to_be_visible(timeout=2500)
            await expect(page.get_by_text("Historique plus long recommandé ; le test continue.", exact=False)).to_be_visible()
            run.update(status="COMPLETED", stage="LEARN")
            experiments.append({**hyp,"decision":"REJECTED",
                                "evidence":{"n":42,"challenge":["INSUFFICIENT_OBSERVATIONS"]}})
            await expect(page.get_by_role("cell", name="Pas assez de données pour juger").first).to_be_visible(timeout=12000)
            await expect(page.get_by_role("cell", name="42", exact=True)).to_be_visible()
            await expect(preflight).to_be_visible()
            await page.get_by_role("combobox",name="Decision",exact=True).select_option("INSUFFICIENT_DATA")
            await expect(page.get_by_role("cell", name="Pas assez de données pour juger").first).to_be_visible()

            release_bounds = asyncio.Event()

            async def delayed_bounds(route):
                await release_bounds.wait()
                await route.continue_()

            await page.route("**/api/cross-asset/v1/replay", delayed_bounds)
            await page.get_by_role("button", name="Replay XASSET").click()
            try:
                await page.get_by_label("Date de départ (UTC)").fill("2026-12-10T09:00")
            finally:
                release_bounds.set()
            await expect(page.get_by_role("button", name="Charger le replay")).to_be_enabled()
            await expect(page.get_by_label("Date de départ (UTC)")).to_have_value("2026-12-10T09:00")
        finally:
            await browser.close()
    print(f"Replay archive: dates, causal candles, stepping/auto-play, missing data, explicit {'real' if paid else 'fixture'} DeepSeek, preserved observations")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paid", action="store_true", help="Make one real DeepSeek request if not already cached")
    asyncio.run(check(paid=parser.parse_args().paid))
