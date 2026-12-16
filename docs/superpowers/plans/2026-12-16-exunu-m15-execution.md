# EXUNU M15 Execution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Placer un ordre MT5 démo protégé sur chaque nouvelle confirmation automatique M15 autorisée par les Settings de Calibrain.

**Architecture:** `SmcService` publie l'intention de plan, sans appeler le courtier. `ExunuExecutor` et son journal pilotent l'ordre sous les contrôles communs de Calibrain ; le pont MT5 contrôle indépendamment l'état natif et la réservation de risque avant l'envoi.

**Tech Stack:** Python, SQLite, aiohttp, MCP stdio, API MT5 native, pytest.

**Spec:** `docs/superpowers/specs/2026-12-16-exunu-m15-execution-design.md`

## Global Constraints

- Même identité de compte démo MT5, même réglage Auto-trade et mêmes limites de risque que Calibrain ; pas de chemin d'envoi sans contrôle.
- Un LIMIT natif avec SL et TP1, jamais une conversion en marché ou en STOP ; `cb:EXUNU SMC:<16 hex>` ; expiration à la prochaine clôture M15.
- Aucun ordre manuel, historique, porté, projeté ou confirmé pendant OFF. Aucun renvoi si la réponse native est incertaine.
- Aucun changement de comportement des stratégies existantes hors comptabilisation du risque EXUNU. Préserver les modifications non commitées dans le pont, l'exécuteur et ETH : isoler le lot, inspecter les diffs avant de toucher ces fichiers, ne pas inclure les modifications tierces.

## Review Focus

1. Auto-trade passe OFF pendant l'attente de l'exécuteur ou la synchronisation : aucun nouveau placement ; annulation contrôlée des seuls ordres EXUNU déjà transmis.
2. Deux plans valides arrivent ensemble : le plus récent voit le risque du premier et ne dépasse aucun plafond.
3. Le marché franchit l'entrée entre le calcul et `order_send` : zéro ordre envoyé au marché ni aux anciens niveaux.
4. Crash autour de `order_send` : réconciliation positive ou état incertain ; jamais de renvoi.
5. Un ordre EXUNU est devenu une position pendant une annulation ou un KILL : ne pas annuler une position ni agir sur un ticket étranger ; rapprocher et signaler les éléments non confirmés.

### Task 1: Enregistrer l'intention M15

**Files:** `ctb/smc/service.py`, `ctb/smc/execution.py` (nouveau), `ctb/smc/journal.py`, `tests/test_smc_routes.py`, `tests/test_exunu_execution.py` (nouveau).

**Interfaces:** `ExunuIntent(market_id, symbol, close_ms, direction, entry, stop_loss, take_profit)` ; `request_id` stable par marché, symbole et clôture M15. `SmcService` reçoit un callback optionnel `on_trade_intent(intent)` et un snapshot du marché/Auto-trade, sans dépendance au pont. La réservation du journal est unique par `request_id`.

- [ ] Ajouter `test_only_new_automatic_plan_while_armed_generates_intent` : une confirmation nouvelle donne exactement un intent reprenant SL et TP1 ; analyse manuelle, projection, OFF, report et replay donnent zéro nouvel intent. Ajouter `test_duplicate_and_uncertain_reservations_survive_restart`.
- [ ] Vérifier le rouge avec `.venv/bin/python -m pytest -q tests/test_smc_routes.py tests/test_exunu_execution.py`.
- [ ] Produire l'intention après commit du plan, sur la branche `automatic` seulement, tant que la clôture est fraîche et le plan `pending`. Réserver en SQLite avant toute écriture MT5 ; états `reserved`, `submitted`, `not_submitted`, `uncertain`, `filled`, `cancelled`, `expired`, avec preuve du rapprochement.
- [ ] Relancer les tests SMC et commiter uniquement les changements de la tâche.

### Task 2: Placer un LIMIT protégé et comptabiliser le risque

**Files:** `ctb/broker/mt5_bridge.py`, `scripts/mt5_mcp_server.py`, `ctb/broker/mt5_executor.py`, `ctb/smc/execution.py`, `tests/test_mt5_bridge.py`, `tests/test_exunu_execution.py`.

