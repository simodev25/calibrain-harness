# Mini-dashboard P&L du replay

**Spec :** [P&L du replay](../specs/2026-12-04-jev-replay-pnl-design.md). Travail local sur la branche en cours ; aucun appel Jev ni déploiement implicite.

- [x] Ajouter à `web-next/tests/backtest-playback.cjs` des cas gains/pertes, non-résolu, aucune clôture et clôture à zéro. Constater le rouge puis implémenter `summarizeReplayPerformance` dans `web-next/lib/backtest-playback.ts` : courbe cumulée par heure de sortie, mesures sur les sorties chiffrées uniquement, pic de référence à zéro et décompte séparé des issues inconnues.
- [x] Dans `tests/browser_backtest.py`, vérifier que le panneau « P&L at replay time » affiche le résultat à la sortie, l’enlève après rembobinage, et reste absent en aperçu de prix. Constater le rouge sur le build précédent, puis rendre le panneau dans `web-next/components/BacktestReplay.tsx` en utilisant les événements déjà filtrés au curseur. Styles locaux adaptatifs dans `web-next/app/globals.css`.
- [x] Recette : 93 tests web, export statique, test navigateur aux trois largeurs, 745 tests Python et `git diff --check` sur les chemins concernés. Les chiffres du run US500.pro archivé concordent aussi en lecture seule : 14 clôtures, −5,06 R. Rapport détaillé et serveur inchangés.
