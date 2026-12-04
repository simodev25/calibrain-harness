# Backtest Jev : cadences du Monitor — plan d’implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ajouter M1 et H1 aux cadences de décision du Backtest, à côté de M5 et M15.

**Architecture:** Publier le catalogue à partir de `TF_PROFILES`; garder l’historique, le worker et le lecteur séparés du live. La limite M1 est vérifiée à la saisie et côté serveur.

**Tech Stack:** Python/SQLite/aiohttp, Next.js/React/TypeScript, tests pytest/Node/Playwright.

**Spec:** [Cadences du Monitor](../specs/2026-12-04-jev-backtest-monitor-cadences-design.md).

## Contraintes

- **M1 : au maximum 7 jours UTC inclusifs** ; M5/M15/H1 : 93 jours comme auparavant.
- Réutiliser `TF_PROFILES`, isoler le manifeste, ne modifier ni le Monitor ni Auto-trade.
- Aperçu et replay sans frais ; aucun plafond serveur augmenté.
- Même style, aucune dépendance nouvelle, aucune modification du déploiement en cours.

## Points de revue

- Huit jours M1 ne déclenchent même pas de lecture historique.
- La première décision M1 peut s’appuyer sur les bougies d’avant la période si elles sont fiables.
- L’archive M1 inclut déjà ses bougies de sortie : pas de doublon après le dernier jour.
- H1 ne révèle pas une bougie partiellement clôturée.
- Passer d’un aperçu H1 à M1 invalide l’ancien budget et explique les dates trop longues sans les modifier.
- Sur un instrument ouvert en continu, 7 jours M1 peuvent excéder le plafond serveur de 10 000 appels : distinguer instants candidats et maximum autorisé, sans étendre le plafond ni masquer qu’un run peut rester partiel (lot 2).

### 1. Contrat serveur, historique et replay

**Fichiers :** `ctb/backtest/history.py`, `ctb/backtest/routes.py`, `ctb/backtest/playback.py`, `tests/test_backtest_history.py`, `tests/test_backtest_playback.py`, `tests/test_backtest_routes.py`.

**Interfaces :** `HistoryRequest` accepte les clés `("1", "5", "15", "60")` de `TF_PROFILES`. `GET /api/backtests/catalog` garde `timeframes` et ajoute `max_days_by_timeframe` et `horizon_minutes_by_timeframe`; valeurs respectives `{1:7,5:93,15:93,60:93}` et `{1:30,5:120,15:240,60:720}`.

- [ ] Ajouter des tests : M1 7 jours accepté, 8 jours rejeté avant import, H1 93 jours accepté, H4 non proposé. Vérifier les quatre profils dans le catalogue et les valeurs de manifeste, sans mutation du réglage source.
- [ ] Ajouter une fixture M1 avec au moins 59 bougies clôturées avant le début : la première décision à la borne est possible, les bougies de préparation ne deviennent pas des appels. Tester les mêmes bornes en H1. Tester les fenêtres de ticks adjacentes : une réponse frontière ne prouve pas une minute non couverte.
- [ ] Ajouter une fixture de replay M1 qui traverse la fin de période, un seul chandelier par timestamp, et une fixture H1 avec une sortie à `+30 min` du dernier chandelier complet.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_backtest_{history,playback,routes}.py` et constater le rouge.
- [ ] Appliquer les limites à `HistoryRequest`, alimenter le catalogue depuis les profils existants et importer au plus 7 jours supplémentaires de préparation M1 (bornés par `warmup_days`) uniquement pour M1. Pour les instants M1 contigus, grouper les lectures de ticks dans des fenêtres d’au plus cinq minutes, sans déduire une minute non couverte d’un échec ou d’une réponse incomplète ; repli sur la minute si nécessaire. Pour M1, afficher l’archive native sans réagréger ses bougies de sortie ; pour H1, conserver l’agrégation des M1 contiguës et clôturées.
- [ ] Vérifier à nouveau les tests ciblés, y compris les régressions DST, routes et isolation.

### 2. Sélecteur et informations de budget

**Fichiers :** `web-next/lib/backtest.ts`, `web-next/components/Backtest.tsx`, `web-next/components/BacktestReplay.tsx`, `web-next/tests/backtest.cjs`, `tests/browser_backtest.py`, `README.md`.

**Interfaces :** `DecisionTimeframe = "1" | "5" | "15" | "60"` ; `decisionTimeframeLabel()` rend `M1`, `M5`, `M15`, `H1`. Les dates de début et fin restent explicites et inclusives UTC.

- [ ] Tester les quatre options publiées et le libellé H1, la limite M1 à 7 jours (exactement 7 valide, 8 invalide) et l’invalidation d’un aperçu H1 lors du passage en M1. Tester un aperçu avec 10 080 candidats et 10 000 appels autorisés.
- [ ] Mettre à jour la fixture navigateur pour vérifier les horizons affichés, l’absence de POST hors limites et l’absence de modification du réglage Monitor.
- [ ] Constater le rouge des nouveaux tests, puis alimenter le sélecteur avec le catalogue du serveur. Afficher l’horizon par défaut à côté de la cadence et le message de limite M1 près des dates. Garder les dates, désactiver l’aperçu hors limite, sans ajouter de réglage live.
- [ ] Vérifier `.venv/bin/python -m pytest -q tests`, `npm test`, `npm run build`, le fixture navigateur aux tailles 1440/900/390 et `git diff --check` sur les fichiers concernés. Laisser `8800` inchangé.

## Journal d’exécution

- Ruling: conserver la branche actuelle et les changements locaux existants. Aucun déploiement.
- Lot 1 : cinq cas ciblés constatés en échec avant le support de M1/H1 ; 50 tests de backtest passent après câblage.
- Lot 2 : test Node rouge sur les nouvelles cadences et le budget ; le fixture navigateur sur l’ancien export échoue au choix de H1. Les 89 tests web passent sur l’implémentation.
- Ruling: rendre le maximum API affiché cohérent avec les plafonds d’appels et de coût du serveur ; afficher les deux comptes lorsque la prévisualisation comporte plus d’instants que le plafond ne permet d’appels.
- Le navigateur confirme aux trois largeurs que passer de H1 à M1 invalide l’aperçu, garde les dates, refuse neuf jours et réactive l’aperçu à sept jours, sans modifier la cadence du Monitor.
- Vérification complète : 729 tests Python, 89 tests web, export statique ; tests navigateur sur le même export à 1440/900/390 px. Terminal `8800` inchangé.
- Revue finale : deux régressions H1 reproduites avant correction et couvertes par des tests. La fin du replay suit la grille horaire du broker (y compris les demi-heures UTC), et l’import M1 de sortie est prolongé d’après l’horizon maximum réellement autorisé par le manifeste figé.
- Vérification après correction : 731 tests Python et 89 tests web. Le déploiement `8800` n’a pas changé.
