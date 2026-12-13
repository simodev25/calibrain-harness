# Scraper Gold Visual Replay Implementation Plan

> **For agentic workers:** Use `executing-plans` inline. Steps use checkbox syntax. Keep changes local and don't commit or push.

**Goal:** Afficher les entrées, SL, TP, sorties et P&L du moteur Scraper Gold dans le replay Backtest sur les dates historiques choisies.

**Architecture:** Projeter le journal du moteur en événements de graphique, l'archiver dans le journal Backtest existant, puis le lire au curseur. Les positions sont suivies individuellement, et le P&L USD vient du règlement du moteur, sans inventer de forecast.

**Tech Stack:** Python, SQLite, pytest, Next.js, TypeScript et Lightweight Charts.

**Spec:** [Replay visuel Scraper Gold](../specs/2026-12-12-scraper-gold-visual-replay-design.md).

## Global Constraints

- Simulation uniquement, `GOLD.pro` M15, de 1 à 93 jours UTC terminés, hors trading et appels de modèle.
- Préserver l'horloge du moteur et ses tuples de parité. Les événements visibles suivent le curseur, sans anticipation.
- Jev/Laya et anciens runs lisibles. Aucun changement sur les comptes, l'Auto-trade ou le testeur.

## Review Focus

- Un fill sans clôture conserve son SL et TP et n'invente pas de P&L.
- Deux positions simultanées gardent leur propre SL et leur identité.
- Deux fermetures à la même seconde conservent l'ordre et les deux montants.
- Un run terminé avec zéro trade reste lisible sur toute la plage choisie.
- Les dates envoyées au moteur viennent de la preview, pas des defaults de recherche.

### Task 1: Archiver les événements et le règlement du moteur

**Files:** `ctb/backtest/scraper_gold.py`, `ctb/backtest/journal.py`, `ctb/backtest/runtime.py`, `ctb/backtest/service.py`, `ctb/backtest/playback.py`, `research/ea_analysis/scraper_gold/engine.py`. Tests: `tests/test_scraper_gold_backtest.py`.

- [ ] Tester une preview sur deux dates choisies : lancement sans appel modèle, entrée 2000/SL 1990/TP 2020, SL déplacé à 2005, clôture à 2005 avec P&L 4900 cents ; l'autre position reste ouverte. Ajouter deux sorties à la même seconde et le cas sans trade sur la plage complète.
- [ ] Vérifier que `.venv/bin/python -B -m pytest -q tests/test_scraper_gold_backtest.py` échoue avant la correction.
- [ ] Ajouter `engine.replay(..., on_close=None)` : publier `(ref, net_cents)` au règlement sans modifier les tuples canoniques. `run_period(start_ms, end_ms, *, history=...)` rend événements, solde et montants par position. Refuser un historique vide et normaliser les heures de la fenêtre selon l'horloge de la preview.
- [ ] `event_rows(events, net_by_ref, clock)` produit des pas ordonnés à leur heure réelle, avec `replay_event` (`entry`, `stop_update`, `exit`), `position_id` et P&L réalisé seulement en sortie. Archiver atomiquement le résultat dans `complete_local_replay(run_id, rows, report)` et marquer les nouvelles previews `replay_mode: events`.
- [ ] L'API `/runs/{id}/replay` utilise ces événements quand présents, conserve l'ordre à la même seconde et va jusqu'à la fin de la période d'un run terminé, même sans événement. Garder le chemin existant pour les autres runs.
- [ ] Tests ciblés Backtest, Scraper Gold et parité du moteur verts.

### Task 2: Afficher les positions au curseur

**Files:** `web-next/lib/backtest.ts`, `web-next/lib/backtest-playback.ts`, `web-next/components/BacktestReplay.tsx`, `web-next/components/Backtest.tsx`. Tests: `web-next/tests/backtest-playback.cjs`.

- [ ] Tester les positions simultanées, l'absence de P&L avant la sortie, puis le P&L cumulé exact de deux sorties. Vérifier que le test échoue avant la correction.
- [ ] Ajouter `replayPositions(events)` et `summarizeReplayCash(events)` ; afficher les SL/TP actifs et les clôtures dans le replay, et la courbe USD issue des sorties visibles. Garder le comportement Jev/Laya. Préciser que les anciens runs Scraper Gold doivent être relancés pour les nouveaux détails.
- [ ] Vérifier `npm --prefix web-next test`, TypeScript et l'export statique. Vérifier le parcours relecture et dates personnalisées sur une fixture locale si possible.
