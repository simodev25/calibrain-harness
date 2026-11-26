# Reduce repeated Jev status messages

The preview loop checks readiness every five seconds. The engine already suppresses
consecutive identical states, but a thinly quoted symbol can repeatedly alternate
between `stale_quote` and `next_bar`, pushing real model activity out of System events.

Keep the first occurrence of each reason immediately visible. After that, allow at
most one event per reason and symbol in 120 seconds, using a monotonic clock. The
next emitted event for that reason reports the number of intervening transitions
grouped. Do not count identical consecutive checks as transitions. Changing the
account, model or decision timeframe resets the reporting window.

Apply this only at the backend event boundary: unlike changing the freshness
threshold or filtering rows in the browser, this reduces both stored events and
WebSocket refreshes without losing readiness state. All other events, including
future timestamps, disconnects, model requests, responses and decisions, keep
their existing behavior. No changes to the 30-second freshness rule, trading
configuration, frontend or stored history. Keep the commit local; no live restart.
