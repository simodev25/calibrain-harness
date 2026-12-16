# Analyse SMC M15 automatique — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Analyser la watchlist sur les clôtures M15 et faire ressortir les nouveaux plans valides dans Markets.

**Architecture:** `SmcService` s’appuie sur `Mt5Feed.on_bar_close`. `/api/monitor` fournit un signal compact pour chaque ligne, sans requête par symbole.

**Tech Stack:** Python, aiohttp, SQLite, Next 16, React, CSS, pytest, node:test.

**Spec:** `docs/superpowers/specs/2026-12-16-smc-m15-watchlist-design.md`

## Global Constraints

- Données MT5 disponibles uniquement ; aucun ordre, aucune modification de l’Auto-trade.
- Un seul plan suivi par symbole ; préserver tout plan H1/H4 actif.
- Narration automatique uniquement pour un nouveau plan, deux appels simultanés au maximum.
- Alerte achat verte, vente rouge, pulsation de 45 secondes au maximum avec alternative statique pour `prefers-reduced-motion`.
- Avant toute édition de `web-next`, lire `web-next/AGENTS.md` et la documentation locale Next.js correspondante.

## Review Focus

1. Aucun navigateur connecté ne doit être nécessaire, ni un clic manuel préalable (tâche 1).
2. Clôture périmée, reçue en double ou données insuffisantes : pas de nouvelle analyse en boucle (tâche 1).
3. Un scan M15 ne remplace pas un plan H1/H4 actif (tâche 1).
4. Pas de clignotement pour un simple biais, un plan invalidé ou une cotation périmée (tâche 2).
5. Un plan gardant son `issuedAt` ne redémarre pas l’animation et le Monitor découvre une analyse apparue après un 404 (tâche 2).

---

### Task 1: Scan serveur

**Fichiers :** `ctb/smc/service.py`, `ctb/smc/routes.py`, `tests/test_smc_routes.py`.

**Interfaces :** conserver `SmcService.on_bar_close(symbol, tf, close_ms=None)` ; ajouter l’option `automatic=False` à `_commit(record, *, automatic=False)`. Persister le dernier `close_ms` traité pour une analyse automatique sous une clé interne, masquée par `public()`.

- [x] Tester la première analyse M15, les doublons, les clôtures périmées, l’historique insuffisant, la reprise SQLite, la préservation H1 et la narration.
- [x] Vérifier que les nouveaux cas échouent sans le scan.
- [x] Analyser les symboles du flux sur clôture M15 fraîche, sans traiter le cache au démarrage. Préserver les plans actifs et borner la narration automatique à deux appels simultanés.
- [x] Vérifier `.venv/bin/python -m pytest -q tests/test_smc_*.py`.

### Task 2: Voyant Markets et raccordement au graphique

**Fichiers :** `ctb/smc/service.py`, `ctb/server.py`, `web-next/lib/smc.ts`, `web-next/lib/smc-store.ts`, `web-next/components/Monitor.tsx`, `web-next/app/globals.css`, `tests/test_smc_routes.py`, `tests/browser_smc_analysis.py`, `web-next/tests/smc.cjs`, `web-next/tests/smc-store.cjs`.

**Interfaces :** chaque ligne de `/api/monitor` contient `smcAlert: null | {direction: "BUY" | "SELL", issuedAt: number, entry: number, target: number}` (`issuedAt` en ms) ; la valeur est nulle sans plan actif confirmé ou si la cotation n’est pas fraîche. `smcAlertStyle(alert, nowMs)` fournit couleur, libellé et temps de pulsation restant.

- [x] Tester BUY/SELL actifs, les niveaux invalides, les plans terminés et les projections. Tester les deux couleurs, la fin de pulsation et la reprise après un 404.
- [x] Vérifier le rouge avec pytest et `node --test tests/smc.cjs tests/smc-store.cjs`.
- [x] Exposer le plan actif validé sur `/api/monitor` si le prix est frais. Utiliser `issuedAt` comme identité du voyant, respecter la réduction des animations et continuer le polling du symbole sélectionné.
- [x] Vérifier les couleurs, le graphique, l’absence d’alerte sur projection et l’absence de requête d’ordre dans Chromium hors courtier. Exécuter `npm test`, `npm run build` et les tests SMC Python.
