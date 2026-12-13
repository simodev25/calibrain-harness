# Cassures de Londres, reprise — Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans`. Cases ci-dessous exécutées dans un dossier neuf, les artefacts initialement arrêtés restent intacts.

**Goal:** Évaluer Jev après un contrôle de couverture inchangé sur le lot révisé.

**Architecture:** Réutiliser la sélection, l'arbitrage M15/M5 et les références du premier pilote en imposant la précision du courtier. Sceller les cas et appels, puis exploiter une seule passe Jev journalisée et un score apparié.

**Tech Stack:** Python, Wine/MT5 en lecture seule, `BacktestJournal`, `SystemOneClient`, pytest.

**Spec:** [Reprise](../specs/2026-12-06-jev-eurusd-cassures-londres-v2-design.md) et [pilote initial](../specs/2026-12-06-jev-eurusd-cassures-londres-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-jev-eurusd-cassures-londres-v2`; références 5 janvier–5 juillet, évaluation 14 septembre–6 décembre 2026 heure Londres. Gates, budget, trading et non-déploiement tels que dans la spec.

## Review Focus

- Transit dimanche UTC/lundi Londres, changement d'heure et absence de barres avant le signal.
- Égalité exacte en points courtier, y compris à maturité ; sources de référence gelées avant le test.
- Pas d'issue ni horodatage absolu dans les requêtes ; un seul renvoi identique par semaine.
- 73e appel rejeté, mauvais modèle arrêté, ne jamais renvoyer une tentative incertaine.
- Gate de couverture et victoire sur **les deux** témoins, uniquement sur les cas communs.

### Task 1: Cohortes et précision

- [ ] RED → GREEN `test_point_precision` : une différence d'un ULP sur la même grille ne déclenche pas de cassure ni de tenue ; conserver les contrôles de trou et de changement d'heure du pilote initial.
- [ ] `RUN/cohort_v2.py`: `point_book(rows, bounds, step, point)` convertit à la grille ; `cases(source, split)` retourne la décision initiale reconstruite pour chaque jour ; `freeze_reference()` écrit `reference.json`. `RUN/native_v2.py` importe seulement 00 h–11 h heure Londres dans deux archives neuves, sur le démo contrôlé ; geler les références avant le test.

### Task 2: Bande et résultats

- [ ] RED → GREEN `test_blinded_repeat`, `test_one_shot`, `test_both_required` : les tests pincent la projection causale, le budget et l'identité, ainsi que la victoire nécessaire face aux deux témoins.
- [ ] `RUN/pilot_v2.py`: `dossier(case, reference)` construit une probabilité binaire `direction` portant sur la borne orientée à zéro ; `freeze()` produit bande et résultats séparés signés ; `dispatch(journal, ident, tape, client)` emploie les garde-fous existants ; `summary(rows)` calcule Brier apparié, différences, intervalles et gate. Analyse hors ligne sans broker ni API.
- [ ] `RUN/verify_v2.py`: reconstruire le signal et l'issue à partir des archives sans appeler la sélection principale ; vérifier empreintes, absence de fuite, bande, coûts et scores. Ne lancer les appels qu'après préflight vert. Tourner la suite projet et les tests ciblés. Écrire `docs/recherche/2026-12-06-jev-eurusd-cassures-londres-v2.md` ; aucune intégration.

## Exécution

- [x] Références admises (72 cas sur 26 semaines) ; lot réservé non admis (34 cas sur 12 semaines, minimum 36).
- [x] Arrêt avant implémentation de la bande payante, sans changement de dates ; [rapport de couverture](../../recherche/2026-12-06-jev-eurusd-cassures-londres-v2.md).
