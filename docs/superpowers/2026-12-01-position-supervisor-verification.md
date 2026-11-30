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
| Python: `.venv/bin/python -m pytest -q tests --tb=short` | 505 passed |
| Dashboard: `npm --prefix web-next test` | 72 passed |
| Dashboard: `npx tsc --noEmit` from `web-next` | Passed |
| Desktop: `npm --prefix desktop test` | 1 passed |
| `npm --prefix web-next run build` | Passed; static export, existing Rosetta warning |
| `.venv/bin/python tests/browser_position_supervisor.py` | Real routes and built UI in isolated Chromium at 1600×1000 and 390×844 |

The browser used temporary SQLite databases, a simulated model, and no MT5
connection. At each viewport: verified model selection alone issues no write,
enabling/switching writes only supervisor settings, the first model's pending
reply becomes stale after switching, the new proposal and history render, and
no execute action exists. A separate simulated **Stop all** also rejects an
already-issued response containing a formerly current recommendation. Two
simulated model calls, two isolated settings writes and one simulated stop,
with zero broker calls, remote browser requests or JavaScript errors per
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

## Independent review

The review of `0c55869..b724464` confirmed the absence of any trading mutation
path and the default deny behavior of the unqualified catalogue. It found seven
important issues and no critical or minor findings. The single fix pass was
verified with failing regressions first, then 505 Python tests, 72 dashboard
tests, one desktop test, the static build, and both browser viewports:

- A position revision remains invalidated if its SL changes and changes back
  or if the position temporarily disappears. A late dashboard response
  cannot restore a current recommendation after Stop all.
- Dispatch rechecks the position and whether Jev is busy just before the
  durable claim. Claims now also preserve cadence and prioritization across
  worker restarts, including unfinished calls.
- A calendar refresh with no new state cannot be used repeatedly to extend TP.
- Replay orders observed triggers by broker timestamp, rejects excessive
  broker or observation gaps, and uses the first eligible post-review quote
  for a simulated close. One terminal observation can be captured up to ten
  seconds after the original deadline; absent or excessive-gap paths stay
  indeterminate. This buffer is for measurement, not an extension of any
  actual trade or proposed action.

The reviewer did not certify real-model quality, price or latency, nor actual
broker fills or counterfactual account-currency P&L. Both limits remain:
the model qualification is a separate opt-in and unobservable outcomes are
not counted as gains. No deployment or merge was performed.

### Follow-up regressions

- Replay holds a simulated close until its observed execution time. An
  earlier native stop still wins; an unresolved tie is indeterminate.
- The terminal grace window records a newly observed pre-deadline tick before
  the first post-deadline quote, without extending the trade's deadline.
- Position fingerprints include broker-observed revisions. A protection
  change and reversal between worker reads invalidates the review, whereas
  unrealized P&L changes alone do not.
- The stop state is sent to existing and newly connected dashboard tabs.
  Chromium checks cover two delayed responses spanning Stop all, as well
  as expiry of a displayed recommendation without waiting for another poll.
  A follow-up review also exercised expiry between render and effect setup.
- Equivalent calendar snapshots and log entries share an evidence ID, so
  the same fact cannot justify a second TP extension in another review.

The static export was built outside the running dashboard's asset directory.
The follow-up passed 516 Python tests, 74 dashboard unit tests, one desktop
test, and Chromium at both original viewports. Chromium used a temporary
database, simulated model and Stop all, with zero broker calls or external
browser requests. The benchmark preview still reports 12 synthetic cases;
the OpenRouter model remains unqualified until the separate paid benchmark
is run.

The follow-up does not change audit retention of raw rejected proposal levels
or scheduled journal pruning while observation is disabled. It does not
migrate prior experimental calendar log IDs; no qualified model was
available to generate such history in the deployed catalogue.

## Local usage

- Open **Trades → Position supervisor**. In the offline milestone the real
  model list is empty; the dashboard shows that qualification is pending
  instead of offering a model that was not tested. Settings are independent
  of Jev and Auto-trade.
- The benchmark command without flags is a non-billable preview. A real
  evaluation would deliberately select model IDs and opt into up to 12 paid
  requests per selected model, using synthetic dossiers only.
- Read-only replay accepts `--db PATH --market-id ID --from UTC --to UTC`
  on `scripts/supervisor_replay.py`. Use UTC ISO-8601 time windows, e.g.
  `2026-12-01T00:00:00Z`. Keep tuning and held-out evaluation windows
  separate; report `indeterminate` and coverage alongside any comparison.
