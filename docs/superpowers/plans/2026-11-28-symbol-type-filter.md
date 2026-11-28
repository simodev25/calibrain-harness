# Symbol Type Filter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for native implementation and one final focused review.

**Goal:** Browse the MT5 symbol popup by type while preserving the full selection draft.
**Architecture:** A pure TypeScript classification/filter helper feeds the existing client component; no backend change.
**Tech Stack:** Existing Next 16.4.6 / React 19, TypeScript, node:test, Playwright.
**Spec:** `docs/superpowers/specs/2026-11-28-symbol-type-filter-design.md`

## Global Constraints

- Exact broker names, existing maximum 30, budget/availability/Apply safeguards unchanged.
- Filters affect display only; no POST or extra catalogue fetch on filter changes.
- Apply includes hidden selections; Cancel never persists drafts.
- English labels consistent with existing UI; no dependencies or backend restart.
- Preserve connected demo settings/Auto-trade/positions, keep commits local.
- Next client-component guide in installed `node_modules/next/dist/docs/` read before coding.

## Review Focus

- Nested `PRO` folders distinguish FX/indices/metals/energy/commodities, not one generic group.
- An unknown/missing path remains visible under All/Other, not incorrectly guessed.
- Search/category changes preserve hidden draft selections and submission payload.
- Selected and Reset reflect the current draft without mutating the saved catalogue.
- Empty/loading/error states and wrapping keyboard-accessible controls remain usable.

### Task 1: Classified popup filtering

**Files:** create `web-next/lib/symbol-filter.ts`, `web-next/tests/symbol-filter.cjs`;
modify `web-next/components/Modals.tsx`; adjust `web-next/app/globals.css` only if existing wrapping is insufficient.

**Interfaces:**
- `brokerSymbolCategory(candidate: {path?: string; asset_type?: string}): AssetCategory`.
- `filterBrokerSymbols<T extends {symbol: string; path?: string; asset_type?: string}>(candidates: readonly T[], category: SymbolFilter, query: string, selected: readonly string[]): T[]`.
- `AssetCategory`: forex/crypto/indices/metals/energy/commodities/stocks/etfs/other.
- `SymbolFilter`: AssetCategory plus all/selected.
- `SYMBOL_FILTER_OPTIONS`: stable dropdown `{value,label}[]` for the approved categories.

- [x] Write table-driven failing tests for every verified broker folder, nested major/non-major PRO groups, case/slash normalization and unknown paths. Assert search intersects each filter, Selected reads the draft, and input arrays remain unchanged.
- [x] Run `node --test tests/symbol-filter.cjs` from `web-next`; expect missing helper/behavior failures.
- [x] Implement the pure helper. Add `category` state and labelled dropdown in UniverseModal; derive rows with the helper. Keep `sel`, toggle and Apply payload independent of visible rows. Add an empty-result message.
- [x] Run `npm test`, `npx tsc --noEmit`, `.venv/bin/python -m pytest -q tests` and desktop `npm test`; require all pass. Review diff and commit scoped code/tests/design/plan locally.

### Task 2: Browser proof and frontend deployment

**Files:** verification record `docs/superpowers/2026-11-28-symbol-type-filter-verification.md`; evidence under ignored `data/symbol-type-filter-20261128/`.

**Interfaces:** actual existing popup, unchanged `/api/universe` GET and `/api/symbols` POST.

- [x] Build with `npm run build` in `web-next`; expect successful static output and no TypeScript errors.
- [x] Use a local isolated browser fixture or intercepted catalogue/Apply response to test changing types, search intersections, hidden checkbox preservation, draft Selected view, unavailable rows, 30-symbol limit, Reset/Cancel and complete Apply payload. Do not mutate the live watchlist.
- [x] Independently review the full scoped change; fix Important/Critical findings with RED/GREEN regressions and a green suite.
- [x] Verify live demo, snapshot settings and Auto-trade, open the updated popup at desktop/mobile widths, verify real categories/empty results without applying changes; confirm zero mutation requests/settings changes and no JS errors. No backend restart.
- [x] Record exact test/build/browser evidence, mark progress, commit remaining scoped docs locally, `git diff --check` and clean working tree. No push/merge.

## Self-review

The helper covers broker classification and unknown groups; the component
covers display-only draft behavior; browser tests cover actual handlers,
accessibility and Apply/Cancel integration. No backend or strategy change is
needed. Completed: 45 frontend / 422 Python / 1 desktop tests, TypeScript and
production build pass; independent review has no findings. Real catalogue and
isolated Apply verified at desktop/mobile widths with unchanged backend/settings.
See `docs/superpowers/2026-11-28-symbol-type-filter-verification.md`.
