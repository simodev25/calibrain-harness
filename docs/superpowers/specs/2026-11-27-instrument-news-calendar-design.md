# Instrument-relevant headlines and economic entry guard

Status: approved by the user on 2026-11-27, including the inclusive +/-15-minute
window, hourly refresh, two-hour cache limit and entry-only fail-closed behavior.
Implementation approved with native execution; offline verification and
independent review precede the demo rollout.

## Intent and agreed scope

The user accepted starting with instrument-specific news filtering and an
economic calendar, to avoid opening positions around major releases rather
than trading from headlines. The current demo uses 22 MT5 instruments. Preserve
Auto-trade, existing settings, native SL/TP, deadlines and historical data.

First version: correct headline routing, add a scheduled-event entry guard and
make its health and reasons observable. No headline-triggered orders, automated
news sentiment, new paid service, position closure/cancellation, new dashboard
screen, historical backfill or claimed performance improvement. A matched
with/without-news experiment is deferred, not implied by existing mirror probes.

## Current implementation

- `ctb/market/context.py` reads crypto RSS. `market_wide` contains words such as
  crypto/SEC/ETF and currently bypasses instrument matching.
- `ctb/features.py` and `/api/market/{symbol}` use that bypass. MT5 `.pro` symbols
  and `BTCUSD` aliases do not match the old `BTCUSDT` keyword map reliably.
- `ctb/policy.py` has non-bypassable hard gates; Explore cannot override these.
- Model calls and broker sizing await external responses. Therefore a policy
  check alone cannot protect an order crossing into a scheduled pause.
- The existing Log displays persisted events. Additive API data need no new UI
  layout. Manual Analyze now must remain strictly analysis-only.

## Approaches

1. Public Forex Factory/Fair Economy export, validated and cached locally:
   no paid account needed, but best-effort availability and no actual results.
2. Subscription calendar API: potentially stronger coverage/results, but needs
   provider credentials, contractual limits and separate spending authorization.
3. Let Jev infer release risk from crypto titles: rejected; unreliable coverage,
   no deterministic pause and no truthful way to distinguish a failed source.

The user chose filtering + calendar. Builder's proposed provider choice is (1)
for this demo phase; no subscription or provider key is to be created.

## Approved behavior

- Pause **new bot entries 15 minutes before through 15 minutes after** relevant
  high-impact events. Bounds inclusive; overlapping windows combine.
- Continue analysis, recording, evaluation and all existing position management.
  No global Auto-trade toggle and no broker position/pending-order mutation
  solely because an event or source outage occurs.
- If no sufficiently fresh, valid calendar covers the decision time, pause new
  entries, explicitly as unknown risk. Keep a valid cached calendar usable for
  up to **2 hours** since its successful fetch; an unsuccessful fetch does not
  refresh this age. Recovery releases the gate automatically.
- Poll at most every **60 minutes**, bounded timeout and backoff. Respect longer
  `Retry-After` values. Cache persisted validated events with original fetch time
  to survive restarts; corrupt, future-dated or wrong-week cache is not trusted.

## Instrument relevance

Centralize deterministic relevance rules for feed ingestion, model-state
headlines and per-symbol API output. Use MT5 base/profit currency metadata for
recognized FX pairs, plus explicit broker aliases for non-FX instruments.

Current mapping:

| Instruments | Calendar macro exposure |
| --- | --- |
| EURUSD, EURJPY, GBPJPY, EURGBP, AUDCAD, GBPAUD (.pro) | Both actual fiat currencies |
| DE30.pro | EUR, USD |
| GB100.pro | GBP, USD |
| JP225.pro | JPY, USD |
| US30.pro, US100.pro, US500.pro | USD |
| GOLD.pro, SILVER.pro, OILWTI.pro, OILBRNT.pro, NATGAS.pro | USD |
| BTCUSD, ETHUSD, BCHUSD, LTCUSD, ADAUSD | USD macro risk, plus own crypto headlines |

Do not classify a crypto/USD quote as fiat FX or blindly make USD-labelled
sector reports relevant to every USD instrument. Separate macro events from
commodity-specific events: crude inventories affect WTI/Brent; natural-gas
storage affects NATGAS, even when their source impact label is Low. These
explicitly recognized releases use the same pause window. Other sector reports
do not receive this override. A new/unmapped symbol reports unknown mapping and
cannot silently bypass the entry guard.

Crypto-wide RSS stories apply only to crypto instruments; a BTC-specific story
does not automatically reach every crypto. Macro relevance requires explicit
economic/currency/central-bank wording, not generic SEC/ETF/crypto tokens.
Avoid substring matches (e.g. `sec` inside another word). Current RSS remains
crypto-focused: an empty FX headline list means no relevant received headlines,
not complete world-news coverage. No new general-news feed is promised here.

