# Evaluation queue recovery

## Cause

The old loop selected the first 400 mature source-scoped unlabelled predictions
on every pass. Each contained gaps in its required M1 path; all remained pending,
so later complete predictions could never be selected.

Read-only native verification confirmed 0/400 eligible old rows could be scored,
while all 10 newer predictions sampled could be scored. No model or broker write
was required for this diagnosis.

## Correction

- Ascending ID batches with a fixed upper bound per sweep. New arrivals cannot
  postpone retries indefinitely, and incomplete old histories cannot monopolize
  every pass. A restart can rescan one blocked batch but cannot lose records.
- Fetch errors are isolated by symbol and left pending for another sweep.
- Deduplicated `label_progress` events expose examined/scored/gap/expired/error/
  pending counts to the existing Log.
- Exact contiguous-M1 scoring, source filters, maturity and three-day terminal-gap
  policy unchanged. No candle synthesis, forced zero results or manual relabelling.

## Verification

**307 Python, 25 frontend and 1 desktop tests passed.** Eight queue regressions
cover starvation, continuous arrivals, later-maturing lower IDs, restart, symbol
fetch errors, expiry/source isolation, deduplicated events and incomplete paths.
Independent review had no blocking findings; additional coverage suggested by
the reviewer was added. Whitespace check passed.

Using an isolated copy of the actual database with read-only broker history:
first batch 0/400, second batch **82/113** scored.

After deployment, the real automatic worker scored **84** records:
**41 primary + 41 mirror + 2 repeat**. The label counter went **122 → 206**.
**431** mature incomplete rows remained pending, without manufactured outcomes.
Newer data matured between the replay and rollout, explaining the different count.

Chromium verified `label_progress`/`scored=84` in Log and opened Evaluate and
Validation. Zero browser mutation requests or JavaScript errors; unchanged settings.

## Deployment and limits

Verified OANDA TMS demo identity. Same 22 symbols, Auto-trade ON and full settings.
Native SL/TP on GBPJPY.pro, US30.pro and JP225.pro checked unchanged after restart.
No deliberate broker trade, close or paid model request was used to test this fix.
The autonomous demo strategy remained enabled.

This removes queue starvation, not missing market history. Incomplete paths stay
unknown and are retried under the existing expiry policy. Additional evaluations
do not establish forecast profitability or sufficient independent validation.
Artifacts remain locally under ignored `data/label-queue-20261127/`.
