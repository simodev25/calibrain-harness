# EUR/USD hybride à 15 minutes — Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` in the existing branch, with new research files only. Steps use checkboxes.

**Goal:** Décider si Jev complète utilement le filtre local en prédisant le sens net à 15 min.

**Architecture:** Revalider le modèle et les archives, extraire un panneau choisi par le score local, le geler avant API, noter trois probabilités conditionnelles et auditer le journal.

**Tech Stack:** Python local, scikit-learn pour la relecture du modèle (sans fit), SQLite `BacktestJournal`, `SystemOneClient`, pytest.

**Spec:** [Pilote hybride](../specs/2026-12-06-forex-local-jev-15m-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-forex-local-jev-15m/`, EUR/USD 15 min, 96 appels au plus, 12 par semaine, réserve 1 057 056 µUSD. Dates, seuil d'appel et critères de jugement de la spec. Recherche locale ; aucun ordre, changement de réglages, fusion ni push.

## Review Focus

1. Échantillonnage indépendant des labels, test v1 correctement figé, réponse bloquée si le dossier est modifié.
2. Même `m` et même issue dans les trois bras ; exclusion de `aucun` uniquement pour le Brier conditionnel.
3. La 97e tentative, une identité différente ou une borne dépassée arrêtent le run ; pas de reprise du journal.
4. Pannes et cas sans couverture ne deviennent jamais des prédictions ou des gains.
5. Coûts, comparaison appariée, bootstrap et décision recoupés hors ligne.

### Task 1: Panneau causal

- [ ] RED→GREEN `test_sample_ignores_labels_and_caps_week`, `test_prompt_projects_only_causal_data`, `test_constant_move`: dates et labels exclus des requêtes, le filtre n'utilise pas l'issue, `m` identique après recombinaison.
- [ ] `RUN/panel_hybrid.py` expose `select(rows)`, `dossier(row)`, `combine(m,q)`, `build()` et `sealed(hash)`. Vérifier les empreintes de l'étude locale, reproduire la borne sur validation et les scores d'appel sur test à partir du joblib existant, sans réentraînement. Geler `panel.json` et `outcomes.json` séparément.

### Task 2: Passe Jev et verdict

- [ ] RED→GREEN `test_cap_and_identity`, `test_requires_both_and_excludes_neutral`: plafond et arrêt testés avec doublures, critères et cas incomplets couverts.
- [ ] `RUN/run_hybrid.py` réserve une fois par dossier avec le journal et le client du projet. Boutons CLI `run HASH` et `score HASH`. `RUN/audit_hybrid.py` recoupe absence de fuite, ordre, timestamps, modèle, coûts, Brier et intervalles indépendamment.
- [ ] Après tests et préflight, lancer la passe unique si admise ; recouper avant/après le démo et les réglages. Lancer la suite Python, écrire `docs/recherche/2026-12-06-forex-local-jev-15m.md` et conserver les artefacts localement.

## Exécution

- [x] Modèle et panneau vérifiés, 96 cas dont 38 directionnels ; revue pré-envoi et 793 tests réussis.
- [x] Passe unique, 96 réponses valides, coût 2 520 µUSD, 0 incertain ; seuil non franchi. [Rapport](../../recherche/2026-12-06-forex-local-jev-15m.md).
