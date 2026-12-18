# EXUNU Watchlist TP1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Généraliser le TP1 net et la sélection de zone à toute la watchlist EXUNU M15.

**Architecture:** Le `SmcService` applique un modèle de coût commun en M15 sans distinguer le type MT5. Le pont, dédié aux LIMIT EXUNU M15, vérifie le ratio pour tous ses appels. Le contrat du Monitor reste `riskRewardBasis='tp1_net'`.

**Tech Stack:** Python, Decimal, pytest, MT5.

**Spec:** `docs/superpowers/specs/2026-12-18-exunu-watchlist-tp1-design.md`

## Global Constraints

- 2:1 net sur TP1, frais estimés comme auparavant, aucun changement H1/H4 ou autre stratégie.
- Ne pas rejouer de signal, modifier l'exposition ou envoyer d'ordre de test au broker. Préserver Auto-trade en démo.

## Review Focus

- Un métal avec spread trop élevé ne doit pas passer un seuil déjà vérifié ; frais non connus => pas d'ordre.
- Le pas de cotation du symbole et le TP1 natif restent cohérents. Les coûts zéro explicites restent valides.
- Aucun changement de comportement des signaux H1/H4 et des ordres en attente à une réanalyse.

### Task 1: Partager la règle existante et vérifier les métaux

**Files:** `ctb/smc/{forex,entry_costs,engine,plan,service}.py`, `ctb/broker/exunu_mt5.py`, `tests/test_{smc_plan,smc_routes,mt5_bridge}.py` et fixture navigateur si nécessaire.

**Interfaces:** Renommer `ForexCosts` en `EntryCosts`, `forex_costs` en `entry_costs` ; aucun changement au JSON d'analyse/ordre. `is_fx_instrument` n'est plus nécessaire. Le pont exige `limits['commission_bp']` pour tous les LIMIT EXUNU.

- [x] Étendre les tests existants à GOLD et SILVER avec leurs pas de cotation, à un symbole sans catégorie et à H1/H4 sans filtre net. Observer le rouge avant la modification.
- [x] Passer le contexte de coût pour chaque analyse M15, protéger les ordres projetés en attente quelle que soit la famille, et retirer le test Forex du pont. Adapter les fixtures dont le R:R grossier ne respecte plus le test net sans modifier les seuils.
- [x] Vérifier la suite Python, le scénario Chromium et les données de l'or, de l'argent et des autres symboles en lecture seule. Déployer le module M15 sur la même release et vérifier la démo, Auto-trade et les tickets inchangés, sans transaction de test.

## Vérification

- 13 échecs attendus avant le correctif : métaux et autres instruments traités avec l'ancienne règle.
- 2 116 tests Python réussis et 7 ignorés, dont 200 tests ciblés réussis dans la release préparée. Les modules ARM64, 158 tests web et Chromium avec acceptation/refus simulés ont été vérifiés. L'export n'a pas changé.
- À 17 h 11 (Paris), 25 symboles relus et analysés en M15 sans ordre ni écriture de journal. Tous avaient le pas de cotation MT5 ; GOLD et SILVER ont été vérifiés avec leurs ticks `.01` et `.001`. Un plan chiffré respectait la règle nette ; aucun plan chiffré sur ces deux métaux à cet instant.
- Revue indépendante : aucune régression détectée dans la règle M15. Ne pas utiliser le script de redémarrage générique : il viserait un ancien pont et peut démarrer la réconciliation EXUNU en mode OFF. Basculer le serveur et son pont depuis la release vérifiée seulement si le journal EXUNU n'a aucune exposition non résolue et que MT5 confirme l'absence d'ordre en attente. Protéger les positions existantes et vérifier l'état Auto-trade avant et après.
- La fixture Chromium utilise le calcul de coût réel sur les scénarios SELL et projette un TP1 net en regard d'un ordre simulé. Après restauration de la fraîcheur au terme du test de cotation périmée, les scénarios Auto-trade ON/refus et OFF passent sur la release exacte.
- Mise en service vérifiée à 17 h 16 (Paris), release `data/deploy-exunu-watchlist.jvR3dG0g/release`, pont à jour, démo OANDA, 25 symboles, Auto-trade ON, plafond de marge 20 %. Deux positions conservées et sept refus historiques inchangés ; aucun ordre de test ni rejeu.
