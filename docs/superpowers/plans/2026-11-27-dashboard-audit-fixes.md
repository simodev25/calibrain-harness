# Dashboard Audit Fixes Implementation Plan

> **For agentic workers:** Independent bounded tasks may run in parallel. Use TDD for every behavior change.

**Goal:** Correct all six confirmed audit findings without weakening trading guards.
**Architecture:** Keep native broker boundaries and source-scoped backend adapters; update their existing UI consumers.
**Tech Stack:** Python/aiohttp/SQLite, MetaTrader5 MCP, Next.js/React, pytest, Node, Playwright.
**Spec:** `docs/superpowers/specs/2026-11-27-dashboard-audit-fixes-design.md`

## Global Constraints
- Same demo account, Auto-trade setting, watchlist and native protection.
- No fabricated volumes, execution measurements or legacy source relabeling.
- Local changes only; no merge or push.

## Review Focus
- Manual analysis never trades, even with Auto-trade ON and probes.
- Missing timeline/invalid denominators cannot crash the entire comparison.
- Export and evaluation scopes match for all filters and historical runs.
- Entry uncertainty still halts; only confirmed broker data populates metrics.
- Socket nulls and stale selection cannot erase or mix broker returns.

### Task 1: Execution telemetry
- [x] Add failing executor tests for long/short signed slippage, confirmed latency,
  requested volume, multi-deal exits and missing legacy measurements.
- [x] Correct only `ctb/broker/mt5_executor.py`, its tests and optional metrics
  guards needed for measured values. Do not weaken entry/close reconciliation.
- [x] Run executor and full backend regressions: 40 executor cases; 295 Python tests overall.

### Task 2: Evaluation export
- [x] Add failing filter regressions in a dedicated test module: 29 API/validation/report cases.
- [x] Share validated filtering between metrics/report in `ctb/server.py`, add
  scoped validation inputs and report scope description.
- [x] Share frontend filter query construction in `Views.tsx`; keep historical
  attribution. Validate filtered download through a read-only browser.

### Task 3: Manual controls and broker UI data
- [x] Add failing manual analysis regression, broker 24h/socket tests and
  comparison robustness tests.
- [x] Make manual `/api/decide` non-executing, preserve autonomous flow.
- [x] Fix monitor 24h and relative performance data; replace legacy Stats and
  funding placeholders; rename local opening intents and stop tooltip.
- [x] Run all tests/build, review integrated diff and fix confirmed findings.
  Final integrated run: 299 Python, 25 frontend, 1 desktop; production build
  and whitespace checks passed. Review identified stale cached quote status,
  unknown legacy exit counts displayed as zero, and historical latency copy.
  All were reproduced and corrected in a regression-tested pass; no deferred findings.

### Task 4: Demo verification
- [x] Snapshot account/settings/protected positions, deploy the existing demo
  backend and restore Auto-trade without halt overrides.
- [x] Rerun comprehensive read-only browser/API audit; verify full export scope
  and controls, record limitations and commit scoped files locally.

## Rollout evidence

- Verified OANDA TMS demo, preserved current **22** symbols, model/timeframe,
  commission, all settings and Auto-trade ON.
- Existing GBPJPY.pro, US30.pro and JP225.pro positions retained their native SL/TP.
- `scripts/dashboard_audit.py` passed against the final backend: 110 chart
  requests, all six screens at 1600/390 px, four read-only dialogs, five chart
  timeframes, performance expansion at four widths, Market map and order-book
  identity, and a **real** filtered report download. No JS/HTTP errors, browser
  mutation requests or settings changes.
- Detailed output is ignored locally under `data/audit-fixes-20261127/`.
- Manual analysis→no order and automatic decision→protected entry/close/P&L
  were exercised with isolated model/SDK boundaries, not by opening live orders.
- Broker pending orders remain explicitly unmonitored/untouched. Unrecorded
  historical request volume/latency remain unknown; no fabricated backfill.
