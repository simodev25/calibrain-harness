# XASSET Proposal Coverage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans for inline execution after review. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Afficher combien de cas une proposition DeepSeek produit sur la première moitié de l'archive, sans toucher à son évaluation.

**Architecture:** Produire un champ optionnel sur chaque plan concerné lors de sa création. Le panneau des campagnes lit ce champ à partir de la réponse existante et le distingue du résultat final.

**Tech Stack:** Python/SQLite, TypeScript/Next.js statique, pytest, Node et Chromium.

**Spec:** `docs/superpowers/specs/2026-12-13-xasset-proposal-coverage-design.md`.

## Global Constraints

- Précomptage sur première moitié uniquement, à titre indicatif. Pas de modification de `POLICY`, du choix des plans, ni des cibles notées.
- `8812` uniquement ; aucun déploiement des autres services, aucun changement de réglage, aucun nouvel appel DeepSeek facturé pendant la vérification, aucun commit/push.
- Plans anciens et plans hors périmètre : champ absent, aucune migration rétroactive. Ne pas relancer une campagne juste pour créer le champ.

## Review Focus

- Bougie ou résultat à la coupure : seul un résultat disponible strictement avant la coupure est éligible.
- Valeurs futures modifiées : le comptage reste identique.
- Une règle rare n'est ni retirée ni marquée rejetée par le précomptage.
- Zéro cas est un vrai résultat ; un champ absent est distinct de zéro ; exactement 200 n'entraîne aucun avertissement.
- Le même compteur reste visible après le verdict final et ne devient jamais le `OOS n` de la seconde moitié.

### Task 1 — Calcul avant évaluation

**Files:** `ctb/cross_asset/research.py`, `ctb/cross_asset/runtime.py`, `tests/cross_asset/test_research.py`, `tests/cross_asset/test_runtime.py`.

**Interface:** ajouter `preview_coverage: bool = False` (mot-clé) à `Agent.advance`, branché par `_work_once` pour une collection `ARCHIVE_ONLY` avec commandes locales ; sélectionner seulement les plans `origin == "model-proposal"`. Chaque plan concerné porte `discovery_coverage: {nonoverlapping_n: int, min_scored: int}`. `min_scored` provient de la politique du plan (`200`). Compter via `rows_for` puis `_nonoverlap` sur les `features` existantes de la première moitié, avec `outcome_stop` égal à la coupure. Aucun calcul de rendement estimé par modèle ou de score ; `discovery_coverage` n'entre ni dans la signature de règle ni dans la clé de réutilisation d'un essai.

- [x] Ajouter `test_archive_proposal_preview_counts_only_discovery_and_does_not_gate` à partir de vraies `Bar` de test : une règle avec conditions donne un compteur positif inférieur à 200, le plan est présent avant toute expérience, changer la seconde moitié ne change pas le compteur, la même règle sans opt-in n'a pas le champ, et l'évaluation s'exécute quand même. Cas de compteur nul et cas à la coupure (`30005` disponible au seuil, exclu).
- [x] Tests ciblés rouges avant le changement (`TypeError: preview_coverage`).
- [x] Implémenter l'interface ; un runtime hors archive ne transmet pas l'opt-in et les autres plans n'ont pas le champ (vérifié par `test_archive_api_shows_discovery_coverage_before_experiments_only_on_proposals`).
- [x] Tests Python ciblés verts ; suite `tests/cross_asset` **167 réussites**.

### Task 2 — Affichage et preuve navigateur

**Files:** `web-next/components/XAsset.tsx`, `web-next/tests/xasset.cjs`, `tests/browser_xasset_replay.py`.

**Interface:** champ optionnel `Hypothesis.discovery_coverage` et texte visible dans la ligne, indépendamment de la présence d'un résultat noté. Le précomptage est annoncé comme portant sur la première moitié. Pour `nonoverlapping_n < min_scored`, ajouter « Historique plus long recommandé ; le test continue. » Conserver la colonne `OOS n` existante.

- [x] Tests Node sur champ absent, zéro, 199 et 200 ; test Chromium avec un plan `PENDING`, précomptage visible, puis verdict et `OOS n` distincts. Données simulées, appels payants interceptés.
- [x] Échec constaté avant l'ajout (`Element type is invalid` / élément absent).
- [x] Affichage ajouté ; **118 réussites Node**, lint ciblé propre, export statique isolé `xasset-coverage-ui.lRITJn`.

### Task 3 — Vérifier et déployer l'aperçu seulement

- [x] Suite complète : **1394 réussites, 2 ignorés** (`pytest -q tests -rs`).
- [x] Avant redémarrage : `8812` en aperçu d'archive, aucune campagne `RUNNING`/`PAUSED`, lanceur et journal confirmés, PID voisins `8800/8801/8813` et observateur `73648` notés.
- [x] Redémarrage du seul lanceur isolé de `8812` (nouveau PID `97629`, export `xasset-coverage-ui.lRITJn`). Navigateur sans paiement vert ; 19 campagnes, 12 propositions et 5 commentaires conservés ; services voisins et observateur inchangés ; prédictions vides.

## Rulings et notes

- Ruling : le précomptage ne s'applique qu'aux plans `model-proposal` en aperçu d'archive (`allow_control` et collection `ARCHIVE_ONLY`) — coût si faux : une campagne pilote ou non-archive n'affiche pas le précomptage, comportement voulu.
- Ruling : le champ est ajouté après le classement des plans et n'entre ni dans la signature ni dans la clé de réutilisation — coût si faux : aucun, la sélection et la déduplication sont inchangées.
- Mineur différé : `_nonoverlap` est un utilitaire privé importé depuis `quant` ; acceptable dans le paquet.
- Campagne `fa586a39` (lancée manuellement à `12:22:34` UTC, terminée `12:23:12`, coût retourné `0,0000829 USD`, 12 tests rejetés) : antérieure au redémarrage, conservée telle quelle ; le précomptage ne lui est pas ajouté rétroactivement.
