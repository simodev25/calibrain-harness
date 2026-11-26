# MT5 market map

Replace the retired Bybit turnover treemap with an equal-size grid of the active
MT5 watchlist. MT5 tick volume is not traded turnover and must not be used to size
the tiles. Use the existing monitor poll and keep the expand/collapse control.

Tile color and signed percent come from two closed M5 bars exactly 24 hours apart
in UTC. The newest close must be no more than 10 minutes old; missing, invalid or
older data gives a neutral tile with `—` rather than an estimated return. Keep
zero return distinct from missing data. Use the same data in the existing market
map API. Clicking a tile only selects the existing chart; no order, model call or
settings change. Verify offline first, then the existing demo deployment without
changing the watchlist or the user's Auto-trade state.
