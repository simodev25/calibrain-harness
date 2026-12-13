# EUR/USD USD/CAD confirmation Implementation Plan

> **For agentic workers:** exécution locale avec `superpowers:executing-plans`. Suivre les cases dans l'ordre ; aucun appel Jev avant le gel complet et la vérification.

**Goal:** Confirmer sur un lot neuf si le signal USD/CAD 60 min améliore la prévision directionnelle de Jev pour EUR/USD à une heure.

**Architecture:** Réutiliser l'infrastructure du pilote (garde MT5, `dossiers`, `outcome_record`, `dispatch`). Ajouter une fenêtre d'entraînement de références, geler un panneau à deux bras, exécuter une fois, puis vérifier et scorer.

**Tech Stack:** Python 3.12, MT5 natif sous Wine, NumPy/SciPy/pandas isolés, `SystemOneClient`, `BacktestJournal`, pytest.

**Spec:** [Protocole](../specs/2026-12-06-jev-usdcad-direction-confirmation-design.md).

## Global Constraints

- Réservation 5 janvier–30 mars 2026 exclusif ; entraînement références 1er septembre 2025–5 janvier 2026. 120 créneaux, 252 tentatives, 2 774 772 µUSD. Modèle `typesafe/jev-1.14-20261014`, sans retry ni fallback.
- Signal gelé USDCAD.pro 60 min, centre `−0.09069374477880555`, échelle `6.573719330814375`, aucun réexamen.
- OANDA TMS démo en lecture seule ; aucun ordre, changement Jev/Auto-trade/moteur, déploiement, fusion ou push. Nouveaux fichiers sous `data/analyses/2026-12-06-jev-usdcad-direction-confirmation/`.

## Review Focus

1. Barres à l'ouverture, trous et passage d'heure d'hiver : ne jamais compter un rendement indisponible.
2. Références entraînées seulement sur la fenêtre antérieure, jamais sur le lot réservé.
3. Dossiers A/B identiques hors l'ajout annoncé ; aucune date, aucun niveau absolu, aucun label ; renvois identiques octet pour octet.
4. Une tentative par requête, borne et identité respectées, aucune 253ᵉ tentative.
5. Seuls les doublets complets comptent ; couverture manquante non transformée en performance.

### Task 1: Archives et références

**Fichiers :** `RUN/history.py`, `RUN/reference.py`, `RUN/test_reference.py`.

- [ ] Écrire `test_train_separation_and_frozen_signal`: une fenêtre du lot réservé n'entre jamais dans l'entraînement des références ; le signal gelé provient de la découverte du pilote et n'est pas resélectionné. Lancer et constater le rouge.
- [ ] Importer les M15 de la fenêtre d'entraînement puis du lot réservé via `history.fetch` du pilote, sous garde du compte. Entraîner `ctb.forex_direction.fit` et la fréquence par heure sur l'entraînement ; figer `train-chart.json.gz`, `confirm-chart.json.gz` et `reference.json`. Vérifier les SHA et l'absence d'issue du lot réservé dans l'entraînement.

### Task 2: Panneau gelé à deux bras

**Fichiers :** `RUN/panel.py`, `RUN/test_panel.py`.

- [ ] Écrire `test_two_arms_and_no_leak`: `B − intermarket == A`, question identique, pas de date ni niveau absolu, renvois identiques, 120 créneaux figés. Lancer et constater le rouge.
- [ ] Construire A et B via `pilot_panel.dossiers` (score FlyTrader neutre), vérifier les labels sur les M5 natives, geler `outcomes.json` puis `frozen-panel.json` avec `sources`, `repeats`, `admitted`. Rejouer les tests en vert ; si moins de 100 fenêtres sur 10 semaines, ne pas appeler.

### Task 3: Appels, scores et rapport

**Fichiers :** `RUN/run_jev.py`, `RUN/score.py`, `RUN/verify.py`, `RUN/test_run.py`, `docs/recherche/2026-12-06-jev-usdcad-direction-confirmation.md`.

- [ ] Écrire `test_bound_identity_and_missing_pair`: 253ᵉ tentative bloquée, hash modifié bloqué, doublet incomplet retiré des comparaisons. Lancer et constater le rouge.
- [ ] Réutiliser `outcome_record`/`dispatch` du pilote pour deux bras + renvois, `SystemOneClient(max_retries=0)`, `BacktestJournal` en fichier neuf. Vérifier démo, Jev, Auto-trade ; exécuter une fois ; réconcilier coûts.
- [ ] Calculer Brier et différences A/B/fréquence/local, intervalles par semaine, stabilité des renvois ; vérifier indépendamment panneau, journal, coûts et intervalles ; lancer `.venv/bin/python -m pytest -q tests` et les tests du dossier. Rédiger le rapport selon les seuils de la spec, sans recommandation opérationnelle si la confirmation complète n'est pas atteinte.
