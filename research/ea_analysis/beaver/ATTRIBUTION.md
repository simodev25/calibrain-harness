# Gold Beaver : d’où vient le PF 1,78 ?

**Les entrées sur ordre stop produisent 94,25 % du net natif et 98,83 % du net ramené à 0,01 lot.** Les neuf signatures stop sont bénéficiaires sur **chacune** des deux périodes, dans les deux unités. Côté sorties, le mécanisme dominant est un **SL déplacé du côté gagnant** : 82,60 % des gains bruts natifs et 82,98 % des gains bruts normalisés viennent de ces sorties. Seules 33 positions sur 10 472 ont touché leur TP.

## Attribution aux entrées

Les fenêtres utilisent l'année de **clôture** du ticket. Le « net 0,01 » est exprimé en USD : chaque net de sortie, swap et commission inclus, est multiplié par `0,01 / lots exécutés`. La colonne « part » a pour dénominateur le net de **toutes** les positions de la fenêtre dans la même unité ; on additionne les montants, pas les PF.

| Période | Entrée | Positions | Net natif USD | Part | PF natif | Net 0,01 | Part | PF 0,01 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2018–21 | Stop | 4 929 | 135 721,40 | 104,44 % | 1,922 | 2 576,25 | 105,63 % | 1,818 |
| | Marché | 1 452 | −5 763,82 | −4,44 % | 0,903 | −137,21 | −5,63 % | 0,917 |
| 2022–25 | Stop | 3 288 | 1 751 348,26 | 93,54 % | 1,984 | 2 380,11 | 92,39 % | 2,096 |
| | Marché | 803 | 120 990,31 | 6,46 % | 1,208 | 195,98 | 7,61 % | 1,210 |
| 2018–25 | Stop | 8 217 | 1 887 069,66 | 94,25 % | 1,980 | 4 956,36 | 98,83 % | 1,932 |
| | Marché | 2 255 | 115 226,49 | 5,75 % | 1,180 | 58,78 | 1,17 % | 1,023 |

### Les signatures exactes changent l’interprétation

Distances initiales en unités de prix `GOLD.pro`, dans le sens de la protection et de la cible. Pour les stops, la référence est le prix de l'ordre : **8 217/8 217** exécutés exactement à ce prix. Pour les marchés, la référence est le **bid à l'achat, l'ask à la vente**, lus sur la requête d'entrée et vérifiés contre le côté d'exécution. Depuis ce côté de la cotation, `4,00/51,00` est exact pour 1 319 positions ; depuis le prix d'exécution, les distances varient avec le spread. Les deux conventions sont exportées dans le [JSON](results_attribution.json), avec chaque distance exacte, y compris les 338 distances SL distinctes du marché sans TP (0,77 à 28,41 depuis la cotation de référence).

| Entrée, SL / TP | N 2018–25 | Part net natif 2018–25 | Part net 0,01 2018–25 | PF 0,01 2018–21 | PF 0,01 2022–25 |
|---|---:|---:|---:|---:|---:|
| Stop 1,80 / 16 | 1 161 | 11,85 % | 17,75 % | 2,535 | 2,168 |
| Stop 1,90 / 15 | 906 | 8,00 % | 8,43 % | 1,567 | 1,988 |
| Stop 2,00 / 14 | 830 | 5,04 % | 12,71 % | 2,449 | 2,221 |
| Stop 2,00 / 15 | 668 | 7,14 % | 6,51 % | 1,354 | 2,326 |
| Stop 2,10 / 13 | 1 165 | 11,90 % | 14,21 % | 2,153 | 1,896 |
| Stop 2,20 / 14 | 562 | 4,09 % | 6,16 % | 1,505 | 2,563 |
| Stop 2,20 / 21 | 761 | 5,68 % | 7,44 % | 1,376 | 2,747 |
| Stop 2,30 / 14 | 482 | 3,33 % | 6,05 % | 1,576 | 3,668 |
| Stop **3,00 / 10** | **1 682** | **37,22 %** | **19,57 %** | 1,713 | 1,818 |
| Marché 4,00 / 51 | 1 319 | −1,70 % | −7,65 % | 0,745 | 0,835 |
| Marché SL variable / aucun TP | 935 | 7,45 % | 8,81 % | 1,301 | 1,779 |
| Marché 0,50 / 0,52 | 1 | <0,01 % | 0,01 % | — | — |

Le bloc `3,00/10` pèse **38,90 %** du net natif de 2022–25, **25,00 %** à lot constant (2018–21 : 13,01 % et 13,85 %). L'entrée marché `4,00/51,00` perd sur les deux fenêtres malgré **910 gains nets sur 1 319** : son TP à 51 n'a **jamais** déclenché. À l'inverse, le marché sans TP gagne sur les deux fenêtres malgré seulement **348 gains nets sur 935** ; 761 de ses positions ont été fermées explicitement au marché. Une signature de protection n'identifie pas à elle seule un module interne du produit.

## Où le résultat est-il réalisé ?

| Sortie constatée | Nombre | Net natif USD | Part du net | Net à 0,01 lot | Part du net 0,01 |
|---|---:|---:|---:|---:|---:|
| SL du côté gagnant du prix d'entrée | 6 198 | 3 772 709,02 | 188,42 % | 10 717,04 | 213,69 % |
| SL au prix d'entrée | 4 | 0,00 | 0,00 % | 0,00 | 0,00 % |
| SL du côté perdant | 2 887 | −2 392 292,87 | −119,48 % | −7 349,05 | −146,54 % |
| Clôture explicite au marché | 1 350 | 402 949,95 | 20,12 % | 1 321,64 | 26,35 % |
| Take profit | 33 | 218 930,05 | 10,93 % | 325,50 | 6,49 % |
| **Total** | **10 472** | **2 002 296,15** | **100 %** | **5 015,13** | **100 %** |

