# Instrument news and economic calendar — verification

## Approved behavior

- Instrument-relevant RSS, never a blanket crypto-wide injection into Forex.
- Inclusive +/-15-minute pause for new entries around relevant high-impact
  announcements, plus specifically scoped oil inventories/natural-gas storage.
- Hourly best-effort calendar HTTP; two-hour maximum validated-cache age.
- Unknown/stale/unmapped/uncovered calendar risk blocks entries, not management,
  closes, reconciliation or analysis. Calendar transitions never toggle Auto-trade.
- No actual results, surprise scores, headline-triggered orders or extra paid
  news-model calls.

## Automated evidence

Baseline: **307 Python tests passed** before changes.

RED/GREEN gates:
- Task 1: missing scoped routing and legacy-global leakage reproduced; final
  profile/news/publication/model/API coverage passes.
- Task 2: missing domain parser/evaluator reproduced; UTC offsets, full-week
  validation, freshness and inclusive/scoped pauses covered.
- Task 3: missing HTTP/cache service and engine transitions reproduced;
  denial HTML, malformed/oversized/wrong-week data, Retry-After, timeout,
  restart cache and disk failure covered offline.
- Task 4: missing entry guard allowed fake protected orders and intents;
  after implementation, blocked/invalid/raising guards reject them. Tests cover
  model-response, lock-wait and sizing boundary races, including cache expiry.
  Existing close/reconciliation behavior remains operational with unavailable
  calendar; fake deal accounting is complete in the exit test.
- Task 5: calendar HTTP 404 reproduced; additive API views now distinguish
  unknown/clear/active/stale states. Real-engine/fake-MCP E2E demonstrates paused
  automatic analysis without an order, recovery/protected entry, and an exit
  during an unavailable calendar. Manual Analyze remains order-free.

Pre-review verification: **407 Python, 25 frontend and 1 desktop tests passed**,
and `git diff --check` passed. No frontend/layout/build change.

## Real source and broker preflight

Verified the connected OANDA TMS account is demo and Auto-trade is ON.
Read-only snapshot recorded all current settings and seven protected tracked
positions; these are current user settings, not the older three-position audit.

One real current-week JSON request through the production parser/feed:
**77 events**, healthy validated snapshot; all **22 selected instruments**
mapped. No active entry pause at that observation. Coverage:
**2026-11-22 05:00 UTC through 2026-11-29 05:00 UTC** (exclusive end).
Actual release results remain unavailable. The cache retained its original fetch
time. The review/fix pass extended beyond its refresh interval, so startup
legitimately refreshed it and again validated 77 events; the persisted retry
state reflects that request.

Evidence under ignored `data/news-calendar-20261127/`: `preflight.json`,
`source-validation.json`. These contain no model/broker credentials.

## Independent review and rollout

One fresh whole-change review identified four Important findings (no Critical,
Minor or declined-to-judge items). All were reproduced before correction:

- Clock rollback could revive a stale snapshot or leave an active pause. The
  evaluator now tracks wall/monotonic observations, refuses backward readings
  and pauses on wall-clock lag. It does not reset that lower bound on install.
- Unknown instruments with two fiat metadata fields could be mistaken for FX.
  Metadata-only aliases now require FOREX/FOREX_NO_LEVERAGE calculation mode.
- Contradictory duplicate events could overwrite High impact with Low. Identical
  rows deduplicate; conflicting normalized duplicates reject the whole response.
- Restart forgot attempt/Retry-After restrictions, and successful responses
  discarded their headers. Validated attempt/deadline metadata now persists
  separately, before requests and after headers, across both 200 and 429 paths.

The **13 reproducing cases failed first**. Final targeted tests passed (114),
and the full Python suite passed **421/421** after the single fix pass. No
second reviewer was used.

Deployed backend PID **92615** after verifying the prior process identity.
All 25 editable configuration values and the full public settings snapshot
matched after restart. At the actual rollout, Auto-trade was already **OFF**;
it remained **OFF** (earlier preflight had observed ON). No assumption was made
about why it changed, and this feature did not re-enable it.

Four current owned positions — GBPJPY.pro, EURUSD.pro, EURJPY.pro and EURGBP.pro —
retained their exact native SL/TP and original deadlines. No position was closed
or order deliberately submitted for rollout verification. Positions that were
present at the earlier preflight are not falsely claimed to still be open.

Live calendar: healthy, 77 events, 22 mapped symbols, no active pause at the
rollout observation. The evaluator's cache and retry deadline were persisted.
The live EURUSD prepared model state contains `economic_calendar`, unknown
actuals and `instrument-news-calendar-v1`; it contains no unrelated crypto
headlines. No new paid request was forced to obtain this evidence.

At the recorded post-start decision-history check, **no natural model cycle had
yet been observed**. Prepared context is not claimed to be a sent model request.
Actual request serialization and pause/recovery behavior were verified offline
through the real-engine/fake-MCP test.

Chromium opened Log, Monitor, Evaluate and Validation. Calendar health was visible
in Log; the read-only calendar API reported source health and all 22 risks.
**Zero browser mutation requests, JavaScript errors or HTTP errors**; settings
and Auto-trade unchanged. No runtime ERROR/CRITICAL/traceback or persisted error
event was found during the post-rollout checks.

Additional local artifacts: `rollout-before.json`, `rollout-after.json`,
`browser.json`, `calendar-log.png`, `natural-cycle.json`, `prepared-context.json`.

### Prolonged check and final rollout — 2026-11-28

A later live check found expired calendar data while an hourly scheduler wait
had not refreshed it. The guard correctly reported stale and blocked new entries;
it did not silently treat the empty risk window as clear. The scheduling wait
could postpone wall-deadline reevaluation across host suspend/time changes.

`test_loop_rechecks_wall_deadline_after_suspend_without_early_http` failed first
with a 3,600-second uninterrupted wait, then passed after limiting individual
waits to 60 seconds. HTTP still honors the same persisted hourly/Retry-After
eligibility; this does not make a network request every minute. Full suite:
**422 Python tests passed**. UI/desktop remain **25 + 1 passing**.

Final deployed PID **9400**, source healthy with **77 events / 22 mapped
instruments**. Full settings, all 25 editable config values, Auto-trade OFF and
all four owned native SL/TP/deadlines matched the final pre-restart snapshot.
Chromium again verified calendar health in Log, the unchanged OFF switch, and
no mutation requests or JavaScript errors.

Overnight, GBPJPY.pro, EURUSD.pro and EURJPY.pro passed their time deadlines.
Before the final restart each close remained explicitly not submitted because
MT5 quotes were stale/markets closed; no close_state/inflight/uncertain write or
executor error existed. Normal close/reconciliation behavior was preserved;
the calendar does not explain or bypass those broker-market restrictions.

Execution ruling: allow this controlled restart for already overdue,
broker-closed FX exits with verified native protection and no uncertain writes,
rather than treating them as imminent executable exits. Cost if wrong: a brief
additional delay to a close retry; native protection is not removed.

Final artifacts: `final-rollout-before.json`, `final-rollout-after.json`,
`final-browser.json`, `final-calendar-log.png`. No forced live paid model cycle.

## Limits

Source timestamps are approximate and changeable. No scheduled-risk guard can
cover every surprise announcement or guarantee broker fills occur outside a
window. The fixed current-week endpoint cannot establish adjacent-week coverage;
near uncovered boundaries the gate pauses entries. Current RSS is crypto-focused,
not comprehensive Forex/commodity news. This change does not demonstrate a
profitable strategy or constitute a matched with/without-news experiment.
