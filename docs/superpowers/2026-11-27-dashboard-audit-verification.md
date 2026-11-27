# Dashboard corrections — verification

The six findings of the 26 November full dashboard audit are addressed:

1. `/api/decide` is analysis-only regardless of Auto-trade or probes. The
   automatic bar-close path still executes protected trades. Stop all now
   accurately states its bot-position scope and exclusion of pending/manual
   orders; local opening intents no longer pretend to be broker pending orders.
2. Monitor, chart header and Market map share broker candle returns. Quote
   updates cannot overwrite them with empty retired ticker fields.
3. Metrics and report export share validated symbol, timeframe, time window,
   question-set, model and run filters. Embedded validation has the same scope.
   Historical identity is retained; GET report no longer overwrites a local file.
4. Disjoint/gapped/invalid histories no longer raise HTTP 500 in relative
   performance. Missing curves are removed rather than leaving old data visible.
5. Broker Stats shows quotes, freshness, tick units and strategy/trend data.
   Absent funding/flow fields are explicit, not perpetual “collecting”. Cached
   quote status ages with time and disconnect state, including in the browser.
6. Newly confirmed entries retain requested volume, reference quote, signed
   slippage and monotonic RPC confirmation latency. Complete closed deal sets
   supply entry/exit VWAP, exit counts, and native SL/TP classification. Missing
   old measurements stay unknown, with exit-count coverage and source-specific
   timing labels.

## Evidence

- **299 Python**, **25 frontend** and **1 desktop** tests passed.
- Production static/TypeScript build and `git diff --check` passed.
- The independent integrated review's two Important findings and one Minor
  finding were reproduced and fixed; no findings deferred.
- `scripts/dashboard_audit.py --output data/audit-fixes-20261127/browser-final`
  passed on the real local demo dashboard. It checked **110** chart API replies
  for the user's current **22** symbols, six desktop/mobile screens, read-only
  dialogs, five display timeframes, panel expansion, broker depth/fallback,
  Market map navigation, and a downloaded report with the chosen filters.
  The browser also reproduced clipped Stats values; scoped wrapping/grid widths
  corrected them, and the repeated audit checks their rendered bounds.
- No browser mutation requests, JavaScript errors or HTTP errors. Before/after
  settings and backend identity unchanged throughout the browser test.
- Deployment retained Auto-trade ON, the demo identity, watchlist, model,
  timeframe and commission. The GBPJPY.pro, US30.pro and JP225.pro native
  protections were checked unchanged immediately after final restart.

## Limits

No deliberate broker entry/close was initiated to verify these fixes. The
manual-no-trade and automatic-protected-execution paths were verified using
isolated SDK/model boundaries. The running autonomous demo strategy remained
enabled; naturally occurring trades are not evidence of an audit mutation.

Unrecorded historical request sizes/latency cannot be reconstructed reliably,
and stay unknown. Broker pending orders are not monitored/cancelled by this
application. Missing central-exchange data is still unavailable. The existing
packaged Electron installation and strategy profitability are not certified.
