# MT5 broker order book

Use the native server-provided DOM for the selected, watched symbol. Label it
as MT5 broker depth, not a centralized order book. A dedicated read-only MCP
client serves display snapshots so a slow depth request cannot stall the
normal model, market-data or order RPC queue. Keep the existing model input,
policy, and execution unchanged. Never derive currency notional or lots from
the broker's raw DOM size.

Use at most one native subscription at a time and release it on switch and
shutdown. Reject mixed-account, mixed-symbol, malformed, crossed or one-sided
snapshots. DOM has no native update timestamp; label the time as a sample time,
not quote freshness. Display bid, ask and spread from the existing quote feed
when depth is missing, and discard old responses after symbol/account changes.
