# Jev Forex `choice-margin-v1` Implementation Plan

> **For agentic workers:** use `superpowers:executing-plans` for inline execution and track each checkbox below.

**Goal:** Remplacer le delta fictif du bras B par la conversion figée d’une réponse `choice`, de la fixture à l’évaluation.

**Architecture:** Conserver le client injecté et la séparation SQLite/évaluation. Le bras B valide une réponse `choice` et convertit ses poids avec des fractions exactes ; un nouveau marqueur SQLite sépare les journaux du prototype.

**Tech Stack:** Python, SQLite, pytest ; aucune dépendance nouvelle.

**Spec:** [conversion `choice-margin-v1`](../specs/2026-12-17-jev-forex-choice-conversion.md).

## Global Constraints

- M15, 240 minutes ; mêmes bras A/C, critères, miroir et coûts.
- Fixtures uniquement. Aucun client API, MT5, déploiement, écriture active ou collecte de 20 séances. Conserver les changements locaux sur la branche existante.

## Review Focus

1. Réponse malformée ou ancien scalaire : B invalide, aucun repli sur C.
2. Somme 0,998/1,002 : bornes incluses ; hors domaine : refus explicite.
3. Égalités et marge faible : pas de correction si égalité ; correction continue sinon.
4. Miroir indisponible : ne pas réutiliser seulement la vue réelle.
5. Journal antérieur et résultat invalide : pas de mélange des versions ; l’évaluation conserve le dénominateur sans Brier imputé.

### Task 1: Enregistrer et évaluer le bras `choice`

**Fichiers :** `research/jev_residual_shadow.py`, `tests/test_jev_residual_shadow.py`, `tests/test_jev_residual_evaluation.py`.

**Interfaces :** `record_opportunity` garde sa signature. Pour B, `ask` renvoie `(réponse Choice du bras, réception UTC)` et reçoit la question typée sur données fictives. `_choice_probability(base: float, answer: object) -> float | None` produit `p_B` ou `None`. L’évaluateur conserve son interface.

- [x] Adapter les fixtures du bras B ; vérifier les six exemples de la spec, les réponses invalides, les bornes de normalisation et le miroir. Vérifier qu’un ancien journal reste intact et qu’un chemin prouvé avec B invalide reste au dénominateur sans Brier imputé.
- [x] Lancer les deux fichiers de tests : échecs attendus sur le nouveau contrat.
- [x] Convertir B selon `choice-margin-v1`, sans accepter l’ancien delta. Utiliser uniquement le texte synthétique explicitement validé par le pilote. Incrémenter le marqueur du journal pour refuser une ouverture ancienne sans migration.
- [x] Isolation du miroir : détour d’import reproduit dans un sous-processus fictif avec un faux fichier `.restart-env.json`. Charger le miroir seulement au besoin et refuser le contexte d’application dédié ou supervisé avant d’importer sa configuration.
- [x] Relancer les tests ciblés avec le réseau bloqué : 78 réussis.
- [x] Relancer `.venv/bin/python -m pytest -q tests --tb=short` sur le lot final : 1 853 réussis, 7 ignorés.
- [x] Noter le périmètre et les contrôles dans la spécification et préserver le travail local sans commit/push ni collecte.
