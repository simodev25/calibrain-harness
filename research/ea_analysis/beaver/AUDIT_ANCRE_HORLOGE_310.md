# Stops 3/10 : distinguer fenêtre de prix, horloge et seuil de distance

Suite du [plan d’analyse](PLAN_ANALYSE_PLACEMENTS.md). Observations sur `GOLD.pro`, Combo Scalper Mode 38, cotations synthétiques OHLC M1, heure serveur. Novembre 3–30 et décembre 1–4 pour l’assemblage ; journées d’octobre des tests A/B comme contrôle sur les seuls tickets dont le magic est connu. Aucun lancement ni réglage MT5. Le témoin autonome est celui de `sweep_assembly --verify`.

**Complément :** les poses inhabituelles de `16:00:20` reprennent les prix retirés à `14:40:00` ces jours-là. Voir [l’audit des recalages](AUDIT_RECALAGE_310.md) : leurs prix compatibles avec une fenêtre longue ne prouvent pas qu’une telle fenêtre est choisie à 16 h.

## 1. Les deux populations manquées par le générateur

La comparaison garde la multiplicité et la clé (seconde, sens, prix, SL 3 $, TP 10 $). « Mauvaise seconde » signifie que la clé sans le temps existe dans le flux, mais pas à la seconde native ; « prix absent » signifie que cette clé n’apparaît jamais dans le flux du segment. À part : les propositions exactes présentes que le carnet simulé ne reproduit pas, traitées dans [le premier lot](AUDIT_PLACEMENTS_LOT1.md).

| Segment, cas | Nombre | Déjà à l’ouverture M5 | À 01:02:00 | Autres secondes | Prix compatible avec au moins une des fenêtres H1 closes 6 / 12 / 48 |
|---|---:|---:|---:|---:|---:|
| Novembre, mauvaise seconde | 48 | **38** | 7 | 3 | 45 |
| Novembre, prix absent | 11 | 8 | 3 | 0 | **11** |
| Décembre, mauvaise seconde | 17 | 8 | 3 | 6 | 17 |
| Décembre, prix absent | 4 | 4 | 0 | 0 | **4** |

Dans les **38** cas à l’ouverture M5 en novembre, aucun n’a le bon prix avec l’ancre actuelle au moment de la pose, même avant le seuil de distance. **36** sont compatibles avec au moins une fenêtre H1 de 6, 12 ou 48 barres closes, dont **27** avec 48. Il ne suffit donc pas d’attendre une seconde différente ou d’abaisser la distance minimale de 20 $. Le contexte est mixte : sur les 48, **13** ont un retrait pour marge du même côté et au même prix dans les 15 minutes précédentes, et **9** une autre annulation à un niveau plus éloigné à la même seconde. Il s’agit d’indices de reprise ou de recalage, pas d’une attribution de magic ni d’un lien causal automatique.

Pour les **11 prix absents** en novembre, **8** collent à un extrême des 6 ou 12 H1 closes ; les **3** autres collent à 48 H1 et sont les ventes du 3 novembre à `01:02:00`, à **3 872,32** et **3 871,32** (deux ordres à ce dernier prix). En décembre : 3 courts et 1 long. Au 4 novembre `03:30:00`, le ticket **#36**, magic **989**, pose **3 963,75** : le haut **3 964,75** est présent dans la fenêtre courte, et la plage H1 compatible est **1 à 11** bougies, donc ni 12 ni 24. Les 6/12/48 ont été comparées **aux prix natifs a posteriori**. Leur union ne sait pas choisir une seule fenêtre au moment de la décision.

L’autre archive OHLC de longue durée retrouve, à la même seconde et au même prix avec la même signature, **31/48** demandes du groupe mauvaise seconde et **9/11** du groupe prix absent en novembre. Respectivement **21** et **5** ne sont visibles que comme refus pour limite de volume dans l’archive après rapprochement des poses acceptées. En décembre : **11/17** (6 refus seulement) et **4/4** (tous posés). Les nombres conservent la multiplicité, ne supposent pas de magic derrière un refus et n’identifient pas l’état du compte. Ils montrent que des divergences du modèle réapparaissent dans un autre passage natif sur les mêmes prix.

## 2. Le module 989 privilégie souvent un extrême récent, sans fenêtre universelle

Pour chaque vrai magic, inverser l’offset au centime : `ancre = prix + sens × offset`, avec 2 $ pour 987 et 1 $ pour 988/989. Sur H1 close, la fenêtre minimale doit inclure la dernière barre à cet extrême ; la maximale doit exclure la première barre plus extrême rencontrée en remontant. Si le test utilise les vrais magics, ce n’est que pour mesurer les prix des ordres **exécutés** après coup ; aucun magic imputé aux refus ou annulations.

