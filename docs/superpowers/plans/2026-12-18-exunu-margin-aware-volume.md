# EXUNU Margin-Aware Volume Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Placer le plus grand volume EXUNU compatible avec les contrôles de risque et de marge déjà actifs.

**Architecture:** Le pont MT5 calcule le budget de marge restant dans `place_pending`, au même endroit que les budgets de risque. Il utilise ce budget dans la recherche existante par pas de lot, puis le recalcule après `order_check` pour valider la taille inchangée.

**Tech Stack:** Python, `Decimal`, API native MT5, pytest.

**Spec:** `docs/superpowers/specs/2026-12-18-exunu-margin-aware-volume-design.md`

## Global Constraints

- Garder les réglages actuels et la réserve de 10 % de marge libre. Aucun changement de risque, d'Auto-trade, de SL/TP1 ou d'expiration.
- Ne jamais arrondir au-dessus du volume admissible, envoyer au marché, rejouer GBPCHF.pro ou transmettre un ordre de test au broker.
- Aucun déploiement sur un compte autre que la démo OANDA vérifiée.

## Review Focus

- Le plafond partagé peut limiter le lot même avec de la marge libre ; les autres ordres en attente consomment une partie de ce budget.
- La réserve de marge libre peut être plus stricte que le plafond Calibrain.
- Le lot minimum peut ne pas passer ; un calcul natif manquant ne vaut pas zéro.
- Le budget peut se dégrader après `order_check` ; ne pas envoyer le volume déjà vérifié.
- Quand le risque au stop est plus strict, préserver le comportement déjà couvert par les régressions de risque par trade et de portefeuille.

### Task 1: Chercher et vérifier le volume admissible par risque et marge

**Files:** `ctb/broker/exunu_mt5.py`, `tests/test_mt5_bridge.py`.

**Interfaces:** `place_pending(bridge, intent: ExunuIntent, limits: dict) -> dict` et la structure de retour ne changent pas. Les helpers internes sont `candidate_margin(volume: float) -> Decimal` et `choose_volume(trade_budget: Decimal, portfolio_budget: Decimal, margin_budget: Decimal) -> float`.

- [x] Ajouter `test_exunu_sizes_to_remaining_margin` avec les doubles natifs existants. Avec €10 000 d'equity, €1 700 de marge utilisée, €70 de marge d'un ordre existant, un plafond de 20 % et €1 000 de marge par lot, vérifier un seul LIMIT de `0.23` lot et `sdk.checked == sdk.sent`. Même scénario avec €1 921 utilisés : marge restante €9, motif « Calibrain margin cap » et aucun `check` ni `send`. Tester aussi `margin_free=85` avec €20 de marge en attente et plafond non contraignant : `0.05` lot. Avec `order_calc_margin` renvoyant `None`, vérifier aucun `send`.
- [x] Ajouter `test_exunu_does_not_send_if_margin_shrinks_after_order_check` : sans autre ordre, avec €1 700 utilisés et plafond de 20 %, `order_check` reçoit `0.30` lot et fait monter la marge utilisée à €1 800. Vérifier `not_submitted`, le motif de marge, un seul `check` et aucun `send`.
- [x] Observer les régressions rouges avec `.venv/bin/python -m pytest -q tests/test_mt5_bridge.py -k 'remaining_margin or margin_shrinks'`.
- [x] Calculer le budget par `min(marge_libre * 0.9, equity * plafond / 100 - marge_utilisée) - marge_en_attente` dans chaque `snapshot`. Avec les montants natifs en `Decimal`, tester le lot minimum puis chaque candidat de la recherche existante contre les trois budgets. Utiliser le même calcul de budget dans la revalidation du volume exact après `order_check`. Un refus de marge indique la marge nécessaire et disponible en devise du compte ; les retours du calcul natif restent validés, et le comportement de la vérification d'exposition ne change pas.
- [x] Vérifier `.venv/bin/python -m pytest -q tests/test_mt5_bridge.py tests/test_exunu_execution.py tests/test_smc_routes.py`, puis `.venv/bin/python -m pytest -q tests` et `git diff --check`. Revoir le diff et commiter uniquement les fichiers du changement.
- [ ] Si le changement est mis en service, prévalider la version exacte du pont, vérifier le compte démo et conserver Auto-trade, le plafond et les protections existantes. Vérifier le pont actif et le journal après bascule sans forcer une entrée.
