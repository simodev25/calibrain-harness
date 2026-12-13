# Stops 3/10 : le recalage immédiat et la reprise de 16 h sont distincts

Suite du [plan d’analyse](PLAN_ANALYSE_PLACEMENTS.md), Mode 38 `GOLD.pro`, cotations et journaux existants du 7 septembre au 4 décembre 2026, heure serveur. Aucune réutilisation de tickets natifs dans une simulation autonome. Le replay de référence n’est pas modifié.

## Recalage immédiat : il faut libérer l’ancien ordre, mais le nouveau prix ne suffit pas

Dans novembre et début décembre scellés, prendre une annulation 3/10 non marquée `[Margin]` qui est suivie du nouveau stop 3/10, même sens, au prochain événement significatif de la même seconde. Ignorer le message de cotation associé au placement, mais pas les autres changements d’état. Pour les achats le nouveau prix doit être plus bas, pour les ventes plus haut. Aucune attribution de magic aux tickets annulés.

| | Novembre | Décembre |
|---|---:|---:|
| Annulation puis nouveau prix vers l’intérieur, à la même seconde | 35 | 10 |
| Budget pour ajouter sans retirer le précédent (rejeu à la ligne) | 32/35 | 8/10 |
| Budget pour ajouter après retrait du précédent | **35/35** | **10/10** |
| Même nouveau prix admissible à une revue silencieuse antérieure du même ticket (≤ 1 h) | **13** | **3** |
| Parmi elles, mêmes IDs de tickets en attente et positions aux deux instants | 8 | 2 |

Le supplément de marge est calculé à la cotation de cette seconde, en conservant les événements antérieurs du journal dans leur ordre. **Cinq exemples** seraient bloqués si l’ancien ticket restait réservé dans le test d’ajout (ex. `#38` → `#44`, le 3 décembre à `05:50:00` : −732,03 $ avant, +1 475,33 $ après). C’est compatible avec un budget calculé sur le remplacement, pas nécessairement avec une suppression irréversible avant chaque test de budget interne.

Pour le contrôle « garder », parcourir les revues M5 et `01:02:00` sur un ticket toujours en attente au début de la seconde. Exclure les secondes avec placement ou retrait 3/10 du même sens (qu’il s’agisse ou non d’un remplacement). Comparer au nouveau prix issu de l’extrême H1 clos avec l’offset de 1 $ ou 2 $ ; tenir compte du magic du nouveau ticket seulement s’il est connu par son exécution. Un remplacement candidat doit rapprocher le prix et laisser l’ancre à ≥20 $ du côté exécutable ; la marge après suppression hypothétique est une condition supplémentaire. Quand le magic est inconnu, l’un ou l’autre offset peut faire compter la revue ; le décompte est par **ticket × revue**, pas par tentative native prouvée.

| Hypothèse, fenêtre fixe 11 H1 closes | Recalages exacts nov. / déc. | Revues de conservation qui déclencheraient nov. / déc. |
|---|---:|---:|
| Prix rapproché + distance + marge après retrait | 34/35 · 10/10 | 16 610/25 205 · 3 113/5 728 |
| Même règle et extrême différent de la revue précédente | 2/35 · 1/10 | 439 · 84 |
| Même règle et première revue à laquelle le prix devient admissible et rapproché | 22/35 · 6/10 | 426 · 78 |

**Cas qui sépare la disponibilité du déclenchement.** Le 5 novembre, la vente **#59 à 3 896,57** est encore en attente à **17:25**. Le niveau candidat **4 077,28** figure déjà dans les fenêtres 6, 11 et 12 H1 ; le carnet et les positions ne changent pas, et le budget après remplacement est **3 289,30 $** aux deux instants. Aucun recalage à 17:25, puis annulation et pose à **17:30** (lignes 315–316 de l’agent 3000). Le prix coté change : ce n’est pas une preuve d’état invisible, mais bien une réfutation de la règle « remplacer dès que le nouveau niveau est rapproché, à ≥20 $ et finançable ». Rechercher un critère supplémentaire plutôt que changer uniquement la longueur H1.

