# Choice Margin Targeted Shadow — run manifest (**unsealed**)

**This manifest is not sealed.** While it carries this note, no paid call is
authorized. It is sealed only after the source proves three consecutive closes
at `>=16/17` timely states, the demo identity is reverified, the file hashes
below still match, and the operator separately sets `JEV_CHOICE_SHADOW_APPROVED=1`.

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
| `research/jev_choice_shadow.py` | `d8ee57f3c1dd723de1e5b63b648af8628222a390665e2f3ccbadae8c8bbf53da` |
| `research/jev_choice_budget.py` | `3fb46146c2e81b61aec1174c76ddce81eda5266cfdb30b5212d6c9486cfd0bcd` |
| `research/jev_choice_runner.py` | `74685dc9c951240ac0ca808e7e97dcd4c3d5c4e9b983cf469f3e5305f2040091` |
| `research/jev_choice_outcomes.py` | `f073b81830c85844b9d28b73fd5d001aa568738f794143f71521c3dbe4b7459d` |
| `research/jev_choice_evaluation.py` | `25e3c80c0ea371e36b4858761289e18bb380a01790b299b695d40c658e3e2bdd` |

Code commit at freeze time: `c5062e0`.

## Non-intervention evidence

```bash
grep -nE "order_send|position_close|order_check|trade_|mt5_executor|Mt5Executor|mt5_bridge|Mt5Bridge" research/jev_choice_*.py
# → no matches (NO_ORDER_OR_BROKER_REFERENCES)

grep -n "ctb.db" research/jev_choice_*.py
# → no matches (NO_CTB_DB_REFERENCE)

grep -nE "\.write\(|journal\.write|store\.write" research/jev_choice_*.py
# → no matches (NO_JOURNAL_WRITE)
```

The only `ctb` import is `from ctb.forex_choice import choice_probability`, a pure
conversion function with no network or order client. The only SQLite connections
are `?mode=rw` handles to the study's own private journals, whose paths the
operator supplies; neither `ctb.db` nor any trading database is opened.

## Operating commands

Free qualification (no paid call) — read-only probe against the loopback API:

```bash
.venv/bin/python -m research.jev_forex_observer \
  --market-id mt5:cbd305f6fad56c182f45 \
  --journal data/choice-shadow/observer.db
```

Dry inspection of a store without spending:

```bash
.venv/bin/python -c "from pathlib import Path; from research.jev_choice_shadow import ChoiceShadowStore; \
print([ (o.snapshot.symbol, o.prediction.status) for o in ChoiceShadowStore(Path('data/choice-shadow/store.db'), resume=True).read('choice-2027-01')])"
```

Paid launch — **do not run until this manifest is sealed**:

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

Maturity capture and evaluation run after the last window matures; halt is
`kill` of the runner, then `recover_interrupted` on the next start.

## Stop conditions

Stop and ask before continuing if: the account is not the frozen demo, any hash
differs, the budget latches `halted`, a `?mode=rw` path is not a study journal,
or coverage is too thin to score.
