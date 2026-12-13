# EURUSD M15 forward check: 0% versus 10% Jev

Freeze this comparison on 2026-12-05, before the first eligible candle. First eligible decision 2026-12-07 00:00 UTC; final coverage deadline 2027-02-01 00:00 UTC. No pooling with the five previously identified November windows or any earlier exploration.

- Use OANDA TMS demo history for `EURUSD.pro` at M15. All features use closed candles at the decision time. Reuse the frozen Jev 1.14 market-only, non-mirrored replay profile; no economic-calendar archive. Match all inputs across weights, leave every other parameter fixed, and do not enter trades.
- Preflight may inspect timestamp completeness and base-rate availability, not outcome classes or model answers. Select eligible windows chronologically, disjoint through maturity, at most six per complete UTC week and two per UTC day. Drop any window that crosses its week boundary. Freeze the first prefix of complete weeks with at least 30 candidates and at least five represented weeks, or report insufficient at the deadline.
- Freeze the selected input stream before requesting Jev. One answer per window at a verified cap, reused for 0% and 10% on both long and short brackets. No model calls until the coverage gate is met. Exclude unknown or ambiguous labels from both arms. Fewer than 30 paired labels after exclusions means insufficient evidence, not permission to change weights or send a replacement series.
- Primary endpoint: paired multiclass Brier, averaged across both sides per window. Report each week and a descriptive 90% week-block interval for improvement over 0%. Promote no weight from this report alone; if the interval crosses zero or sample is too small, improvement is not demonstrated.
- No live configuration changes or background scheduling. Run the study only once enough closed history is available, without adding EURUSD to the active watchlist.

Preflight on 2026-12-05 at 13:54 UTC: verified demo connected; future candidate period had zero recorded EURUSD M15 Jev decisions. No model calls made.

### Manual resumption

- [x] Freeze the protocol and verify that the readiness check blocks early preparation.
- [ ] On or after 2027-01-11 00:00 UTC, import read-only demo candles from 2026-12-07 through the latest completed UTC week (at most through 2027-01-31), with the standard historical warmup. Use a new sealed EURUSD.pro M15 archive, not the November archive. Five elapsed weeks are necessary, not proof of M1 coverage.
- [ ] Freeze and inspect the coverage plan without model calls; then run and score once in a new isolated journal only if coverage passed. Do not retry a paid run with a different journal.

```bash
.venv/bin/python -m scripts.jev_eurusd_fixed_check forward-status
.venv/bin/python -m scripts.jev_eurusd_fixed_check prepare-forward "$HISTORY" data/ctb.db.backtests.sqlite3 "$STUDY/frozen.json"
.venv/bin/python -m scripts.jev_eurusd_fixed_check run "$HISTORY" "$STUDY/frozen.json" "$STUDY/isolated.sqlite3"
.venv/bin/python -m scripts.jev_eurusd_fixed_check score "$HISTORY" "$STUDY/frozen.json" "$STUDY/isolated.sqlite3" "$STUDY/scores.json"
```

`HISTORY` is the new frozen candle archive and `STUDY` is a new output directory. Only `run` can spend; it checks the active demo scope and reserves at most 11,011 µUSD per candidate at the currently verified tariff.
