# Relative Performance Layout Implementation Plan

> **For agentic workers:** Execute locally with browser-first regression testing.

**Goal:** Make the expansion control reachable without losing the symbol legend.
**Architecture:** Keep the shared header, move the existing legend, and scope its wrapping styles to `.a-perf`.
**Tech Stack:** Next.js static export, CSS flexbox, Playwright Chromium.
**Spec:** `docs/superpowers/specs/2026-11-26-relative-performance-layout-design.md`

## Global Constraints

- Keep all displayed series, the chart, and the existing click/Escape behavior.
- No data, API, trading settings or backend process changes.

## Review Focus

- Use hit testing, not DOM presence alone, to catch clipped controls.
- At narrow widths every legend item remains inside the panel.
- Both button and Escape collapse the enlarged panel; the chart grows on expand.

### Task 1: Fix layout and verify the browser

- [x] Add `check_perf_panel(page, expected_series)` in `scripts/e2e_browser.py` with checks at 1600, 1440, 1024 and 390 px. Replayed read-only: failed on the clipped button at 1600 px before the fix.
- [x] Move `PerfLegend` below `Ph` in `Monitor.tsx`, add scoped wrap styles in `globals.css`, and remove legacy nonbreaking horizontal spacing from `Charts.tsx`.
- [x] `npm test` (12 passed), `npm run build`, and the browser check all passed. All four widths preserve five series, expand the chart and collapse by click or Escape. Backend PID and Auto-trade unchanged; no browser mutation requests or JavaScript errors.
