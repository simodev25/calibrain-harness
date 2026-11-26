# MT5 Market Map Implementation Plan

> **For agentic workers:** Execute directly on the existing feature branch with failing tests first.

**Goal:** Restore a usable market map from the actual MT5 watchlist and price history.
**Architecture:** A backend adapter reads cached M5 closing timestamps and populates the existing `universe` arrays; the monitor renders those rows in a responsive button grid.
**Tech Stack:** Python/aiohttp, Next.js/CSS, pytest, Node tests and Playwright.
**Spec:** `docs/superpowers/specs/2026-11-26-mt5-market-map-design.md`

## Global Constraints

- Equal-size tiles; no turnover estimate or trading behavior change.
- Exact 24-hour UTC interval; at most 10 minutes of lag for the latest closed bar.
- Preserve the watchlist and Auto-trade on verified demo deployment.

## Review Focus

- Reject unclosed/future bars, old latest closes and missing exact anchors.
- Keep positive, negative, zero and unavailable returns distinguishable.
- Respect exact broker symbols and configured watchlist ordering.
- Keyboard/click navigation must select a chart without mutation requests.
- All tiles remain accessible when the panel is narrow or enlarged.

### Task 1: Broker data and monitor delivery

- [x] Run the failing `/api/monitor` and `/api/market-map` test with deterministic M5 inputs in `tests/test_mt5_api.py`: the old response returned the retired turnover universe.
- [x] Implement `mt5_market_map(store: MarketStore, now: float) -> list[dict]` in `ctb/market/mt5.py` and wire it into both endpoints in `ctb/server.py`. Each row contains `symbol`, `pct24h`, `as_of` (UTC epoch seconds).
- [x] Rerun the Python suite, including the API regression: 234 passed.

### Task 2: Equal-size tile UI and verification

- [x] Run the failing monitor rendering test in `web-next/tests/openrouter-ui.cjs` for all signed/neutral cases: zero tiles instead of five before the fix.
- [x] Replace the legacy map in `web-next/components/Monitor.tsx` and scope the responsive grid styles in `web-next/app/globals.css`.
- [x] `npm test` (13 passed), `npm run build` and read-only Playwright passed. Mobile/desktop tile dimensions, expand/collapse, click and Enter navigation verified, without browser mutations or JavaScript errors.
- [x] Commit scoped files locally and verify the demo rollout preserves its configuration. Verified same demo account, 21 watchlist symbols with returns, unchanged Jev/timeframe and commission, Auto-trade restored ON.
