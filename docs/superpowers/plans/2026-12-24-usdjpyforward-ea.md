# USDJPYForward EA — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Un EA de graphique `USDJPYForward` appliquant Tokyo Nikkei v0.1 filtre dollar sous le garde partagé v3.

**Architecture:** `USDJPYForward.mq5` reprend les règles publiées et ajoute `CSharedStopBudget` (v3) autour de l'envoi ; les fichiers de recherche restent intacts. La parité est prouvée dans le Testeur contre le rapport annuel publié.

**Tech Stack:** MQL5, C++11 pour les règles partagées, Python 3.

**Spec:** [Protocole](../specs/2026-12-24-usdjpyforward-ea-design.md)

## Global Constraints

Fenêtre 09:15–09:30 Tokyo ; stop 20 pips ; aucun TP ; sortie 15 min après exécution ; un ordre par jour bancaire ; risque demandé 0,50 %, lots arrondis vers le bas, notionnel ≤ 10× ; filtre dollar avec retard ≤ 5 s et écart ≤ 2 s. Fichiers publiés intacts, aucun changement des règles, aucune mise en service, aucun commit.

## Review Focus

- Fériés et 1–3 janvier, 31 décembre : aucun ordre ces jours-là.
- Semaines où le décalage d'heure d'été diffère : l'ancre reste 09:15/09:30 Tokyo.
- Cotation manquante ou désynchronisée : abstention, jamais d'imputation.
- Garde : refus sans ordre ; stop et sortie jamais conditionnés au garde.
- Deuxième signal le même jour : refusé.

---

### 1. Règles et EA

- [x] `tests/test_usdjpyforward_rules.py` (RED) : compile `TokyoRules.mqh` en C++ et vérifie `TRAligned`, `TRResidual`, `TokyoSignal` et les ancres Tokyo (hiver, été, férié, 1–3 janvier, 31 décembre, hors couverture).
- [x] `mql5/Experts/OpenCode/USDJPYForward/USDJPYForward.mq5` (GREEN) : règles reprises, garde v3 **obligatoire sur graphique**, jamais d'ordre si le garde refuse, stop et sortie indépendants du garde.
- [x] `mql5/Presets/USDJPYForward.set` : `InpRiskPercent=0.50`, `InpAllowChart=true`, `InpMagic=2026122401`, `InpSharedStopBudget=true`.

### 2. Qualification MT5

- [x] Compilation en laboratoire isolé : `0 erreur, 0 avertissement` pour l'EA.
- [x] Parité Testeur, garde désactivé, fenêtre 24/12/2025 → 24/12/2026 : deals identiques au rapport publié (`62 trades`).
- [x] Testeur, garde activé, allocation v3 à quatre robots : audit `audit_guarded_run` — appariement complet, stop exactement à 20 pips, risque admis ≤ part, sortie temporisée ou au stop.
- [x] Suite complète : `python3 -m pytest tests -q` → 0 échec.
- [x] `docs/recherche/2026-12-24-usdjpyforward-ea.md` : règles, preuves, et la décision de mise en service laissée à l'utilisateur.

### 3. Corrections après relecture indépendante (24/12/2026)

Relecture indépendante demandée par le propriétaire. Verdict initial :
**non prêt**. Deux défauts bloquants et cinq points importants relevés ; tous
traités, un laissé ouvert et documenté.

- [x] Critique — garde désactivable sur graphique et compte non vérifié :
  `GuardRequired()` (désactivation réservée au Testeur) et
  `ChartAuthorised()` (login, serveur, mode démo, EUR, hedging, magic,
  paramètres, symboles de contrôle exacts).
- [x] Critique — sortie à 15 min perdue au redémarrage ou sur confirmation
  tardive, et sélection du mauvais ticket en hedging : `CloseDuePositions`
  relit les positions par symbole **et** magic, dérive l'échéance de
  `POSITION_TIME_MSC` et ferme **par ticket**.
- [x] Important — un ordre par jour non garanti après redémarrage :
  `DayAlreadyTraded()` interroge l'historique du compte au changement de jour
  et juste avant l'envoi ; historique illisible = refus.
- [x] Important — plafond de notionnel mélangeant USD et EUR :
  `NotionalCapLots()` dans la devise du compte, taux bid, plafond nul = refus.
- [x] Important — calendrier s'arrêtant fin 2026 : `JapanHolidays2027.mqh`
  (Cabinet Office, 22 mars compris) et borne de couverture
  `TOKYO_CALENDAR_LAST_KEY`.
- [x] Important — envoi possible hors fenêtre : contrôle refait juste avant
  l'envoi.
- [x] Important — banc ne verrouillant pas les invariants : `audit_guarded_run()`
  et ses tests sur données fabriquées.
- [x] Mineur — déviation d'exécution implicite : `SetDeviationInPoints(20)`.
- [x] Mineur — traçabilité : `data-effective.sha256` et `--strict-data`.
- [ ] **Laissé ouvert** : « 0,45 % admettrait les 62 signaux » n'a pas été
  rejoué et n'est pas affirmé. À trancher avec le propriétaire.
- [ ] **Laissé ouvert** : un rejeu strict (sans substitution) exige de
  retrouver le fichier de ticks figé de décembre 2026, ou de figer les
  données avant de les rejouer.

## Décision de mise en service

Non prise. L'EA n'est pas attaché au démo.
