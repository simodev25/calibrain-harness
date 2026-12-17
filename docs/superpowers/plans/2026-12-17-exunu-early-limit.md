# EXUNU Early LIMIT Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Déposer le LIMIT d'un nouveau scénario M15 en attente de retour, avant que son entrée soit atteinte.

**Architecture:** `SmcService` produit une intention à partir des niveaux projetés valides et associe la zone au journal durable. L'exécuteur, le pont et leurs contrôles natifs restent autoritaires. L'API dissocie le plan de prix du résultat MT5 dès la projection.

**Tech Stack:** Python, SQLite, pytest, aiohttp, Next 16, React.

**Spec:** `docs/superpowers/specs/2026-12-17-exunu-early-limit-design.md`

## Global Constraints

- Compte démo, Auto-trade ON, LIMIT seulement, stop et TP1 natifs. Risque, spread, calendrier et protections inchangés.
- Expiration native à la clôture M15 suivante ; pas de replay ni de deuxième tentative pour la même zone/sens, aucun ordre forcé de validation.
- Le prix touché ne confirme pas un fill MT5 ; une projection n'est pas un plan SMC confirmé.

## Review Focus

- OFF → ON, répéter une clôture, redémarrer, effacer le graphique ou confirmer le retest : aucun doublon.
- Une projection sans prix, de sens inattendu ou déjà franchie ne produit aucun ordre natif.
- Invalidé par les prix ou par un autre plan : annulation de l'attente seulement ; le résultat natif garde la priorité.
- Un ordre projeté peut être consulté sans `plan`, puis conserve le même ticket si l'analyse se confirme.

### Task 1: Dédoublonner et armer un LIMIT de retracement

**Files:** `ctb/smc/service.py`, `ctb/smc/journal.py`, `ctb/smc/execution.py`, `tests/test_smc_routes.py`, `tests/test_exunu_execution.py`.

**Interfaces:** `SmcJournal.observe_exunu_setup(symbol, setup_key) -> bool` enregistre la première apparition de la zone. `SmcService.current_intent(intent) -> bool` revalide les niveaux et la durée pour la réconciliation ; `execution_status(record, market_id)` lit le même identifiant depuis la projection ou le plan.

- [x] Écrire les cas `test_projected_retrace_prepares_one_order_before_a_ready_plan` et `test_projection_seen_while_off_is_not_replayed_after_restart` : intention native dès la projection structurée, aucun `plan`, même statut transmis lors du retest et aucune seconde intention ; statut lecture seule et annulation si invalidé.
- [x] Exécuter `.venv/bin/python -m pytest -q tests/test_smc_routes.py tests/test_exunu_execution.py` et observer les nouvelles assertions en échec.
- [x] Enregistrer l'identité et les niveaux du scénario d'origine, et appeler la même voie de LIMIT. Ne pas réutiliser un plan déjà visible au startup. Séparer `current_intent` (l'ordre peut être en attente ou se déclencher à droite du retest) de la confirmation native du fill.
- [x] Relancer les tests ciblés et commiter.

### Task 2: Afficher l'ordre projeté et valider le flux

**Files:** `web-next/components/Monitor.tsx`, `web-next/components/smc/TradeTrack.tsx`, `web-next/tests/smc-tracking.cjs`, `tests/browser_smc_analysis.py`.

**Interfaces:** champ `execution` déjà exposé dans le JSON ; composant d'exécution réutilisé pour le rendu sans plan.

- [x] Tester l'affichage « Awaiting retrace » et « MT5 order submitted » sur un LIMIT simulé avant le retest, distinct de « MT5 position open » ; vérifier OFF.
- [x] Observer les tests rouges, raccorder la ligne MT5 au graphique en M15, et exécuter `npm test`, `npm run build`, la suite Python et les tests Chromium.
- [ ] Vérifier la release démo, le compte, le même état Auto-trade et les tickets existants avant toute mise en service. Ne pas rejouer les plans antérieurs et ne pas envoyer de signal synthétique au broker.
