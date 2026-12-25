# Réaction du yen à New York — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mesurer séparément la vente USD/JPY après un choc US500 selon que le yen a déjà réagi ou non.

**Architecture:** Adapter hors dépôt le banc refuge éprouvé sans changer son exécution. Le Testeur MT5 isolé rend deux rapports ; une lecture séparée rapproche leurs journaux du témoin et leurs transactions des rapports.

**Tech Stack:** MQL5, test C++11 local et Python 3.

**Spec:** [Protocole figé](../specs/2026-12-24-usdjpy-new-york-reaction-retardee-design.md).

## Global Constraints

Choc US500 ≥ 0,30 % de 09:30 à 10:00 New York ; décision à 10:00:01–05. Deux M15 USD/JPY consécutives et closes ; seuil de réaction zéro. Vente seule, stop 20 pips, pas de TP, sortie après une heure, risque nominal 0,50 %, 10 000 USD fictifs. Période 01/01/2023–23/12/2026 exclu. Empreintes du test refuge inchangées. Aucun ordre réel, déploiement, annonce, changement Tokyo ou du partage 2 % ; pas de commit.

## Review Focus

- Clôture identique à l'ouverture : retard, pas déjà réagi.
- Prix non fini ou barre absente : non classé, aucun ordre.
- Décalage d'heure d'été : vérification MT5 et heure de décision issue des journaux.
- Dérive des données ou des signaux du témoin : échec du rapprochement.
- Trade refusé, doublon ou groupe incomplet : pas de conclusion avant rapprochement.

### 1. Classement et passes

- [x] Écrire et lancer le test RED de `NYReactionClass(first_open, first_close, last_open, last_close)` : baisse → 1, hausse/égalité → 0, `0`, NaN et infini → −1.
- [x] Implémenter le classement et revoir le test GREEN avec `c++ -std=c++11 -Wall -Wextra -pedantic test_rule.cpp -o test_rule && ./test_rule`.
- [x] Ajouter au banc refuge la lecture USD/JPY des deux M15 et `NY_CLASS` sur chaque signal du témoin ; lancer `prepare.py` puis `run.py` dans le banc isolé en utilisant les 56 fichiers figés. Attendu : compilation sans erreur ni avertissement, rapports `retard` et `deja`, fin le 22/12/2026.

### 2. Rapprochement et rapport

- [x] Vérifier les jours, heure, cotations, prix du signal, sens, volumes, P&L et couverture via `verify.py RESULT`. Attendu : les deux passes classent les 113 mêmes chocs que le témoin ; ensembles des ventes disjoints et couvrant les signaux classables sans doublon ni ordre refusé.
- [x] Publier net, PF, DD d'équité natif, stress +1,7 pip, deux blocs et résultat hors meilleur trade. Comparer les groupes sur les lots exécutés et en pips, distinguer la description historique des critères de qualification. Garder les fichiers localement.
