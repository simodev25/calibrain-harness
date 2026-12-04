# Graphique et replay Jev — plan d’implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mettre le graphique de prix au centre du Backtest, utilisable pendant le calcul et en relecture sans frais.

**Architecture:** Une projection de lecture du journal et des bougies figées expose la chronologie en pages bornées. Le lecteur impose la borne simulée et réutilise la présentation de `Charts.tsx`, sans s’abonner au Monitor.

**Tech Stack:** Python/SQLite/aiohttp, Next.js/React/TypeScript, Lightweight Charts déjà installé, Playwright.

**Spec:** [Design du replay](../specs/2026-12-04-jev-backtest-chart-replay-design.md).

## Contraintes

- Pas de deuxième thème, de nouvelle bibliothèque de graphiques, ni d’écran séparé.
- Aucun clic de lecture n’envoie de requête à Jev. Ne modifier ni Auto-trade, ni les positions, ni le modèle live.
- Seul `completed` avec tous les instants traités ouvre la suite de la période. Aucune bougie ni sortie trop tôt.
- Ne pas réintroduire Signaux V2 et ne pas redéployer sans nouvelle demande.

## Points de revue

- Entrée et sortie déjà calculées, mais datées après la dernière étape : aucune fuite par la projection (lot 1).
- Une sortie exacte après fin de période ne doit pas dévoiler le prochain chandelier incomplet (lot 1).
- Données figées manquantes : afficher l’indisponibilité, pas le cours live (lots 1 et 3).
- Une réponse réseau tardive ou un nouveau résultat ne doit pas faire avancer un mode manuel (lot 2).
- Une actualisation navigateur ne doit pas abandonner le curseur manuel et dévoiler les résultats suivants (lots 2 et 3).

### 1. Projection chronologique en lecture seule

**Fichiers :** `ctb/backtest/playback.py`, `ctb/backtest/routes.py`, `ctb/backtest/journal.py` si nécessaire, `tests/test_backtest_playback.py`.

**Interface :** `GET /api/backtests/previews/{id}/replay` et `GET /api/backtests/runs/{id}/replay`. Paramètres optionnels `after_ms` (borne exclusive) et `limit` (par défaut et maximum : 500 instants, tri croissant). Réponse `{start_ms, end_ms, available_to_ms, price_available, next_after_ms, frames}`. Une frame `{at_ms, candle?, events}` associe la clôture d’une bougie ou un instant d’événement à un timestamp unique ; aucun objet d’exécution brut. `end_ms` est la borne exclusive demandée ; `available_to_ms` est inclusif et peut dépasser `end_ms` pour une sortie d’un run terminé. Les types d’événements sont `decision`, `entry`, `exit` et `execution_status`, avec identifiant de l’étape, horodatage et seulement les champs connus à cet instant.

