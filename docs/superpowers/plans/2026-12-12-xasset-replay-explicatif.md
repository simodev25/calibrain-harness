# Replay explicatif XASSET — Implementation Plan

> Exécuter localement avec `executing-plans` et les étapes de test ci-dessous.

**But :** rejouer les archives M5 du début choisi et expliquer la réaction de XASSET, avec commentaire DeepSeek optionnel.

**Architecture :** routes réservées à l'aperçu pour la plage disponible, l'instantané causal et la demande d'explication. Composant React indépendant du tableau d'observations ; avance de 300 s, y compris à travers les trous, sans action de marché. OpenRouter achève au plus un appel par contexte réservé dans le journal d'aperçu.

**Spec :** [design approuvé](../specs/2026-12-12-xasset-replay-explicatif-design.md). Python/aiohttp/SQLite et Next.js statique existants ; aucune dépendance nouvelle.

## Contraintes et décisions

- Analyse de l'archive seulement sur `8812`. Ne pas toucher au pilote `8813`, à l'observateur ou aux instances `8800` / `8801`. Construire l'export dans un répertoire isolé et recharger uniquement `8812` sur son journal actuel.
- Dates d'entrée et sortie libellées UTC. `at` est la clôture d'une bougie M5 ; temps simulé `at + 5 s`. Avant ce temps aucune bougie suivante ; barres réservées exclues ; l'heure d'ingestion historique ne devient pas une promesse de disponibilité réelle.
- DeepSeek V4.1 Flash via la clé OpenRouter existante, uniquement par POST explicite, JSON strict, quota de 12 appels sur 24 h dans l'aperçu et 320 jetons de sortie par appel, sans outils. Journal distinct des campagnes dans la même base d'aperçu. Pas de prévision, d'ordre, de P&L ou de promotion de règle.
- Maintenir les changements dans l'arbre de travail existant ; pas de commit, merge ni push.

## Tests et réalisation

1. **Instantané causal** — `ctb/cross_asset/replay.py`, `tests/cross_asset/test_replay_preview.py`. Écrire d'abord un test à `at=300` qui conserve la bougie clôturée à 300, cache la suivante et reste identique après ajout futur ; une fenêtre réservée reste vide même quand les bougies sont présentes ; un trou ne devient pas une clôture inventée. Implémenter `ReplayArchive.bounds()` et `ReplayArchive.snapshot(symbol, at)` : sélection via `MarketData.bars(public=True)`, réutilisation des features et du seuil de choc existants. GET `/api/cross-asset/v1/replay` (plages par paire) et `/api/cross-asset/v1/replay/step?symbol=…&at=…` (bougies sélectionnées et faits de l'instant). `pytest -q tests/cross_asset/test_replay_preview.py` rouge puis vert.
2. **Commentaire isolé** — mêmes fichiers et `ctb/cross_asset/proposer.py` pour partager le transport JSON borné sans changer les campagnes. Faux OpenRouter HTTP : vérifier absence d'appel en GET, un seul appel concurrent/répété au même instant, contexte agrégé sans OHLC brut/Jev, et rejet des POST non conformes. `POST …/replay/explain` accepte uniquement `{symbol,at}` ; résultat `{status,text?,cost_usd?}` ; réservation unique avant réseau et mémorisation des réponses ou refus incertains. Faire passer les tests du replay et du proposeur existant.
3. **Interface** — `web-next/components/XAssetReplay.tsx`, `Terminal.tsx` et `web-next/tests/xasset.cjs`. Tester d'abord la mise en page, les états de manque de données et le cloisonnement du commentaire selon le pas. Ajouter navigation Observations/Replay, graphique lisible, date et paire, Lecture/Pause/+1 et bouton DeepSeek. Les requêtes en retard ne doivent pas mettre à jour une autre bougie. Vérifier avec `npm test` et Chromium : choix de date, progression, pause, puis action manuelle.
4. **Livraison locale** — raccorder les routes à l'archive uniquement dans le lanceur du port `8812`; construire l'export à part ; ne redémarrer que cette instance avec sa base existante. Vérifier les quatre ports, la campagne antérieure, les prévisions/ordres désactivés, le résultat DeepSeek et sa réutilisation. Exécuter `.venv/bin/python -m pytest -q tests` et `npm --prefix web-next test`, puis documenter le résultat.

Points de revue : embargo et horloge de lecture, données absentes vs neutres, commentaire ancien sous une bougie nouvelle, réservation/reprise OpenRouter et isolation de l'aperçu.

## Journal d'exécution

- Ruling: garder `feature/jev-backtest` et les modifications locales XASSET existantes ; isoler l'export statique et le processus d'aperçu plutôt que déplacer les travaux non suivis dans un worktree. Pas d'intégration git implicite.
- 1–2 : tests manquants observés en rouge puis 6 tests du rejeu et du proposeur réussis ; le modèle de recherche existant garde son enveloppe de propositions. Le commentaire ne reçoit que les faits agrégés déjà calculés par le replay ; pas de prix bruts ni de données futures.
- 3 : deux tests frontend d'abord en échec puis 107 tests réussis ; export Next.js isolé. Le navigateur vérifie date, pas de cinq minutes, lecture/pause, trou du week-end, appel explicite et masquage des commentaires des autres étapes.
- 4 : premier déploiement local `8812` sur le journal préexistant ; `8800`, `8801`, `8813` et observateur inchangés. Ancienne campagne conservée, prédictions vides, routes de trading refusées. Une explication réelle (EURUSD, 10/12 09:00 UTC) reçue à 0,0000635 USD ; la répétition a renvoyé le résultat enregistré. Suite projet initiale : 1 319 réussis, 2 ignorés.
- Revue finale : horloge simulée avec secondes distincte de la clôture, remise à zéro du graphique et de ses boutons lors d'un changement de paire, cache consultable sans clé. Les nouveaux tests ont reproduit le défaut d'horloge et du cache ; couverture supplémentaire du passage sur une bougie réservée. Garde-fou testé sur un coût provider impossible à convertir ; libellé du score indisponible élargi aux fenêtres trop uniformes.
- Suite Python après revue : 1 320 réussis, 2 ignorés ; suite frontend : 107 réussis. Chromium a aussi reproduit une date saisie avant la réponse de chargement qui était remplacée par le défaut ; le défaut ne remplace désormais qu'un champ vide.
- Livraison finale : rechargement de `8812` sur le même journal et l'export isolé `calibrain-xasset-replay-ui.rasvha/out`. Chromium sur la version servie confirme l'horloge avec secondes, le pas de cinq minutes, lecture/pause, changement de paire, trou de données et saisie précoce conservée. Le commentaire DeepSeek réel a été relu sur mobile après redémarrage sans deuxième réservation. Les trois autres services et l'observateur ont gardé leurs PID. Rien n'a été poussé ni fusionné.
