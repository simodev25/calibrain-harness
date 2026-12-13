# Scraper Gold Candle Playback Implementation Plan

> **For agentic workers:** Execute inline; keep changes local, no commits or push.

**Goal:** Avec Play, faire avancer le graphique Scraper Gold d'une bougie M15 visible à la fois, sans perdre le pas manuel événement par événement.

**Architecture:** Le curseur manuel reste lié à la chronologie complète. Le minuteur de lecture automatique suit une chronologie de bougies et, à la fin, la borne disponible ; les événements entre deux bougies sont visibles au plus tard à la seconde bougie, jamais avant leur heure. Le mode Scraper Gold ne saute pas à la fin d'un run qui vient de terminer.

**Tech Stack:** React, TypeScript, Lightweight Charts, Playwright.

**Spec:** [Replay visuel Scraper Gold](../specs/2026-12-12-scraper-gold-visual-replay-design.md), précisé par la demande de lecture bougie par bougie.

## Global Constraints

- Limiter la correction à Scraper Gold ; préserver le comportement Jev/Laya.
- Aucun changement au moteur, aux dates choisies, à l'API, au compte ni à l'Auto-trade.

## Review Focus

- Plusieurs événements dans une bougie ne consomment pas d'intervalle de lecture supplémentaire.
- Pause garde la bougie en cours ; reprise et rembobinage ne dévoilent pas le futur.
- Un run terminant son calcul ne quitte pas le début en l'absence d'action de l'utilisateur.
- Play est réutilisable depuis la fin ; aucune bougie inventée pendant un trou.
- Les flèches conservent le contrôle fin sur les SL et les sorties.

### Task 1: Separate Play from manual stepping

**Files:** `web-next/lib/backtest-playback.ts`, `web-next/components/BacktestReplay.tsx`, `web-next/tests/backtest-playback.cjs`, `tests/browser_scraper_gold_replay.py`.

- [ ] Écrire les cas Play avec trois événements avant la première clôture, puis pause, reprise et relance depuis la fin. Le fixture navigateur démarre sur un run en calcul qui devient terminé ; le curseur reste au début. Exécuter d'abord le test contre l'export actuel : il doit échouer.
- [ ] Ajouter `candlePlayTimeline(timeline, endAt?)` ; sélectionner cette grille dans `useBacktestPlayback(source, candlePlayback)` et ne changer que le minuteur de lecture, pas les flèches. Retourner `canPlay` et permettre une relance en fin de run, uniquement côté Scraper Gold.
- [ ] Vérifier tests web, export statique et tests navigateur Scraper Gold et Jev. Installer uniquement l'export front sur le port 8800 sans redémarrage ; vérifier dans le navigateur avec un run archivé.
