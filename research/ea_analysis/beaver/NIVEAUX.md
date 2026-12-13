# Comment Gold Beaver place ses ordres : deux résultats à distinguer

**Le visuel fourni est GOLD ALL / Auto: Smooth. Le backtest complet à PF 1,78 est Combo Scalper / Mode 38.** Pour le premier, on sait suivre un ticket de l'écran jusqu'à sa sortie et vérifier son ancre dans les bougies. Pour le second, on dispose d'un rapport entier et de milliers de placements : on peut compter les prédictions qui tombent juste, et attribuer les gains observés.

### GOLD ALL : un niveau vérifié de bout en bout

Le **sell-stop 1 320,98** correspond exactement au plus bas à 08:00 du 22 février 2018. Il n'est placé qu'à midi, expire le 26, est replacé cinq minutes plus tard au même prix, puis s'exécute le 27. Deux minutes après le fill, le SL de la vente passe de 1 327,60 à 1 320,68 ; une heure après le fill, la cible de 1 315,70 clôture le trade. [Captures, tickets et options de protection](CAPTURES_GOLD_ALL.md). Une seule observation ne départage pas plusieurs règles qui donnent le même creux ce jour-là.

### Combo Scalper : un modèle du prix, mais pas encore du moment

Le premier essai avec 102 ancres (canaux glissants, précédents extrêmes de séance, pivots confirmés à différentes échelles) et une correction fixe en dollars explique **781/4 361** premières poses au centime en 2022–25. Ces 781 hits proviennent tous de la famille SL 3 / TP 10. La correction ne se transfère pas pour les autres familles quand l'or change de prix.

Un diagnostic exploratoire des **résidus de 2018–21** montre une autre régularité : en exprimant la correction en fraction du niveau au lieu de dollars, les écarts se concentrent sur quelques points de base. Le deuxième modèle retient **un** niveau par ordre selon sa signature (sens, distance SL et TP). Huit signatures orientées retiennent un pivot H1 ou H4 confirmé, non dépassé et du bon côté de la cotation, décalé **vers l'intérieur** d'environ 0,046 à 0,064 % de sa valeur. Pour le groupe 3/10, le modèle retient une autre construction : l'extrême des **96 M15 terminées** moins 1 dollar pour l'achat, plus 1 dollar pour la vente. Ce ne sont pas des univers de règles mutuellement exclusives : plusieurs pivots/horizons peuvent désigner le même prix. La symétrie de la famille 3/10 explique les dix signatures *orientées* pour neuf paires SL/TP.

**Exemple :** 5 janvier 2022 à 14:34:40 (courtier), famille achat SL 2 / TP 15 : sommet sélectionné **1 831,80**, correction de **−501 ppm** → **1 830,88** après arrondi au centime, prix exact du stop journalisé ; l'ask est alors **1 824,87**. Des ordres du même instant peuvent partir de la même ancre avec une correction différente.

| Premières poses, évaluées une fois par jour/sens/signature/prix | 2018–21 (ajustement) | 2022–25 | 2026 (jusqu'au 4 déc.) |
|---|---:|---:|---:|
| Total à prédire | 7 311 | 4 361 | 1 752 |
| Second modèle, exact au centime | 4 580 (62,6 %) | **2 624 (60,2 %)** | **766 (43,7 %)** |
| Second modèle, à 0,10 USD près | 4 996 | 2 811 | 819 |
| Distance fixe familiale, exacte | 30 | 8 | 1 |
| Dernier ordre antérieur de cette signature, exact | 958 | 334 | 127 |
| Placebo : déplacer de ±1 USD la prédiction technique | voir JSON | 377 | 204 |

Une abstention est comptée comme un échec au dénominateur. Un réarmement d'un ancien niveau un *autre* jour peut compter comme première pose de la séance. L'addendum intervient après le premier écran ; **86 038 scores de coefficient** (en plus des offsets fixes) ont été essayés sur apprentissage. Ce sont des mesures de fidélité rétrospectives, non une probabilité statistique de succès. Le seuil de 50 % n'est pas atteint en 2026. Sur cette période, les nouvelles poses sont surtout 3/10 ; un modèle donnant un seul des deux niveaux ne peut pas expliquer les deux tickets d'une paire.

**Contrôle séparé, jamais ajouté au score principal :** parmi les couples 3/10 avec exactement deux stops du même côté à la même seconde, dédupliqués par jour, le couple prédit **1 et 2 dollars à l'intérieur du même extrême** correspond *aux deux prix* dans **359/446** cas en 2022–25 et **276/359** en 2026. Un jumeau à 1 dollar ne garantit donc pas la bonne ancre, mais la correspondance des deux prix est fréquente.

### D'où vient le PF dans le testeur ?

Sur les 10 472 positions attribuées par ticket, **94,25 % du gain net natif** vient des entrées déclenchées par stop, **98,83 %** si l'on ramène chaque sortie à 0,01 lot. Le TP final explique peu de clôtures : **33** seulement. Une grande part des gains est matérialisée par un SL remonté/abaissé du côté gagnant, pas par la cible lointaine annoncée à la pose. Détail important pour juger le ×201 : **2 547 entrées sur stop ont déjà leur première modification de protection à la seconde du fill** ; ces positions représentent 92,63 % du net natif. C'est une description après coup et non un filtre qu'on peut appliquer à l'avance. Elle justifie une vérification de l'ordre des ticks et des fills avant toute extrapolation hors du mode OHLC M1. [Attribution, hypothèses de taille et rapprochement avec les soldes MT5](ATTRIBUTION.md).

### Reproduire

Depuis `calibrain-harness` :

```sh
python3 -B -m research.ea_analysis.beaver.levels --verify
python3 -B -m research.ea_analysis.beaver.scales --verify
```

[Premier protocole](LEVELS_PROTOCOL.md) · [addendum](SCALE_PROTOCOL.md) · [premier écran, témoins par segment](results_levels.json) · [règles et scores du deuxième écran](results_scales.json).

**Limite pour le recodage :** ces modèles reçoivent l'heure, le sens et la signature du placement natif. Ils ne lisent pas son prix cible pour prédire sur les périodes ultérieures, mais ne choisissent pas encore quels ordres armer lorsqu'aucune intervention native ne leur est signalée. La prochaine comparaison utile consiste à proposer les niveaux sur *toutes* les fenêtres, compter les faux signaux sur les minutes sans ordre, puis rejouer les sorties et la marge. Aucun PF autonome n'est déduit de ces pourcentages.
