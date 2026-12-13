# UBS seul : distinguer prix admissible et moment de pose

Troisième scalper testé isolément (Mode 35 redirigé vers **UBS Scalp C Plus**), GOLD.pro M15, OHLC M1, lot fixe 0,01, 3–30 novembre 2026, heure serveur. Voir [décomposition des scalpers](DECOMPOSITION_SCALPERS.md). Audit en lecture seule, aucune écriture MT5. L’historique d’octobre chauffe les bougies, il n’est pas scoré.

## Référence : 138 poses sans retrait de marge journalisé

| Type d’événement | Tickets |
|---|---:|
| Pose sans annulation vers l’intérieur associée ni reprise à 16 h | **92** |
| Annulation immédiatement suivie d’un nouvel ordre plus proche, à la même seconde et du même sens | **43** |
| Reprise des prix retirés à 14:40 le 6 novembre | **3** |
| Total | **138** |

Les 92 ne sont pas toutes des premières poses d’un prix dans le mois. Parmi les 135 poses hors reprise à 16 h, **127** surviennent à une ouverture M5 et les **8** autres à `01:02:00`. Un recalage est associé dans l’ordre des lignes ; cette association n’identifie pas le magic de l’ancien ticket. Sur les 138 tickets, les **86 exécutés** ont un magic dans le CSV et les 52 annulés (y compris fin de test) n’en ont pas dans la source. Aucun refus ou retrait de marge journalisé dans ce passage.

## Ce qui départage les horaires des modules

