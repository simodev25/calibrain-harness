# MT5 Order Book Implementation Plan

> **For agentic workers:** Execute locally with bridge/API/UI regression tests first.

**Goal:** Restore the panel with actual broker depth and a clearly labelled quote-only fallback.
**Architecture:** A validated native depth tool with one owned subscription is called by an isolated read-only app service. The panel polls only its selected symbol and does not write state used by Jev or execution.
**Tech Stack:** Python/MetaTrader5, aiohttp, MCP stdio, Next.js and Playwright.
**Spec:** `docs/superpowers/specs/2026-11-26-mt5-order-book-design.md`

## Global Constraints

- No synthesized size, currency notional or volume conversion.
- Separate MCP queue, verified demo identity, watchlist-only API.
- Preserve all trading/model behavior and Auto-trade on rollout.

## Review Focus

- Confirm MT5 BUY/SELL side, decimal size, price order, subscription cleanup.
- No data from stale browser selection, a different symbol or broker account.
- Failed/slow/absent depth degrades to quote-only, not to stale levels.
- No order/model request initiated by the UI display path.

### Task 1: Native and server boundaries

- [x] Reproduce missing native and HTTP depth in `tests/test_mt5_bridge.py` and `tests/test_mt5_api.py` (five failing cases before implementation).
- [x] Implement `Mt5Bridge.market_depth(symbol)` and `release_depth()`. Add tool registration, a `Mt5Depth` optional display client in `ctb/market/mt5_depth.py`, and `GET /api/order-book/{symbol}`.
- [x] Confirm the normal market API's legacy book/model values stay unchanged and all 239 backend tests pass.

### Task 2: Monitor and rollout

- [x] Reproduce missing ladder/fallback with `web-next/tests/openrouter-ui.cjs`.
- [x] Wire an account/symbol-scoped loader and the broker-size ladder with named quote/spread fallback.
- [x] Native read-only snapshots: EURUSD.pro, GOLD.pro, BTCUSD. 15 UI tests, TypeScript/static build and Chromium checks passed. Verified symbol switching, phone-sized layout, and missing-depth fallback with a browser fixture. No mutation requests or JS errors in the browser test.
- [x] Restarted only the verified demo backend, restored Auto-trade ON, same 21 symbols and unmodified GB100.pro native SL/TP position. The primary market/model path still reports no central depth. Evidence: ignored `data/e2e-20261126/order-book-live-api.json` and `order-book-browser.json`. Commit locally.
