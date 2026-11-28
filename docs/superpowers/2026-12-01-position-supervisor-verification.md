# MT5 position supervisor V1 — verification

## Scope

Offline observation milestone on `feat/position-supervisor`. The independent
supervisor has no broker tools or trading mutation path. Its recommendations
are read-only; native SL/TP, Auto-trade, Stop all, position deadlines and
Jev's entry path are unchanged. No MT5 or OpenRouter service was contacted
for implementation tests; no live backend or account was changed.

## Evidence

| Check | Result |
| --- | --- |
| Python: `.venv/bin/python -m pytest -q tests --tb=short` | 493 passed |
| Dashboard: `npm --prefix web-next test` | 72 passed |
| Dashboard: `npx tsc --noEmit` from `web-next` | Passed |
| Desktop: `npm --prefix desktop test` | 1 passed |
| `npm --prefix web-next run build` | Passed; static export, existing Rosetta warning |
| `.venv/bin/python tests/browser_position_supervisor.py` | Real routes and built UI in isolated Chromium at 1600×1000 and 390×844 |

The browser used temporary SQLite databases, a simulated model, and no MT5
connection. At each viewport: verified model selection alone issues no write,
enabling/switching writes only supervisor settings, the first model's pending
reply becomes stale after switching, the new proposal and history render, and
no execute action exists. Two simulated model calls and two isolated settings
writes, zero broker calls, remote browser requests or JavaScript errors per
viewport. Local tests also cover lot/ticket/account scoping, SL/TP guardrails,
persisted budget, no provider fallback, and replay chronology/coverage.

## Real model and evaluation status

The model selector works with a finite server-side list, but **no production
model is qualified or selectable yet**. The harness preview via
`.venv/bin/python scripts/supervisor_benchmark.py` lists 12 synthetic cases
and three candidates. The same benchmark code passed with loopback HTTP and
fixture replies; no actual provider quality, latency or price was measured.
Do not treat public catalogue capabilities as a model quality result.

Replay estimates exits using identical starting fills and sampled Bid/Ask
paths. It keeps gaps or ambiguous ordering out of gains, and never substitutes
actual realized P&L for a hypothetical currency conversion. Current SQLite
capture does not establish reliable historical conversion or fill costs for
every hypothetical exit. No retrospective claim about real demo results or
profitability is made, and no tuning or held-out real period has been scored.

The whole-branch independent review is pending at this checkpoint.
