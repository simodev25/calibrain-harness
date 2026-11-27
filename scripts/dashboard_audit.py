"""Read-only live demo regression pass. Leaves Auto-trade and broker positions untouched.

Run: .venv/bin/python scripts/dashboard_audit.py --output data/dashboard-audit
Requires requirements-e2e.txt and installed Playwright Chromium.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote, urlencode
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.e2e_browser import check_market_map, check_perf_panel


def run(base: str, output: Path) -> dict:
    from playwright.sync_api import sync_playwright, expect

    output.mkdir(parents=True, exist_ok=True)
    def get(path):
        with urllib.request.urlopen(base + path, timeout=25) as response:
            return json.load(response)

    before, health = get("/api/overview"), get("/api/health")
    assert before["mt5"]["mode"] == "demo" and before["mt5"]["connected"]
    settings = before["settings"]
    symbols = settings["symbols"]
    monitor = get("/api/monitor")
    moves = {r["symbol"]: r["pct24h"] for r in monitor["universe"]}
    assert all(r["pct24h"] == moves[r["symbol"]] for r in monitor["rows"])
    paths = [f"/api/market/{quote(s, safe='')}?tf={tf}" for s in symbols for tf in ("1", "5", "15", "60", "240")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        markets = list(pool.map(get, paths))
    for m in markets:
        assert m["source"] == "mt5" and m["volume_unit"] == "ticks"
        stamps = [b["time"] for b in m["bars"]]
        assert stamps and stamps == sorted(set(stamps))
    for path in ("/api/metrics", "/api/validation", "/api/runs", "/api/news", "/api/trades", "/api/events", "/api/perf"):
        get(path)

    report = {"checks": ["all chart APIs and shared 24h returns"], "charts": len(markets),
              "symbols": len(symbols), "page_errors": [], "http_errors": [], "mutation_requests": []}
    expect.set_options(timeout=25000)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1600, "height": 1000}, accept_downloads=True)
        def readonly(route):
            if route.request.method not in ("GET", "HEAD", "OPTIONS"):
                report["mutation_requests"].append(route.request.method)
                route.abort()
            else:
                route.continue_()
        context.route("**/*", readonly)
        page = context.new_page()
        page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        page.on("response", lambda r: report["http_errors"].append([r.status, r.url])
                if r.status >= 400 else None)
        page.goto(base, wait_until="domcontentloaded", timeout=35000)
        expect(page.get_by_role("switch", name="Auto-trade", exact=True)).to_have_attribute(
            "aria-checked", str(settings["trading_enabled"]).lower())
        expect(page.locator(".a-chart canvas").first).to_be_visible()
        expect(page.locator(".a-mon tbody tr").first.locator("td").nth(2)).not_to_have_text("—")
        expect(page.locator(".a-stats")).to_contain_text("Broker quote")
        expect(page.locator(".a-stats")).not_to_contain_text("collecting…")
        assert page.locator(".a-stats .kv .v").evaluate_all(
            "els=>els.every(e=>e.scrollWidth<=e.clientWidth+1)"), "Broker Stats values are clipped"
        expect(page.locator("footer")).not_to_contain_text("funding in")
        expect(page.get_by_role("button", name="Stop all", exact=True)).to_have_attribute(
            "data-tip", "Stop Auto-trade and close tracked bot positions only. Manual positions and broker pending orders are not changed.")
        expect(page.get_by_role("button", name="Analyze now", exact=True)).to_have_attribute(
            "data-tip", "Analysis only, no order. May include mirror analysis and sampled probes; subject to freshness and model budget.")
        report["checks"].append("manual analysis/stop copy, 24h column, broker Stats and footer")
        for label in ("1m", "5m", "15m", "1h", "4h"):
            btn = page.locator(".a-chart").get_by_role("group", name="Chart timeframe").get_by_role("button", name=label, exact=True)
            btn.click()
            expect(btn).to_have_attribute("aria-pressed", "true")
        report["checks"].append("five chart timeframes")
        check_perf_panel(page, min(5, len(symbols)))
        check_market_map(page, symbols)
        report["checks"].extend(["relative performance four widths", "equal-size map and symbol navigation"])
        # Markets can close: require a truthful fallback rather than forcing an order/depth subscription.
        selected = page.locator(".a-map .map-tile[aria-pressed=true] .map-symbol").inner_text()
        expect(page.locator(".a-book .book-source")).to_contain_text(selected)
        expect(page.locator(".a-book .book-source")).to_contain_text(
            re.compile("MT5 broker depth|Quotes only"))
        report["checks"].append("symbol-scoped broker depth or quote fallback")
        expect(page.locator(".a-tape")).to_contain_text("MT5 Activity")
        expect(page.locator(".a-tape")).to_contain_text("quote updates, not trades")

        for name, text in (("API keys", "MT5 Demo"), ("Settings", "MT5 round-trip commission"),
                           ("Strategy", "Bracket"), ("Edit list", "MT5 broker symbols")):
            page.get_by_role("button", name=name, exact=True).click()
            dialog = page.locator("dialog[open]")
            expect(dialog).to_contain_text(text)
            dialog.get_by_role("button", name="Close", exact=True).first.click()
        report["checks"].append("four settings dialogs read-only")
        command = page.get_by_role("textbox", name="Symbol or command", exact=True)
        command.fill(symbols[0])
        command.press("Enter")
        expect(page.locator(".a-chart .chart-head")).to_contain_text(symbols[0])
        page.locator(".a-stats").get_by_role("button", name="Model input", exact=False).click()
        expect(page.locator("dialog[open]")).to_contain_text("MT5 broker")
        page.keyboard.press("Escape")
        report["checks"].append("exact model input preview")

        nav = page.get_by_role("navigation", name="Screens")
        for width in (1600, 390):
            page.set_viewport_size({"width": width, "height": 1000})
            for tab, text in (("Monitor", "Markets"), ("Evaluate", "Model evaluation"), ("Validation", "independent windows"),
                              ("Trades", "Run"), ("News", "Headlines"), ("Log", "System events")):
                nav.get_by_role("button", name=tab, exact=True).click()
                expect(page.locator("main.view.on:visible")).to_contain_text(text)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{tab} overflows at {width}px"
            report["checks"].append(f"six screens at {width}px")

        page.set_viewport_size({"width": 1600, "height": 1000})
        nav.get_by_role("button", name="Evaluate", exact=True).click()
        toolbar = page.locator("main.view.on:visible .toolbar")
        select = toolbar.locator("select")
        select.nth(0).select_option(value=symbols[0])
        select.nth(1).select_option(value="15")
        select.nth(4).select_option(value="perp-v2")
        select.nth(5).select_option(value="4")
        with page.expect_download() as download:
            toolbar.get_by_role("button", name="Export report", exact=True).click()
        target = output / "filtered-evaluation.md"
        download.value.save_as(str(target))
        md = target.read_text()
        raw = json.loads(md.split("## Raw metrics\n\n```json\n", 1)[1].split("\n```", 1)[0])
        assert "## Evaluation scope" in md
        assert all(raw["filters"][k] == v for k, v in
                   {"symbol": symbols[0], "tf": "15", "qset": "perp-v2", "hours": 4.0,
                    "market_id": settings["market_id"], "model_id": settings["model_id"]}.items())
        query = urlencode({"symbol": symbols[0], "tf": "15", "qset": "perp-v2", "hours": "4"})
        metrics = get("/api/metrics?" + query)
        assert raw["generated_from"] == metrics["generated_from"]
        assert raw["validation"]["filters"] == raw["filters"]
        report["checks"].append("real filtered report download matches metrics and validation scope")
        page.screenshot(path=str(output / "evaluation.png"), full_page=True)
        nav.get_by_role("button", name="Monitor", exact=True).click()
        page.screenshot(path=str(output / "monitor.png"), full_page=True)
        browser.close()
    after = get("/api/overview")
    report["settings_unchanged"] = settings == after["settings"]
    report["auto_trade"] = after["settings"]["trading_enabled"]
    report["same_backend"] = get("/api/health") == health
    assert report["settings_unchanged"] and report["same_backend"]
    assert not report["page_errors"] and not report["http_errors"] and not report["mutation_requests"], report
    (output / "audit.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8800")
    parser.add_argument("--output", type=Path, default=Path("data/dashboard-audit"))
    args = parser.parse_args()
    print(json.dumps(run(args.base.rstrip("/"), args.output), indent=2))
