# Fair evaluation queue

The first 400 mature, unlabelled predictions currently contain gaps and are
retried forever, hiding newer complete histories. Keep the existing batch size
and exact contiguous-M1 requirement, but scan by ascending decision ID with a
round-robin cursor. Bound each sweep to the highest mature ID observed at its
start so incoming predictions cannot indefinitely postpone older retries.

Unlike sorting newest-first, this eventually revisits every older gap. Unlike
filling candles or marking gaps terminal early, it preserves unknown outcomes.
The cursor may reset on process restart; no historical row or schema migration
is required. Only source-scoped mature rows are eligible.

Isolate fetch failures by symbol so one broker history error cannot block the
rest of a batch. Report progress, gaps and history errors in the existing Log,
deduplicating unchanged blocked summaries. Keep current three-day terminal-gap
behavior. Do not change scoring, validation thresholds or trading rules.
Verify recovery against the existing demo, preserving Auto-trade and native
position protections. Commit locally only.
