# Cassures de Londres, évaluation réservée — Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` after the last reserved day. Nothing is scheduled; until then only the frozen protocol and read-only source checks are in scope.

**Goal:** Comparer Jev aux deux références déjà figées sur le premier test de Londres suffisamment couvert et chronologiquement isolé.

**Architecture:** Réutiliser le contrôle de couverture et la reconstruction en points entiers de la v2, dans un dossier neuf. Geler cas, sélection et requêtes distinctes des résultats, puis effectuer une seule passe Jev vérifiée si les seuils l'autorisent.

**Tech Stack:** Python, `zoneinfo`, SDK MT5 natif sous Wine en lecture seule, `BacktestJournal`, `SystemOneClient`, pytest.

**Spec:** [Réservation de 26 semaines](../specs/2026-12-06-jev-eurusd-cassures-londres-v3-design.md) avec le [protocole de la v2](../specs/2026-12-06-jev-eurusd-cassures-londres-v2-design.md).

## Global Constraints

- `RUN=data/analyses/2026-12-06-jev-eurusd-cassures-londres-v3/`. 26 semaines du 7 décembre 2026 au 6 juin 2027 inclus, heure Londres ; dernière séance théorique 4 juin. Ne pas évaluer ou envoyer avant le 7 juin 2027 ; ne pas modifier le calendrier ni les références consignés.
- Même EUR/USD Last et mêmes seuils : 36 cas sur 8 semaines, au moins 8 par classe après réponses, gain Brier ≥0,005 contre chacun des témoins avec borne basse >0. Maximum 60 prévisions et 12 renvois, 792 792 µUSD, aucun retry ni fallback. Démo lecture seule, aucun changement de réglage ou d'état actif ; conserver les artefacts localement.

## Review Focus

1. Fin de la période vérifiée par date Londres ; transitions Londres et serveur autour des week-ends, aucune barre hors intervalle.
2. Références v2 immuables ; échec de constat si SHA, compte ou précision ne concordent pas.
3. Échantillonnage à plafond constant, invariant au sens et aux labels, couverture calculée sur les cas sélectionnés.
4. Aucune fuite dans les requêtes, renvois exclus du score, réservations uniques et bornées.
5. Rapprochement du journal avec les 3 bras appariés, intervalles et règle de décision ; pas de conclusion de trading.

### Task 1: Lot consolidé après échéance

**Files:** `RUN/cohort_v3.py`, `RUN/test_cohort_v3.py`, `RUN/test-chart.json.gz`, `RUN/frozen-panel.json`, `RUN/outcomes.json`.

- [ ] Écrire en rouge `test_waits_until_close` : une date Londres du 6 juin 2027 refuse même l'import. `test_budget_sample_is_order_only` : 60 cas restent entiers, sur 120 seuls les index impairs 1…119 sont pris, une permutation des labels ne change pas les index. `test_reference_integrity` : SHA de référence ou de source modifié, ou scope/point différents, arrêt sans appel. Vérifier les trois tests en rouge avec `.venv/bin/python -m pytest -q "$RUN/test_cohort_v3.py"`.
- [ ] Implémenter la date d'autorisation et `sample_indices(n, cap) -> tuple[int, ...]` avec `((2*i+1)*n)//(2*cap)` si `n>cap`. Réutiliser l'export `native_london` en lecture seule avec les dates de la spec, puis `cohort_v2.point_book` et le sélecteur initial. Rejeter les semaines ou cas non vérifiables via les règles existantes, sans remplacement. Construire les renvois avec la même fonction, cap 12 sur les semaines sélectionnées.
- [ ] Sceller le panneau et les labels séparément, vérifier indépendamment la sélection des cas, les empreintes et l'absence de colonnes futures dans les dossiers. Tests verts et couverture ; si le seuil n'est pas atteint, rapporter l'arrêt et ne rien envoyer.

### Task 2: Appels et verdict

**Files:** `RUN/run_v3.py`, `RUN/verify_v3.py`, `RUN/test_run_v3.py`, `docs/recherche/2026-12-06-jev-eurusd-cassures-londres-v3.md` (rapport écrit à l'issue du pilote).

- [ ] Écrire et exécuter en rouge `test_prompt_and_identity`: inversion d'une issue n'affecte pas le flux sortant ; 73e tentative et mauvais modèle bloquent. `test_gate_and_repeat`: le renvoi ne compte pas, victoire sur le seul témoin historique ne qualifie pas, couverture insuffisante inconnue.
- [ ] Préparer la question binaire sur la même borne (signée à zéro), puis réutiliser `configured_tariff`, le client sans retry et `BacktestJournal` en fichier neuf. Vérifier activité démo, plafonds, dates, empreintes et schéma `noul` avant l'envoi. N'envoyer qu'une fois ; objectifs et données ne contiennent ni ordre ni signal live.
- [ ] Recalculer Brier et variations par blocs à partir des prix et réponses archivés, vérifier les coûts confirmés/incertains puis exécuter `.venv/bin/python -m pytest -q tests` et les tests du dossier. Publier couverture, verdict et limitations, sans changement de réglage ou déploiement.

## État au 6 décembre 2026

- [x] Dates et règles réservées avant toute séance ; portée historique du terminal contrôlée en lecture seule ; références v2 vérifiées hors ligne.
- [ ] Import d'évaluation et modèle : **en attente de la fin de période**. Aucun appel, ordre ou tâche automatique lancés.
