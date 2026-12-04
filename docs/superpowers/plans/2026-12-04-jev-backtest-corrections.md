# Corrections du backtest Jev — plan d’implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rendre l’aperçu utilisable autour du changement d’heure et les rapports et reprises fiables.

**Architecture:** Conserver le bridge MT5 en lecture seule et la séparation entre le moteur live, le journal et le fournisseur du backtest. Réparer chaque contrat au point où la panne ou l’ambiguïté se produit.

**Tech Stack:** Python/asyncio, aiohttp, SQLite, MT5 MCP, TypeScript/React.

**Spec:** [Corrections du backtest Jev](../specs/2026-12-04-jev-backtest-corrections-design.md)

## Contraintes

- Aucun changement live, appel payant ni déploiement ; ne pas toucher au suivi des refus.
- Ruling: déploiement local sur `8800` autorisé après approbation de l’utilisateur, compte démo vérifié et Auto-trade préservé. Aucun appel payant pour la recette ; retour possible à la version actuellement servie.
- Pas de conversion d’une heure incertaine en heure supposée certaine, ni de migration destructive des runs.
- Garder séparés le score au prix de décision et le P&L simulé après latence.

## Points de revue

- Une borne de préparation tombe dans le pli du 25 octobre alors que la période visible est en décembre.
- SQLite rejette une base illisible au démarrage ; le terminal et sa session principale restent actifs.
- Une reprise après interruption conserve le statut de contrôle ; une période de réglage d’un autre run suffit à contaminer le contrôle.
- Un budget épuisé avant le contrôle ne produit pas un rendement nul ; un contrôle observé mais flat le peut.
- Un changement à chaud de modèle n’affecte ni la reprise ni le plafond du run précédent.

### 1. Import MT5 aux changements d’heure

**Fichiers :** `ctb/backtest/history.py`, `tests/test_backtest_history.py`.

- [ ] Ajouter `test_fall_back_ambiguous_warmup_bound_keeps_reliable_history` : pour du 27 novembre au 3 décembre 2026 avec 45 jours de préparation et `Europe/Warsaw`, l’aperçu garde les bougies valides, exclut les heures ambigües et expose un avertissement. Ajouter un cas de `RuntimeError` non temporelle qui doit encore échouer.
- [ ] Exécuter `pytest -q tests/test_backtest_history.py` et constater le rouge.
- [ ] Dans `freeze_history`, planifier les requêtes à bornes certaines à partir du fuseau vérifié ; préserver les suffixes valides du bridge et représenter les trous sans interpolation. Ne pas changer la voie live de lecture.
- [ ] Vérifier `tests/test_backtest_history.py`, `tests/test_mt5_clock.py`, `tests/test_mt5_bridge.py`.

### 2. Isolation de l’amorçage

**Fichiers :** `ctb/server.py`, `ctb/backtest/journal.py`, `tests/test_backtest_integration.py`.

- [ ] Ajouter `test_corrupt_backtest_db_does_not_prevent_app_start` : faux moteur, base de backtest non SQLite, `/api/backtests/catalog` répond `503 backtest_unavailable` mais l’application démarre et clôt proprement ses sessions.
- [ ] Constater l’échec puis isoler les erreurs `sqlite3.Error` de l’ouverture du journal dans `make_app` et fermer toute connexion SQLite partiellement initialisée.
- [ ] Vérifier `pytest -q tests/test_backtest_integration.py`.

### 3. Contrôle, couverture et libellés de rapport

**Fichiers :** `ctb/backtest/{journal,replay,report}.py`, `web-next/{components/Backtest.tsx,lib/backtest.ts,tests/backtest.cjs}`, `tests/test_backtest_{integration,report}.py`.

