# MT5 Activity Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans; verify each layer test-first.

**Goal:** Replace the unavailable old tape with actionable, accurately labeled MT5 quote observations.
**Architecture:** Retain native bar spread in memory; a pure display adapter reads cached M1 bars and adds `activity` to the existing monitor payload. Render it in the old panel slot.
**Tech Stack:** Python/aiohttp, Next.js, pytest, Node, Chromium Playwright.
**Spec:** `docs/superpowers/specs/2026-11-26-mt5-activity-design.md`

## Global Constraints

- No new subscriptions or broker requests, no changes to Jev or trading.
- Closed MT5 M1 bars only, recent UTC closes, up to 80 events.
- Keep the existing demo account and its Auto-trade state through deployment.

## Review Focus

- Reject a jump across a missing candle, a future bar and a foreign feed.
- Ignore zero/invalid spread and zero/incomplete tick baselines; no extra RPCs.
- Different event kinds carry explicit units, not USD or order directions.
- Quiet/unavailable data has a clear UI state and never shows a fake event.
- Preserve account, symbols, open protections and Auto-trade on rollout.

### Task 1: Derive MT5 display observations

- [x] Add failing `/api/monitor` fixture tests and extend the MT5 feed regression. Both reproduced the missing bar spread before implementation.
- [x] Add `Bar.spread_points`, preserve it through `Mt5Feed._bars`, implement `mt5_quote_activity(store: MarketStore, now: float) -> dict` in `ctb/market/mt5_activity.py`, and expose `activity` (`source`, `window_min`, `available`, `events`). Keep `tape` explicitly empty for MT5.
- [x] Run targeted tests and the full Python suite: 240 passed.

### Task 2: Render and verify

- [x] Add failing monitor render tests with signed moves, spreads, ticks and quiet state. The old layout still rendered the legacy BLOCK row before the change.
- [x] Replace the tape layout with **MT5 Activity**, keep the expand/collapse control.
- [x] Node (16 passed), static/TypeScript build, and Chromium checks passed. Verified all three event types on live demo, mobile expansion and collapse, no JS errors or browser mutations.
- [x] Demo rollout: same 21 symbols, Auto-trade ON, GB100.pro stop and target unchanged. Live sample: 59 price moves, 11 spread widenings, 10 tick spikes (80-row cap). Evidence in ignored `data/e2e-20261126/activity-rollout-after.json` and `activity-browser.json`. Commit only this scope locally.
