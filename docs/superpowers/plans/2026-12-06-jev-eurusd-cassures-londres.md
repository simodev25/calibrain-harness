# Jev — Cassures de Londres Implementation Plan

> **For agentic workers:** exécuter localement avec `superpowers:executing-plans` après revue ; ne pas modifier le moteur. Étapes suivies par cases.

**Goal:** Mesurer si Jev prédit mieux que deux références si la première cassure de Londres tient une heure plus tard.

**Architecture:** Import natif en lecture seule, reconstruction M15/M5, références gelées avant lecture du lot réservé, requêtes sans issue, journal Jev plafonné et vérification hors ligne des scores.

**Tech Stack:** Python, `zoneinfo`, MT5 natif sous Wine, `SystemOneClient`, `BacktestJournal`, pytest.

**Spec:** [Protocole du pilote](../specs/2026-12-06-jev-eurusd-cassures-londres-design.md).

## Global Constraints

- `EURUSD.pro` Last, plages `Europe/London`, 5 janvier–29 mars puis 6 avril–28 juin 2026 inclus ; 60 jours ouvrés réservés, un signal quotidien maximum, pas de remplacement.
- `typesafe/jev-1.14-20261014`, TypeSafe sans retry/fallback, 72 tentatives et 792 792 µUSD maximum. Pas d'appel si couverture insuffisante.
- OANDA TMS démo contrôlé avant/après ; aucun ordre, calendrier, changement de réglages, déploiement, fusion ou push. Nouveaux artefacts seulement sous `data/analyses/2026-12-06-jev-eurusd-cassures-londres/` (`RUN`).

## Review Focus

1. Décalage Londres été/hiver et changement de jour UTC ; les 32 bougies de nuit et le premier signal doivent rester alignés.
2. Une égalité, un trou avant une cassure ou un retour au range avant l'échéance ne doivent pas modifier la définition de l'issue.
3. Aucun label ni horaire absolu ne doit partir vers le fournisseur ; supprimer l'issue ne change pas le dossier d'une cassure valide.
4. Une répétition n'est pas une deuxième observation ; toute tentative, même incertaine, consomme le budget autorisé.
5. Une panne, un manque de données ou un gain non reproduit face à un seul des témoins ne permettent pas de dire « validé ».

### Task 1: Cas et références

**Files:** `RUN/native_london.py`, `RUN/cohort_london.py`, `RUN/test_cohort_london.py`.
**Interfaces:** `session(day: date) -> tuple[int, int, int, int]` (00 h, 08 h, 10 h, 11 h en UTC époch ms), `candidate(m15, m5, day, point) -> dict` avec `status` et, si valide, `at`, `side`, `width`, `distance`, `y`, données closes ; `fit_reference(cases) -> dict` avec `history`, `median`, `near`, `far`.

- [ ] Écrire et exécuter en rouge `test_clock_and_first_close` (08 h Londres = 08 h UTC le 27 mars et 07 h UTC le 30 mars ; une touche à égalité n'est pas une cassure), `test_missing_and_maturity` (trou avant le signal rejeté, pas de remplacement ; égalité à maturité donne `0` ; réintégration suivie d'une clôture au-delà donne `1`), `test_training_only_distance` (médiane à égalité dans le groupe bas, lissage vers l'historique).
- [ ] Importer les M15/M5 en limitant les lectures à 00 h–11 h de Londres, sous garde du compte de l'étude précédente ; convertir les horodatages natifs à l'ouverture en clôtures UTC, vérifier le mode Last et la correspondance M15/M5. Préserver la portion du dimanche UTC appartenant au lundi londonien. Geler `reference.json` et son archive d'entraînement avant d'ouvrir la seconde période.
- [ ] Vérifier les tests en vert, publier les comptes par motif sur les deux périodes, et conserver les signatures des archives. Ne pas appeler si les critères de couverture et de référence ne sont pas atteints.

### Task 2: Dossiers, budget et scoring

**Files:** `RUN/pilot_london.py`, `RUN/verify_london.py`, `RUN/test_pilot_london.py`, `docs/recherche/2026-12-06-jev-eurusd-cassures-londres.md`.
**Interfaces:** `dossier(cas, reference) -> dict` avec `state/questions`, `call_tape(panneau) -> list[dict]` avec `at`, `role`, `input`, `score(pairs) -> dict` avec couverture, Brier, écarts, intervalles, gate.

- [ ] Écrire et exécuter en rouge les tests `test_payload_blind_and_repeat` (même état malgré une issue future inversée, renvoi exact), `test_budget_and_identity` (73ᵉ appel impossible, mauvais modèle arrêté après un seul appel) et `test_score_needs_both_controls` (un seul gain ou une couverture insuffisante ne qualifie pas).
- [ ] Geler dossiers, issue séparée et calendrier des renvois sous SHA-256. Réutiliser `configured_tariff`, la réservation `BacktestJournal` et `SystemOneClient(max_retries=0)` sur un journal neuf. La question doit nommer la borne cassée, et non le prix actuel ; valider la probabilité avec `ctb.kairos.parse.validate`. Vérifier barres, dates, requêtes et tarif hors ligne avant l'envoi.
- [ ] Vérifier les tests en vert puis exécuter une fois si admis ; scorer seuls les cas communs et exclure les renvois. Recalcul indépendant des issues, scores appariés et coûts ; lancer `.venv/bin/python -m pytest -q tests` avec les tests du nouveau dossier. Publier le verdict, les limites, les coûts et le statut démo/Auto-trade sans modification du runtime.

## Journal d'exécution

- [x] Préparation et vérification des deux lots : 30 cassures sur la période des références et 39 sur le lot réservé.
- [x] Arrêt prévu avant l'étape Jev : seuil de 36 cassures non atteint sur les références. Le runner et le scoring n'ont pas été nécessaires ; zéro appel. [Rapport](../../recherche/2026-12-06-jev-eurusd-cassures-londres.md).
