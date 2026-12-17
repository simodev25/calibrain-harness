# Jev Forex résiduel — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use `superpowers:executing-plans` for inline execution, or `superpowers:subagent-driven-development` if explicitly selected. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construire sur données fictives un banc apparié qui détermine si la correction de Jev ajoute de la valeur nette à la référence Forex.

**Architecture:** Un collecteur de recherche rejoue des instantanés horodatés à travers un client factice A/B ; C vient de l’instantané. Il écrit un journal local distinct, sans cibles ni accès au moteur. Un module séparé lit le journal figé et, après la clôture, le rapproche avec les résultats disponibles.

**Tech Stack:** Python, SQLite de recherche, pytest ; bibliothèques existantes uniquement.

**Spec:** [`docs/superpowers/specs/2026-12-16-jev-forex-residual-shadow.md`](../specs/2026-12-16-jev-forex-residual-shadow.md).

**Suivi (17 décembre) :** les tâches 1–3 sont implémentées et testées sur
fixtures. La tâche 4 reste hors périmètre : aucun manifeste de collecte
réelle, appel au fournisseur ni branchement MT5.

## Global Constraints

- 17 paires Jev Forex isolées, M15, horizon exact de 240 minutes, événement de marché et gardes opérationnelles historiques satisfaites. Une fenêtre à la fois par paire. Ne pas traiter les gardes manquantes comme satisfaites.
- A et B : `typesafe/jev-1.14`, même état, même routage, une question par requête et même traitement miroir. C : `price_higher_at_horizon` enregistré, aucun appel. Comparaison secondaire seulement avec le questionnaire de production.
- Première étape sur fixtures exclusivement : ni MT5, ni clé/API, ni scheduler, ni base active, ni exécuteur. Aucun ordre, aucun changement de routes, protections ou Auto-trade. Toucher seulement `research/`, `tests/` et les documents Jev Forex.
- Toute collecte ultérieure nécessite une clôture fixée à 20 jours de cotation après le départ, des textes A/B scellés et un plafond de requêtes. Le pilote de format/latence, s’il est autorisé, n’entre jamais dans la cohorte.

## Review Focus

1. Réponse B « plausible » mais hors domaine, ou miroir absent d’un seul bras : ne rien corriger ni remplacer silencieusement (tâche 2).
2. Barres arrivées tardivement ou hors ordre : ne jamais les antidater ni réécrire une opportunité (tâche 1).
3. Crash après réservation mais avant réponse : garder l’opportunité, aucune relance automatique (tâche 2).
4. Chemin de marché non prouvé et échec du modèle le même jour : séparer les deux couvertures (tâche 3).
5. Fenêtre encore ouverte ou insuffisante : masquer les résultats économiques, jamais de prolongation décidée après lecture (tâche 3).

---

### Task 1: Instantanés et cohorte (~30 min)

**Fichiers :** `research/jev_residual_shadow.py`, `tests/test_jev_residual_shadow.py`.

**Interface :** `select_candidates(rows: Iterable[Snapshot], *, demo_account_id: str, symbols: frozenset[str], start: datetime, end: datetime, max_age: timedelta) -> list[Snapshot]`.
`Snapshot` expose `id`, `symbol`, `account_id`, `account_mode`, `model_id`, `tf`, `horizon_min`, `bar_close_at`, `available_at`, `state`, `p_base`, `sl_bp`, `tp_bp`, `has_event`, `hard_gates_clear`, `symmetrize`. Ce contrat ne transporte aucun label.