Use publication timestamps, reject future/undated headlines from model inputs,
retain the existing maximum three titles within six hours. Deduplicate and sort
by published time. Retain source, publication time and relevance explanation.
Headlines are untrusted source data, not model instructions.

## Calendar source and truthfulness

Read-only reconnaissance on 2026-11-27 found:

- `https://nfs.faireconomy.media/ff_calendar_thisweek.json` responds with title,
  currency (`country`), offset-aware ISO date, impact, forecast and previous.
- No `actual` field was present. Never infer released actuals or surprises from
  forecast/previous. API/model output should explicitly say actual unavailable.
- The guessed next-week JSON URL returned 404: do not depend on it or invent
  future coverage. XML is timezone-less; do not use it to override JSON offsets.
- Provider-hosted community guidance quotes the export's hourly update notice:
  `https://www.forexfactory.com/thread/1311021-mql45-programmers-this-weekly-news-download-code-solves`.
  Treat quota statements as changeable, not contractual API guarantees; do not
  poll faster than hourly or bypass denial/verification responses.

Use only the verified JSON endpoint with bounded response size/schema checks,
recognized impacts/currencies and offset-aware UTC conversion. Reject malformed
payloads rather than dropping a bad potentially important row and claiming a
complete calendar. Validate dates against the expected source week (Sunday to
Sunday in America/New_York), not the local machine or broker timezone. Coverage
comes from that validated weekly export, not the last listed event. Require
coverage of the full current +/-15-minute guard neighborhood; at week rollover,
missing adjacent coverage is unknown and blocks new entries until refreshed.
An empty export is unknown, not an all-clear. Source validity does not guarantee
completeness, exact publication times or detection of unscheduled announcements.

## Integration and observability

- A small calendar component owns parsing, cache, source status and synchronous
  per-symbol risk evaluation. Network reads stay off the broker RPC queue.
- Feed and request paths use one relevance helper; do not rely on the old
  `market_wide` bypass at downstream consumers.
- Persist calendar exposure, freshness and applicable event snapshots in each
  decision's metadata, with a context version; preserve old historical rows.
- Jev primary state can receive relevant upcoming scheduled-event context,
  marked as schedule/unknown actuals, not a directional forecast. Mirror logic
  must not pretend to invert economic text; keep execution risk independent of
  mirrored model inputs. No new `news_return` calls or model-budget increase.
- Policy hard gate blocks both strict and Explore. Re-evaluate risk inside the
  executor entry lock and immediately before submission-intent persistence,
  after quote/sizing awaits. Missing guard wiring must not silently bypass an
  enabled calendar feature. Never apply the entry guard to close/reconcile.
- Add read-only calendar status to overview/per-symbol APIs (and an optional
  focused calendar endpoint): source, last success, age, coverage, next relevant
  events, blocked flag and precise reason. Distinguish healthy/no-event from
  stale/error/unmapped. Expose transitions and recoveries in deduplicated Log
  events, including source outages and native order rejection due to the guard.

No new layout or settings redesign. Builder may choose module/helper names and
additive JSON field names, but not change the agreed pause/outage behavior.
Defaults may be server-side validated configuration; do not add a casual
Explore-mode bypass for calendar safety.

## Acceptance and rollout

- Offline tests first: MT5 aliases, both FX currencies, crypto-only routing,
  commodity scoping, stale/future/missing publication timestamps, API/model
  routing parity, source failure, cache ages, wrong week, empty/malformed data,
  DST/offset conversion, week boundaries, exact pause bounds and overlaps.
- Integration tests prove strict/Explore refusal, model-response and sizing
  crossing into a pause, unavailable guard refusal, and unaffected closes.
- Full Python/frontend/desktop regression suite and independent focused review.
- Verify connected demo identity and save settings/protection snapshots before
  relevant deployment. Preserve Auto-trade without removing safety guards.
- Demonstrate deterministic pauses with fake time/offline fixtures, not invented
  live events or deliberate broker orders. Verify real source health and API/
  Log output read-only; no paid calls solely for this feature test.
- Keep changes local; report remaining source coverage/availability limits.

## Design checklist

- [x] Inspect existing relevance, state, API, policy and executor paths.
- [x] Check public calendar shape and current demo/watchlist read-only.
- [x] Compare public-feed/subscription approaches; propose no-cost demo option.
- [x] Write proposed design.
- [x] Independent builder check: only material open questions are user approval
  of the inclusive 15-minute pause (including scoped energy releases) and the
  two-hour-cache/fail-closed outage behavior. Final proposed refresh is hourly,
  following the provider's export update guidance; no implementation blocker
  beyond approval of these behavior choices.
- [x] User approves exact pause window and source-outage policy in this design.
- [x] Only after approval: implementation plan, tests, code, review and rollout.
