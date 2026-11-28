# MT5 symbol type filter — verification

## Delivered

The existing symbol popup now has a labelled Type dropdown: All, Forex, Crypto,
Indices, Metals, Energy, Commodities, Stocks, ETFs, Other and Selected.
Classification uses broker folder segments only; trading/calendar classifications
are unchanged. Search intersects the chosen type. The full selection draft stays
independent from the visible rows and is submitted only by Apply.

No backend/API/dependency changes or backend restart. Existing 30-symbol,
availability, budget, Reset/Cancel and Apply safeguards remain in place.

## Test evidence

- Baseline frontend: 25 tests passed.
- RED: all 18 original classification/filter cases failed before the helper
  existed; the old real popup also failed the browser assertion for Type.
- Two additional unknown PRO folder cases (`constructor`, `__proto__`) failed
  before the own-key lookup correction and now pass.
- **45 frontend tests, 422 Python tests and 1 desktop test passed.**
- TypeScript no-emit check and production static build passed. The existing
  Rosetta/x86 Node performance warning is informational; no environment change.
- One fresh focused review found no Critical, Important, Minor or
  declined-to-judge items; reviewer independently ran all 20 new helper tests.

## Real browser and broker catalogue

Chromium checked desktop **1600×1000** and mobile **390×844** against the real
verified demo. Observed counts:

| Filter | Symbols |
| --- | ---: |
| All | 1758 |
| Forex | 76 |
| Crypto | 13 |
| Indices | 13 |
| Metals | 2 |
| Energy | 3 |
| Commodities | 9 |
| Stocks | 1602 |
| ETFs | 40 |
| Other | 0 |
| Selected | 22 |

Each popup fetched the catalogue once; changing filters made no new catalogue
requests. Search/type intersections and the explicit empty state worked.
Controls stayed inside the mobile viewport; no page-level horizontal overflow.

## Isolated interaction proof

Intercepted browser fixtures verified hidden selections, draft Selected,
search intersection, unavailable rows, Reset, Cancel discarding edits, loading
and catalogue errors, and the existing 30-symbol limit.

Apply was intercepted and never forwarded to the live backend. With only ETHUSD
visible, its payload correctly contained all three chosen symbols:
`EURUSD.pro`, `BTCUSD`, `DE30.pro`, with `raise_budget=false`.
The intentionally intercepted response prevented any restart/persistence.

## Preservation

No forwarded mutation requests or JavaScript errors. Full settings and all 25
editable config values unchanged, Auto-trade **OFF** before and after, same
backend PID **9400**, and matching native SL/TP on existing positions.
No watchlist change, paid model call or broker write was used for these tests.

Evidence (ignored local artifacts): `data/symbol-type-filter-20261128/` contains
`before.json`, `browser-check.py`, `browser.json`, `types-1600.png`, `types-390.png`.
No push or merge.
