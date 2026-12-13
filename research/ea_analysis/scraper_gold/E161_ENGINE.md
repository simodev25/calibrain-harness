# E161 — moteur autonome porté dans le paquet

## Ce qui est livré

`research/ea_analysis/scraper_gold/engine.py` : moteur A/B/C/D autonome, hors
ligne, déterministe. Il ne lit qu'un flux de cotations et un carnet H1 causal ;
jamais une date, un ticket ou un rapport natif. Il expose `replay(rows, ...)`
(trace ordonnée + solde) et une CLI (`python -m ...engine`).

Règles portées, chacune avec son test : occupation B/D par sens, revue C/D
consommée seulement en cas d'action, seuils de spread C/D ≤ 79, nettoyage
férié à 18:00 sur une **table de dates en entrée**, aucune pose le week-end,
créneau de minuit = 00:05, pivot B achat par la clôture Bid précédente,
échéances C puis D retirées dans l'ordre du carnet (D avant B).

## Preuve

- `tests/test_scraper_gold_engine.py` : six tests synthétiques (week-end,
  minuit, seuil C/D, occupation par sens, férié, créneau) plus un test de
  **parité native** sur SG-REF-2.
- Le test de parité exige `trace == référence native` **et** le solde exact
  **22 262,74 USD**. Il est ignoré proprement si l'installation dédiée ou les
  archives scellées sont absentes.
- Suite complète : **1 216 réussis, 2 ignorés**.

## Reste à faire (plan, phase 3 → 5)

1. Contrôler la dépendance E84 au temps réel (deux passages identiques qui
   divergent en mai) et le nettoyage férié/sensible à la vitesse.
2. Isoler le refus B `10019` à froid et le silence à chaud.
3. Rejouer les archives de régression via `engine.py` et consigner les écarts.
4. Sceller deux passages natifs identiques sur la période réservée **SG-V1**,
   puis comparer le rejeu autonome : zéro écart, soldes compris.
5. Intégrer Scraper Gold dans Backtest (API `scraper-gold`, écran, tests
   rouges/verts, parcours navigateur) et documenter.

**Contrôle qualité — OpenCode, 12/12/2026.** Portage en TDD (rouge → vert),
parité native vérifiée par empreinte. SG‑V1 et Backtest inchangés.
