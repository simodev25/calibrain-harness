# Placements Mode 38 — où le prototype agit trop

Premier lot du [plan](PLAN_ANALYSE_PLACEMENTS.md). **Rejeu autonome des entrées stop uniquement** sur novembre et début décembre : pas de données natives dans les décisions. Journal natif utilisé après le calcul pour comparer. Un placement ou un fill est reconnu à la **seconde, au sens, au prix et aux distances SL/TP initiales**, avec multiplicité. Ni magic supposé pour les annulations, ni score P&L. Le témoin instrumenté restitue à l’identique les compteurs du simulateur publié après agrégation avec ses anciennes clés (minute pour les poses, sans signature pour les fills).

## Diagnostic du témoin

| Novembre | Natives | Posées par le prototype | Exactes | Surnuméraires | Absentes |
|---|---:|---:|---:|---:|---:|
| Stops 3/10 — SL 3 $, TP 10 $ | 222 | 760 | 88 | **672** | 134 |
| Pivots | 74 | 57 | 24 | 33 | 50 |
| Total | 296 | 817 | **112** | **705** | 184 |

**95,3 % des poses surnuméraires relèvent des 3/10**. Début décembre, 99 sur 105. Il faut corriger cette famille en priorité sans ignorer les 50 poses pivot manquées en novembre.

| Décomposition des poses natives | Nov. 3/10 | Nov. pivots | Nov. total | Déc. total |
|---|---:|---:|---:|---:|
| Placements reconnus | 88 | 24 | 112 | 20 |
| Proposition exacte présente, non retrouvée après rejeu du carnet | 75 | 5 | 80 | 21 |
| Niveau/signature proposé à une autre seconde seulement | 48 | 33 | 81 | 18 |
| Niveau/signature absent du flux | 11 | 12 | 23 | 6 |
| Total natif | 222 | 74 | 296 | 65 |

**Plafond du flux brut figé : 192/296 en novembre et 41/65 en décembre**, avant le moindre effet de carnet et sans ajouter de proposition. C’est un plafond d’audit, pas un résultat prédictif : même un filtre idéal ne suffit pas. À l’inverse, les 80 propositions exactes que le carnet simulé ne reproduit pas ne sont pas nécessairement des refus de marge : une position existante ou l’ordre à remplacer peuvent aussi bloquer. Un mauvais état du carnet peut provenir d’une décision antérieure.

## Interventions, une à la fois

Cases `correspondantes / total simulé (surnuméraires)`. Références : **296 poses / 116 fills** en novembre, **65 / 29** début décembre. L’ancre dominante filtre les propositions du générateur, sans lui autoriser de fabriquer un autre niveau ; le test compare le niveau projeté au centime et ne prouve pas l’identité physique d’un pivot. Les deux verrous 3/10 sont par jour, niveau, magic simulé et sens, sans toucher directement aux pivots ; leurs effets indirects passent par le carnet partagé.

| Bras | Poses nov. | Fills nov. | Poses déc. | Fills déc. |
|---|---:|---:|---:|---:|
| Témoin publié | **112 / 817 (705)** | 77 / 156 (79) | **20 / 125 (105)** | 19 / 39 (20) |
| Pivots : ancre dominante 120 H1 / 30 H4 | 68 / 686 (618) | 70 / 132 (62) | 17 / 115 (98) | 17 / 34 (17) |
| 3/10 : une fois par niveau/jour, verrou sur demande | 60 / 656 (596) | 82 / 154 (72) | 11 / 107 (96) | 16 / 39 (23) |
| 3/10 : une fois par niveau/jour, verrou sur admission | 65 / 674 (609) | 82 / 154 (72) | 13 / 108 (95) | 19 / 39 (20) |
| 3/10 : revue M5 et `01:02:00` | 112 / 817 (705) | 77 / 156 (79) | 20 / 125 (105) | 19 / 39 (20) |

**Aucune promotion.** Pour le verrou sur demande, les cinq fills retrouvés en plus en novembre masquent 56 poses exactes perdues et seulement quatre gagnées. Un exemple de pose perdue est la vente à **3 896,57** du 3 novembre à **14:35:00**. En décembre, le verrou sur admission perd notamment deux ventes au même prix **3 571,99** à **14:50:00 le 2** ; compter une simple présence par prix masquerait la perte de multiplicité. Le filtre pivot réduit ses poses surnuméraires de 33 à 4 en novembre, mais efface la moitié de ses accords (24 → 12) et change aussi la disponibilité des 3/10. Le meilleur recul de poses surnuméraires du portefeuille n’est que de **15,5 %** (705 → 596), en dessous du seuil de 25 % fixé avant rejeu.

## L’horloge n’est pas le seul verrou

- Hors grille M5, le journal compte **13/222** poses 3/10 en novembre (10 à `01:02:00`, 3 à `16:00:20`) et **9/56** début décembre (3 puis 6). Il reste des poses manquées *sur* la grille : parmi les 48 niveaux 3/10 vus à une autre seconde en novembre, 38 poses natives sont déjà à une ouverture M5.
- Ajouter `01:02:00` génère **5 des 10** signatures/prix attendus à cette seconde en novembre, **3 des 3** en décembre. L’instrumentation juste avant la décision montre que **les 8 propositions exactes** rencontrent déjà, dans la simulation, un ordre au **même prix, sens et magic simulé**. Elles sont toutes écartées **avant** le contrôle de marge. Par exemple le 1er décembre, le journal natif ne pose qu’à `01:02:00` les trois achats à `3 702,49` et `3 703,49` (dont deux à ce dernier prix, lignes 2402/2403/2407), tandis que le modèle les a déjà en attente. Cela justifie d’examiner les placements prématurés à l’ouverture de séance avant de toucher au refus des doublons.
- Les poses `16:00:20` arrivent le **6 novembre** et le **4 décembre**. Corrélation à traiter comme piste, pas règle de calendrier ou de news. Dans les deux journaux, les cotations imprimées correspondent bien au tick de `:20` ; il ne suffit pas de renommer `16:00:00` en `16:00:20`.

**Contrôle de l’ouverture :** sur le bras `M5 + 01:02:00`, retirer uniquement les revues 3/10 de `00:00:00` à `01:01:59`. Aucun des deux journaux ne contient de pose 3/10 dans ce créneau ; le bras de contrôle en admet respectivement 53 et 6. Le veto récupère **5/10** poses de `01:02` en novembre et **3/3** en décembre, sans perdre de pose exacte. Le portefeuille passe à **117/802** poses exactes/proposées (685 en trop) et **23/119** (96 en trop), avec toujours **77** et **19** fills exacts. Le nombre de fills simulés reste 156 en novembre et baisse de 39 à 36 en décembre. La baisse de poses surnuméraires en novembre n’est que de **2,8 %** ; le veto reste un témoin, pas une règle générale. Ce test suggère de chercher les poses prématurées qui perturbent le carnet, plutôt que de permettre indistinctement les doublons.

Vérification : `sweep_assembly --verify` pour le témoin ; instrumentation exploratoire exécutée deux fois hors MT5 avec assertion d’identité du témoin. Les données sont les passages scellés de `passage_source` et le cache M1 épinglé (SHA-256 `06c3a52f384ca0725e3add0aa7a7379d74b3a4fbfb91f36d823d95f027309eba`). Le script de sondage n’a pas été intégré au moteur. Aucun changement de règle publiée, aucun nouveau backtest MT5.
