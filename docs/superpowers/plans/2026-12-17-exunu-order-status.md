# EXUNU Order Status Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ne plus confondre « niveau touché » et « position MT5 ouverte », notamment pour USDCHF.pro.

**Architecture:** La réponse SMC expose une synthèse de journal `execution: {status, ticket, reason} | null`, rattachée à l'identité et au compte du plan. La carte affiche séparément le suivi du prix et cette synthèse. Le pont rend ses refus de cotation plus lisibles sans changer les contrôles.

**Tech Stack:** aiohttp, SQLite, pytest, React, Next 16, Node test.

**Spec:** `docs/superpowers/specs/2026-12-17-exunu-order-status-design.md`

## Global Constraints

- Aucun replay, aucun nouvel ordre de test, aucune modification du moteur, des seuils ou d'Auto-trade.
- Un ticket MT5 appartient au compte et au plan d'origine ; ne jamais l'associer par symbole seul.

## Review Focus

- Un plan conservé après une nouvelle clôture et un redémarrage retrouve toujours son premier ordre.
- Une analyse manuelle ou issue d'un autre compte ne récupère pas un ticket antérieur.
- Prix touché, refus natif et confirmation incertaine ne sont pas des positions ouvertes.
- Le refus « entrée déjà atteinte » reste un refus avant écriture MT5 ; aucun ordre de rattrapage.

### Task 1: Exposer et afficher l'état d'exécution réel

**Files:** `ctb/smc/service.py`, `ctb/smc/journal.py`, `ctb/smc/routes.py`, `ctb/server.py`, `ctb/broker/exunu_mt5.py`, `tests/test_smc_routes.py`, `tests/test_mt5_bridge.py`, `web-next/lib/smc.ts`, `web-next/components/Monitor.tsx`, `web-next/components/smc/TradeTrack.tsx`, `web-next/tests/smc-tracking.cjs`.

- [x] Écrire les tests de réponse SMC pour le même plan après redémarrage, la séparation par compte, et l'analyse manuelle ; tester les libellés refus, soumis, confirmé et incertain ; tester le détail du refus au pont sans ordre envoyé.
- [x] Observer le rouge des tests ciblés, puis implémenter la synthèse issue du journal, sa présentation et les motifs explicites au pont.
- [x] Vérifier pytest, les tests navigateur ON/OFF et refus, `npm test` et `npm run build`. Garder intactes les autres stratégies et le signal USDCHF déjà refusé.
