# Contre-mouvement du fixing — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mesurer dans le Testeur MT5 la passe « contre » et son témoin « suite » définis par le protocole.

**Architecture:** EA de laboratoire écrit en entier (pas de substitutions de texte), règle de signal isolée dans un en-tête testable en C++. Banc isolé et données figées du test refuge ; vérification Python indépendante des rapports et journaux.

**Tech Stack:** MQL5, C++11, Python 3.

**Spec:** [Protocole](../specs/2026-12-24-usdjpy-fix-fade-design.md).

## Global Constraints

Fenêtre 16:00–17:00 serveur (15:00–16:00 Londres), décision 16:05:01–05 Londres, stop 20 pips, pas de TP, sortie à partir de 16:55 New York, risque 0,50 %, 10 000 USD, délai 100 ms, 01/01/2023–23/12/2026 exclu. Aucun ordre réel, aucune annonce, pas de commit.

## Review Focus

- Semaines où New York et Varsovie n'ont pas la même heure d'été : la sortie doit rester à 16:55 New York (21:55 serveur) — contrôle MT5 et contrôle Python sur chaque signal.
- Bougie manquante dans l'heure du fixing : abstention comptée, jamais d'imputation.
- Sens : le témoin doit avoir les mêmes jours, cotes et heures, avec le sens opposé.
- Fermeture tardive (pas de tick à 16:55) : signalée, pas masquée.
- Rollover : swaps attendus nuls ; tout swap est rapporté.

### 1. Règle

- [x] `test_rule.cpp` pour `FixFadeSignal(open, close, follow, move, side)` : hausse → −1 (contre) / +1 (suite), baisse → +1 / −1, égalité → 0, prix nul ou NaN → faux. RED puis GREEN avec `c++ -std=c++11 -Wall -Wextra -pedantic test_rule.cpp -o test_rule && ./test_rule`.

### 2. Banc et passes

- [x] `NYFixFadeLab.mq5` avec auto-test DST (5 dates) et `run.py` ; attendu : `Result: 0 errors, 0 warnings`, `FX_SELF_TEST_PASS` et `FX_COUNTS` pour `contre` et `suite`, dernier tick 22/12/2026. Ruling : copies figées purgées par macOS, sources retrouvées par SHA-256.

### 3. Vérification et rapport

- [x] `verify.py RESULT` : décisions identiques et sens opposés, entrées à 16:05 Londres, stops à 20 pips de la cote, sorties à 16:55 New York ou au stop, chaînes de solde exactes ; métriques par bloc, stress, hors meilleur jour, fin de mois. Ruling : vendredis sans tick après 16:55 NY comptés à part (34/40 trades), pas masqués.
- [x] Rapport `docs/recherche/2026-12-24-usdjpy-fix-fade.md` avec verdict selon les critères figés : écarté.
