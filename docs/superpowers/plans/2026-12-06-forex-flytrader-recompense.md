# FlyTrader — Reward Learning Implementation Plan

> **For agentic workers:** use superpowers:executing-plans; run this local study inline with no further handoff as requested.

**Goal:** Mesurer l'apport de la valence apprise et du câblage de récompense sur le classement de trades Forex.

**Architecture:** Réutiliser les contrôles MT5 et le replay fixe, en gelant les entrées avant les ticks. Isoler la chronologie des récompenses de l'encodeur FlyTrader et évaluer quatre bras appariés.

**Tech Stack:** Python 3.12, NumPy/SciPy/pandas isolés par uv, pytest, MT5 natif sous Wine en lecture seule.

**Spec:** [FlyTrader — récompense](../specs/2026-12-06-forex-flytrader-recompense-design.md).

## Global Constraints

- Dates et comparateurs du protocole, aucun ordre, changement de modèle, d'Auto-trade, appel Jev ou calendrier. Ne pas modifier le moteur ni les anciens artefacts.
- Chemins neufs sous `data/analyses/2026-12-06-forex-flytrader-recompense/` (`RUN`) et un compte-rendu dans `docs/recherche/`.
- Branche existante selon AGENTS.md ; fichiers de recherche locaux, sans fusion ou push.

## Review Focus

1. Clôtures UTC autour de l'heure d'hiver : rejet d'un bloc traversant un changement, acceptation des deux journées ouvrées adjacentes.
2. Entrées ou issues inconnues : ne jamais les transformer en labels ; la séance d'évaluation garde tous les candidats.
3. Absence de fuite : résultat à l'échéance + 2 s, premier score indépendant du label courant.
4. Les témoins utilisent les mêmes entrées et gains ; sans dopamine la valence reste nulle, permutations appariées.
5. AUC des scores ex æquo, rééchantillonnage apparié, qualification refusée si couverture insuffisante.

### Task 1: Gel du lot et issues communes

- [ ] Ajouter `RUN/test_cohort.py` : test `broker_shift(clock,lo,hi)` des 23 et 26 octobre et d'un intervalle traversant le dimanche de transition ; `features(book,t,side)` causal, rendements inversés pour un short, fenêtre manquante retournée inconnue.
- [ ] `.venv/bin/python -m pytest -q "$RUN/test_cohort.py"` : rouge si interfaces absentes, vert après implémentation.
- [ ] Implémenter `RUN/cohort.py` : `bars`/`quotes` en natif Wine avec gardes du précédent export ; `freeze` extrait la règle `prepare_symbol` à partir de Last et les six valeurs, inscrit les empreintes, `labels` filtre en commun via `admissible` et remplit le témoin `reflex.replay(..., False)` avec `net_r`, `released_at` et cause d'exclusion. Les échecs de source sont distingués des trous de cotation.
- [ ] Exporter les graphiques par jour ouvré, geler le panneau, exporter les ticks après contrôle du SHA-256, puis produire `labels.json`. Vérifier les issues par rapport au replay déjà vérifié du témoin sur un corpus existant et les nouveaux chemins par un calcul indépendant.

### Task 2: Prédictions en ordre chronologique et rapport

- [ ] Ajouter `RUN/test_reward.py` pour `prequential(rows,models)` (label non révélé avant `released_at`, même entrée absente, prédiction précédente inchangée si label futur modifié), `auc(scores, labels)` et `qualifies(...)` avec blocs insuffisants. Exécuter en rouge.
- [ ] Dans `RUN/reward.py`, créer des modèles par symbole et une méthode `score(x,t)` avant `update(reward,t,trace)` ; implémenter les trois lésions officielles, la ridge, l'AUC (rangs avec ex æquo), la comparaison hebdomadaire appariée et les seuils figés. `scores.json` et `predictions.json` sont propres au lot. Répertorier les empreintes des données et sources upstream, versions et graines.
- [ ] Vérifier les tests ciblés et `.venv/bin/python -m pytest -q tests "$RUN/test_cohort.py" "$RUN/test_reward.py"` ; scorer une fois sur la période d'évaluation, vérifier AUC/filtrage/ordre de mise à jour et confier une revue finale en lecture seule. Documenter les scores par paire sans interprétation en P&L.

## Journal d'exécution

- [x] 420 entrées gelées avant import des ticks ; 385 issues connues confirmées par deux chronologies de sortie. Même compte démo et mêmes réglages avant et après lecture.
- [x] 165 scores d'évaluation vérifiés indépendamment, chronologie et intervalles contrôlés. Aucun des quatre symboles ne qualifie. [Rapport par paire](../../recherche/2026-12-06-forex-flytrader-recompense.md).
