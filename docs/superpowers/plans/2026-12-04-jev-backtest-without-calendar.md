# Jev Backtest — option sans calendrier

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** permettre un nouvel aperçu et un backtest simulé sans dépendance au calendrier, sur choix explicite de l’utilisateur.

**Architecture:** la route d’aperçu valide un mode, le manifeste le fige, le moteur de replay seul l’applique. Le moteur live et le contrat de lancement restent identiques.

**Tech Stack:** Python, aiohttp, SQLite, Next.js/React, Playwright.

**Spec:** [simulation sans filtre calendrier](../specs/2026-12-04-jev-backtest-without-calendar-design.md).

## Contraintes et points de revue

- Ne pas utiliser l’archive dans le mode désactivé, même si elle existe, est bloquante ou est illisible. Le mode strict ne change pas.
- Ne jamais traiter la couverture inconnue comme vérifiée. Le mode désactivé ne transmet pas de contexte économique fictif au modèle.
- Un ancien manifeste sans champ reste strict ; un run repris réutilise le manifeste original ; aucun paramètre de lancement ne peut changer ce choix.
- Les trois scénarios utilisent le même mode. Une commission inconnue, un spread excessif ou une validation insuffisante ne deviennent pas acceptables du fait de ce choix ; vérifier avec des cas par ailleurs admissibles.
- Aucun changement live ni appel payant pour les vérifications. Aucune fusion, aucun push.

### 1. Contrat et comportement de simulation

**Fichiers :** `ctb/backtest/routes.py`, `ctb/backtest/runtime.py`, `ctb/backtest/replay.py`, `ctb/backtest/service.py`, `ctb/server.py`, `tests/test_backtest_routes.py`, `tests/test_backtest_integration.py`.

**Interface :** ajouter `calendar_mode="strict"` à `runtime_manifest(settings, request, control, *, calendar_mode="strict")` et à `make_manifest`. Valider exactement `"strict"` ou `"disabled"` à l’entrée du Backtest ; propager ce mot-clé via la fabrique de manifeste et conserver la politique dans le manifeste. Ne pas modifier le type de requête de données MT5.

- [ ] Ajouter un test de route : valeur invalide → `400` avant import ; omission → `strict` ; `disabled` fonctionne avec une archive invalide, donne `calendar_mode: "disabled"`, aucune couverture ni provenance calendrier, et fige le mode sans appel au modèle. Modifier les fabriques de manifeste fictives afin qu’elles prennent le même mot-clé.
- [ ] Ajouter un test de replay à réponse fictive : état autrement admissible, mode omis → veto ; mode `disabled` → pas de veto même si un intervalle bloquant était fourni ; commission inconnue → veto dans les deux modes. Vérifier les scénarios et l’absence de contexte économique fictif dans le modèle.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_backtest_routes.py tests/test_backtest_integration.py` et constater le rouge sur les nouveaux contrats.
- [ ] En `disabled`, ne pas ouvrir l’archive et ne pas calculer sa couverture dans l’aperçu (`calendar_coverage: null`, `calendar_sources: []`). Dans le replay, ne pas passer de calendrier au constructeur de contexte modèle ; appliquer au seul contexte de décision simulée un état distinct `{"available": false, "status": "disabled", "blocked": false}` après construction. Garder les chemins stricts et la politique live intacts.
- [ ] Vérifier la suite de backtest. Vérifier que le lancement et la reprise utilisent toujours le manifeste figé.

### 2. Contrôle et avertissement dans le Backtest

**Fichiers :** `web-next/lib/backtest.ts`, `web-next/components/Backtest.tsx`, `web-next/tests/backtest.cjs`, `tests/browser_backtest.py`, `README.md`.

**Interface :** le formulaire envoie `calendar_mode`. Les réponses d’aperçu et les manifestes de runs exposent le mode ; les vieux objets sans champ s’affichent comme stricts.

- [ ] Ajouter des assertions navigateur sur le choix par défaut, le changement de mode, l’invalidation d’un aperçu existant, la requête et l’affichage `Calendar filter disabled — simulation only` dans l’aperçu et le run. Le passage au mode désactivé ne déclenche aucun lancement.
- [ ] Vérifier que le test échoue sans le contrôle. Ajouter le sélecteur au formulaire en utilisant l’invalidation existante ; remplacer les compteurs calendrier par l’avertissement du mode désactivé ; conserver les compteurs et messages stricts. Distinguer les lacunes de prix (`price history gaps`).
- [ ] Exécuter la suite Python, `npm test`, `npm run build`, le scénario Playwright et `git diff --check` sur les chemins concernés. Pour tout déploiement demandé, vérifier un aperçu gratuit JP225.pro en H1 avec le mode `disabled`, le mode strict par défaut, l’identité du compte démo et la conservation des anciens runs et du réglage Auto-trade. Ne lancer aucun run payant.
