# EUR/USD M1 Direction — Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans`; only new local research artifacts.

**Goal:** Mesurer si les dernières bougies M1 ajoutent une information directionnelle à EUR/USD +15 min.

**Architecture:** Exporter un lot natif en lecture seule, former le même panel pour les deux entrées, entraîner et geler les modèles puis mesurer les écarts appariés sur le test filtré.

**Tech Stack:** Python local, SDK MT5 Wine, NumPy/SciPy/scikit-learn CPU, pytest.

**Spec:** [EUR/USD M1](../specs/2026-12-06-forex-local-m1-direction-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-forex-local-m1-direction/`. Dates, horaires, cible, frais, filtre et chiffres de la spec ; 0 appel modèle, ordre, changement de réglage, fusion ou push.

## Review Focus

1. Aucune minute postérieure à `t`, pas de comblement, correspondance M1/M15.
2. Horloge de courtier, coutures du SDK et quotes Bid/Ask futures pour les labels uniquement.
3. Même cohorte pour tous, filtre indépendant des labels, verrou antérieur au test.
4. `aucun` n'est pas direction ; probabilités et seuils appariés, faible couverture inconclusive.
5. Sources, modèles, filtre et calculs reproduits hors ligne.

### Task 1: Import et cohorte

- [x] RED→GREEN `test_closed_minutes`, `test_evaluation_slots_are_separate`, `test_move_filter_does_not_use_labels`.
- [x] `RUN/data_m1.py`: `minute_features(m1, m15, at, point)`, `rows(doc, split)`, `selected_indices(rows, p_move)`. Réutiliser `snapshot`/`label` et heures [07:00,16:00). `RUN/native_m1.py` vérifie démo/point/horloge et réutilise `quote_path` avec coupures en secondes entières; archive de test porte l'empreinte du verrou et des sources.
- [x] Exécuter les tests ciblés, importer train, vérifier la couverture ; aucun test avant le gel.

### Task 2: Fit, mesure et audit

- [x] RED→GREEN `test_directional_gate`, `test_no_pass_without_each_control`. `RUN/model_m1.py`: `train()` et `evaluate(hash)` ; sceller les deux modèles et l'identité du filtre. Résultat Brier conditionnel apparié, intervalle hebdomadaire et décision. `RUN/audit_m1.py` recalcule dates, fenêtres, labels, probabilités archivées, choix du filtre et écarts ; aucune inférence de P&L.
- [x] Tester, geler, importer le lot test, évaluer une fois puis auditer. Suite dépôt et ciblée, rapport dans `docs/recherche/2026-12-06-forex-local-m1-direction.md`. Aucun déploiement.

## Exécution

- [x] Entraînement non admissible sur le créneau du soir : 38 cas directionnels (minimum 100), couverture 57,5 % (minimum 70 %), audit reproduit. Aucun fit ni import du test. [Rapport](../../recherche/2026-12-06-forex-local-m1-direction.md).
- [x] Créneau du soir écarté (sonde lecture seule : 82,5 % de fills et 11,6 % de cas directionnels) ; nouveau lot réservé 00:00–06:45 UTC, non chevauchant le modèle de jour. Préflight du nombre de labels avant tout entraînement.
- [x] Lot de nuit 00:00–06:45 non admissible : 514/840 (61,2 %), 53 directionnels (24/29) ; hors journée le taux directionnel est ≈10–11 %, aucun créneau non chevauchant n'atteint 100 labels. [Rapport](../../recherche/2026-12-06-forex-local-m1-direction.md).
- [x] Créneau de jour 07:00–15:45 UTC retenu par l'utilisateur comme **exploratoire** (chevauche le premier modèle). Admission 938/1080 (86,9 %), 238 directionnels. Deux logistiques gelées (M15, M15+M1), test importé sous l'empreinte du gel, évalué une fois.
- [x] **Verdict : non démontré.** Test filtré 357 fenêtres, 140 directionnels (61/79). Brier M15+M1 **0,26351** vs M15 **0,26063**, constante 0,5 **0,25000**, horaire **0,25066** ; les trois écarts sont négatifs, bornes inférieures < 0. Aucun fit ni backtest supplémentaire, aucun ordre. Audit reproduit et **786 tests**. [Rapport](../../recherche/2026-12-06-forex-local-m1-direction.md).
