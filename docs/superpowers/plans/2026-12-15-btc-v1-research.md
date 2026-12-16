# BTC V1 research Implementation Plan

> Exécution directe, hors ligne. Aucun ordre, aucun commit, aucun push.
> Spec : `docs/superpowers/specs/2026-12-15-btc-v1-research-design.md`.

**Goal:** décider sur preuves si BTCUSD peut porter une V1 défendable, et en
figer la spécification + le protocole prospectif, ou produire un rejet explicite.
**Architecture:** harnais de mesure gelé (`research/btc_v1/`) au-dessus du
replay de clone existant ; aucune écriture courtier.
**Tech Stack:** Python, ticks archivés `data/tick-cache/BTCUSD`, pytest.

## Contraintes globales

- Mesure seule. Pas d'ordre, pas de changement de route, pas de déploiement.
- Juger le R **net après coûts** et le **retour signé** entrée→sortie.
- Aucun paramètre choisi sur la fenêtre d'évaluation. Purge + embargo entre
  entraînement et évaluation.
- Ne pas modifier le code partagé de production ; le chantier vit dans
  `research/btc_v1/`.

## Tâches

- [x] **T0 — Socle.** Reproduit à l'identique (2025 +70,958 R ; 2026 +123,056 R).
- [x] **T1 — Robustesse.** 9/10 déciles, 19/23 mois, 4/4 moteurs, 5/5 jours,
  DD −12,1 R, top-5 = 9,4 % du net. Livrable : `stability.json`.
- [x] **T2 — Régimes.** Aucun seau négatif ; plus fort en volatilité haute.
  Livrable : `regimes.json`.
- [x] **T3 — Sensibilité.** Aucune perturbation n'améliore entraînement ET
  évaluation. Livrable : `sensitivity.json`.
- [x] **T4 — Hypothèses.** Registre livré (gpt-6.2-sol) :
  `2026-12-15-btc-v1-hypotheses.md`.
- [x] **T5 — Exécution.** B0 +194,7 R / B1 corrigé −83,2 R (même cohorte
  appariée) ; le glissement mesuré croît avec Δt → témoin, pas borne.
  Livrables : `fill_realism_full.json`, `tick_density.json`, `gate_replay.json`.
- [x] **T5 — Rapport.** `docs/scraper-btc-v1-research-report.md`.
  Verdict : **rejet au titre des critères gelés**.
- [x] **T6 — Revue adverse.** `2026-12-15-btc-v1-adversarial-review.md` ;
  trois bugs de mesure corrigés, rapport corrigé, oracle synthétique ajouté.
- [ ] **H05 (ablation trailing).** En cours.



## Vérification

- Chaque phase écrit un JSON reproductible + un test qui fixe un chiffre clé.
- Le rapport final cite les chiffres mesurés, pas des impressions.
