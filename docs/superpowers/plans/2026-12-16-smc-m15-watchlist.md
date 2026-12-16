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

- [ ] Ajouter des cas asynchrones dans `tests/test_smc_routes.py` : premier `on_bar_close` M15 crée un résultat sur un symbole sans record ; un second appel avec le même `close_ms` garde son `id` ; un ancien `close_ms` et un cas sans historique suffisant n’écrivent rien. Tester la reprise depuis SQLite, la préservation d’un plan H1 actif, zéro appel au narrateur sur un résultat neutre et un seul appel pour un plan porté sur plusieurs bougies.
- [ ] Exécuter `.venv/bin/python -m pytest -q tests/test_smc_routes.py` et vérifier que les nouveaux cas échouent sans le scan.
- [ ] Sur les nouvelles clôtures M15, analyser les symboles déjà présents dans le flux du store même sans `prev`. Réutiliser la vérification de fraîcheur du feed, la fusion des zones de même unité et `_carry` sur les plans actifs de même unité. Conserver le suivi des analyses manuelles non M15. Ne lancer aucune analyse sur le cache au démarrage. Borner la narration automatique en protégeant sa section d’appel avec un sémaphore et revalider l’identifiant du résultat après attente.
- [ ] Vérifier `.venv/bin/python -m pytest -q tests/test_smc_*.py`.

### Task 2: Voyant Markets et raccordement au graphique

**Fichiers :** `ctb/smc/service.py`, `ctb/server.py`, `web-next/lib/smc.ts`, `web-next/lib/smc-store.ts`, `web-next/components/Monitor.tsx`, `web-next/app/globals.css`, `tests/test_smc_routes.py`, `web-next/tests/smc.cjs`, `web-next/tests/smc-store.cjs`.

**Interfaces :** chaque ligne de `/api/monitor` contient `smcAlert: null | {direction: "BUY" | "SELL", issuedAt: number, entry: number, target: number}` (`issuedAt` en ms) ; la valeur est nulle sans plan actif confirmé ou si la cotation n’est pas fraîche. `smcAlertStyle(alert, nowMs)` fournit couleur, libellé et temps de pulsation restant.

- [ ] Ajouter un test de résumé serveur pour BUY/SELL actifs, un objectif du mauvais côté, un plan terminé et un plan prévisionnel. Ajouter un test front vérifiant la couleur des deux sens, la fin de la pulsation après 45 s, et que le suivi d’un symbole monté continue de le rafraîchir après un 404.
- [ ] Vérifier le rouge avec les commandes de tests ciblées (pytest et `node --test tests/smc.cjs tests/smc-store.cjs`, depuis `web-next` pour Node).
- [ ] Dans `SmcService.alert(symbol)` retourner uniquement les données d’un plan actif confirmé dont les niveaux sont finis, positifs et ordonnés. Dans `/api/monitor`, rendre `smcAlert` nul si le flux ou la cotation du symbole est périmé. Utiliser `issuedAt` comme identité d’animation ; rendre le libellé accessible et désactiver uniquement l’animation en mode mouvement réduit. Continuer le polling du symbole sélectionné tant que la vue l’observe, même après un 404, sans redemander les 30 analyses.
- [ ] Tester sur une page locale de test, sans réseau courtier : ligne verte/rouge à l’arrivée du plan, graphique du symbole sélectionné alimenté, ni couleur ni pulsation pour une projection, pas de requête d’ordre. Exécuter `npm test` et `npm run build` depuis `web-next`, puis confirmer les tests Python.
