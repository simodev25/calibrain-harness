# Choice Margin Targeted Shadow — run manifest (**unsealed**)

**This manifest is not sealed.** While it carries this note, no paid call is
authorized. It is sealed only after the source proves three consecutive closes
at `>=16/17` timely states with at least one admissible observation, the demo
identity is reverified, the file hashes below still match, and the operator
separately sets `JEV_CHOICE_SHADOW_APPROVED=1`.

Authority: [design](2026-12-18-choice-margin-targeted-shadow-design.md) and
[plan](../../plans/2026-12-18-choice-margin-targeted-shadow.md).

## Identity and window

| Field | Frozen value |
|---|---|
| Account | OANDA TMS **demo**, fingerprint `mt5:cbd305f6fad56c182f45`, clock `Europe/Warsaw` |
| Universe | 17 Jev 1.14 `.pro` pairs (`research.jev_forex_observer.FX`) |
| Sessions (UTC) | 4–8, 11–15, 18–22, 25–29 January 2027 |
| Admitted closes | M15 from 00:00 to 17:30 UTC inclusive |
| Horizon | 240 min; last maturity 21:30 UTC |
| Cadence | M15, `decision_tf="15"` |
| Model | `typesafe/jev-1.14-20261014`, provider TypeSafe only, no fallback, no retry |
| Baseline | `state.historical_base_rates.price_higher_at_horizon`, captured at the snapshot |

## Eligibility

One observation per pair per 240-minute window, only when the sealed observer
reports: on-time (`close +20 s`), horizon 240, a market event present, operational
hard gates clear, a valid MT5 quote, and a JSON-safe prompt state. Model drift and
quality gates are stored as diagnostics and never exclude a snapshot.

## Label rule

The first valid MT5 bid/ask seen from `close + 240 min` through `close + 240 min
+ 30 s` gives `direction = int(midpoint > reference_price)`, where
`reference_price` is the frozen `state.last_price`. A window never observed stays
unlabelled and is never reconstructed from history.

## Budget and stops

- Ceiling: 17 pairs × 5 windows/session × 20 sessions = **1,700 calls**.
- Nominal cap: **1.70 USD** at `0.001 USD`/call (`research.jev_choice_budget.PER_CALL_USD`).
- Halt permanently on: real or changed account, wrong model/provider, fallback,
  retry, malformed envelope, unknown/negative/over-cap bill, corrupted journal, or
  clock inconsistency.
- An interrupted reservation is never resent; `recover_interrupted` only marks it.

## Evaluation

- Primary: paired Brier `Choice − baseline`, 95% interval by 10,000-draw UTC-day
  block bootstrap (`seed=18122026`).
- Verdicts: `promising` if upper bound `<0`; `degrading` if lower bound `>0`;
  `neutral` if the interval contains zero; `non_interpretable` if coverage or
  scored days are insufficient; `not_ready` if any window is unmatured.
- Thresholds: `min_response_coverage=0.90`, `min_label_coverage=0.90`,
  `min_scored_days=15`.
- No margin, threshold, or selection is tuned from these results.

## Frozen artefacts

| File | SHA-256 |
|---|---|
| `research/jev_forex_observer.py` | `fa3bb3a1f28db982514180e99a5fe9b1237038625f9887e5b66d0aa30c8eda08` |
| `research/jev_choice_shadow.py` | `1b87ac961b0165111c844c1a42989df4cef1da5f2a62569cc7353da855046c93` |
| `research/jev_choice_budget.py` | `b24b545159586413b6cf8d6e52823b5ce57f8db94a927861dc123ce804eef9f3` |
| `research/jev_choice_runner.py` | `68fc5bb882b777e3bcc6ad340b5d262ba4161c6fc49aefe582ae9223a8e37080` |
| `research/jev_choice_outcomes.py` | `403c9cbae67b8c26a3fad2318baaac32d87aad1a2d1c0389a4f26330b82795a7` |
| `research/jev_choice_evaluation.py` | `2bd5b1be162e624fdee2d2b61da53f7142c1665d025499137accb250192f1209` |

The observer is included because the qualification gate lives in it: a change to
its read pattern silently changes whether the source can qualify.

Recompute with `shasum -a 256 research/jev_*.py` before sealing; the manifest is
void if any digest differs.

## Dry-run qualification (18 December 2026, not the sealed run)