Les **6 198** SL du côté gagnant ont tous été révisés sur le ticket. **6 194** de ces sorties restent positives après coûts ; pour quatre, le swap inverse le signe (−1 469,50 USD cumulés). Les **2 887** SL du côté perdant se décomposent en 2 698 au SL initial et 189 après resserrement. Les 4 sorties au prix d'entrée sont des stops `3,00/10`. **31 des 33 TP** viennent également de `3,00/10` ; les deux autres sont un stop `2,00/15` et la petite entrée marché `0,50/0,52`. Le JSON restitue la matrice entrée × sortie pour chaque fenêtre ; ces tableaux sont deux lectures du **même** P&L.

### Trailing : ce que prouvent les modifications acceptées

- **10 446 révisions sur 7 297 positions** ; chacune resserre strictement le SL dans le sens de la position, aucune ne déplace le TP. 5 206 de ces positions n'ont reçu qu'une seule révision. Après la première, le plus petit déplacement observé est **0,30**, la médiane **0,86**. Ce sont des pas observés, pas un paramètre logiciel identifié.
- **Huit signatures stop sur neuf :** leurs **4 535** positions révisées verrouillent dès la première modification au moins **+0,50** unité de prix par rapport au fill, achats et ventes orientés dans le sens du gain. La signature `3,00/10` se distingue : **1 370** positions révisées sur 1 682, mais seulement **551** premières révisions strictement gagnantes. Son premier niveau médian est à **−0,99** du fill, le dernier médian à **+0,675** (sur les positions révisées).
- **Marché :** les 910 positions `4,00/51,00` révisées verrouillent au moins **+0,20** dès la première modification, après un délai médian de **21 min**. Pour la branche sans TP, seules **218/482** premières révisions sont du côté gagnant ; les **264** autres sont exactement à **−15,05** du prix d'entrée. Elle reçoit au maximum deux modifications.
- **Concentration temporelle :** 2 547 des 8 217 entrées stop ont déjà leur première révision **à la seconde du fill**. Ces tickets réalisent **+1 854 816,20 USD** (92,63 % de tout le net ; 92,77 % à 0,01 lot). La part normalisée vaut **100,64 %** en 2018–21 et **85,31 %** en 2022–25. Les entrées stop avec révision ultérieure rapportent aussi (+5 092,91 USD normalisés), tandis que celles sans révision perdent (−4 789,06 USD normalisés). C'est un classement **après** le fill : il n'est pas possible de sélectionner ces tickets ex ante à partir de ce résultat.

Le journal n'imprime pas le bid/ask sur une ligne `position modified`. Il donne l'ordre des événements, la seconde courtier et les niveaux acceptés ; il n'établit ni le tick exact d'activation, ni la distance de suivi au marché, ni le P&L causal d’une stratégie sans trailing. Les 8 217 entrées stop au prix demandé et les 9 122 sorties SL/TP exactement au seuil sont des propriétés de **ces exécutions simulées**.

## Reproduire et contrôler

Depuis `calibrain-harness` (Python 3.11+, bibliothèque standard pour l'analyse) :

```sh
base="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5"
export BEAVER_REFERENCE_HTML="$base/GB_2018_2025.htm"
export BEAVER_AGENT_LOG="$base/Tester/Agent-127.0.0.1-3000/logs/20261206.log"
python3 -B -m research.ea_analysis.beaver.attribution "$BEAVER_REFERENCE_HTML" "$BEAVER_AGENT_LOG" -o research/ea_analysis/beaver/results_attribution.json
.venv/bin/python -m pytest -q tests/test_beaver_attribution.py tests/test_beaver_reference.py
```

- Sélection unique : début exact Expert/symbole/période, puis `GBSTATS` (PF 1,780, net 2 002 296,15, 10 472 trades), solde final 2 012 296,15 USD, test réussi et fin de thread. Lignes **130 492–449 960** incluses du journal fourni. Le JSON empreinte en SHA-256 le HTML entier et ce seul segment de journal (lignes décodées en UTF-8, fins de ligne LF) : des écritures ultérieures hors du run ne changent pas le résultat.
- Identité : le deal du journal cite son ordre ; `stop loss/take profit triggered #position […] [#ordre_sortie …]` relie la sortie à l'ouverture. Une requête `market …, close #position` est liée uniquement à la confirmation `Trades` **immédiatement suivante**, dont le ticket de deal et le ticket d'ordre sont vérifiés dans le HTML, ainsi que seconde, sens, prix, volume et cotation. Les révisions sont indexées par position ; le dernier SL/TP doit être celui imprimé au déclenchement. Aucun appariement FIFO ni par proximité temporelle.
- **10 472/10 472 positions, 20 944/20 944 deals commerciaux**, aucune ouverture ou sortie non attribuée. Pour chaque paire, `Profit` hors coûts du HTML est **exactement** `sens × (prix de sortie − prix d'entrée) × lots × 100`. Le contrôle indépendant `beaver_reference.load_reference` réconcilie également balances, commissions, swaps, volume exécuté par ordre et totaux ; le PF global non arrondi est **1,7799641065**, et **1,6345781698** à 0,01 lot. Les tests vérifient aussi que chaque partition reconstitue séparément les gains bruts, pertes brutes et nets des deux fenêtres et de l'ensemble.
