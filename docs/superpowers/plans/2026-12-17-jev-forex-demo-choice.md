# Jev Forex Demo Choice Pilot Implementation Plan

> Execute inline on the existing feature branch; leave existing research and runtime files intact.

**Goal:** Activate `choice-margin-v1` on the existing Forex demo route and distinguish suppressed entries from actual demo fills.

**Architecture:** Keep the primary prompt and policy as the control. If they would send an automatic entry, ask the dated Jev model one additional sanitized `choice` question. Apply the result only as a veto, using the existing direction margin; it cannot originate or reverse a trade. Record the original action and the result separately from calibrated forecasts.

**Tech Stack:** Python, aiohttp, SQLite, MT5 (existing executor only).

**Spec:** [conversion contract](../specs/2026-12-17-jev-forex-choice-conversion.md). This operational pilot replaces waiting for the January experiment; its fills are not the locked A/B/C study and do not establish an unbiased performance comparison.

## Global Constraints

- Flag off by default, pinned to the existing OANDA TMS demo identity, 17 Jev 1.14 Forex pairs, M15/240 min, automatic entries only. Verify identity before asking and before any allowed entry; keep the existing fresh broker and executor checks. No forced ticket.
- Preserve primary forecasts, bracket, risk, guards, exploration settings, exits and Auto-trade. Other routes, including Gold and ETH V1, are untouched.
- TypeSafe only, dated model, one bounded request per pair/bar, no retry/fallback, 12,000 bytes max, 3,400 attempts/3.40 USD reserve. Failed, late or unknown evidence cannot allow an entry; cost/route uncertainty stops the pilot's requests.
- On demo rollout, stage from the exact running release, verify config equivalence, keep old release available for immediate rollback, preserve Auto-trade through existing broker checks. Do not run `run_scraper.sh`, merge or push.

## Review Focus

Wrong account or stale check; race at the entry deadline; malformed or truncated response; duplicate request after restart; leaked fields and unintended route/exit changes; restart differences to the existing runtime.

- [x] Common frozen conversion and production transport: prove payload and response cases in offline tests.
- [x] Durable budget and engine veto: single question and restart-safe reservation, no authorization expansion, unchanged other routes and published metadata. Review: recheck account and drift after the extra await and reject a stale signal at native submission. Targeted verification: 137 passed.
- [x] Verify a single sanitized synthetic request on the exact route before demo activation. TypeSafe accepted the dated model at USD 0.00002121; no order or market payload was involved.
- [x] Full suite on the final candidate: 1,933 passed, seven skipped; no failures.
- [x] Activate only on verified demo and restore/check Auto-trade. Local release `data/deploy-forex-choice.n3zrajns/release`; unchanged rollback release `data/deploy-exunu-risk.6PdOt5U3/release`. Deployment verified at 11:10 UTC: same MT5 terminals, same runtime settings and run, pilot configured and native expiry available, Auto-trade ON.
- [ ] Observe the first naturally occurring pilot decision; no forced entry. At 11:16 UTC, the 11:15 close had produced decisions on all 17 pairs, all flat before the pilot gate (15 had no market event). The pilot remained configured on the verified demo account, Auto-trade ON; no pilot request or linked fill was recorded.

## Observation after rollout

`GET /api/overview` reports the configured version and whether the bridge supports native expiry. The ordinary decisions journal contains an optional `forex_choice` receipt (`baseline_action`, `baseline_strict_action`, `baseline_exploration`, historic and corrected probabilities, pass/veto, reason status and verified call cost). Join decisions to actual demo fills with `trades.decision_id` and separate broker refusals from model vetoes. Don't infer a fill from `pass`, or a rejection from the absence of a candidate. The private `*.forex-choice-v1.sqlite3` ledger is append-only for reservations (cost settled once); an uncertain attempt blocks further requests without switching back to the original entry automatically. The pilot does not use the January experiment's holdout or labels.

## Commentaire des nouvelles entrées Jev

Sur les 17 paires Forex du pilote effectivement routées vers Jev, ajouter `:Jev` au commentaire d'ouverture MT5. Conserver la référence propriétaire `cb:<20 hex>` et calculer le même commentaire à partir de l'identifiant de requête dans le journal et le pont. Un identifiant `jev:<uuid>` identifie les nouvelles requêtes ; les anciens identifiants, les entrées non Jev et les autres stratégies gardent leur commentaire actuel. Aucun changement de règles de trading ni de tickets existants.

- [x] Tests rouges puis verts : routage du libellé Jev uniquement sur les entrées visées, commentaire identique dans le journal et chez le broker simulé, rapprochement après réponse perdue, prévention des doublons et compatibilité des anciens commentaires. 140 tests ciblés réussis ; aucun ordre MT5 pour ces tests.
- [x] Suite complète : 1 935 réussis, 7 ignorés. Release locale `data/deploy-jev-comment.bweqtda3/release` vérifiée sur le même compte démo, mêmes réglages et même terminal, Auto-trade ON. L’ancienne release `data/deploy-forex-choice.n3zrajns/release` reste disponible. La première tentative de redémarrage a été annulée par le délai de vérification côté client ; la bascule suivante a préservé le réglage après vérification.
- [ ] Observer le premier ordre démo naturellement ouvert avec `:Jev` dans son commentaire MT5. Testé sur le pont simulé et le journal local ; aucun ordre forcé pour vérifier l’affichage courtier.
