# World-Intel news: collection and comparison

## Input and rollback

`CTB_NEWS_MODE=legacy` (default): existing RSS and Jev inputs; no World-Intel process. `shadow`: independent collection and watchlist preview, legacy Jev and supervisor inputs, paired receipts on primary decisions. `world_intel`: shared live selection, subject to field qualification. Restart the backend for a mode change; preserve the current demo account, Auto-trade and supervisor settings. The shadow preview is explicitly labelled; switching back to `legacy` does not delete the observations. No automatic promotion.

`CTB_WORLD_NEWS_COMMAND` can point at an installed `world-intel-mcp` executable; the project default uses its adjacent `.runtime/world-intel` venv. No MT5 or OpenRouter credentials are passed. Category/limit are the only news query parameters. Current articles and category health are served from memory; receipts of individual publication and reception survive restart in a separate SQLite file adjacent to the application DB.

## Frozen baseline (30 November, approx. 11:20 UTC)

18 symbols: 13 indices, 5 commodities. 60/60 display headlines were from crypto media (Cointelegraph 24, CoinDesk 19, Decrypt 17). Six displayed articles were less than six hours old and none was routed. For the 126 stored non-probe Jev requests with request IDs for those symbols and account in the preceding 24 h: no `recent_headlines`, crypto sentiment present in all 126. These are aggregate observations, **not** five sessions of captured comparison data. The original source responses cannot be retrospectively reconstructed from the UI.

## Calendar investigation (independent of news)

The verified demo `/api/market/{symbol}` returned these broker descriptions and profit currencies:

| Alias | Broker description | Exposure to investigate |
|---|---|---|
| AU200 | Australia 200 Futures | AUD |
| EU50 | Europe 50 Futures | EUR |
| FR40 | France 40 Futures | EUR |
| CH20 | SMI 30 Futures | CHF; verify benchmark identity before broadening rules |
| ES35 | Spain 35 Futures | EUR |
| PL20 | WIG 20 Futures | PLN; not among currencies in the last validated export |
| US2000 | Russell 2000 Mini Futures | USD |

Do not infer sufficient local-event or currency coverage from a CFD's quote currency. These seven were `unmapped`; the other eleven were `unavailable`. The previous cached export was fetched 29 Nov 04:46:22 UTC and ended 29 Nov 05:00 UTC. An archived fetch error rejected an invalid event title/currency/impact. The retry journal showed 30 Nov 08:41:46 → 12:41:46 UTC; it did not record the raw upstream payload or the last failed field. Restart loaded the stale-cache diagnostic, not proof of which field failed on the latest fetch. Do not fetch ahead of the persisted retry deadline or skip rejected rows. `/api/calendar.refresh` (the `refresh` object of GET `/api/calendar`) now reports the latest attempt, its known result and the next allowed refresh; old journals have an unknown result. Entry guards and partial-coverage policy are unchanged.

## How to evaluate

For an actual comparison window, use the account-scoped capture time (UTC epoch seconds; interval `[start,end)`). No `.env` loading, SQL writes, model requests or broker calls are needed for reporting:

```sh
.venv/bin/python scripts/news_coverage.py --db data/ctb.db --market-id "$MARKET" --start "$START" --end "$END"
.venv/bin/python scripts/news_coverage.py --db data/ctb.db --market-id "$MARKET" --start "$START" --end "$END" --blind > review.json
# Fill only the relevant boolean per key, independently of pipeline results.
.venv/bin/python scripts/news_coverage.py --db data/ctb.db --market-id "$MARKET" --start "$START" --end "$END" --labels review.json
```

Probes and known manual decisions do not contribute to coverage. Use the actual deployment start time for `START`. Missing/incompatible primary receipts, including failures whose manual status is unknown, are counted conservatively and prevent promotion. Precision uses distinct proposed associations. For omissions, v2 receipts freeze a sampled article, its available summaries, and each pipeline's routing for **every** instrument on the contemporaneous watchlist *before* imposing the three-headline limit. Annotate the relevant instruments for each sampled article even if it appeared during a decision on another symbol. The review may contain fewer than 100 associations/50 distinct corpus articles if there is not enough data. A nonempty day of decisions is not necessarily a complete market session. Inspect quote/session coverage, outages and calendar pauses separately; missing decision days are unknown. Five actual sessions, the pre-agreed thresholds, no leaks/future data, and an explicit adoption decision are required. No claim about P&L.

## Local verification

Real MCP smoke with temporary cache and no broker/model: 240 normalized items; finance 6 live feeds, energy 5, Asia-Pacific 5, Europe 3 live and DW Europe failed with HTTP 404. One sample, not a reliability guarantee. Isolated Chromium on real API routes at 1600px and 390px verified watchlist/all, comparison label and live source outage. Loopback Jev HTTP test verifies publisher, timestamp, title and ordering of the top three, no lookahead and no crypto fallback. Empty or failed cycles cannot release the calendar guard.

Independent review triggered regressions for membership and publisher-name false positives, cross-feed identity and immutable supervisor evidence, changes in subscribed categories, expiry/all-stale/crypto-source outages, whole-watchlist routing omissions and Monitor/News consistency. These were reproduced before correction. The final regression run passed 573 Python and 75 frontend tests; the rebuilt UI passed desktop and mobile Chromium using both panels. A fresh standalone collection with the demo watchlist took about 67 ms to prepare its first full dashboard selection and 16 ms when warm on this host. The five-session trial must use v2 receipts only. Process shutdown during an unresponsive external MCP call was not certified by the fake-fetch tests.
