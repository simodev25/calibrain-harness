# Combiner deux experts faibles rend-il leurs décisions rentables ?

**Non sur ce replay EUR/USD à +15 minutes.** Sur les 1 300 départs dont les deux prix sont observables, deux demi-livres séparés perdent **5 957,45 USD**. N'exécuter que l'accord des deux experts ramène la perte à **3 675,59 USD**, pour 10 000 EUR de notionnel par position entière. Le consensus perd sur **40 jours sur 40 et 8 semaines sur 8**. Son avantage de **2 281,86 USD** sur les livres séparés vient intégralement du spread et du glissement économisés, pas d'un changement d'exposition directionnelle. Le cash termine à zéro.

Le [protocole](PROTOCOL.md) a été gelé avant ce calcul de P&L (SHA-256 `50f0ff278c764b6ce4cc8d35098ebb38858b1e677b2dc340c33958a3a0700700`). Les dates avaient déjà été examinées pour d'autres questions. Ni nouveau modèle, ni appel courtier, ni sélection d'un seuil après lecture des rendements.

## Test et couverture

Les deux experts prennent le côté dont la probabilité est la plus haute **entre achat et vente**. Le premier utilise les arbres locaux EUR/USD gelés ; le second utilise la fréquence par heure UTC estimée uniquement en entraînement. C'est une règle directionnelle forcée, distincte de la règle initiale à 50 % qui ne déclenchait aucune entrée. « Aucun sens net positif après coûts » n'est jamais une raison d'exclure une fenêtre : **899 des 1 300** cas notés sont de cette classe ; 192 sont `achat`, 209 `vente`.

| Sur la grille d'octobre–décembre 2026 | Nombre | Interprétation |
|---|---:|---|
| Départs planifiés | 1 440 | 40 jours, 8 semaines ; +15 min, sans stop ni objectif intermédiaire. |
| Deux prévisions disponibles avant le fill | 1 411 | 884 accords (198 achats, 686 ventes) et 527 désaccords ; aucune égalité de probabilités. |
| Deux prévisions et deux cotations dans le délai | **1 300** | Dénominateur commun des résultats. **807 accords** (193 achats, 614 ventes), **493 désaccords**. |
| Prévisions disponibles, fill d'entrée ou de sortie manquant | 111 | Consensus : 34 vrais zéros (désaccord, aucun ordre voulu) ; 77 positions voulues non notables (5 achats, 72 ventes). Les deux livres séparés voulaient agir sur les 111. |
| Prévision locale indisponible | 29 | Spread causal absent ; 25 ont néanmoins deux fills. Le couple d'experts n'est pas défini sur ces 29. |

Le local n'est pas constant : sur les 1 300, il choisit 570 fois l'achat et 730 fois la vente. Le témoin horaire est **constant à heure donnée** : acheteur à 13 et 14 h UTC seulement (309 achats) et vendeur aux sept autres heures (991 ventes). Aucun expert individuel ne s'abstient quand ses variables sont disponibles. Dans une heure donnée, le consensus ne peut donc pas découvrir un autre sens que celui du témoin horaire : il choisit à quels départs le garder. Sur les 807 accords, **563** sont des fenêtres où aucun sens ne finit positif après coûts ; **114** opérations du consensus gagnent et **693** perdent.

## P&L absolu, coûts et rotation

Une position entière représente 10 000 EUR, les demi-livres 5 000 EUR chacun. Les montants sont des USD cumulés sur cotations Bid/Ask archivées, sans capitalisation. Le glissement adverse de référence est **2 pb par exécution** ; le stress archivé est **2,5 pb par exécution** (+1 pb aller-retour), le second stress **3 pb par exécution**. Les trois scénarios sont recalculés au prix de chaque côté, y compris pour les ventes. Le spread est déjà inclus ; aucun frais explicite supplémentaire dans ce profil. Le résultat en pb est une moyenne sur les **1 300 occasions**, zéros compris, normalisée par le notionnel au milieu d'entrée. Un fill simulé au prix coté n'est pas une exécution garantie.

| Politique | Participation sur les 1 300 | Brut au milieu, USD | Net à 2 pb, USD | Net à 2,5 pb, USD | Net à 3 pb, USD | Net à 2 pb, pb/occasion | Rotation aller + retour, M EUR |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local seul | 100 % | +77,40 | −5 935,70 | −7 377,55 | −8 819,40 | −4,1182 | 26,00 |
| Heure seule | 100 % | +33,90 | −5 979,20 | −7 421,05 | −8 862,90 | −4,1497 | 26,00 |
| Deux demi-livres séparés | 100 % | **+55,65** | **−5 957,45** | −7 399,30 | −8 841,15 | **−4,1340** | 26,00 |
| Consensus, ordres opposés annulés | 62,08 % | **+55,65** | **−3 675,59** | −4 570,28 | −5 464,98 | **−2,5524** | 16,14 |
| Placebo apparié par semaine et heure, en espérance | 62,08 % | −37,65 | −3 768,86 | −4 663,52 | −5 558,18 | −2,6171 | 16,14 |
| Cash | 0 % | 0,00 | **0,00** | 0,00 | 0,00 | 0,0000 | 0,00 |