- [ ] Tests : une paire éligible sur deux observations distantes de 15 min → garder la première, accepter la prochaine exactement 240 min après ; autre paire au même moment → l’accepter. Rejeter hors liste, compte différent ou non démo, mauvais modèle, M5, horizon différent, calendrier/position bloquants ou inconnus, pas d’événement, `available_at < bar_close_at` et `available_at > bar_close_at + max_age`. Dupliqué identique → une ligne ; même identifiant mais données différentes → erreur.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_jev_residual_shadow.py -k candidate` : échec avant le sélecteur.
- [ ] Implémenter `select_candidates` : ordre stable `(available_at, id)`, limite temporelle `[start, end)` en UTC sur la barre et sa disponibilité, éligibilité booléenne explicite et base numérique finie dans `[0,1]`. Pour chaque paire, réserver jusqu’à `bar_close_at + 240 min`, quel que soit le résultat du modèle. Comparer à l’identité de démo approuvée dans les fixtures et exiger `account_mode == "demo"`.
- [ ] Réexécuter la commande : tous les cas de sélection passent.

### Task 2: Contrat A/B/C et reprise (~60 min)

**Fichiers :** `research/jev_residual_shadow.py`, `tests/test_jev_residual_shadow.py`.

**Interface :** `record_opportunity(run_id: str, candidate: Snapshot, *, store: ShadowStore, ask: FixturePredictor, deadline: datetime) -> None`.
`FixturePredictor` reçoit `arm`, l’état réel ou miroir et une question ; il renvoie un score et son horodatage de réception. `ShadowStore` expose une opportunité immuable et trois résultats, avec états `pending`, `ok`, `invalid`, `error`, `late` ou `interrupted`. Utiliser une base dédiée dans `tmp_path` pour les tests.

- [ ] Tests : A = `0.62`, B = `−0.08`, C = `0.55` → B = `0.47`, C inchangé, deux appels factices et état identique ; B = `0` → B = C. Avec miroir requis → quatre appels, appliquer la même symétrisation dans chaque bras, miroir manquant → bras inutilisable. B hors des bornes `[-p_base, 1-p_base]`, booléen, `NaN` ou réponse mal formée → `invalid` ; panne → `error` ; réception après l’échéance → `late`. Double livraison ou reprise après réservation → aucun nouvel appel, état incomplet `interrupted`.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_jev_residual_shadow.py -k opportunity` : échec avant l’enregistreur.
- [ ] Implémenter `record_opportunity` : réserver par `(run_id, id)` avant les requêtes. Pour A reprendre `build_questions(..., 240)["direction"]` ; pour B la fixture représente un réel signé, sans supposer de type réseau. Vérifier les bornes sans écrêtage. Pour le miroir, appliquer le delta à la base du miroir, puis combiner les probabilités comme dans `ctb/ensemble.py`. Conserver C, les horodatages et les statuts même sans résultat A/B.
- [ ] Réexécuter la commande : appariement, invalides, latence, reprise et isolement passent.

### Task 3: Évaluation séparée et grille de décision (~60 min)

**Fichiers :** `research/jev_residual_evaluation.py`, `tests/test_jev_residual_evaluation.py`.

**Interface :** `evaluate(run: FrozenRun, rows: Sequence[Opportunity], outcomes: Mapping[str, Outcome], *, as_of: datetime) -> Evaluation`.
`FrozenRun` apporte les dates de séance, la clôture et les seuils de couverture fixés avant le départ ; `Outcome` apporte la disponibilité réelle, la cible binaire et les R nets simulés long/short, nominal et stressé. Le résultat sépare couverture, Brier apparié et économie.

- [ ] Tests : clôture ou horizon non atteint → pas de score ; une réponse manquante avec chemin prouvé → abstention et `0 R`, jamais de Brier imputé ; chemin indisponible → exclure du R des trois bras et le compter en couverture. `p == 0.5` → `0 R`. Les intervalles rééchantillonnent les mêmes jours UTC et les mêmes lignes dans tous les bras, pas les paires isolément. Si seule la moyenne de B est positive, ou si un seul écart perd son avantage au stress → ne pas avancer ; couverture insuffisante → `inconclusive`.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_jev_residual_evaluation.py` : échec avant l’évaluateur.
- [ ] Implémenter `evaluate` : Brier B−A et B−C sur leurs sous-échantillons appariés, avec dénominateurs et échecs publiés séparément. Économie par opportunité avec stop/cible identiques, bootstrap de jours entiers, bornes basses unilatérales à 95 % pour l’absolu et à 97,5 % pour chacun des deux écarts appariés (Bonferroni). Exiger les trois bornes positives aux coûts nominaux et au stress de +1 pb (`1 / sl_bp` en R uniquement en cas d’entrée, sans recompter le coût nominal).
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_jev_residual_shadow.py tests/test_jev_residual_evaluation.py` : tous les tests ciblés passent. Vérifier dans le diff l’absence de client réseau, d’écriture active et d’import du moteur.

### Task 4: Conditions avant collecte — hors du lot fixtures

- [ ] Vérifier sur la documentation Jev le format signé effectivement supporté. Le parseur local actuel traite `noul` comme une probabilité `[0,1]`, pas comme un delta. Ne pas inventer un type API ni envoyer un delta négatif sous `noul`. Si la cible doit être reformulée pour le fournisseur, amender le protocole et le figer **avant** de lancer.
- [ ] Vérifier la démo avant toute lecture MT5. Prouver l’export privé des états horodatés et des gardes, sans labels et sans écriture active. Confirmer la couverture des chemins bid/ask et la disponibilité des frais ; aucune interpolation.
- [ ] Sceller un manifeste versionné : univers/compte, textes A/B, routage et miroir, date/20 séances exactes, échéance d’une réponse, budget total et arrêt, seuils minimaux de couverture des réponses et des chemins, méthode de coût et règle d’évaluation. Aucun score intermédiaire. Si le plafond ou un défaut de couverture rend la fenêtre inutilisable, conclure « données insuffisantes ».

**Dépendances et jalons.** Les fixtures ne dépendent d’aucun accès externe (environ 2 h 30 + 25 min de marge). Le schéma de réponse signé, la disponibilité des instantanés frais et la couverture bid/ask restent à établir avant la collecte. La décision de recherche n’intervient qu’après le lot prospectif et la maturation du dernier horizon. Aucun changement de production ne fait partie de ce plan.
