# Robot Gold Beaver — branches 962 et 963, portage MQL5

**Date :** 2026-12-07
**Statut :** conception à valider avant toute ligne de code.

## Intention et pourquoi

Reconstruire un **robot qui trade** à partir des branches de Gold Beaver déjà comprises et vérifiées hors ligne, puis le faire tourner dans le **testeur MT5** d'abord, sur le **compte démo** ensuite. L'objectif n'est pas d'analyser ni de rapprocher un bénéfice, mais d'obtenir un programme autonome dont on peut montrer qu'il prend **les mêmes décisions** que Gold Beaver là où la logique est établie, et dont les écarts sont connus.

Pourquoi maintenant : les branches **962** et **963** sont reproduites de bout en bout dans les passages Titan — **30 trades sur 30**, entrées, stops et sorties — et cette logique vit dans du Python non exécutable par MT5. Le portage est le seul moyen d'avoir un robot qui trade.

## Périmètre

**Dans le périmètre (branches Titan) :**
- **962** : approche du haut/bas **bid** du dernier jour coté, ask achat / bid vente, une tentative par sens et par jour, protections 4 $ / 51 $, gestion de sortie par paliers.
- **963** : pivot **H4** projeté, confirmation 8 + 6, demande à l'ouverture M1 suivante, SL initial 15 $ du niveau projeté, aucun TP serveur, cible virtuelle et suivi.
- Taille de position : `solde réalisé × 0,0000116` pour 962, `× 0,0000058` pour 963, arrondie au centième (lot fixe optionnel 0,01).
- Filtre calendaire **NFP/FOMC** : exposé en option, **désactivé par défaut** (voir Décisions).

**Hors périmètre (non testé en autonomie, donc pas porté) :**
- Les stops 3/10 (987/988/989), la famille Hoggy 945–953, le micro-lot d'initialisation 909.
- L'assemblage **Combo Scalper** et la marge partagée entre branches.
- GOLD ALL, les autres presets, tout symbole autre que l'or.
- Tout compte **réel** : démo uniquement.

**Anti-objectifs (échec même si le code tourne) :**
- Annoncer une fidélité au **P&L** de Gold Beaver ou un « pourcentage de logique comprise ».
- Corriger les trois cas non résolus par une exception codée en dur pour coller aux journaux.
- Écrire sur MT5, décompiler le `.ex5` ou toucher à un actif non lié.

## Approches considérées

- **A — Copie fidèle du Mode 38 entier.** Bloquée : trois inconnues non résolues (26 octobre, réessai du 9 octobre, pose hors heure de 987/988). Écartée.
- **B — Portage des branches comprises (962, 963), en MQL5 (choisie).** Réutilise une logique déjà prouvée, donne un robot exécutable et comparable à Gold Beaver. Les cas non résolus deviennent des **écarts documentés**.
- **C — Robot neuf inspiré des motifs.** Écartée pour l'instant : stratégie nouvelle à valider de zéro, sans le bénéfice de la vérification déjà faite.

## Décisions prises

- **Fidélité aux règles gelées, écarts documentés.** Les trois inconnues ne sont pas devinées : le robot applique la règle simple (accepter l'achat du 26 octobre, une seule tentative, pas de réessai après refus, pose hors heure selon la règle M5 figée) et l'écart attendu est écrit.
- **La spécification, c'est le code Python gelé**, pas une reformulation en prose. Voir « Source de vérité ».
- **Filtre calendaire optionnel, désactivé par défaut** : c'est un témoin exploratoire, pas une règle établie. Le robot doit tourner avec et sans.
- **Cible : MQL5**, car seul le MQL5 tourne dans le testeur MT5. Un portage Python ne servirait qu'en démo live.

## Source de vérité (le portage doit s'y conformer)

- `replay_962.py` — signal 962, protections, obtention des traces de référence.
- `replay_963.py` — signal 963, gestion de sortie.
- `day_breakout.candidates` — règle d'approche journalière.
- `market_transfer.causal_signals` — pivot H4 projeté.
- `short_phases.staged` — gestion de sortie par paliers.
- `tests/test_beaver_replay_962.py`, `tests/test_beaver_replay_963.py` — comportements attendus.

Ces modules sont figés ; le portage ne les modifie pas. Toute divergence entre le MQL5 et ce code doit être expliquée, pas compensée.

## Critère d'acceptation

Dans le testeur MT5, `GOLD.pro` M15, modélisation **1 minute OHLC**, **lot fixe 0,01**, dépôt 10 000, levier 1:100, sans optimisation, sur **23–30 octobre 2026** et **3 novembre – 1er décembre 2026**, le robot doit produire **la même liste de traces** que `replay_962` et `replay_963` : seconde, sens, prix d'exécution, protections initiales, chaque modification de stop (seconde, prix), puis sortie (seconde, prix, motif).

Cible précise, mesurée sur les rejeux gelés : **31 traces produites**, dont **30 exactes** (962 : 23 produites, dont l'achat connu du 26 octobre en trop ; 963 : 8 exactes). L'écart du 26 octobre est **attendu et listé**, pas compté comme réussite. Le résultat doit être identique **avec et sans** le filtre calendaire sur ces deux fenêtres.

Si une fenêtre contient un réessai 963 connu (aucune dans ce périmètre), il serait listé de la même façon.

## Laissé au constructeur

Langage MQL5, structure des fichiers, nommage, découpage en classes, boucle `OnTick`, mode de persistance des ancres et des latches, tests unitaires MQL5 ou comparaison hors ligne, et outillage de comparaison des deux listes de trades.

## Interface entre le rejeu et MT5 (appels tranchés après relecture)

Ces cinq points étaient ouverts ; ils sont fixés ici.

1. **Source de cotation = MT5 elle-même, pas une reconstruction.** L'expert lit les cotations du testeur (`SymbolInfoTick` / les prix de `OnTick`). On ne reconstruit **pas** la bande depuis les M1 en MQL5. Le rejeu Python a été bâti **à partir** de l'historique du testeur ; l'acceptation rejoue donc **les mêmes réglages** (GOLD.pro M15, **1 minute OHLC**, mêmes dates). Un écart résiduel ne vient que de la façon dont Python reconstitue la bande ; il est **rapporté**, pas corrigé par une exception.
2. **Un seul expert, deux branches, compte hedging.** Le testeur MT5 est en hedging : 962 et 963 cohabitent, positions opposées comprises, suivies par magic. À 0,01 lot et 10 000 $, la marge et le volume ne mordent pas ; ils ne sont pas modélisés. Si un jour le compte était netting, on validerait les deux branches **séparément**.
3. **Pivots H4 et extrêmes de la veille : agrégés depuis les M1**, en reproduisant `levels.Bars` (buckets alignés sur l'époque, gestion des trous de séance, extrêmes **bid**), et **non** les barres natives `PERIOD_H4`/`D1`. L'alignement natif dépend du décalage serveur et changerait les niveaux.
4. **Sens de « même liste » :** l'expert doit produire **31 traces, dont 30 exactes**, avec l'achat du 26 octobre comme **extra attendu**. Toute autre trace en trop est un échec. Voir le critère d'acceptation.
5. **Taille et dates (variante démo, hors acceptation) :** solde = `AccountInfoDouble(ACCOUNT_BALANCE)` (réalisé), comparaisons de dates en **heure serveur**. La variante à lot fixe 0,01 rend ces deux points sans effet sur l'acceptation.

