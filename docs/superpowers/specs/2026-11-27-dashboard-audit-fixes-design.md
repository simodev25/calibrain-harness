# Dashboard audit corrections

Approved scope: the six findings from the read-only full dashboard audit.
Keep existing Python/Next.js architecture and the user's demo settings.

## Approach

Correct the data and behavior at their source rather than concealing blank
panels. Do not introduce a new broker, synthetic prices or guessed historical
execution metrics. Retain protected autonomous trading; manual Ask now is
analysis-only and cannot submit orders. Stop all accurately describes bot-only
position closure, without implying cancellation of broker pending orders.

## Changes

1. `/api/decide` requests are analysis-only, including probes. Automatic decisions
   retain execution. Label tooltips/call counts honestly. Label local opening
   intents separately from broker pending orders (which are not monitored).
2. Markets and selected-chart 24h use the same exact broker return as Market map,
   including explicit missing values. Old WebSocket null values cannot erase it.
3. Metrics and report export share symbol/timeframe/hours/question-set/run/model
   filters. Validation within reports observes the same scope; reject invalid
   filters. Preserve historical run identity. Export is a read-only download.
4. Relative performance handles empty/nonoverlapping/invalid histories without a
   500. Only compare observed common timestamps; missing data stays unknown.
5. Replace legacy funding/flow placeholders with broker quotes, freshness,
   tick-volume units and explicit unavailable/source labels. Historical Bybit
   details remain attributed rather than deleted.
6. Store measured entry request volume, reference quote, signed slippage and
   monotonic RPC confirmation latency. Derive exit volume/VWAP and stop/target
   reason from complete owned deals. No fake backfill for old latency/requests.
   Missing measurements remain explicitly unavailable in the UI.

## Verification and deployment

Write failing regressions first, then full Python/Node/build tests and browser
coverage across the six screens, charts, export filters and analysis semantics.
No deliberate live broker orders. Verify connected account is demo; preserve
Auto-trade, identity, watchlist, native protections and user configuration.
Commit locally without merge or push.
