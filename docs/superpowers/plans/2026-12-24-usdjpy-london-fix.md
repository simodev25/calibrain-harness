# Fixing de Londres — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tester en Testeur MT5 natif la vente USD/JPY à 16:05 et 14:05 London, fixée par le protocole du fixing WMR.

**Architecture:** Adapter hors dépôt le banc refuge éprouvé sans modifier son exécution ; les deux passes partagent le binaire et ne diffèrent que par l'heure d'entrée. Une vérification séparée rapproche rapports, journaux et transactions, et calcule le diagnostic par groupe de réaction du yen.

**Tech Stack:** MQL5, test C++11 local et Python 3.

**Spec:** [Protocole des fixings de Londres](../specs/2026-12-24-usdjpy-london-fix.md).

## Global Constraints

Vente `USDJPY.pro` à **16:05 London** et à **15:05 London** — jamais
l'inverse ; l'ancien témoin 14:05 London est écarté car il tombe avant
l'ouverture de New York. SL **20 pips**, aucun TP, sortie **60 minutes** après le remplissage, risque demandé **0,50 %**, capital fictif **10 000 USD**, délai **100 ms**. Premier tick de décision dans la minute suivant l'ancre ; même période **01/01/2023–23/12/2026 exclu** et données figées du banc refuge. Seuil d'admission : **≥100 trades, ≥30 par bloc, PF > 1,30, net > 0 sous +1,7 pip/trade dans chaque bloc, DD d'équité < 10 %**, pas de dépendance au meilleur jour. Aucun ordre réel, aucun signal d'annonce, aucun changement de Tokyo v0.1, du démo ou du partage 2 % ; pas de commit.

## Review Focus

- Ancre du 16:05 London : sans conversion DST correcte, toute la passe se décale — test des mêmes dates frontières que les bancs précédents, plus le check natif `Anchor()`.
- Minute manquante ou retard au remplissage : le banc compte `timing_gaps` sans entrer — les comptes doivent s'additionner dans les journaux.
- Prix du signal figé : `NY_SIGNAL bid/ask` et `NY_LFIX bid/ask` doivent coïncider entre passes pour les dates exécutées.
- Couverture du témoin : la vérification doit retrouver les **113 signaux** du témoin refuge sur ces 1 037 journées observées ; sinon échec du rapprochement.
- Trade refusé, doublon ou écart de P&L : les deux passes doivent se recouper trade par trade.

---

### 1. Règle de réaction, test RED→GREEN

- [x] Test C++ `NYFixRule` : écrire `test_fixrule.cpp` avec assertions d'ancre puis l'exécuter avec `c++ -std=c++11 -Wall -Wextra -pedantic`; échec attendu (inclusion manquante). Deux corrections de bogue du *test* (unité jour/seconde et bascule janvier/février du calendrier) avant le vert.
- [x] Implémenter `NYFixRule.mqh` avec `Anchor()` ; relancer : le test compile et passe (`FIXRULE_GREEN`).

### 2. Banc natif et deux passes

- [x] Écrire `run.py` (dérivation interne du source) réutilisant les 56 fichiers figés ; lancer `python3 -B run.py $PWD` ; attendu : `Result: 0 errors, 0 warnings` puis les traces `NY_SELF_TEST_PASS`, `NY_SIGNAL` et `NY_COUNTS` pour `fix` (16:05) et `avant` (15:05). Deux relances nécessaires : ancre secondes/ms corrigée, puis appel du signal remis à `inverse=false`.

### 3. Vérification indépendante et rapport

- [x] Écrire `verify.py` ; `python3 -B verify.py RESULT` ; attendu : `metrics.json` sans erreur, 1 037 journées observées, 113 signaux du témoin retrouvés, 0 erreur d'exécution, parité trade par trade entre les deux passes. La passe `fix` a manqué une séance (15/12/2025, pas de tick d'entrée) : 112 trades, couverture appariée vérifiée jour par jour.
- [x] Publier `docs/recherche/2026-12-24-usdjpy-london-fix.md` : net, PF, DD d'équité, stress +1,7 pip par trade, deux blocs et résultat hors meilleur jour ; conclure en distinguant diagnostic historique et seuils d'admission. Verdict : écarté.