A read-only probe on 18 Dec 15:00–15:30 UTC returned 17/17 on-time states on
three consecutive closes → `qualified`. This proves the gate is reachable; the
formal qualification must still be redone on the three closes immediately before
the January `--first-close`.

It also fixed a real defect: the observer read the decision list once per pair,
and the engine serializes that endpoint (~140 ms per call), so a round cost
~2.4 s and the last pair landed at +20.1 s. One bulk read now covers all 17
pairs in ~255 ms; the worst case is +13.1 s.

## Non-intervention evidence

```bash
grep -nE "order_send|position_close|order_check|trade_|mt5_executor|Mt5Executor|mt5_bridge|Mt5Bridge" research/jev_choice_*.py
# → no matches (NO_ORDER_OR_BROKER_REFERENCES)

grep -n "ctb.db" research/jev_choice_*.py
# → no matches (NO_CTB_DB_REFERENCE)

grep -nE "\.write\(|journal\.write|store\.write" research/jev_choice_*.py
# → no matches (NO_JOURNAL_WRITE)
```

The only direct `ctb` import is `from ctb.forex_choice import choice_probability`, a
pure conversion function with no network or order client. The runner transitively
imports other `ctb` modules (`ctb.kairos.client`, `ctb.ensemble`, `ctb.models`),
none of which carries an order client. The only SQLite connections are `?mode=rw`
handles to the study's own private journals, whose paths the operator supplies;
neither `ctb.db` nor any trading database is opened.

## Operating commands

**Free qualification** (no paid call) — read-only probe against the loopback API.
The probe auto-selects its own three closes, while the paid launch demands the
three closes ending at `--first-close - 15 min`; start the probe exactly one hour
before the intended `--first-close` so the two windows line up:

```bash
.venv/bin/python -m research.jev_forex_observer \
  --market-id mt5:cbd305f6fad56c182f45 \
  --journal data/choice-shadow/observer.db
```

**Paid launch** — do not run until this manifest is sealed. `--store` and
`--budget` are created on the first start and resumed afterwards:

```bash
JEV_CHOICE_SHADOW_APPROVED=1 .venv/bin/python -m research.jev_choice_runner \
  --run-id choice-2027-01 \
  --market-id mt5:cbd305f6fad56c182f45 \
  --journal data/choice-shadow/observer.db \
  --store data/choice-shadow/store.db \
  --budget data/choice-shadow/budget.db \
  --first-close 1799049600 \
  --closes 1
```

**Maturity capture** — a long-lived poller, not a one-shot. Each window is open
only for 30 seconds at `close + 240 min`, so it must run continuously through the
sessions (start it before the first window matures and leave it running):

```bash
.venv/bin/python -m research.jev_choice_outcomes \
  --run-id choice-2027-01 \
  --market-id mt5:cbd305f6fad56c182f45 \
  --store data/choice-shadow/store.db \
  --minutes 1440 --interval 15
```

**Dry inspection** of the store without spending:

```bash
.venv/bin/python -c "from pathlib import Path; from research.jev_choice_shadow import ChoiceShadowStore; \
print([(o.snapshot.symbol, o.prediction.status) for o in ChoiceShadowStore(Path('data/choice-shadow/store.db'), resume=True).read('choice-2027-01')])"
```

**Evaluation** — after the last window has matured:

```bash
.venv/bin/python -m research.jev_choice_evaluation \
  --run-id choice-2027-01 \
  --store data/choice-shadow/store.db \
  --session-dates 2027-01-04,2027-01-05,2027-01-06,2027-01-07,2027-01-08,2027-01-11,2027-01-12,2027-01-13,2027-01-14,2027-01-15,2027-01-18,2027-01-19,2027-01-20,2027-01-21,2027-01-22,2027-01-25,2027-01-26,2027-01-27,2027-01-28,2027-01-29 \
  --closes-at 2027-01-29T21:30:00+00:00
```

**Halt** is `kill` of the runner; `recover_interrupted` runs on the next start.

## Stop conditions

Stop and ask before continuing if:

- the account is not the frozen demo, or any hash above differs;
- the budget latches `halted`, or a `?mode=rw` path is not a study journal;
- `require_qualified` reports `no admissible state on any required close` — that
  means every snapshot is being excluded, most often because the engine runs with
  model drift routed to `hard` (`CTB_DRIFT_ACTION=pause`). Confirm the engine uses
  the default `base` drift action before sealing, or the study silently collects
  nothing;
- coverage is too thin to score (`non_interpretable`).
