# Tokyo Nikkei M5/M15 — plan d’implémentation

> **Pour la réalisation :** utiliser `superpowers:executing-plans` en
> exécution locale ; pas de déploiement.

**But :** livrer un binaire de Testeur commun aux deux unités validées.

**Architecture :** dériver les sources exactes de la version M15 filtrée
dans un dossier distinct. Changer seulement la garde de `_Period`, puis
compiler dans le labo isolé. Livrer deux presets ciblant le même binaire.

**Outils :** MQL5, Testeur MT5 sous Wine, contrôles Python de rapports.

**Spec :** [fusion M5/M15](../specs/2026-12-23-tokyo-nikkei-m5-m15-design.md).

## Contraintes

Sans ZIP, uniquement M5 et M15, uniquement Testeur hors optimisation.
Stop et filtre actifs dans les deux presets. Aucun calendrier, sens,
horaire, lot, seuil ou règle de sortie réoptimisé. Le démo ne reçoit rien.

## Revue et tâche unique

- Mauvais graphique ou mode : garder le refus natif existant en dehors de
  M5/M15, et vérifier que le diff de source est limité à la garde.
- Risque de presets divergents : comparer tous les paramètres sauf le
  champ `Period` et le nom du rapport. Vérifier le fichier Expert commun.
- Risque de faux gain de compatibilité : comparer les ordres et les deals,
  pas seulement le solde. Comparer les sources et empreintes d'entrée aux
  tests de référence.

- [x] Ajouter et lancer le contrôle de livraison ; il doit échouer sans
  le nouveau dossier et la garde M5/M15.
- [x] Créer la source commune et les deux presets dans
  `mql5/releases/TokyoNikkei-v0.1-filtre-dollar-M5-M15/`.
- [x] Compiler et rejouer en M5 et M15 dans le labo ; aucun avertissement,
  et parité attendue avec 62 ordres exécutés et les rapports d'origine.
- [x] Livrer le `.ex5` testé, les presets, le guide, les rapports et les
  empreintes. Vérifier les fichiers, laisser les changements locaux sans
  publication ni installation sur le démo.
