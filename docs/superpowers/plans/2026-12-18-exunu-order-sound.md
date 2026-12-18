# EXUNU Order Sound Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Jouer le bip existant lors d'une nouvelle confirmation d'ordre LIMIT EXUNU.

**Architecture:** L'exécuteur appelle un hook de notification après confirmation MT5 journalisée ; le serveur publie un événement WebSocket distinct, que la page remonte au lecteur audio existant. Aucun changement de courtier, de stratégie ou de préférence.

**Tech Stack:** Python, aiohttp, TypeScript, Playwright, Node test.

**Spec:** `docs/superpowers/specs/2026-12-18-exunu-order-sound-design.md`

## Global Constraints

- **Sound ON / OFF** existant, un bip par ticket par session, temps réel uniquement.
- Aucun ordre réel ou synthétique envoyé au broker pour tester, aucun rejeu, aucun changement des réglages.

## Review Focus

- Le signal analytique, les refus et les confirmations sans ticket valide restent silencieux.
- Un ticket retrouvé à la réconciliation (notamment au démarrage) ne crée pas une nouvelle notification.
- Un autre compte, les anciens événements, les doublons, le mode muet et le rechargement restent silencieux.
- Un EXUNU LIMIT confirmé avant le retour en zone peut sonner même si aucun plan confirmé n'est encore affiché.
- Le son des autres trades et le bouton Test restent inchangés.

### Task 1: Confirmer et jouer le bip temps réel

**Files:** `ctb/smc/execution.py`, `ctb/server.py`, `web-next/lib/{data,trade-sound}.ts`, `web-next/components/TradeSoundControl.tsx`, `tests/test_exunu_execution.py`, `web-next/tests/trade-sound.cjs`, `tests/browser_smc_analysis.py`.

**Interfaces:** `ExunuExecutor(..., on_submitted: Callable[[ExunuIntent, int], None] = ...)` reçoit l'intention et le ticket positif après la mise à jour durable. WebSocket `kind: "exunu_order_submitted"`, `data: {action: "exunu_order_submitted", market_id, broker_ticket, symbol, confirmed_ts}`. Le module audio garde `handleTradeEntry(event, marketId)` et l'identité de session existante `[market_id, broker_ticket]`.

- [x] Ajouter le test Python du hook : confirmation avec ticket `88` journalisé, pas de nouvel appel sur un doublon, réconciliation ou acquittement non confirmé.
- [x] Ajouter les tests Node pour une notification valide avec ticket `102`, identiques à un son normal, et le silence pour événement ancien, autre marché, sans ticket, doublon et mode OFF. Étendre le test de transport WebSocket au nouveau type sans traiter le texte du journal.
- [x] Observer les régressions rouges (`.venv/bin/python -m pytest -q tests/test_exunu_execution.py`, `node --test tests/trade-sound.cjs` depuis `web-next`).
- [x] Raccorder le hook de `submit`, le message temps réel du serveur et le lecteur partagé. Distinguer strictement l'action de notification de l'ouverture d'une position ; conserver les critères de fraîcheur et de compte.
- [ ] Le test Chromium `tests/browser_smc_analysis.py` active Son et observe les déclenchements audio avec les ordres simulés : ON → 2 confirmations, refus d'un des deux → 1, Auto-trade OFF → 0. L'annulation suivante et le rechargement ne rejouent rien. Vérifier la suite Python, `npm test` et `npm run build`.
- [ ] Si la version est mise en service, prévalider l'export et le serveur, garder le compte démo et Auto-trade inchangé, et vérifier la release sans placer de ticket de test.
