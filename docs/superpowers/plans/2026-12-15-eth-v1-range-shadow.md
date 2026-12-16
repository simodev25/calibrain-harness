# ETH V1 range shadow Implementation Plan

> Exécution directe sur la branche locale. Garder les correctifs V1 existants.

**Goal:** évaluer un signal de cassure adapté à ETH dans V1 sans envoyer d’ordre.
**Architecture:** signal pur sur M1 closes ; simulation à deux journaux
dans la boucle courante ; rejeu hors ligne du même code.
**Tech Stack:** Python / SQLite / pytest, sans nouvelle dépendance.
**Spec:** `docs/superpowers/specs/2026-12-15-eth-v1-range-shadow.md`.

## Séquence

- [x] `ctb/eth_pilot_shadow.py` : `EthRangePlanner.live_intents(rows, quote)`
  armé seulement dans un nouveau créneau frais, à partir de 61 M1 closes
  contiguës. Tests prix, sessions, pas de fuite des barres futures et pas
  de réarmement après un trou ou un franchissement antérieur.
- [x] `EthShadowBook.on_quote(quote, now_ms, intents)` simule un seul trade
  par bras avec `EntryGate`, sorties bid/ask et coût de 1 pb. Tester les
  deux côtés, les refus et les sorties non mesurées, sans client courtier.
- [x] Brancher les deux bras uniquement sur ETH V1 sous
  `CTB_ETH_PILOT_SHADOW`. Vérifier en test avec un exécuteur qui échoue
  s’il est appelé ; ne modifier ni la route Gold, ni l’Auto-trade.
- [x] Rejouer une fenêtre historique pour la comparaison par session et
  à +2 pb, vérifier la suite entière et le diff. Pas de commit ni de
  déploiement dans ce lot.

**Vérification :** 1 524 tests réussis, 7 ignorés. Rejeu du
7 au 11 décembre : [résultats exploratoires](../../scraper-eth-v1-range-shadow.md).