- [ ] Ajouter `test_active_replay_hides_future_execution` : une décision à 10 h, une entrée à 10 h + 500 ms et une sortie à 10 h 20 ; lorsque la dernière étape est à 10 h, l’API ne contient ni entrée ni sortie. À 10 h 15, seule l’entrée apparaît. Vérifier également qu’un veto ne crée aucune entrée.
- [ ] Ajouter `test_complete_replay_exposes_exact_exit_without_open_candle` : le dernier stop apparaît avec son timestamp et son P&L, sans inclure le chandelier encore ouvert. Ajouter les cas arrêté, budget atteint, interrompu et `completed` avec compteur incomplet.
- [ ] Ajouter des assertions sur la pagination sans saut ni doublon, la limite de taille, l’absence d’appel externe et un instantané inutilisable qui conserve les événements lisibles.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_backtest_playback.py` et constater l’échec.
- [ ] Implémenter `playback_page(journal, *, preview_id=None, run_id=None, after_ms=None, limit=500) -> dict` et les GET. Pour les niveaux, utiliser le prix exécuté et les distances enregistrées sur l’étape ; si elles manquent, ne pas inventer. Pour les barres postérieures, agréger les M1 contiguës, non chevauchantes et complètes. Ne pas utiliser `describe` sur le chemin fréquemment interrogé si cela charge le rapport et ses courbes.
- [ ] Rejouer les tests de projection, routes et intégration du backtest.

### 2. Contrôleur du lecteur

**Fichiers :** `web-next/lib/backtest-playback.ts`, `web-next/lib/backtest.ts`, `web-next/tests/backtest-playback.cjs`.

**Interface :** types `ReplayPage`, `ReplayFrame`, `ReplayEvent` correspondant au lot 1. `visibleFrames(frames, cursorMs)` renvoie uniquement les instants `<= cursorMs`. `stepCursor(frames, cursorMs, direction)` utilise les timestamps disponibles, y compris les événements entre chandeliers. `useBacktestPlayback(source)` associe les pages et le suivi bornés à une seule source `preview` ou `run`, avec `follow`, `seek`, `step`, `togglePlay`, `setSpeed`, `cursorMs`, `speed`, `playing`, `following`, `frames`, `loading`, `error`.

- [ ] Ajouter les tests : plage de préparation visible mais pas de future clôture ; entrée et sortie exclues avant leur instant même après rembobinage ; saut de week-end sans bougie inventée ; vitesse limitée à 1×/2×/5×.
- [ ] Ajouter une régression pour une réponse en retard de la source A après sélection de B ; une mise à jour du suivi ne change pas la position manuelle ; restauration d’une position manuelle en pause, ramenée à la borne valide si nécessaire.
- [ ] Exécuter `npm test` dans `web-next` et constater le rouge.
- [ ] Implémenter le contrôleur avec `createRequestGate`, pagination incrémentale, interrogation seulement pour les runs actifs, et préférence stockée par identifiant de run. Distinguer « pause du lecteur » et « arrêt du calcul ». Une lecture qui atteint temporairement le dernier instant chargé peut attendre une page sans faire avancer le curseur arbitrairement.
- [ ] Vérifier `npm test`.

### 3. Écran Backtest et recette

**Fichiers :** `web-next/components/BacktestReplay.tsx`, `web-next/components/Backtest.tsx`, `web-next/components/Charts.tsx`, `web-next/app/globals.css`, `tests/browser_backtest.py`.

- [ ] Étendre le fixture navigateur : aperçu gratuit, chandeliers visibles, commandes lecture/pause/pas/frise, motif de veto, sortie cachée au signal et visible plus tard, retour arrière qui la masque, suivi actif qui peut être quitté et retrouvé, rechargement du mode manuel, et absence de POST payant durant la navigation.
- [ ] Lancer les tests navigateur contre l’export actuel et vérifier l’échec sur le lecteur manquant.
- [ ] Réutiliser les réglages `baseOpts` et les couleurs de `Charts.tsx` dans `BacktestReplay` sur une série autonome ; conserver le zoom quand une bougie est ajoutée et ne transmettre au canvas que les frames visibles. Placer les événements entre deux bougies d’après leur timestamp ; le panneau détail affiche leur heure et prix exacts. Tracer les niveaux durant la position si disponibles. Un événement de veto est un motif, pas un marqueur d’entrée.
- [ ] Monter le replay au-dessus du rapport dans `BacktestView`, séparer le rapport entier du panneau temporel et résumer l’aperçu en plaçant ses détails dans un panneau repliable. Conserver les classes, unités et contrôles existants ; n’ajouter du CSS que pour la disposition.
- [ ] Vérifier `.venv/bin/python -m pytest -q tests`, `npm test`, `npm run build`, le fixture navigateur aux tailles 1440/900/390, puis `git diff --check` sur les fichiers concernés. Laisser `8800` inchangé.

## Journal d’exécution

- Ruling: travailler dans le dossier courant, comme pour les correctifs, et conserver les modifications précédentes hors du lot replay. Aucun déploiement.
- Lot 1 : sept régressions vues en échec avant la projection ; 43 tests du backtest passent après câblage.
- Lot 2 : quatre régressions vues en échec avant le contrôleur. La récupération incrémentale suit la révision déjà interrogée par l’écran, y compris le passage de statut, plutôt que d’ajouter une deuxième boucle réseau.
- Ruling: un pas visite aussi les événements entre deux bougies ; sinon une entrée et une sortie dans le même chandelier seraient impossibles à inspecter séparément.
- Lot 3 : le fixture navigateur reproduit l’absence de lecteur sur l’ancien export puis l’absence de commande de pause du suivi. L’export du nouveau lecteur passe aux trois largeurs, y compris pause du suivi face à l’arrivée d’une nouvelle décision et retour au suivi.
- Revue finale : régressions rouge → vert pour la récupération des décisions sans métadonnées de prix, l’état d’exécution indéterminé après fin de période, la pagination des étapes immuables, la restauration d’un curseur sur une autre page et les marqueurs stables.
- Ruling: si les prix et les métadonnées de l’archive ont été perdus, nommer l’instrument inconnu et dater la relecture d’après le journal survivant ; ne pas présenter cette plage comme la période d’origine.
- Ruling: les marqueurs se fixent au dernier chandelier qui était déjà clôturé à leur instant ; le panneau conserve l’heure et le prix exacts. Cela évite de déplacer un marqueur quand le chandelier en cours devient visible.
- Vérification finale : 722 tests Python, 88 tests web, export statique et recette navigateur à 1440/900/390 px. Terminal `8800` inchangé.
