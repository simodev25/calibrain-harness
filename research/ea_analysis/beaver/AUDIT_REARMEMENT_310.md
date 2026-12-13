# Stops 3/10 : première pose, annulation et réarmement

Suite du [plan d’analyse](PLAN_ANALYSE_PLACEMENTS.md). Mode 38, `GOLD.pro`, prix et événements des deux journaux scellés (3–30 novembre et 1–4 décembre 2026), heure serveur, OHLC M1. Les résultats par ticket ne déduisent pas un magic des ordres annulés. Étude hors ligne, pas de nouveau run MT5.

## Description du carnet natif

Une grappe groupe les tickets de la même seconde et du même sens. « Première » veut dire **première grappe observée de ce côté ce jour**, et non un nouveau départ du compte ou une ancre forcément nouvelle. L’occupation est relevée avant la première pose de la grappe, dans l’ordre des lignes du journal.

| | Novembre | Début décembre |
|---|---:|---:|
| Grappes / tickets 3/10 | 143 / 222 | 31 / 56 |
| Grappes premières du jour par sens / leurs tickets | 36 / 63 | 8 / 13 |
| Tickets dans des grappes ultérieures | 159 | 43 |
| Grappes avec déjà un ordre 3/10 du même sens | 100 | 17 |
| Dont au moins un ordre du même sens et au même prix | 37 | 11 |

Un veto général « ce côté est déjà occupé » ou « ce prix est déjà en attente » contredit donc le journal. Il ne faut pas en déduire qu’un module peut dupliquer son *propre* ordre : le magic des tickets en attente n’est pas toujours observable. Les premières grappes observées couvrent `01:02`–`21:30` en novembre ; une unique heure d’ouverture ne suffit pas.

## Réutilisation du prix selon l’issue du ticket

Pour chaque ticket sortant, on cherche une pose ultérieure 3/10 de même côté et au centime, jusqu’à 15 minutes, puis on compte la sous-fenêtre de cinq minutes. L’ordre des lignes compte à seconde égale. On n’inclut que les événements ayant 15 minutes avant la coupure observée ; un ticket de clôture forcée ne représente pas une annulation par la stratégie. Plusieurs tickets retirés au même niveau peuvent pointer vers la même repose : ces décomptes ne sont ni des appariements un-à-un ni des observations indépendantes.

| Événement de départ | Nov. ≤5 min | Nov. ≤15 min | Déc. ≤5 min | Déc. ≤15 min |
|---|---:|---:|---:|---:|
| Retrait explicitement pour marge | 87/101 | **90/101** | 13/17 | **17/17** |
| Autre annulation | 0/38 | **1/38** | 0/16 | **0/16** |
| Exécution d’un stop | 0/77 | **0/77** | 0/20 | **0/20** |
| Clôture de la position issue du stop | 0/77 | **0/77** | 0/20 | **0/20** |

Pour les autres annulations, la première pose du même côté à la même seconde va vers l’intérieur dans **35/35** cas en novembre et **10/10** en décembre. Cette coïncidence n’établit pas la raison de l’annulation ni l’identité du module. Au contraire, la repose au même prix partage souvent la signature d’un ordre précédemment retiré **pour marge**. Le 5 novembre, la vente `#43` à **3 896,57** est retirée à `01:30:45` puis ce prix est reposé à **`01:35:00`**, alors que le générateur courant ne propose pas ce prix à cette seconde (agent 3000, lignes 287–288 et 307).

## Test conditionnel centré sur les retraits pour marge

Regrouper les retraits à la même seconde, du même sens et même prix : **90 cohortes / 101 tickets** en novembre et **13 / 17** en décembre. Cible : **première repose visible** au même niveau dans les 15 minutes. Comparaison à la seconde ; quand deux cohortes se chevauchent, ne pas lire ces nombres comme un appariement indépendant de tous les tickets. Pour le budget, reconstituer l’état **strictement antérieur** à la seconde, sans anticiper l’ordre des nouvelles demandes de cette même seconde. Cette partie reçoit les vrais retraits ; aucun crédit dans le score autonome.

