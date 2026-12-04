# Backtest — champs et motifs : plan d’implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aligner la barre de sélection et afficher le blocage de calendrier en une ligne, avec les détails conservés.

**Architecture:** Petites modifications dans les composants Backtest, sans changer l’API ou les règles d’entrée.

**Tech Stack:** React, TypeScript, CSS existant, tests Node et Playwright.

**Spec:** [Champs et motif lisible](../specs/2026-12-04-jev-replay-fields-and-reasons-design.md).

## Contraintes

- Même style que `Period`, symboles exacts du catalogue, dates inclusives UTC et limites inchangées.
- Aucun changement live ou tarifaire ; ni import ni activation d’un calendrier dans ce lot.

## Points de revue

- Le select reste vide tant qu’aucun symbole n’est choisi, sans choisir le premier instrument implicitement.
- Sur 390 px, les champs repliés ne provoquent pas de défilement horizontal.
- Un ancien motif inconnu reste intégralement consultable.
- Un veto réel de calendrier n’est ni masqué ni présenté comme une décision de marché de Jev.

### 1. Champs et panneau de décision

**Fichiers :** `web-next/components/{Backtest,BacktestReplay}.tsx`, `web-next/app/globals.css`, `web-next/tests/backtest.cjs`, `tests/browser_backtest.py`.

- [ ] Ajouter une assertion statique sur **Symbol** de type select sans sélection initiale. Vérifier en navigateur les valeurs du catalogue, la hauteur commune des contrôles et les dates modifiables au clavier.
- [ ] Ajouter une fixture reprenant le motif de calendrier exact suivi de `no market event`, `no base rates` et `not validated`. Vérifier le message court visible, les autres motifs repliés, puis tous lisibles en ouvrant **Details**. Tester un `flat` avec un motif inconnu et une décision d’entrée.
- [ ] Constater l’échec sur l’export antérieur. Réutiliser les classes de la barre d’outils et garder les dates natives ; si nécessaire couvrir le dimensionnement du champ date sur Safari sans changer la charte. Formater le motif principal seulement quand la raison de calendrier correspond, sans modifier la chaîne archivée.
- [ ] Vérifier `npm test`, `npm run build`, `tests/browser_backtest.py` aux trois largeurs, et `git diff --check` sur les fichiers concernés.