Chaque expert isolé demande 2 600 exécutions ; les deux livres séparés en demandent 5 200 de demi-taille, le consensus 1 614 de taille entière. On ne compense pas des positions de fenêtres adjacentes : la compensation ici concerne uniquement les deux décisions simultanées. **Même à glissement nul**, le brut de +55,65 USD du consensus ne couvre pas ses **152,45 USD de spread** : le net resterait à **−96,80 USD**. Le glissement de référence ajoute ensuite 3 578,79 USD de coûts. La perte n'est donc pas seulement une conséquence du choix de stress.

## Ce que l'accord ajoute — et ce qu'il n'ajoute pas

**1. Économie mécanique, vérifiée fenêtre par fenêtre.** En cas d'accord, deux demi-positions dans le même sens et une position entière ont exactement le même P&L. En cas de désaccord, les deux demi-positions ont une exposition au milieu nulle mais paient chacune l'aller-retour. En annulant ces ordres, le consensus économise **93,25 USD de spread** et **2 188,61 USD de glissement** sur 493 départs ; la rotation diminue de **9,86 millions d'EUR**. Leur somme explique tout l'écart net, sans contribution directionnelle. Cette identité ne dépend pas d'un test statistique.

**2. Information supplémentaire à exposition comparable : non démontrée.** Le placebo redistribue les achats, ventes et abstentions dans chaque cellule semaine ISO × heure UTC, en conservant exactement leurs effectifs. Il ne consulte ni les issues ni les rendements pour cette répartition ; son P&L affiché est l'espérance exacte, pas le meilleur tirage. C'est un témoin rétrospectif conditionnel à la couverture, pas un signal à mettre en service. Le consensus le dépasse de **93,28 USD nets au total**, soit **+0,0647 pb par occasion**. Cet écart, comme l'écart brut, est compatible avec zéro. Si les taux de participation du placebo sont calculés sur les 1 411 prévisions avant exclusion des fills manquants, son net coté est −3 761,47 USD ; l'écart au consensus reste petit (+0,0595 pb/occasion, IC hebdomadaire [−0,0780 ; +0,2071]).

| Contraste apparié, pb par occasion cotable | Moyenne | IC 95 % par jour | IC 95 % par semaine | Jours / semaines avec contraste positif |
|---|---:|---:|---:|---:|
| Séparé − cash, net | −4,1340 | [−4,3158 ; −3,9586] | [−4,3506 ; −3,8956] | 0/40 ; 0/8 |
| Consensus − cash, net | −2,5524 | [−2,7765 ; −2,3353] | [−2,8537 ; −2,2333] | 0/40 ; 0/8 |
| Consensus − séparé, net | +1,5816 | [+1,4559 ; +1,7128] | [+1,4686 ; +1,6936] | 40/40 ; 8/8 |
| Consensus − placebo, brut au milieu | +0,0646 | [−0,0593 ; +0,1807] | [−0,0796 ; +0,2183] | 23/40 ; 5/8 |
| Consensus − placebo, net | +0,0647 | [−0,0963 ; +0,2166] | [−0,0788 ; +0,2171] | 23/40 ; 5/8 |

Les intervalles descriptifs proviennent de 10 000 rééchantillonnages appariés des journées puis des semaines entières (graine 23, sommes divisées par le nombre d'occasions des blocs tirés). Ils conditionnent sur les poids du placebo du panel et ne traitent pas les 1 300 lignes comme indépendantes. Sur les huit semaines, le net hebdomadaire du consensus va de **−546,09 à −336,15 USD**. Les deux critères gelés échouent : ni rentabilité absolue, ni information directionnelle supplémentaire démontrée face au placebo.

**Portée des manquants.** Le net commun est une somme sur les 1 300 chemins cotables. Pour le consensus, les 34 abstentions supplémentaires ont un P&L connu de zéro, même sans fill. Les 77 autres **n'ont pas de rendement observable** ; pour compenser arithmétiquement à elles seules la perte observée, il aurait fallu en moyenne **+47,73 USD par position** de 10 000 EUR. Ce point de bascule ne leur attribue aucune issue et n'est pas une borne de prix. On ne revendique donc pas de P&L mesuré sur les 1 411 ou les 1 440 départs.

## Reproduire et vérifier

Depuis la racine, avec les seules archives locales (retirer `--offline` si les paquets ne sont pas encore en cache) :

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run --no-project --isolated --offline --python 3.12 \
  --with scikit-learn==1.8.0 --with joblib==1.6.0 --with numpy==2.5.5 --with scipy==1.18.1 \
  python -B research/global_audit/ensemble/code.py
```

Le [code](code.py) vérifie l'empreinte du protocole, réutilise la reconstruction en lecture seule d'A2 et reproduit les probabilités archivées (écart maximal zéro sur les 1 300). Les marges acheteuse et vendeuse aux deux coûts archivés sont recontrôlées contre `predictions.json`. Le [journal CSV](outputs.csv) donne les 1 440 décisions, les deux côtés cotés en **points courtier** (1 point = 0,00001 USD/EUR), la couverture et les nets ; les montants non observables restent vides, les abstentions volontaires valent zéro. La [synthèse JSON](outputs.json) contient les empreintes, la ventilation par heure, les huit P&L hebdomadaires, les quarante P&L journaliers et les intervalles en USD et en pb.