- [ ] Écrire trois régressions : exploratoire puis contrôle qui se chevauchent => contrôle consulté ; reprise du même run => même statut ; zéro observation en contrôle => `net_r is None`, observation flat seule => `net_r == 0`.
- [ ] Ajouter un test web qui distingue « Forecast at decision price » de « Simulated executable result ». Vérifier le rouge Python et web.
- [ ] Enregistrer les plages observées par run à partir des étapes persistées, y compris les anciens runs via leurs étapes ; exclure le run courant de la détection. Conserver le statut de contrôle dès sa première attribution, indépendamment du rapport final.
- [ ] Dans `make_report`, qualifier chaque segment par sa couverture réelle. Exposer la base du score sans changer la question ni le label au prix de décision ; documenter la base distincte du P&L côté UI. Ne pas donner de verdict confirmatoire à un contrôle contaminé, y compris pour un ancien rapport consulté.
- [ ] Vérifier `pytest -q tests/test_backtest_integration.py tests/test_backtest_report.py` et `npm test`.

### 4. Fournisseur figé par run

**Fichiers :** `ctb/backtest/{runtime,service,replay}.py`, `tests/test_backtest_{jobs,provider}.py`.

- [ ] Ajouter `test_model_switch_keeps_current_run_and_refreshes_new_previews` : un aperçu A reste A, un aperçu B admet B et la reprise d’A continue d’utiliser A et le plafond d’A. Ajouter un cas de plafond modifié qui refuse la reprise avant appel.
- [ ] Vérifier l’échec puis résoudre le fournisseur à partir du modèle du manifeste à chaque admission/reprise et transmettre le fournisseur choisi au worker ; archiver les options tarifaires et préserver le budget ainsi que l’absence de retry.
- [ ] Vérifier `pytest -q tests/test_backtest_jobs.py tests/test_backtest_provider.py`.

### Recette

- [x] Lancer `.venv/bin/python -m pytest -q tests`, `npm test` et `npm run build` dans `web-next`, puis vérifier `git diff --check` sur les seuls fichiers modifiés par ces corrections. Premier passage : 711 tests Python, 82 tests web, export statique et contrôle navigateur à 1440/900/390 px.
- [x] Confirmer que les sources de Signaux V2 sont retirées, que le suivi des refus est intact et que seul le terminal démo `8800` est redéployé. Refaire l’aperçu fautif sans appel Jev et confirmer la préservation d’Auto-trade.

## Journal d’exécution

- Ruling: conserver la branche et le dossier de travail actuels comme demandé ; isoler uniquement la construction et le déploiement. Les fichiers de suivi locaux ne font pas partie du diff livré.
- Ruling: retirer les sources de Signaux V2 et désactiver son aperçu dédié si encore actif, sans toucher à l’instance de comparaison `8801`, aux archives de recherche ni aux fichiers de suivi.
- Reproductions locales avant correction : panne SQLite, heure ambiguë, reprise du contrôle, segment non exécuté, fournisseur par modèle et confusion des deux prix dans le rapport.
- Recette MT5 isolée en lecture seule : EURUSD.pro M15, 27 novembre–3 décembre 2026, 480 instants, deux heures UTC ambiguës exclues de la période de préparation, aucun appel Jev.
- Revue indépendante : tenir compte des observations entre l’arrêt et la reprise, ignorer les observations ultérieures pour l’affichage des anciens rapports, et récupérer les symboles des anciennes estimations sans résumé. Régressions vérifiées.
- Revue indépendante : les fenêtres d’indicateurs redémarrent après un pli horaire ; une table SQLite incomplète désactive le service ; une reprise tarifée conserve le modèle sur les nouveaux appels.
- Ruling: les anciennes estimations sans contrat tarifaire complet restent lisibles mais ne peuvent pas lancer ou reprendre d’appels payants. Une nouvelle estimation est requise plutôt que de présumer des anciens paramètres de routage.
- Suite finale : 713 tests Python et 82 tests web ; export statique et test navigateur vérifiés.
- Déploiement local `8800` : même compte démo, Auto-trade actif, 9 positions protégées préservées, aperçu EURUSD.pro confirmé à 480 instants. Aperçu V2 sur `8802` arrêté.
