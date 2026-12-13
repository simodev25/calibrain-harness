# Combo approximatif — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. No commit unless asked.

**Goal :** Étendre l'expert MQL5 pour trader les 15 magics du Combo approximatif (règles confirmées, écarts documentés) et produire un rapport d'écarts chiffré.

**Architecture :** On étend `Beaver962963.mq5` : lot natif, comptabilité de marge, branche UBS, famille Hoggy, puis 909. Le journal de décisions (`Journal.mqh`) reste le canal de comparaison.

**Tech Stack :** MQL5 + testeur MT5 (Wine) ; comparateur Python (`compare_ea.py`, `gt_extract.py`).

**Spec :** `docs/superpowers/specs/2026-12-08-combo-approximatif-spec.md`.

## Global Constraints

- `GOLD.pro` M15, 1 minute OHLC, dépôt 10 000, levier 1:100, hedging, **démo**.
- Lot natif = `solde réalisé × 0,0000116` (`AccountInfoDouble(ACCOUNT_BALANCE)`), au centième.
- Marge partagée : budget `max(résa achat, résa vente + besoin) ≤ marge libre` ; retrait à 95 % (plus haut prix demandé, puis plus grand ticket).
- Journal : `time;magic;event;side;price;sl;tp` (`entry/edit/exit_sl/exit_tp/exit_market`).
- Aucune exception codée en dur. Chaque écart est documenté.

## Review Focus

- La marge doit **mordre** : un lot natif → les refus/retraits doivent apparaître, sinon le modèle est faux.
- Le journal doit écrire **chaque** pose, annulation, retrait, modification.
- Un lot natif change le solde → le lot suivant. La boucle solde→lot ne doit pas diverger.

---

### Task 1 : Lot natif + comptabilité de marge
- Create : `MQL5/Experts/OpenCode/Beaver962963/Margin.mqh`
- Produces : `int LotCenti()` (lot au centième depuis le solde), `bool Admit(int side, int need_centi)`, `void Sweep()` (retrait 95 %), état des réservations par sens.
- Étapes : test comparateur Python (fixture 3 requêtes simultanées) → implémenter → compiler → vérifier que les refus comptent sur un run Combo.

### Task 2 : Branche UBS (987/988/989)
- Modify : `Beaver962963.mq5` (ajouter M15 bars + `TickUBS`).
- Règle : extrême opposé 96 M15, décalage intérieur **200 (987) / 100 (988, 989)** ; bracket `SL 300 / TP 1000` ; sorties 989 (300 puis 0.80 $, clôture marché) ; 987/988 proxy 1 %.
- Étapes : test niveau (fixture) → implémenter → compiler → comparer à `gt_extract` sur `gb_m35_2026`.

### Task 3 : Famille Hoggy (945–953, 959)
- Modify : `Beaver962963.mq5` (ajouter `TickHoggy`).
- Règle : 9 brackets ; pivot H1 confirmé le plus proche ; cadence au tick.

### Task 4 : Magic 909 (init)
- Micro-lot au démarrage.

### Task 5 : Rapport d'écarts
- Un run testeur sur une fenêtre d'essai ; comparaison journal ↔ `Bober_*` par branche ; taux par branche et liste des écarts ; écrit dans `ROBOT_COMBO_APPROX_RESULTATS.md`.
