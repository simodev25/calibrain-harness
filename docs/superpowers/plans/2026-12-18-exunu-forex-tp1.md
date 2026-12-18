# EXUNU Forex TP1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Choisir une zone Forex M15 viable et filtrer le plan sur le TP1 net estimé.

**Architecture:** Une règle de coût partagée par le moteur et le pont valide le même objectif. Le Monitor distingue le ratio net à TP1 de l'objectif analytique TP2.

**Tech Stack:** Python, Decimal, MT5, TypeScript, pytest et Node.

**Spec:** `docs/superpowers/specs/2026-12-18-exunu-forex-tp1-design.md`

## Global Constraints

- 2:1 sur TP1 après le spread et la commission aller-retour configurée. Aucun changement de risque, plafond, réglages ou ancien ticket.
- Forex M15 uniquement ; pas de rejeu, d'ordre forcé, de bascule sur compte réel ou de changement Auto-trade.

## Review Focus

- BUY / SELL, arrondi du bracket et égalité au seuil ; pas de ratios calculés sur TP2 pour décider du LIMIT.
- Une première zone invalide n'empêche pas la suivante ; les analyses sans niveaux restent visibles.
- Commission nulle explicitement connue, cotation périmée ou inconnue, et spread qui augmente après `order_check`.
- TP2 et le suivi historique restent disponibles, et le comportement de l'or/H1/H4 est inchangé.

### Task 1: Net TP1, zone selection and chart

**Files:** `ctb/smc/{forex,plan,engine,service}.py`, `ctb/{server,smc/execution,broker/exunu_mt5}.py`, `web-next/lib/smc.ts`, `web-next/components/smc/{overlay,tradeBox}.ts`, tests ciblés existants.

- [x] Tests rouges : zone éloignée valide malgré la zone la plus proche invalide ; seuil net TP1 BUY et SELL ; frais inconnus ; variation du spread à la dernière revalidation MT5 ; ratio net transporté au graphique. Exécuter les tests ciblés avant le code.
- [x] Créer `ForexCosts(spread, commission_bp, tick_size)` et `is_fx_instrument(info)`, `tp1_net_rr(direction, entry, sl, tp1, spread, commission_bp)` dans `ctb/smc/forex.py`. Passer le contexte optionnel au moteur et à `StageInput` uniquement sur M15 Forex, distinguer `None` (règle d'origine) et contexte sans frais valides (pas de niveaux). Sélectionner la première zone qui passe par ordre de distance. Garder `riskReward` numérique et renseigner `riskRewardBasis='tp1_net'` sur les plans assortis de la règle et le ratio de la projection. Utiliser les paramètres et cotations courants ; le pont revalide le bracket déjà arrondi et refuse si le ratio n'est plus suffisant.
- [x] Tester Python, web, et cas réels ou simulés en lecture seule. Comparer les règles et l'export avant de mettre en service, sans toucher aux autres stratégies, et sans déployer si le compte ou la bascule ne sont pas sûrs.

## Vérification hors ligne

2 098 tests Python réussis et 7 ignorés, 158 tests web réussis et export statique construit. Rejeu exploratoire de 432 clôtures/paires sur six paires MT5 : 2 observations chiffrées avec l'ancienne règle, 11 avec un spread fixe simulé de 1 pip, 8 avec 2 pips. Sur GBPUSD le 18 décembre à 09:15 UTC, aucune zone chiffrée avant le correctif, une autre zone à 2,15:1 net à 1 pip et aucune à 2 pips. Les spreads sont des hypothèses fixes, aucun fill n'a été simulé, et l'échantillon ne mesure pas la rentabilité.

Revue indépendante : `test_forex_crossed_zone_does_not_hide_an_untouched_limit` et `test_manual_stale_forex_analysis_does_not_invalidate_a_working_limit` reproduisent les deux cas signalés et passent après correction. Utiliser le Bid/Ask courant pour essayer la prochaine zone et ne pas changer un bracket en attente lors d'une réanalyse manuelle. Le garde-fou juste avant envoi reste en place.

Déployé sur la démo OANDA depuis `data/deploy-exunu-forex.DFUQLvQj/release`. La release exacte a passé 146 tests Python ciblés et Chromium avec ordres simulés. Le pont et l'export actifs, le plafond de marge de 20 %, Auto-trade ON, les sept refus historiques et les deux positions GOLD présentes avant le redémarrage ont été vérifiés. Aucun ordre forcé et aucun ticket modifié.