| Témoin | Nov. exactes / propositions (80 visibles) | Déc. exactes / propositions (13 visibles) |
|---|---:|---:|
| Première ouverture M5 cotée après retrait | 77/90 | 10/13 |
| Première M5 avec budget suffisant au début de la seconde | **79/90** | **12/13** |
| Même budget, prix obligatoirement régénéré par le modèle actuel | 58/59 | 6/7 |

Toutes les reposes visibles de ces cohortes tombent à une ouverture M5. Le modèle courant ne propose pas leur prix à l’heure native pour **21/80** cohortes en novembre et **6/13** en décembre. Conserver l’ancien prix est donc une piste distincte de recalculer le niveau neuf ; un autre sélecteur d’ancre qui produirait ce même prix reste possible. Exiger que le niveau soit encore devant le marché, ou n’ait pas été touché depuis le retrait, ne change aucun résultat du témoin budget dans ces fenêtres.

**Contre-exemple qui isole la concurrence.** Le **4 décembre à 20:10**, le rejeu avant requête donne **1 896,01 $** d’excédent pour une vente 3/10 de 0,12 lot. Le journal pose d’abord la vente à **3 631,78** ; en la comptant, l’excédent estimé pour une deuxième vente devient **−283,06 $**. L’autre prix retiré, **3 632,78**, ne revient qu’à **20:15** (agent 3001, lignes 2874–2879, 2886, 2899–2900). Cela explique la faisabilité d’un seul ordre à 20:10 dans le modèle de marge ; ce n’est pas la preuve qu’une deuxième demande a été émise ni que l’ordre général de priorité est connu. Il reste, en novembre, des silences avec un budget positif et sans touche du prix.

## Le gain ne se transfère pas au portefeuille autonome

Seuls les retraits **simulés** déclenchent une éventuelle repose dans les deux derniers bras. Le niveau est mémorisé par magic simulé/sens, invalidé à la touche ou après 15 minutes, proposé sur une M5 et soumis aux mêmes contrôles de carnet et de marge. Le bras complémentaire propose ce prix seulement si le générateur ne propose rien pour ce magic/sens ; le bras prioritaire choisit le prix mémorisé. Les deux autres interventions testent un verrou jusqu’au jour suivant après un fill au même niveau, ou une revue sur changement de prix/jour/libération, prise à la demande ou à l’admission. Aucun ticket natif ne déclenche un événement des bras autonomes.

| Bras | Poses exactes / simulées nov. | Fills exacts / simulés nov. | Poses exactes / simulées déc. | Fills exacts / simulés déc. |
|---|---:|---:|---:|---:|
| Témoin | 112/817 | 77/156 | 20/125 | 19/39 |
| Verrou par prix après fill, jusqu’au jour suivant | 115/818 | 81/156 | 17/120 | 19/39 |
| Revue sur demande | 108/794 | 77/156 | 17/123 | 19/39 |
| Revue sur admission | 112/817 | 77/156 | 20/125 | 19/39 |
| Mémoire de retrait, complément | 113/874 | 77/157 | 20/125 | 19/39 |
| Mémoire de retrait, priorité | 111/879 | 77/157 | 20/125 | 18/39 |

**Aucune promotion.** Le témoin complémentaire gagne une seule pose en novembre et fait passer ses poses en trop de **705 à 761**. Le portefeuille de départ ne retrouve que **51/131 retraits de marge** à la seconde en novembre, toutes familles confondues : alimenter une mémoire avec ses propres retraits peut reproduire de mauvais niveaux. Le verrou après fill fait gagner des exécutions en novembre mais perd trois poses exactes en décembre. Le premier signal 3/10, les recalages et l’ordre de concurrence restent les priorités, pas une généralisation du réarmement conditionnel.

Vérification : `sweep_assembly --verify` repasse sans modification ; le témoin instrumenté conserve les mêmes compteurs que le lot 1. Extraction à partir des blocs de `margin_sweep_clock.journal` et `passage_source.read_period`, cache M1 épinglé. Sondes autonomes temporaires, pas de changement du moteur.
