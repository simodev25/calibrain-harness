# MT5 execution and evaluation corrections

Four defects, as approved in the review of `2647b4d`:

1. A verified reduction must not depend on unrelated deal history. Check fresh account and native ownership before closing; preserve the durable uncertain-close state and report unresolved trades until accounted for.
2. Before entry, value every tracked native position at its actual volume and current stop in account currency. Include downside from the current executable mark as well as loss from the fill. Unknown exposure blocks entry, not exit; the original allocation remains the denominator for historical R.
3. Use only labels available at the start of each walk-forward test block. Report the amount of usable training data and distinguish an unscored fold from a zero score.
4. Fit the shared long/short weight only with 30 independent, scorable windows. Counting two outcomes in one window must not double the evidence.

Keep the existing broker, policy, SQLite history and UI. These changes correct the inputs to existing decisions; relaxing broker permissions or changing trading thresholds would not address the defects.