Le **6 novembre**, 989 pose une vente à **4 031,10** à **16:45**, puis 988 pose la vente au **même prix** à **17:00** (tickets **#43/#45**, lignes **105396/105398**). À 16:45, l’extrême des 24 H1 closes, avec le décalage de 1 $, donne déjà ce prix, et l’ancre est à **20,47 $** du bid. Le niveau et le seuil ne suffisent donc pas à expliquer l’attente de 988. Cette comparaison ne prouve pas que 988 utilise la fenêtre de 24 H1 ni que lui seul décide de l’ordre.

- Sur **15 paires** où le CSV montre directement un ordre 989 suivi d’un 988 au même prix et dans le même sens dans les deux heures, **10** satisfont le contraste strict : 989 agit hors ouverture H1, 988 agit à l’ouverture H1 suivante, le prix est déjà éligible pour le témoin 24 H1 à la pose de 989, et aucun ordre non remplaçable ni position 988 n’a été identifié comme obstacle. L’absence d’obstacle sur les ordres annulés utilise les hypothèses d’occupation ci-dessous ; les deux magics de chaque paire sont lus dans le CSV.
- Pour vérifier la sensibilité au magic manquant, on teste les hypothèses suivantes séparément et ensemble : au plus un ordre en attente par magic et par sens ; un remplacement immédiat conserve le magic ; une grappe de trois au même sens à la même seconde partage une ancre (offset de 2 $ pour 987, de 1 $ pour 988/989). Le problème de contraintes a au moins une solution ; avec ces trois hypothèses, **43/52** tickets annulés n’ont qu’une attribution compatible, **6** en ont deux, **3** en ont trois. Ce sont des déductions conditionnelles, pas des labels natifs. En les ajoutant aux labels directs, le contraste strict concerne **14 paires**. Ces attributions ne sont jamais fournies au simulateur ni utilisées pour scorer ses propositions.

## Rejeu autonome : une revue horaire ne suffit pas

Reprendre `sweep_assembly` sans les autres générateurs et fixer le lot à 0,01. Garder les paramètres du témoin et la logique de gestion du prototype. **Une seule variation par bras : l’autorisation d’émettre une proposition pour 987/988**. 989 reste à l’ouverture M5 ; aucun prix ou autre événement du journal UBS n’est injecté. L’horloge de reprise et le départ à 01:02 ne sont pas ajoutés dans cette comparaison. Poses : seconde, sens, prix et signature avec multiplicité ; exécutions : seconde, sens, prix avec multiplicité, sans imposer le magic.

| Revue 987/988 | Demandes brutes | Poses exactes / produites (138 natives) | Exécutions exactes / produites (86 natives) |
|---|---:|---:|---:|
| À chaque ouverture M5 (témoin) | 24 940 | **43/598** | **68/122** |
| À l’ouverture H1 seulement | 9 660 | **49/576** | **70/110** |
| À l’ouverture H1, ou dès que le nouveau niveau est proposé par le générateur à la revue M5 | 9 954 | **43/598** | **68/122** |

Pas de retrait ni de refus pour marge dans les trois rejeux isolés. Le filtre H1 seul retire **28** poses surnuméraires (555 → 527, environ 5 %), loin du seuil de tri de 25 % pris comme repère dans le plan. Il est **réfuté comme règle stricte** : par exemple, les vrais 987 et 988 sont posés à **09:15 le 6 novembre** aux prix **4 037,81 et 4 036,81**, et à **03:25 le 12 novembre**. Le filtre H1 + première éligibilité retire environ 60 % des demandes brutes du témoin, **sans aucun effet sur les poses ni sur les exécutions** : l’état du carnet bloquait déjà ces demandes. Il ne faut pas mesurer le progrès sur le volume brut des propositions.

À part, raccourcir seulement la fenêtre de 989 à 11 H1 (24 H1 inchangées pour 987/988) donne **52/588 poses** et **68/131 exécutions** ; 22 M30 donne **50/669 poses** et **71/133 exécutions**. Aucune ne retire suffisamment de faux placements. **Ne rien intégrer** : novembre est un diagnostic sur les données déjà ouvertes, pas une validation sur un passage UBS indépendant.

## Pourquoi 987/988 peuvent agir entre deux ouvertures H1

**Témoin conditionnel, sans choisir la fenêtre de prix.** Pour chaque pose dont le magic est lisible dans le CSV, reconstruire l’ancre à partir du prix natif et de l’offset du module (2 $ pour 987, 1 $ pour 988). Mesurer la distance signée entre cette **même** ancre et le côté exécutable à la pose, puis exactement 5 minutes avant. Ce calcul compare les horaires : il ne donne pas le droit au clone de connaître l’ancre à l’avance.

- Sur les **52 poses** 987/988 avec magic directement connu, **30** sont à l’ouverture H1, **4** à `01:02`, et les **18 autres** (9 paires) passent toutes de **moins de 20 $ à au moins 20 $** entre les deux cotations. Le seuil compatible avec ces 9 paires est **19,96–20,05 $**. Ce n’est pas un seuil sur le prix du stop mais sur l’extrême utilisé pour le calcul.
- Exemple le **6 novembre à `09:15`** : la paire de ventes 987/988 `4 037,81` / `4 036,81` correspond à l’ancre `4 035,81`. L’écart bid–ancre est **18,45 $ à `09:10`**, puis **20,85 $ à `09:15`**, lignes **105360–105361**. Dans les 9 paires, aucun ticket 987/988 possible du même sens ne disparaît dans l’intervalle **strictement avant** la pose. À la seconde de la pose, **3 paires** remplacent chacune deux ordres, **6** n’ont pas d’annulation associée. Cela réfute l’idée que chaque pose hors heure attend d’abord une libération du carnet.
- Avec les attributions **conditionnelles** des tickets annulés, on retrouve **27 poses** hors H1 compatibles avec le franchissement et **2** hors H1 non expliquées par lui, en dehors du départ de `01:02` et de la reprise de 16 h. Ces deux dernières sont les ventes du **24 novembre à `16:10`**, `3 504,99` et `3 503,99`, avec une distance à l’ancre `3 502,99` déjà supérieure à **100 $** à la revue précédente. Un franchissement de 20 $ ne couvre donc pas tout le carnet selon ces attributions.
- **Contrôle Combo :** parmi les poses 987/988 à magic direct, hors H1, `01:02` et reprise de 16 h, **14/18 en novembre** et **3/5 début décembre** coïncident avec le passage de 20 $. Les **6 autres** ont chacune un retrait **explicitement pour marge** au même sens et prix dans les 15 minutes précédentes, compatible avec une repose et non la sélection d’une nouvelle ancre. La correspondance au prix n’est pas une attribution certaine de chaque ticket annulé.

**Le test négatif empêche d’en faire un déclencheur suffisant.** Avec l’ancre du témoin 24 H1 et sans prendre les prix natifs comme entrée, le passage de 20 $ hors H1 et hors créneaux spéciaux donne **274** propositions 987/988. **16** concordent avec des poses directement identifiées ; **170** sont écartées du diagnostic pour occupation possible ou événement concomitant ; **88** restent sans pose de ce sens et sans obstacle détecté sous les hypothèses d’occupation. Exemple : le 3 novembre à `08:25`, une ancre de vente `3 891,26` passe de **19,48 $ à 20,05 $** de distance ; aucun ordre correspondant n’est posé. Il manque donc encore la sélection d’une ancre revue, ou un autre état d’autorisation.

**Rejeu autonome**, même témoin UBS, fenêtres et lots inchangés : autoriser 987/988 à l’ouverture H1 **ou** sur le passage de 20 $ entre deux revues M5 ramène les poses de **43/598 à 43/590**, et ne change pas les **68/122 exécutions**. Pas de refus ni retrait de marge dans les deux bras. Cela enlève **8** placements surnuméraires seulement, bien en dessous du seuil du plan. **Rien n’est intégré.** On a identifié une condition observée sur les entrées hors heure connues, pas la décision complète.

## Premier passage de l’heure : une explication partielle, pas la règle de pose

**Hypothèse testée :** hors ouverture H1, autoriser la paire 987/988 seulement si aucune revue M5 antérieure de la même heure n’a déjà montré une distance ≥20 $ **à cette même ancre**. Garder la fenêtre de 24 H1 et le témoin d’entrée précédents. Ne pas déduire de cette condition que le robot a envoyé un ordre lors de la première revue.

| UBS, heure serveur | Distance avant → à la revue | Distance déjà ≥20 $ dans l’heure ? | Résultat natif |
|---|---|---|---|
| 3 nov. `08:25`, vente, ancre `3 891,26` | 19,48 → 20,05 $ | Oui, dès `08:00` (20,59 $) | Pas de pose ; anciennes ventes encore en attente à des prix plus bas |
| 3 nov. `15:15`, achat, ancre `3 971,27` | 19,03 → 21,92 $ | Non | Pas de pose ; aucun ordre d’achat 3/10 en attente ni position native ouverte |
| 6 nov. `09:15`, vente, ancre `4 035,81` | 18,45 → 20,85 $ | Non | Pose de 987/988, ainsi que 989 |

Le premier filtre explique le contraste `08:25` / `09:15`, mais **échoue** sur `15:15`, même sans ancien ordre d’achat à remplacer. À l’ancre native, **8 des 9 paires** hors H1 à magic direct sont compatibles avec le premier passage dans l’heure ; le **16 novembre à `02:15`**, la neuvième paire pose au niveau issu de `3 852,58`, malgré une distance de **36,75 $** à la même ancre à `02:00`. Le témoin 24 H1 ne trouve de toute façon pas cette ancre. Ce cas distingue une mémoire de la distance au seul prix d’une mémoire attachée au niveau effectivement suivi ; il ne prouve pas cette dernière.

**Contrôle du dernier H1 fermé.** L’achat silencieux à `15:15` utilise le sommet de la dernière H1 fermée (`3 971,27`). Exclure cette bougie change l’ancre à `3 970,27`, mais laisse **un franchissement** (18,03 → 20,92 $). Cette hypothèse change le prix prédit sans expliquer le silence. Elle est testée comme changement d’ancienneté d’une seule bougie, sans réajuster la fenêtre.

| Rejeu UBS, variation 987/988 seulement | Poses exactes / produites | Exécutions exactes / produites | Candidats hors H1 sans pose ni blocage détecté, avec carnet natif |
|---|---:|---:|---:|
| H1 ou franchissement à 20 $ | 43/590 | 68/122 | 88 |
| Même règle, premier passage de l’heure seulement | 43/590 | 70/122 | 44 |
| Même règle, ignorer le dernier H1 clos | 55/581 | 59/115 | 96 |

Les trois bras gardent **16** correspondances hors H1 à magic direct avant l’admission. Les diagnostics de silence utilisent les mêmes exclusions de concurrence et les mêmes bornes d’occupation que la section précédente. Le score autonome n’utilise pas le carnet natif et 989 reste inchangé. La mémoire du franchissement divise les silences de ce diagnostic par deux mais **n’enlève aucune pose surnuméraire dans le rejeu autonome** (547). Ignorer le dernier H1 gagne 12 poses exactes, perd 9 exécutions exactes et augmente les silences. **Aucune promotion.**

**Point d’arrêt.** Ne pas élargir le balayage des bougies ou du seuil. Les traces séparent maintenant le franchissement répété, le premier franchissement sans pose et le premier franchissement suivi d’une pose. Elles ne montrent pas quel extrême le robot a évalué au moment du silence. La cible suivante doit être un observable qui départage notamment le `15:15` du 3 novembre du `09:15` du 6 novembre, ou une trace indépendante de l’ancre choisie. Les sorties après fill, la reprise du vendredi et les réessais après retrait pour marge restent des étapes distinctes.

## Deux conditions couvrent les 16 poses et ramènent les silences de 88 à 20

Comparaison, sur les **mêmes 274** franchissements à 20 $ hors H1 et hors `01:02`/reprise, de plusieurs indicateurs observables au moment de la revue : répétition dans l’heure, bougie H1 la plus récente, marge au-delà de 20 $, spread, minute.

| Indicateur | 16 poses confirmées | 88 silences |
|---|---|---|
| Distance déjà ≥20 $ à une revue **antérieure de la même heure** | **0** | 44 |
| Extrême de 24 H1 **modifié** par la dernière bougie H1 close | **0** | 40 |
| Les deux conditions réunies (ni répétition, ni rafraîchissement) | **16** | **20** |

Aucune des 16 poses hors heure confirmées **parmi les candidats du témoin 24 H1** n’a de revue antérieure à ≥20 $ dans l’heure, ni un extrême rafraîchi par la dernière H1. Le filtre laisse **20 silences** dans cet échantillon. En revanche, le `3 novembre à 15:15` **n’en fait pas partie** : l’extrême 24 H1 a changé de `3 970,27` à `3 971,27` depuis la même minute de l’heure précédente. Le tri par spread ou par minute n’ajoute aucun seuil parfait dans le diagnostic testé.

**Bilan :** les deux conditions (première traversée de l’heure ; ancre non rafraîchie) conservent les 16 accords du témoin 24 H1 et retirent **68 des 88** candidats silencieux de ce diagnostic, sans en expliquer 20. Elles ne sont pas établies comme conditions nécessaires pour toutes les poses 987/988, notamment celles dont le prix ne vient pas du témoin 24 H1. Rien n’est intégré.

**Contrôle négatif — le prix ne suffit pas.** Le sondage de 27 fenêtres d’extrêmes fermées (M5 à H1 48) dans `beaver-ubs-unions.py` comparait les **16 poses confirmées et les 12 premiers silences** de la cohorte initiale de 88, pas les 20 silences restants. Parmi les fenêtres sondées, aucune n’est exclusive aux poses dans cette comparaison. C’est un résultat sur cet échantillon, pas une preuve qu’une autre fenêtre est impossible.

**Contrôle négatif — le témoin H1 pivot ne sépare pas les deux classes.** Dans le test des pivots H1 confirmés à 2, 3, 5, 8 ou 12 barres, les 16 vraies poses comprennent **8 accords avec le témoin à 2 barres** et **8 sans accord** ; sur les 20 silences, **4** correspondent à 2 barres, **2** à 3, **2** à 5, **4** à 8 et **8** à aucun des témoins. Parmi les silences ayant un pivot mesuré, son âge va de **860 à 4 315 minutes**, soit environ 14 à 72 **heures**, pas minutes. La règle exacte de sélection ne découle pas de ce test.

**Limite du diagnostic :** les filtres testés ne reproduisent pas le déclencheur. Cela ne prouve pas qu’aucune autre règle observable n’existe, ni qu’un état interne particulier est nécessaire.

**Rectificatif — trois ordres déjà en attente n’est pas une condition.** Le premier compteur avait inclus les ordres posés pendant la seconde qu’il cherchait à expliquer. Juste **avant** la seconde des 8 paires à magic direct correspondant au témoin 24 H1, on trouve **0 ordre** du même sens dans **4 paires**, **1** dans **1 paire** et **3** dans **3 paires** ; aucune position du même sens n’est ouverte. L’indice précédent `16/16 avec 3 ordres` n’est donc pas utilisable. Aucun changement n’avait été intégré au modèle.

## Contrôle sur une bande de ticks plus fine (repli, pas ticks réels)

Test utilisateur UBS Scalp C Plus (Mode 35), `GOLD.pro` M15, **2–10 novembre 2026**, réglage **« Every tick based on real ticks »**, lot fixe 0,01. Le journal **n’obtient pas les ticks réels** : il écrit `Ticks GOLD.pro : 2026.11.02 00:00 - 2026.11.10 00:00 no real ticks, every tick generation used`. Le testeur a donc **généré** une bande de ticks, plus fine que le témoin OHLC M1 à quatre nœuds, mais **toujours synthétique**. Les fichiers `.tkc` de novembre existent pourtant côté terminal ; seule la base propre du testeur ne les contient pas. Ne pas présenter ce run comme des cotations réelles horodatées.

| Comparaison des poses sur 2–10 novembre | Résultat |
|---|---|
| Poses identiques aux deux tapes (seconde, sens, prix), sur les 33 du témoin OHLC | **24** |
| Différences | la revue `01:02` tombe le **2 nov.** ici et le **3 nov.** dans l’OHLC ; la repose de `14:40` se fait à **16:00:01** ici, **16:00:20** en OHLC ; le reste est à la seconde |

**Bande plus fine, mêmes décisions de pose.** Les cas hors heure ronde étudiés ci-dessus **reproduisent** : le **6 novembre à 09:15**, la paire de ventes `4 037,81` / `4 036,81` est posée ; le **3 novembre, aucune pose à 15:15**, seulement à `15:30` (`3 970,27`). Le contraste `09:15` / `15:15` n’est donc **pas un artefact** des quatre nœuds OHLC. Les secondes d’exécution, elles, diffèrent (ex. remplissage à `14:37:32`, `14:46:03`, `20:38:42`), parce que la bande de ticks est plus dense. Le run ajoute deux cas hors heure sur le **2 novembre** (`09:10` et `20:25`), tous deux à une ouverture M5, cohérents avec la revue M5 déjà décrite.

**Ce que ce run ne fait pas.** Il ne fournit pas les ticks réels, ne teste pas le réessai du 9 octobre (hors fenêtre) et ne sépare pas les 20 silences restants : le même silence à `15:15` persiste sur une bande plus fine, ce qui renforce l’idée d’un état interne plutôt que d’un défaut de résolution. Source : agent 3000 `20261207.log`, lignes **126209–126485**, SHA-256 `d12c1f044e8c8d8d20024db9c185deec8901d32df21decd183696d5992bec392` ; CSV dans `data/mode35_everytick_2026_11/`.

Sources : bloc de l’agent 3000 `20261207.log` **105179–106267**, SHA-256 `dbaf3bae0eccb2bed43e838d6b578bf15e4dd3b0f90c8e67dbbacfdf5916d255` ; CSV figé dans `data/mode35_2026_11/`, empreinte dans [la décomposition](DECOMPOSITION_SCALPERS.md). Sondes locales temporaires ; le témoin original n’a pas été modifié.
