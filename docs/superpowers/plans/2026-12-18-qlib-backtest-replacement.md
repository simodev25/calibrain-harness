# Qlib Backtest Replacement — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution, or superpowers:subagent-driven-development if the user requests delegation. Steps use checkbox (`- [ ]`) syntax. Plan proposé : ne pas démarrer l’implémentation avant validation.

**Goal:** Remplacer le Backtest actuel par un seul onglet **Backtest · Qlib** dans Calibrain, capable de préparer, lancer et lire un véritable backtest Qlib.

**Architecture:** L’interface Next.js statique appelle une API de recherche Python qui supervise un processus Qlib séparé. Ce processus ne reçoit que des bougies exportées et des paramètres validés ; il écrit des résultats de simulation dans un dossier dédié. Le moteur de trading ne dépend pas de Qlib.

**Tech Stack:** Python 3.12 dans un environnement de recherche séparé, Qlib source `v0.9.8` (`54355232463878d2eebb91fe0ee5fa7fa1f5976c`), LightGBM, aiohttp, Next.js/React, Lightweight Charts.

**Spec:** [Périmètre et critères proposés](#périmètre-et-critères-proposés) dans ce document ; les valeurs de V1 sont des choix proposés, pas des réglages live.

**Réalisation du 19 décembre :** à la demande de l’utilisateur, clone Git officiel et non modifié, pas de réimplémentation de Qlib. Les écarts du prototype (archive OANDA scellée, adaptateur `ctb/qlib_backtest/`, graphique SVG et environnement ARM séparé) sont documentés dans [le guide Qlib](../../recherche/2026-12-19-qlib-backtest.md). Le calendrier prend en charge les fermetures hebdomadaires, mais refuse les exceptions non couvertes au lieu de les deviner.

## Global Constraints

- Aucun ordre ni accès écriture à `ctb.db`, aucune modification d’Auto-trade, de configuration live ou du protocole Choice de janvier. Pas de déploiement sans demande séparée.
- Aucun import Qlib dans le processus du moteur. Le worker ne reçoit ni clé, ni DB live, ni connecteur MT5, ni code ou YAML fourni par le navigateur. Pas d’appels Jev/OpenRouter. Ne jamais charger d’artefact exécutable d’origine externe.
- Le worker reçoit un export de recherche, pas les données via le terminal en fonctionnement. Toute acquisition nécessaire est une opération distincte, en lecture seule et sur démo vérifiée. Aucune hypothèse que l’historique adapté est déjà disponible.
- Un seul onglet Backtest au final ; pas de second moteur de simulation exposé dans l’application. L’historique legacy reste préservé en archive, pas dans le parcours de lancement.
- Lire `web-next/AGENTS.md` et les guides Next.js locaux dans `web-next/node_modules/next/dist/docs/` **avant d’écrire le frontend**. Garder `output: "export"` ; pas de serveur Node pour les API.

## Review Focus

1. Une bougie est horodatée à l’ouverture, mais n’est pas exploitable avant la clôture ; ni l’entrée ni la cible d’entraînement ne peuvent franchir la frontière du test. Test : tâche 1.
2. Un fichier incomplet, une barre dupliquée ou un horaire ambigu ne doivent pas devenir un backtest annoncé valide. Test : tâche 1.
3. Le résultat doit refléter l’ouverture retenue et les frais des deux côtés, sans remplissage au prix de clôture qui a produit le signal. Test : tâche 2.
4. Worker manquant, hors délai ou deux lancements simultanés : l’onglet affiche une erreur claire, le moteur reste disponible et aucun rapport partiel n’apparaît comme terminé. Test : tâches 3 et 4.
5. Si l’ancien service disparaît, Gold, ETH, les usages multi-actifs et l’historique des sessions live continuent à fonctionner. Test : tâche 5.

---

## Périmètre et critères proposés

**Question de l’écran :** sur une période que le modèle n’a pas vue, que donne une stratégie Qlib explicite quand on lui applique des coûts de simulation ? Utilisateur : l’opérateur Calibrain, pour décider si une idée mérite un autre test, pas pour lancer une transaction.

- V1 : **`EURUSD.pro` / M15 / LightGBM**, un modèle et une politique long/neutre, sans levier. Fenêtre de **180 jours UTC maximum**. L’utilisateur choisit les dates parmi la couverture du jeu de données et les coûts hypothétiques (**1 point de base par côté par défaut**, modifiable de 0 à 50). Ni réplique Jev/Laya ni simulation Gold au tick dans cette V1.
- Le pilote utilise quatre variables de bougies clôturées : rendements sur 1 et 4 barres, `(high-low)/open` et `(close-open)/open`, sans normalisation globale ni historique emprunté à un autre segment. Label binaire : hausse entre **l’ouverture strictement après la clôture du signal** et l’ouverture M15 suivante. Exemple sans trou : la bougie 09:00–09:15 produit un signal à 09:15 ; l’entrée simulée est à 09:30 et la sortie à 09:45. L’index Qlib de la prédiction est l’heure du signal, pas celle du début de la bougie.
- Séparation chronologique 70/30 par créneaux, avant exclusions. Test intouché, sans réglage a posteriori ; entraînement limité aux cibles connues **strictement avant** le début du test. Minimum après exclusions : **1 000 observations d’entraînement et 200 de test**. Ces seuils permettent de lancer l’expérience, pas de conclure à une rentabilité. Modèle et seuil sont figés pour toute la période de test ; seuil long `p > 0,5`.
- Vérifier les ouvertures attendues sur un calendrier UTC explicite de la source. Une fermeture documentée n’est pas un trou ; aucun trade n’est planifié si les deux ouvertures requises ne font pas partie du même segment M15 continu du calendrier. Toute lacune **non expliquée dans un segment attendu** bloque l’évaluation ; ne jamais combler avec un prix inventé. Pas de données ou de calendrier fiables = pas de rapport de performance.
- Dans la simulation, prendre le signal admissible suivant seulement après la sortie du précédent (pas de positions qui se chevauchent). Allouer **95 % du cash simulé disponible** à l’entrée, en unités fractionnaires pour cette recherche sans lots MT5. Calculer les deux courbes à partir des mêmes exécutions, avec le rendement hors frais et les coûts calculés par Qlib. Afficher une valeur de portefeuille indexée à **100**, pas un solde OANDA. Indiquer que coûts et exécution sont hypothétiques et qu’ils ne modélisent pas lots, marge, carnet ou slippage MT5.
- **Approche retenue :** conserver l’onglet et le raccourci Calibrain, mais remplacer le contenu et le service qui l’alimente. Lancer uniquement `qrun`/MLflow hors de l’application ne livre pas l’interface demandée ; faire passer Qlib pour le simulateur live de Gold ne livre pas une parité démontrée.

### Interface

```text
Backtest · Qlib                 Simulation hors ligne
EURUSD.pro · M15 · LightGBM     [Début UTC] [Fin UTC] [Coût en pb/côté]
Couverture et période de test   [Vérifier les données] [Lancer]

Rendement net     Baisse max     Transactions     Coûts simulés
Portefeuille indexé à 100 : courbes brute et nette (test uniquement)
Historique des simulations | Détail des transactions | Export CSV
```

Avant le lancement, la vérification affiche le jeu de données, sa couverture, le découpage entraînement/test et les exclusions. Après lancement : `queued` → `running` → `succeeded`, `failed` ou `cancelled`. Un tableau de résultats n’est affiché que pour une simulation terminée ; indiquer explicitement le cas « aucune transaction ». Les dates du formulaire s’appliquent à une nouvelle exécution, pas aux résultats déjà ouverts. Le rapport affiche le rendement net (variation de l’indice net), la baisse maximale (pic à creux sur l’indice net), le nombre d’exécutions et la somme des frais simulés en points d’indice. Chaque graphique indique la période de test en UTC, comporte une légende et un résumé textuel ; aucun résultat n’est distingué par la couleur seule.

## Files and ownership

| Fichiers | Responsabilité |
|---|---|
| `ctb/qlib_backtest/dataset.py` ; `tests/test_qlib_dataset.py` | Contrat d’export, validation, couverture et découpage sans Qlib dans le serveur. |
| `research/qlib_lab/worker.py`, `research/qlib_lab/strategy.py`, `research/qlib_lab/requirements.txt` ; `tests/test_qlib_worker.py` | Entraînement, stratégie Qlib, simulation et conversion du rapport. Test d’intégration réel opt-in dans l’environnement Qlib. |
| `ctb/qlib_backtest/service.py`, `ctb/qlib_backtest/routes.py`, `ctb/server.py` ; `tests/test_qlib_routes.py` | Cycle de vie du worker, stockage recherche et API. L’activation de Qlib n’est pas un prérequis au démarrage de Calibrain. |
| `web-next/components/QlibBacktest.tsx`, `web-next/lib/qlib-backtest.ts`, `web-next/components/Terminal.tsx`, `web-next/tests/qlib-backtest.test.cjs` ; `tests/browser_qlib_backtest.py` | Nouvel écran, contrat typé, branchement du même onglet et vérification dans le navigateur. |
| `ctb/backtest/`, `ctb/server.py`, `web-next/components/Backtest*.tsx`, `web-next/lib/backtest*.ts` ; `tests/test_qlib_cutover.py` | Inventaire et retrait de l’ancien parcours. Ne supprimer un fichier que si tous ses consommateurs ont disparu ou ont été migrés. |

## Tasks

### 1. Valider un export OANDA et fermer les fuites temporelles

**Interfaces :** `load_dataset(path: Path) -> DatasetSnapshot` ; `preflight(snapshot: DatasetSnapshot, start: date, end: date) -> Preview`. L’import explicite crée `candles.csv` (`open_time_utc`, `open`, `high`, `low`, `close`, `tick_volume`) et `manifest.json` (source OANDA, symbole exact, fréquence, calendrier/segments UTC et SHA-256 du CSV). `Preview` identifie le jeu immuable par le SHA-256 du manifeste canonique, qui inclut celui du CSV, et indique couverture, nombres d’observations et bornes du découpage ; les dates UI sont inclusives en UTC et converties en intervalle semi-ouvert.

- [ ] Ajouter et faire échouer `test_preflight_rejects_duplicate_and_unknown_gap`, `test_signal_time_is_candle_close`, `test_split_removes_labels_maturing_at_test_start` et `test_features_are_unchanged_when_future_bars_are_appended` : un doublon ou un trou non couvert est refusé ; signal 09:15, entrée 09:30, sortie 09:45 ; une cible atteignant exactement la frontière du test est exclue de l’entraînement ; ajouter des bougies futures ne modifie aucune variable déjà calculée.
- [ ] Implémenter le contrat et le validateur dans `ctb/qlib_backtest/dataset.py`. Vérifier des timestamps UTC explicites, la grille M15, prix finis/positifs et cohérence OHLC, la couverture des segments attendus, la provenance et le hash. Utiliser uniquement des fixtures synthétiques jusqu’à disposer d’un export autorisé ; le worker revérifiera le hash avant calcul.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_qlib_dataset.py`. Attendu : vert, y compris un calendrier avec fermeture documentée et un refus `insufficient_history` sous l’un des minima. Vérifier séparément la disponibilité d’un export réel ; ne pas substituer de données Yahoo ou d’exemple.

### 2. Prouver le backtest Qlib sur M15 avant de brancher l’interface

**Interfaces :** processus `<python-qlib> -m research.qlib_lab.worker --job <job.json>` ; le job figé contient `run_id`, répertoire de résultats, chemins recherches sélectionnés par le serveur, SHA-256, bornes du `Preview` et `cost_bps_per_side`. Le worker produit `report.json` (version, hypothèses, métriques, courbes UTC et compteurs) et `trades.csv` (heure, sens, prix, coût). Publication atomique du rapport de fin uniquement.

- [ ] Ajouter un test d’intégration qui échoue d’abord : sur M15 synthétique, fournir aussi une prédiction contrôlée pour vérifier les fills Qlib aux deux ouvertures prévues, les frais positifs aux deux côtés, aucune exposition simultanée et la différence brut/net. Tester `p=0,5` et absence de signal (aucune transaction, frais nuls, série plate à 100). Un second test entraîne réellement `LGBModel` et exige des prédictions uniquement sur le segment de test et un rapport sans NaN.
- [ ] Épingler le tag avec son commit dans l’environnement dédié et geler les dépendances résolues après le test sur macOS. Construire le calendrier et les données de cotation `15min` pour Qlib à partir du snapshot approuvé ; neutraliser les réglages actions par défaut (lot, limite de variation, commission minimale) dans le simulateur. Utiliser `DatasetH`/`LGBModel` (`loss="binary"`, graine fixe, arrêt anticipé désactivé pour ce split fixe) et **`qlib.backtest`**, avec une stratégie long/neutre qui consomme les signaux horodatés. Les ordres et les coûts du rapport doivent provenir du simulateur, pas d’une formule ad hoc présentée comme une sortie Qlib.
- [ ] Exécuter `<python-qlib> -m pytest -q tests/test_qlib_worker.py` dans l’environnement dédié. Comparer les transactions du scénario déterministe au calcul manuel. Si le calendrier M15, la chronologie ou les coûts ne sont pas prouvés, **stopper la bascule** ; pas de fallback au close ni de rapport simulé par un autre moteur.

### 3. Exposer des simulations sans dépendance au compte de trading

**Interfaces :** `GET /api/qlib-backtests/catalog` (disponibilité, couverture, preset), `POST .../preview` (`dataset_id`, `start`, `end`, `cost_bps_per_side` → `preview_id` et couverture), `POST .../runs` (`preview_id` → `202` et `run_id`), `GET .../runs`, `GET .../runs/{id}`, `POST .../runs/{id}/cancel`, `GET .../runs/{id}/trades.csv`. Les identifiants sont opaques ; le corps de la requête n’accepte aucun chemin, ordre, URL ni paramètre de worker.

- [ ] Ajouter et faire échouer les tests de contrat : worker absent → disponibilité `false` et lancement `503` ; un second lancement actif → `409` ; une annulation ou un délai dépassé ne produit jamais un succès ; une preview dont le hash a changé est rejetée. Tester aussi qu’un redémarrage ne laisse pas un run déclaré actif sans processus supervisé.
- [ ] Implémenter API et supervision avec stockage séparé sous `data/qlib/`, un seul calcul à la fois, délai maximal **10 minutes**, stdout/stderr bornés, arrêt/récupération du processus à l’annulation ou à la fermeture du service. Lancer sans shell, avec environnement filtré et dossier de travail de recherche. Aucun accès à l’historique live dans cette API. Ne pas modifier `/api/runs` ni sa sémantique.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_qlib_routes.py tests/test_server_host.py`. Prendre en charge l’indisponibilité sans bloquer le démarrage du serveur ni ses routes existantes.

### 4. Construire l’écran adapté à Qlib

**Interfaces :** le composant `QlibBacktest` consomme exclusivement les routes de la tâche 3. Il reprend le slot de navigation `backtest` et le raccourci existant, sans ajouter de second onglet. Le catalogue détermine disponibilité et couverture ; le détail du run est la seule source des métriques et transactions affichées.

- [ ] Lire les guides Next.js locaux applicables. Ajouter des tests de contrat UI et un scénario navigateur avec serveur de test : vérifier → lancer → afficher les courbes brute/nette et exporter. Vérifier les états indisponible, données refusées, annulé, erreur et zéro transaction. Ne pas vider le dernier résultat valide pendant que l’utilisateur édite les dates d’une nouvelle simulation.
- [ ] Construire le formulaire, la zone de résultats et l’historique dans le style Calibrain. Poller uniquement un run actif, arrêter au démontage ou à un état terminal ; rendre l’export accessible au clavier. Réutiliser Lightweight Charts, sans reprendre les formulaires OpenRouter, les notions de budget d’appels ou les contrôles de replay propres à l’ancien écran.
- [ ] Depuis `web-next/`, exécuter `npm test` puis `npm run build`. Exécuter le scénario navigateur sur un serveur de test, jamais contre un compte live. Tester le parcours complet sur un export OANDA autorisé avant le retrait de l’ancien service.

### 5. Retirer le Backtest historique sans toucher aux dépendances live

**Interfaces conservées :** `GoldLiveDriver` et son moteur déterministe, `PilotPlanner`, historiques et fonctions partagées de `ctb/backtest/history.py`, paramètres des clones, `/api/runs`, journaux de diagnostic et études reproductibles existantes. L’archive `ctb.db.backtests.sqlite3` reste intacte ; aucun déplacement ou effacement de fichiers utilisateur dans cette migration.

- [ ] Inventorier les imports depuis `ctb/`, `scripts/`, `research/` et les tests/déploiements. Ajouter `test_qlib_cutover.py` : `/api/backtests` ne lance plus de job legacy ; `/api/qlib-backtests/catalog` répond ; `/api/runs` n’est pas redirigé ; l’ouverture de l’application n’instancie plus le service legacy. Fixer un cas de non-régression sur la trace Gold existante avant tout déplacement de code partagé.
- [ ] Après validation du pilote, retirer le branchement des routes `/api/backtests`, leur session HTTP et le cycle de vie legacy de `ctb/server.py`, puis les composants/requêtes de l’ancien onglet. Migrer le raccourci F7 et sa couverture de test avant le retrait de `lib/backtest.ts`. Remplacer les scénarios d’interface legacy (`web-next/tests/backtest*.cjs`, `tests/browser_backtest.py`, `tests/browser_scraper_gold_replay.py`) par le parcours Qlib, sans retirer les tests Python du moteur Scraper partagé. Retirer les modules de l’ancien service uniquement si l’inventaire prouve l’absence de consommateurs ; traiter les restes nécessaires aux diagnostics et études comme internes, pas comme un second Backtest actif.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests`, `npm test` et `npm run build`. Vérifier en test les replays Gold/ETH et le multi-actifs, ainsi que l’absence d’appel broker depuis le worker. Relire le diff : aucun changement de configuration live, d’Auto-trade, de base de trading ni du manifeste Choice. Conserver le dernier build legacy comme point de retour, sans risquer de perdre les résultats des deux outils.

## Critères de bascule

- Un backtest Qlib complet sur un export OANDA, reproductible à partir de la version, du hash des bougies et des paramètres enregistrés ; dates réellement hors échantillon et coûts vérifiés sur le scénario témoin.
- Un seul onglet fonctionnel, historique Qlib lisible, erreurs explicites et export. Si le worker n’est pas disponible, Calibrain reste utilisable et l’onglet l’indique.
- Aucun effet fonctionnel sur le live Gold/ETH, le multi-actifs, les sessions de trading ou l’étude Choice ; anciens résultats intacts. Tant que ces critères ne sont pas démontrés, pas de retrait ni de déploiement.