- **989, novembre** : toute fenêtre fixe de **6 à 11 H1 closes** convient aux **30/30** niveaux exécutés quand on connaît déjà l’heure de la pose ; 12 H1 donne **29/30**. Cela ne distingue pas 6 à 11.
- **989, décembre** : **11 H1 donne 6/7** et c’est le meilleur score H1 fixe sur ce petit échantillon. Le 4 décembre à `16:00:20`, le ticket #94 nécessite **au moins 25 H1 closes** ; même ajouter `16:00:20` à l’horloge n’explique pas son prix avec une fenêtre courte. Cette même grappe contient aussi des achats #90/#92 avec la même ancre d’origine **3 778,05**. Le 6 novembre, les trois achats à `16:00:20` nécessitent au moins **35 H1 closes** avec les offsets testés. La longueur de fenêtre n’est pas un simple paramètre universel ; une autre façon de sélectionner ou de mémoriser un extrême reste possible.
- **989, contrôle du 5 au 9 octobre A/B** : rapprochement des CSV à magic connu et de la pose par ID, avec contrôle des empreintes de [l’audit A/B](REESSAIS_963_AB.md). En dédupliquant les deux tests sur (magic, seconde, sens, prix), **11 H1 donne 9/12** ; chacune des fenêtres 7 à 10 H1 donne **10/12**. Le prix **4 183,39** du 9 octobre à `02:05:00` réfute notamment 11 H1 comme loi générale. Ce contrôle ne contient pas les tickets annulés non attribuables.

## 3. Ablations en autonomie, sans niveaux ni horaires donnés par le journal

Une seule famille modifiée par bras ; marge, remplacements, ordre des événements, lots et sorties du témoin inchangés. La revue supplémentaire `16:00:20` est testée chaque jour coté, sans filtre de date ou d’actualité. Les fenêtres courtes ne remplacent celles de 987/988 que dans le bras explicitement commun. `11 H1` est la borne haute de l’intervalle compatible en novembre ; les résultats de décembre ont déjà été examinés : comparaison de transfert, pas validation aveugle.

| Bras | Poses exactes / total nov. | Fills exacts / total nov. | Poses exactes / total déc. | Fills exacts / total déc. |
|---|---:|---:|---:|---:|
| Témoin | **112/817** | **77/156** | **20/125** | **19/39** |
| Seuil 18 $ au lieu de 20 $ | 88/841 | 77/166 | 17/132 | 19/41 |
| Seuil 15 $ | 85/905 | 78/194 | 17/146 | 16/50 |
| Revue supplémentaire à 16:00:20 | 112/817 | 77/156 | 20/125 | 19/39 |
| 12 H1 closes pour les trois | 79/871 | 72/193 | 22/178 | 15/50 |
| 48 H1 closes pour les trois | 60/585 | 56/115 | 19/85 | 19/26 |
| 96 M15 closes pour les trois | 111/1188 | 82/161 | 19/171 | 19/41 |
| 6 H1 closes pour 989 seulement | 116/846 | 76/185 | 20/147 | 17/46 |
| 12 H1 closes pour 989 seulement | 115/804 | 77/167 | 22/133 | 18/42 |
| **11 H1 closes pour 989 seulement** | **118/808** | **78/170** | **23/134** | **19/43** |

**Aucune promotion.** Avec 11 H1 pour 989 seulement, le flux brut retrouve 174/222 poses 3/10 en novembre et 38/56 en décembre, contre 163/222 et 35/56 pour le témoin. Mais dans l’assemblage, novembre gagne six poses et un fill exact en ajoutant 13 fills surnuméraires (79 → 92). Décembre gagne trois poses exactes avec six poses surnuméraires en plus (105 → 111). En novembre la baisse du surplus de poses (705 → 690) n’est que de 2,1 %, sous le seuil du plan. Inversement, allonger toutes les fenêtres à 48 H1 retire 180 poses surnuméraires en novembre mais perd 52 poses et 21 fills exacts. Baisser le seuil de distance n’ajoute **aucune** proposition brute exacte en novembre ni en décembre ; ajouter seulement la revue `16:00:20` en ajoute trois en décembre, toutes côté vente, sans aucune pose exacte supplémentaire dans le portefeuille.

**Prochain test ciblé :** comparer la sélection d’un prix court et le maintien d’un prix plus ancien avant et après les annulations suivies d’un nouveau placement, en commençant par les **6** niveaux nouveaux de novembre liés à une annulation vers l’intérieur et le groupe **16:00:20**. Ne pas laisser le générateur proposer les trois fenêtres à la fois ni spécialiser un calendrier par date. Le but est de prévoir *le changement de référence* et les silences qui l’entourent, avant d’intégrer le réarmement.

Vérification : passages scellés, cache `2026.hcc` épinglé, `sweep_assembly --verify`; sondes exploratoires locales hors moteur. Aucun changement du prototype publié.