**Interfaces:** `ExunuExecutor.submit(intent)` ; RPC dédié `place_exunu_pending` recevant le compte attendu, l'intention normalisée et les limites vivantes. Il répond `submitted` avec ticket et commentaire, `not_submitted` avant tout appel à `order_send`, ou `uncertain`. Ne pas élargir le `place_pending` STOP de Gold. Le contrôle commun doit exposer aux autres voies l'exposition EXUNU vérifiée ; une réservation non résolue ne doit pas être ignorée.

- [ ] Dans les fake SDK, vérifier `BUY_LIMIT`/`SELL_LIMIT`, `TRADE_ACTION_PENDING`, `sl`, `tp`, commentaire stable et expiration `close_ms + 900_000`. Tester les niveaux après arrondi, une entrée franchie au dernier `order_check`, une réponse native ambiguë ou `PLACED`, un compte réel/différent et l'absence de capacité d'expiration.
- [ ] Dans `test_sizes_at_native_limit_and_reads_current_settings`, vérifier que le calcul en devise du compte part de l'entrée LIMIT, arrondit les lots vers le bas et refuse sous le lot minimum. Tester limites de risque, marge, spread, perte quotidienne, calendrier, short, plafond par côté et collision de symbole. Dans `test_second_intent_sees_reserved_pending_risk`, vérifier le refus du deuxième envoi si l'autre réservation atteint le plafond ; tester le même plafond pour une entrée des voies coexistantes.
- [ ] Vérifier le rouge avec `.venv/bin/python -m pytest -q tests/test_mt5_bridge.py tests/test_mt5_executor.py tests/test_exunu_execution.py`.
- [ ] Implémenter sous verrou d'entrée Calibrain et verrou natif du pont : compte démo revérifié, photographie exacte des positions **et** ordres, préparation et valorisation au prix arrondi, `order_check`, dernière vérification de l'entrée et de l'exposition, envoi protégé. Rendre explicite dans les contrats existants l'exposition EXUNU et mettre à jour le contrôle de toute voie d'ouverture qui l'ignorerait. Ne toucher ni les tickets existants ni les conventions d'identité des autres routes.
- [ ] Faire passer la suite ciblée, ainsi que les tests Scraper et ETH qui touchent au risque. Commiter séparément.

### Task 3: Arrêt, réconciliation et validation de la release

**Files:** `ctb/server.py`, `ctb/engine.py`, `ctb/smc/execution.py`, `ctb/smc/journal.py`, `tests/test_exunu_execution.py`, `tests/browser_smc_analysis.py`.

**Interfaces:** `ExunuExecutor.cancel_pending(reason)` et `ExunuExecutor.reconcile()` utilisent uniquement le compte et l'identité journalisés. Si le ticket s'est rempli entre lecture et annulation, rapprocher la position et n'appliquer aucune fermeture hors KILL. Le journal d'événements Calibrain expose refus, soumission, annulation et incertitude.

- [ ] Ajouter les tests du OFF en cours de synchronisation, de l'annulation des seuls tickets étiquetés, du plan invalidé, de la relecture d'un fill après redémarrage, du KILL et du défaut de permission native. Vérifier que OFF → ON ne rejoue rien et que le bouton `New analysis` n'a aucun effet d'exécution.
- [ ] Vérifier le rouge avec `.venv/bin/python -m pytest -q tests/test_exunu_execution.py`.
- [ ] Brancher la consommation de l'intention au cycle de vie serveur ; doubler le contrôle Auto-trade juste avant réservation et envoi. Réconcilier avant activation et au besoin sur arrêt. Utiliser uniquement des annulations strictement attribuées au compte et au commentaire ; exposer les refus, incertitudes et expositions non résolues dans les événements plutôt que les masquer.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests`, `.venv/bin/python tests/browser_smc_analysis.py`, `npm test` et `npm run build`. Dans le scénario navigateur, vérifier qu'un plan M15 simulé produit un unique ordre natif simulé quand ON et aucun quand OFF. Réaliser la revue de branche.
- [ ] Préparer la release locale et vérifier l'interpréteur ARM64, le compte, le pont et les paramètres avant le redémarrage. Vérifier après démarrage le même compte, les anciens tickets, Auto-trade préservé et les capacités EXUNU. Aucun ordre réel ou synthétique envoyé au courtier comme test. Conserver les changements localement, sans push ni fusion.
