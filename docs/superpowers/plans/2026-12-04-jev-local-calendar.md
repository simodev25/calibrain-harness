# Backtest Jev : calendrier local et retouches — plan d’implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Récupérer la couverture historique déjà observée et rendre l’onglet Backtest plus lisible.

**Architecture:** Exporter les contrôles en lecture seule dans le format d’archive existant et compter leur couverture dans l’aperçu. Appliquer séparément les retouches de présentation.

**Tech Stack:** Python/SQLite, TypeScript/React et Playwright existants.

**Spec:** [Calendrier local](../specs/2026-12-04-jev-local-calendar-design.md) et [retouches du replay](../specs/2026-12-04-jev-replay-fields-and-reasons-design.md).

## Contraintes

- Journal SQLite source en lecture seule ; aucun nouveau réglage live, appel payant ou abonnement.
- Au plus 15 minutes par contrôle, aucun rétro-remplissage, aucune déduction « pas d’événement » à partir d’un trou.
- Conserver la politique d’entrée, les filtres et les anciens runs. Pas de redéploiement sans demande.

## Points de revue

- Un contrôle reçu à 12:00:03 n’est pas utilisé à 12:00:00.
- Une observation saine ne survit pas à un contrôle invalide plus récent.
- Une pause annoncée commence bien après le constat et ne devient pas claire sans nouvelle observation.
- Pas de mélange de comptes ni de symboles ; une archive existante n’est pas écrasée.
- Le résumé, les dates et Symbol restent lisibles sur mobile ; les détails bruts du veto demeurent consultables.

### 1. Exporteur gratuit

**Fichiers :** `ctb/backtest/calendar_archive.py`, `scripts/backtest_calendar_export.py`, `tests/test_backtest_calendar_archive.py`.

**Contrat :** `export_calendar(db_path, *, market_id, symbol, period) -> list[dict]`. CLI `--db --market-id --symbol --from --to --output`, bornes UTC inclusives, refuse d’écraser. Chaque ligne `{symbol,start_ms,end_ms,published_ms,blocked,source}` est compatible avec `runtime_manifest`.

- [ ] Ajouter des fixtures SQLite : anciens contrôles sains, contrôle plus récent invalide, pause imminente, fin de fraîcheur et de couverture, timestamp après la clôture, symboles et comptes voisins, conflits, fichier de sortie préexistant. Vérifier que le fichier source est byte-identique après lecture.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_backtest_calendar_archive.py` et constater le rouge.
- [ ] Ouvrir la base avec `mode=ro`; ne sélectionner que `ts` et `decision_json.meta.calendar_risk` pour le marché/symbole et la période plus 15 min de recul. Calculer et borner les intervalles en réutilisant les limites et fenêtres du calendrier existant. Ne pas réinterpréter un contrôle hors couverture.
- [ ] Exécuter le test Python ciblé, puis produire un nouvel export local ignoré pour l’exemple EURUSD.pro. Vérifier la résolution du 2 décembre 12:00 UTC via le contrôle de 11:45, sans lancer de backtest.

### 2. Couverture de l’aperçu

**Fichiers :** `ctb/backtest/service.py`, éventuellement `ctb/backtest/replay.py`, `web-next/lib/backtest.ts`, `web-next/components/Backtest.tsx`, `tests/test_backtest_routes.py`.

- [ ] Tester sur trois instants candidats `{clear:1,blocked:1,unknown:1}` avec une ligne publiée dans le futur ; vérifier zéro appel Jev et que le manifeste conservé ne change pas si l’archive source est remplacée.
- [ ] Constater le rouge puis exposer `calendar_coverage: {clear,blocked,unknown}` en réutilisant les règles de `calendar_at`. Afficher la provenance et la couverture partielle dans l’aperçu sans promettre des trades ni modifier le contrat de lancement.
- [ ] Vérifier les tests ciblés et les régressions du backtest.

### 3. Retouches UI

**Fichiers et étapes :** appliquer le [lot de présentation séparé](2026-12-04-jev-replay-fields-and-reasons.md). Vérifier que la présentation du veto fonctionne sur un run déjà archivé et que le nouveau détail n’altère pas le curseur.

### Recette

- [ ] Vérifier la suite Python, `npm test`, `npm run build`, le fixture navigateur aux tailles 1440/900/390 et `git diff --check` sur les fichiers concernés.
- [ ] Rapporter le taux de couverture effectivement observé et ce qui reste bloqué. Expliquer comment pointer un nouveau Backtest sur le fichier local sans changer ni réécrire les anciens runs.

## Journal d’exécution

- Ruling: conserver l’état local de la branche et ne rien redéployer sur `8800`. Les archives réelles restent dans `data/`, non suivies par Git.
- Lot 1 : tests rouges sur l’export manquant, l’intervalle causal, les frontières d’événements et la protection du fichier existant ; passage au vert.
- Lot 2 : `calendar_coverage` manquait avant l’implémentation. En local, l’export EURUSD.pro donne 89 intervalles ; le contrôle de 11:45 couvre l’instant demandé du 2 décembre à midi.
- Ruling: conserver `market_id` dans les nouvelles lignes exportées. L’aperçu les filtre selon le compte effectivement vérifié par le bridge historique avant de les figer ; l’ancien format d’archive manuelle reste compatible.
- Lot 3 : Symbol, les dates, le détail repliable du veto et les compteurs ont été testés sur le navigateur aux largeurs 1440/900/390 px.
- Recette complète : 736 tests Python, 90 tests web, export statique ; 82/480 instants M15 sans veto du calendrier et 398 non couverts via l’archive attachée au compte. Aucun appel Jev, aucun déploiement.
- Revue : les contrôles du dossier d’entrée et de la décision finale sont conservés à leur propre instant ; un contrôle invalidé ne prolonge pas un état clair. La limite de reprise de 15 minutes s’applique à l’instant du constat et non au départ de la requête.
