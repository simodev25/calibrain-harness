"""Live read-only browser/API E2E. Never enables trading, changes settings, or submits orders.

Requires `pip install -r requirements-e2e.txt` and `python -m playwright install chromium`.
An existing Chrome can be selected with --chrome /absolute/path/to/Chrome.
Run: .venv/bin/python scripts/e2e_browser.py
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
import urllib.request
from urllib.parse import parse_qs, unquote, urlsplit


def check_perf_panel(page, expected_series: int) -> None:
    """Exercise the actual hit target: a button can exist yet be clipped by the legend."""
    from playwright.sync_api import expect

    panel = page.locator(".pnl.a-perf")
    title = panel.get_by_text("Relative performance, 24h", exact=True)
    button = panel.get_by_role("button", name="Expand or collapse this panel", exact=True)
    chart = panel.locator(".chart-host")
    legend_items = panel.locator(".legend > span")
    viewport = page.viewport_size
    assert viewport is not None
    try:
        expect(legend_items).to_have_count(expected_series)
        for width in (1600, 1440, 1024, 390):
            page.set_viewport_size({**viewport, "width": width})
            panel.scroll_into_view_if_needed()
            assert button.evaluate("""button => {
                const box = button.getBoundingClientRect();
                return button.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
            }"""), f"Performance expand button is clipped at {width}px"
            assert title.evaluate("title => title.clientWidth > 0 && title.scrollWidth <= title.clientWidth"), \
                f"Performance panel title is clipped at {width}px"
            assert panel.evaluate("""panel => {
                const bounds = panel.getBoundingClientRect();
                const header = panel.querySelector('.ph').getBoundingClientRect();
                return [...panel.querySelectorAll('.legend > span')].every(item => {
                    const box = item.getBoundingClientRect();
                    return box.top >= header.bottom && box.left >= bounds.left && box.right <= bounds.right;
                });
            }"""), f"Performance legend does not fit below the header at {width}px"
            normal_height = chart.bounding_box()["height"]
            assert normal_height > 0
            button.click()
            expect(panel).to_have_class("pnl a-perf expanded")
            assert chart.bounding_box()["height"] > normal_height
            button.click()
            expect(panel).to_have_class("pnl a-perf")
            button.click()
            page.keyboard.press("Escape")
            expect(panel).to_have_class("pnl a-perf")
    finally:
        page.set_viewport_size(viewport)


def check_market_map(page, symbols: list[str]) -> None:
    from playwright.sync_api import expect

    panel = page.locator(".pnl.a-map")
    legend = panel.locator(".map-symbol")
    assert symbols, "The Market map check needs a nonempty watchlist"
    expect(legend).to_have_text(symbols)
    viewport = page.viewport_size
    assert viewport is not None
    try:
        for width in (1600, 390):
            page.set_viewport_size({**viewport, "width": width})
            sizes = panel.locator(".map-tile").evaluate_all("tiles => tiles.map(t => [t.offsetWidth, t.offsetHeight])")
            assert min(x for x, _ in sizes) > 0 and max(x for x, _ in sizes)-min(x for x, _ in sizes) <= 1
            assert len({y for _, y in sizes}) == 1
        target = panel.locator('.map-tile[aria-pressed="false"]').last
        if target.count():
            name = target.locator(".map-symbol").inner_text()
            panel.get_by_role("button", name="Expand or collapse this panel", exact=True).click()
            expect(panel).to_have_class("pnl a-map expanded")
            target.focus()
            with page.expect_response(lambda r: unquote(urlsplit(r.url).path) == f"/api/market/{name}" and r.status == 200):
                page.keyboard.press("Enter")
            expect(panel).to_have_class("pnl a-map")
            expect(page.locator(".a-chart .chart-head")).to_contain_text(name)
            expect(panel.locator('.map-tile[aria-pressed="true"] .map-symbol')).to_have_text(name)
    finally:
        page.set_viewport_size(viewport)


def check_order_book(page, symbol: str, *, available: bool) -> None:
    from playwright.sync_api import expect

    panel = page.locator(".pnl.a-book")
    expect(panel.get_by_text("Order book", exact=True)).to_be_visible()
    expect(panel.locator(".book-source")).to_contain_text(symbol)
    if available:
        expect(panel.locator(".book-source")).to_contain_text("MT5 broker depth")
        expect(panel.get_by_role("columnheader", name="Broker size")).to_be_visible()
        assert panel.locator("tbody tr.bid").count() and panel.locator("tbody tr.ask").count()
    else:
        expect(panel.locator(".book-source")).to_contain_text("Quotes only")
        expect(panel.locator(".kv .k")).to_have_text(["Bid", "Ask", "Spread"])
        expect(panel.locator("tbody tr")).to_have_count(0)


def run(base: str, output: Path, chrome: str | None) -> dict:
    from playwright.sync_api import sync_playwright, expect
    expect.set_options(timeout=30000)

    output.mkdir(parents=True, exist_ok=True)
    def get(path):
        with urllib.request.urlopen(base+path, timeout=30) as response:
            return json.load(response)

    before = get("/api/overview")
    assert before["settings"]["trading_enabled"] is False, "Live E2E requires Auto-trade OFF"
    assert before["mt5"]["mode"] == "demo", "Expected verified demo account"
    identity = before["settings"]["market_id"]
    settings = before["settings"]
    report = {"base_url": base, "market_id": identity, "checks": [], "console_errors": [],
              "failed_requests": [], "http_errors": [], "websocket_kinds": [], "mutations": []}
    blocked = report["mutations"]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome or None, headless=True)
        context = browser.new_context(viewport={"width": 1600, "height": 1000})
        page = context.new_page()
        page.set_default_timeout(30000)
        page.on("pageerror", lambda error: report["console_errors"].append(str(error)))
        page.on("requestfailed", lambda request: report["failed_requests"].append(
            {"url": request.url, "failure": request.failure}))
        page.on("response", lambda response: report["http_errors"].append(
            {"url": response.url, "status": response.status}) if response.status >= 400 else None)
        def websocket(ws):
            def frame(payload):
                try:
                    kind = json.loads(payload).get("kind")
                    if kind and kind not in report["websocket_kinds"]:
                        report["websocket_kinds"].append(kind)
                except (ValueError, TypeError):
                    pass
            ws.on("framereceived", frame)
        page.on("websocket", websocket)
        def readonly_route(route):
            request = route.request
            if request.method not in ("GET", "HEAD", "OPTIONS"):
                blocked.append({"method": request.method, "url": request.url})
                route.abort()
            else:
                route.continue_()
        context.route("**/*", readonly_route)
        response = page.goto(base, wait_until="domcontentloaded", timeout=60000)
        assert response and response.status == 200
        expect(page.get_by_role("switch", name="Auto-trade", exact=True)).to_have_attribute("aria-checked", "false")
        expect(page.get_by_role("button", name="Edit list", exact=True)).to_be_visible(timeout=30000)
        expect(page.locator("canvas").first).to_be_visible()
        report["checks"].append("monitor_and_chart")
        check_perf_panel(page, min(5, len(settings["symbols"])))
        report["checks"].append("performance_panel_expand_and_collapse")
        check_market_map(page, settings["symbols"])
        report["checks"].append("mt5_market_map_tiles_and_chart_navigation")

        for tab, title, endpoint in (
            ("Evaluate", "Model evaluation", "/api/metrics"),
            ("Validation", "Validation, independent windows", "/api/validation"),
            ("Trades", None, "/api/trades"),
            ("News", "Headlines", None),
            ("Log", None, "/api/events"),
        ):
            if endpoint:
                try:
                    with page.expect_response(lambda r, endpoint=endpoint: endpoint in r.url and r.status == 200, timeout=30000):
                        page.get_by_role("button", name=tab, exact=True).click()
                except Exception:
                    (output/"browser-failure.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                    raise
            else:
                page.get_by_role("button", name=tab, exact=True).click()
            if title:
                expect(page.get_by_text(title, exact=True).first).to_be_visible()
            report["checks"].append("view_"+tab.lower())

        page.get_by_role("button", name="API keys", exact=True).click()
        dialog = page.locator("dialog[open]")
        expect(dialog.get_by_text("MT5 Demo · MCP", exact=True)).to_be_visible()
        expect(dialog.get_by_text("connected", exact=True)).to_be_visible()
        assert "Bybit" not in dialog.inner_text()
        dialog.get_by_role("button", name="Close", exact=True).click()
        report["checks"].append("connection_dialog")

        page.get_by_role("button", name="Settings", exact=True).click()
        dialog = page.locator("dialog[open]")
        commission = dialog.locator("tr").filter(has_text="MT5 round-trip commission bp").get_by_role("spinbutton")
        expect(commission).to_have_value(str(int(settings["mt5_commission_bp"] or 0)))
        assert "Order venue" not in dialog.inner_text()
        dialog.get_by_role("button", name="Close", exact=True).first.click()
        report["checks"].append("settings_readback")

        page.get_by_role("button", name="Monitor", exact=True).click()
        page.get_by_role("button", name="Edit list", exact=True).click()
        dialog = page.locator("dialog[open]")
        expect(dialog.get_by_text("MT5 broker symbols", exact=True)).to_be_visible()
        symbol = settings["symbols"][0]
        dialog.get_by_placeholder("filter or type a symbol").fill(symbol)
        expect(dialog.get_by_text(symbol, exact=True).first).to_be_visible(timeout=30000)
        dialog.get_by_role("button", name="Close", exact=True).first.click()
        report["checks"].append("exact_symbol_catalogue")

        if len(settings["symbols"]) > 1:
            symbol = settings["symbols"][1]
            with page.expect_response(lambda r: "/api/market/" in r.url and symbol in r.url and r.status == 200, timeout=30000):
                command = page.get_by_role("textbox", name="Symbol or command", exact=True)
                command.fill(symbol)
                command.press("Enter")
            report["checks"].append("symbol_switch")
        group = page.get_by_role("group", name="Chart timeframe", exact=True)
        for tf, label in (("1", "1m"), ("5", "5m"), ("15", "15m"), ("60", "1h"), ("240", "4h")):
            button = group.get_by_role("button", name=label, exact=True)
            if button.get_attribute("aria-pressed") != "true":
                with page.expect_response(lambda r, tf=tf: "/api/market/" in r.url and
                                          parse_qs(urlsplit(r.url).query).get("tf") == [tf] and r.status == 200, timeout=30000):
                    button.click()
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(page.locator("canvas").first).to_be_visible()
            report["checks"].append("chart_timeframe_"+tf)
        page.screenshot(path=str(output/"monitor.png"), full_page=True)
        assert "market" in report["websocket_kinds"], "No market frame observed over real WebSocket"
        assert not blocked, f"Unexpected browser mutation requests: {blocked}"
        assert not report["console_errors"], report["console_errors"]
        assert not report["http_errors"], report["http_errors"]
        assert not report["failed_requests"], report["failed_requests"]
        browser.close()

    after = get("/api/overview")
    assert after["settings"] == settings, "Live settings changed during read-only E2E"
    assert after["settings"]["market_id"] == identity
    assert not after["settings"]["trading_enabled"]
    report["checks"].extend(["real_websocket_market_frames", "no_javascript_or_http_errors", "settings_unchanged_auto_trade_off"])
    report["finished_at"] = time.time()
    (output/"browser.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8800")
    parser.add_argument("--output", type=Path, default=Path("data/e2e-20261126"))
    parser.add_argument("--chrome", help="Optional existing Chrome executable; default is Playwright's pinned Chromium")
    args = parser.parse_args()
    try:
        result = run(args.base, args.output, args.chrome)
        print(json.dumps(result, indent=2))
    except Exception as exc:
        print(f"E2E FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
