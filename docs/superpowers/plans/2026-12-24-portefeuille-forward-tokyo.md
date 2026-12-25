# Portefeuille Forward + Tokyo — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for inline execution. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rejouer A (3 Forward), B (3 Forward + Tokyo) et C (parts fixes) au plafond commun de 2 %.

**Architecture:** `allocation.py` (règle du démo et rejeu à budget partagé, testés), `collect.py` (passes MT5 instrumentées dans le laboratoire isolé), `analyse.py` (chargement, raccord, scénarios, métriques). Dossier `calibrain-harness/runs/qlib/2026-12-24-forward-tokyo-200/`, à côté des rejeux 2 % précédents.

**Tech Stack:** Python (venv Qlib du dépôt), MQL5.

**Spec:** [Protocole](../specs/2026-12-24-portefeuille-forward-tokyo-design.md).

## Global Constraints

24/12/2025–23/12/2026 exclu ; 10 000 USD ; plafond commun 2 % ; règle de `ctb/portfolio_observer/policy.py` ; stress +0,10 R et +1,7 pip Tokyo. Aucun ordre, aucune modification du démo.

## Review Focus

- Parts : somme ≤ 2 % chaque semaine ; 3 robots identiques au calendrier du rejeu 2 % archivé.
- Raccord Forward : sans position au 01/11/2026, tickets non réutilisés, soldes continus.
- Tokyo instrumenté : mêmes deals que le rapport annuel publié.
- Profit en JPY : réserve et coûts de Tokyo convertis en USD.
- Positions simultanées : le plafond doit retrancher le risque déjà engagé.

### 1. Règle et rejeu

- [x] `test_allocation.py` (RED) : parts 3 et 4 robots, absence de bonus sans perdant, score sur exactement 20 clôtures antérieures, plafond commun, coût de stress. Puis `allocation.py` (GREEN). Ruling : limite de taille par robot — Forward jamais au-delà de leur taille native (parité exacte avec l'archive, un trade EURUSD plafonné à 0,62 %), Tokyo limité par son plafond de notionnel 10×.

### 2. Passes MT5

- [x] `collect.py` : Tokyo annuel instrumenté et trois Forward novembre–décembre ; `0 errors, 0 warnings`, rapports et courbes copiés dans `evidence/`.

### 3. Analyse

- [x] `rejeu.py` (nommé ainsi pour ne pas masquer le module `analyse` archivé) : contrôles de chargement, parité Tokyo, raccord, parité du rejeu 3 robots avec l'archive ; scénarios A/B/C avec et sans stress ; contributions par robot.
- [x] Rapport `docs/recherche/2026-12-24-portefeuille-forward-tokyo.md`.
