# EXUNU M15 — impression d'une analyse peu adaptée au forex

**18 décembre 2026 — observation notée, pas une validation.** L'impression
rapportée est que l'analyse EXUNU convient mal aux paires forex, mieux à
d'autres instruments. Ce document la conserve pour la suite ; il ne conclut
rien et ne change ni le code, ni les réglages, ni le périmètre.

## Ce que les données montrent aujourd'hui

- **Aucun ordre EXUNU n'a jamais été placé.** L'instantané du 18 à 15:46 UTC
  donne sept intentions enregistrées, toutes en `not_submitted` : quatre
  forex, deux or, une autre paire.
- **Les refus portent sur les garde-fous, pas sur la qualité du scénario** :
  motifs de risque, de marge (`Calibrain margin cap`) ou de cotation et
  d'entrée déjà franchie. Un refus ne dit donc rien sur la valeur de
  l'analyse pour le forex.
- **Sur le M15 actif de la watchlist**, les paires forex restent surtout au
  premier stade : dix en `awaiting_sweep`, cinq en `awaiting_shift`, deux en
  `awaiting_retrace`. Un seul plan de la watchlist affiche des niveaux
  chiffrés, et il n'est pas en forex.

## Pourquoi cela ne prouve encore rien

Zéro exécution signifie zéro remplissage et aucun résultat à comparer entre
le forex et les autres instruments. Le faible nombre de plans forex chiffrés
peut venir du comportement du marché, du filtre rendement/risque 2:1, ou du
seuil de contexte H1/H4 ; les données disponibles ne départagent pas ces
causes. La même réserve s'applique en sens inverse : rien n'établit non plus
que la stratégie soit meilleure ailleurs.

## Ce qui permettrait de trancher

1. Comparer, à code et réglages identiques, le taux d'aboutissement jusqu'à un
   plan chiffré puis jusqu'à un ordre accepté, **par type d'instrument**.
2. Consigner les motifs de refus par famille de symbole pendant une période
   assez longue pour couvrir plusieurs régimes.
3. Ne conclure qu'après des exécutions réelles sur démo, avec les niveaux et
   les sorties d'origine, et non sur les seuls stades d'analyse.

## Statut

Observation consignée à la demande de l'utilisateur. Rien n'a été modifié
dans EXUNU ; aucune recherche ni validation n'a été lancée.
