# MT5 quote activity

Replace the unavailable liquidation/block tape in Monitor with a display-only
feed derived from cached, closed MT5 M1 bars. Do not bring back an exchange feed
or treat tick volume, book size, or account deals as market transactions.

For each watched symbol, over the last 60 minutes, display:

- **Price move:** signed close-to-close move of at least 5 bp (0.05%), between adjacent minutes.
- **Spread widening:** positive broker-reported bar spread at least 1.5× the preceding minute's and at least 2 broker points wider.
- **Tick spike:** count at least 2× the median of the preceding 20 consecutive closed minutes and at least 10 ticks above it. A zero baseline is not usable.

Enforce adjacent UTC closes, reject unfinished/future bars, ignore non-MT5
sources and don't fabricate values across gaps. Timestamp events at the bar
close; return up to 80, newest first. Missing or quiet data is explicit.
No new subscriptions or broker requests, no changes to Jev or trading. Keep
the existing demo account and its Auto-trade state through deployment.