L’archive longue OHLC présente **35/35** et **10/10** nouvelles demandes à la seconde de ces recalages du petit compte, avec multiplicité. Dans l’autre passage, **13** et **2** respectivement ne sont visibles que via un refus tarifé de volume après rapprochement des poses acceptées. Cela soutient l’existence d’une décision de prix distincte du résultat du contrôle de volume, pas une identité des carnets. L’archive a aussi une demande tarifée du même prix à `2026.11.06 01:55:00` alors que le petit compte garde encore le ticket #31 : ne pas transformer un silence en absence certaine d’intention.

## Les neuf poses de 16:00:20 ne sont pas des nouveaux prix

Les **3 achats** du 6 novembre et les **6 ordres** du 4 décembre à **16:00:20** sont, avec les mêmes multiplicités, exactement les ordres 3/10 annulés sans motif explicite à **14:40:00** le même jour. Ce sont également les **9 annulations non-marge restantes** qui n’ont pas de nouveau placement immédiat dans les deux journaux étudiés. Exemples : 6 novembre, 4 144,92 une fois et 4 145,92 deux fois, lignes 402–407 ; 4 décembre, lignes 2787–2798. Volume et ID de ticket peuvent évoluer. Cela ne prouve pas si le robot mémorise les ordres ou réutilise la même ancre.

| Passage, fenêtre 7 sept.–4 déc. | 2 oct. | 6 nov. | 4 déc. | Horodatage de reprise imprimé |
|---|---:|---:|---:|---|
| Archive longue OHLC : placements + refus tarifés | 6 | 3 | 6 | 16:00:20 |
| Annuel OHLC du 7 déc. : placements + refus tarifés | 6 | 3 | 6 | 16:00:20 |
| Annuel « every tick generating » : placements + refus tarifés | 6 | 3 | 6 | **16:00:01** |

Les trois passages ont les **mêmes 15 clés** (date, sens, prix, SL/TP, multiplicité) et pas de pose ni de refus **tarifé 3/10** entre 14:40 et 16:00 ces trois jours. Les affichages `:20` et `:01` dépendent donc du mode de génération testé, pas d’une constante générale d’exécution à 16:00:20. Les autres vendredis ont des demandes visibles dans ce créneau : aucun veto universel le vendredi. Les trois dates coïncident avec les publications du rapport emploi US dans [le calendrier BLS](https://www.bls.gov/schedule/2026/home.htm), mais ce rapprochement ne prouve pas le calendrier interne du robot.

**Contre-exemple à « remettre uniquement les tickets annulés ».** Le 2 octobre, l’annuel OHLC retire trois **ventes** à 14:40 et demande aussi **trois achats** à la reprise (lignes 28047–28055). Dans l’archive longue, le plafond de volume supprime en plus certains tickets présents dans le petit compte, sans faire disparaître la demande de reprise. Il faut distinguer remise en service des prix précédents et autorisation d’autres demandes à la reprise.

## Décision de recherche

Ne pas utiliser les poses de reprise comme preuves d’une fenêtre H1 longue ordinaire. Pour le recalage courant, réutiliser **les 16 couples** conservation/action comme témoins, avec la variation de cote, la confirmation d’un extrême plus récent ou un changement d’état du module, et tester aussi hors des secondes positives. Pour la reprise, l’architecture à examiner séparément est `retrait groupé → suspension → revue de reprise` ; ne pas imposer des dates ni les prix du journal au simulateur. Aucune règle n’est promue ici : une identification conditionnelle ne remplace pas le test autonome des poses, fills et silences.

Sources : passages scellés de `margin_sweep_clock.journal` et `passage_source.read_period`, cache M1 épinglé. Pour le contrôle `16 h` : agent 3001 `20261206.log` lignes 13821–484584, agent 3000 `20261207.log` lignes 4816–38296 et agent 3000 `20261206.log` lignes 37056–84592 ; empreintes dans [l’audit A/B](REESSAIS_963_AB.md). Les comparaisons ne lisent ni ne modifient l’EA compilé. `sweep_assembly --verify` conserve le témoin publié.
