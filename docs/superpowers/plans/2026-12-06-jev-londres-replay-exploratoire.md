# Cassures de Londres — Historical Replay Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans`. Exécution locale demandée sur le test historique immédiat ; aucune activation.

**Goal:** Comparer Jev aux deux témoins entraînés sur des séances antérieures à l'évaluation connue.

**Architecture:** Réutiliser l'exporteur et la reconstruction de Londres. Geler références, dossiers et labels ; vérifier une fois hors ligne, exécuter sous journal, puis scorer les cas communs.

**Tech Stack:** Python, Wine/MT5 lecture seule, `SystemOneClient`, `BacktestJournal`, pytest.

**Spec:** [Replay exploratoire immédiat](../specs/2026-12-06-jev-londres-replay-exploratoire-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-jev-londres-replay-exploratoire/`. Références août–décembre 2025, évaluation janvier–juillet 2026 ; ne pas modifier les archives v2/v3 ni le produit. Plafond 72 appels et 792 792 µUSD. Aucun ordre ni changement du démo, du modèle ou d'Auto-trade.

## Review Focus

1. Date Londres, trous de bougies, égalité au pas courtier et absence de jours 2026 dans les références.
2. Labels séparés du dossier ; le prix relatif est orienté correctement dans les deux sens.
3. Requête altérée et prix/modèle incorrects bloqués ; journal unique, fenêtre technique de 93 jours respectée.
4. Le compteur couvre ensemble l'intégralité des sous-lots ; aucun retry ni appel automatique après erreur.
5. Les deux témoins ont les mêmes cas que Jev ; seuils distincts de couverture et de succès.

### Task 1: Lot et dossiers

- [ ] RED→GREEN `test_separation_and_payload`, `test_partition_is_capped`: aucune date 2026 dans les références ; modifier un label ne modifie pas la question et une cassure baissière a le bon OHLC relatif ; les deux partitions de journal ont au plus 93 jours et aucun chevauchement.
- [ ] `RUN/replay_london.py` : réutiliser la lecture native et la sélection initiale, ajouter `dossier(case, reference)`, `build()` et `locked(sha)`, produire `panel.json` et `outcomes.json` séparés. Geler l'archive 2025 et vérifier le SHA 2026 ; références strictement antérieures, un seul dossier par cas. Si le jeu 2025 est insuffisant, ne lancer aucun appel.

### Task 2: Appels et rapport

- [ ] RED→GREEN `test_stop_identity_and_cap`, `test_both_comparators`: trop d'appels ou identité invalide bloque, victoire contre un seul témoin ne suffit pas.
- [ ] `run()` journalise le lot global une fois sous deux previews successives, périodes réelles de ≤93 jours, un budget commun calculé en amont, un seul client TypeSafe. Les arrêts interrompent l'ensemble. `score()` calcule les écarts et intervalles hors ligne. `RUN/audit_london.py` vérifie indépendamment le lot, la bande, le journal et les scores. Vérifier les tests ciblés et `.venv/bin/python -m pytest -q tests` puis publier `docs/recherche/2026-12-06-jev-londres-replay-exploratoire.md` sans conclure à un gain exécutable.

## Exécution

- [x] Références 64 cas ; 72 cas appariés. Correction de l'encodage avant envoi, du compteur global et du journal partiel, vérification indépendante et 784 tests.
- [x] 72/72 appels valides, 1 771 µUSD confirmés, zéro incertain ; résultat sous les deux seuils. [Rapport](../../recherche/2026-12-06-jev-londres-replay-exploratoire.md).
