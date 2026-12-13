# Gold Beaver : choisir un pivot, y revenir, retirer un ticket

**Ce sont trois décisions différentes.** Étude comportementale en lecture seule du Mode 38 sur GOLD.pro M15 : 3–30 novembre et 1er–4 décembre 2026 ; octobre sert à la chauffe. Les autres passages archivés sont utilisés uniquement pour ces mêmes dates (et leurs marqueurs d'identité). Un « pivot » ici est un sommet/creux confirmé H1/H4 ; les résultats de réessai ne portent ni sur les stops 3/10, ni sur les ordres au marché. Le bénéfice n'entre dans aucun critère de sélection.

## Une paire qui départage les explications

Le 3 novembre, signature achat `2,00/15`, pivot H4 à **3 970,27**, niveau **3 968,28** :

| Heure courtier | Ce qui est comparable | Décision du run mensuel |
|---|---|---|
| 14:31:40 | Même niveau | Pose du ticket #14 ; exécuté à 14:32:20, clôturé à 14:32:40 |
| **14:33:59** | Retour de l'extérieur de la bande, écart **5,99 USD**, marge restante après réservation hypothétique **396,99 USD**, aucune position ni pending de cette signature | **Aucune demande achat journalisée dans cet épisode** (jusqu'à 14:34:20) |
| **14:39:40** | Même pivot, signature, prix et écart **5,99 USD** ; même marge restante **396,99 USD**, même disponibilité de la signature | Pose de **#23** ; à 14:45:15 le journal attribue son retrait à la marge |

Les deux passages sont dans des bougies M5 différentes : 14:33:59 est dans la M5 de la première admission, 14:39:40 ne l'est plus. Dans un autre run ayant démarré avec une autre histoire du compte, à **14:33:59 exactement**, il existe bien une demande d'achat tarifée à **3 968,28**, même bracket, explicitement refusée pour limite de volume. Le prix et la seule marge disponible au début du tick n'identifient donc pas la décision du run mensuel. Cette comparaison ne prouve pas quelle variable interne a changé entre les runs. Trois couples stricts de ce type (silence propre antérieur, puis pose dès le retour ; pas nécessairement même écart) en novembre, zéro en décembre, sans fabriquer de témoins.

## Quand le pivot a déjà été révélé : isoler le réessai

Un refus de volume donne le niveau, la signature et le sens **avant les événements suivants**, sans créer l'ordre. Dans le run long en mode OHLC M1, après ce refus, tester les 15 minutes suivantes au maximum, jusqu'à la touche, à une pose acceptée, à une lacune ou à la fin de période. Fenêtres disjointes par clé ; la demande d'amorçage ne rapporte aucun point. Même clé à la même seconde = une occasion, pas un nombre de messages. Les cotations imprimées des poses de ce run concordent avec les données du run mensuel (77/77 couples bid/ask en novembre, 23/23 en décembre). Ce contrôle ne garantit pas l'identité de toutes les autres variables.

| Après un refus de volume | Novembre : re-tentatives retrouvées / proposées | Début décembre : retrouvées / proposées |
|---|---:|---:|
| Chaque tick dans la bande ≤6,75 USD | 226 / 1 302 | 89 / 425 |
| Seulement quand le cours revient dans la bande | 190 / 190 | 77 / 77 |
| Retour **ou** ouverture M15 en bande, pour toutes les branches | 215 / 215 | 85 / 85 |
| Retour **ou** ouverture M5 en bande, pour toutes | 226 / 264 | 89 / 102 |
| **Retour ou ouverture de la bougie propre à la branche**, avec distinction des jumeaux | **226 / 226** | **89 / 89** |

Formulation compatible : il faut que l'ordre soit encore *devant* le côté exécutable et à au plus environ **6,75 USD** de celui-ci. Re-tenter à la réentrée dans la bande ; si le prix reste dedans, re-tenter aussi à l'ouverture de la barre de revue. Les achats `2,00/15` et la variante haute des ventes `1,80/16` se comportent en **M5** ; les six autres signatures et la variante basse de cette vente en **M15**. Les niveaux jumeaux sont distingués seulement avec l'information déjà divulguée à l'amorçage ou avant (prix supérieur de 1 à 3 centimes) ; pas de magic déduit d'un message d'échec. Ne pas distinguer les jumeaux ajoute cinq fausses propositions en novembre et aucune en décembre : décembre ne distingue donc pas les deux interprétations sur ce détail. Le montant 6,75 n'est pas démontré comme l'unique frontière au centime.

Les **226 et 89** sont toutes les re-tentatives **tarifées** dans ces fenêtres, réparties sur respectivement 39 et 16 clés prix/signature avec au moins une cible, 13 et 3 jours. Ce ne sont ni 315 premiers signaux ni 315 observations statistiquement indépendantes. Règle élaborée sur novembre, appliquée telle quelle en décembre ; décembre avait déjà été exposé lors des diagnostics antérieurs.

## Après une admission réussie, la situation change

Sur les 28 poses du run mensuel qui répètent une clé exacte, **aucune dans la même M5** que sa pose précédente, mais **8 en moins de 300 secondes**. Exemple : #47 posé à 01:19:40 le 5 novembre, annulé à 01:19:45 ; #50 reposé au même niveau à 01:20:00. Cela réfute un délai universel de cinq minutes, pas une mémoire de barre. Trois répétitions suivent même l'exécution **et la clôture** d'une précédente position du même niveau.

Dans les épisodes amorcés par les retraits de marge de ces branches sur le petit compte, la règle de réessai prévoit **51** propositions pour **15** re-poses tarifées. Avec une interdiction jusqu'à la M5 suivante après un succès : **15 correspondances sur 32 propositions** ; avec 300 secondes glissantes : **7 sur 21**. Verrou jusqu'à la prochaine barre propre à la branche : **14 sur 19** (une re-pose manquée ; les cinq propositions surnuméraires coïncident toutes avec au moins un refus du même côté **sans prix ni signature**, donc non attribuable). Aucun épisode exploitable de ce type en décembre. Ce n'est pas une preuve d'un verrou interne unique.

## Quand le niveau n'est pas donné : ce qui reste à expliquer

Pour chaque clé (signature, sens, prix) conserver seulement sa **première** indication dans le segment et comparer au premier ordre accepté local, à la seconde. Avec les niveaux des pivots confirmés et les horloges, sans fournir de tentative native :

| | Niveaux distincts proposés | Niveaux distincts natifs | Communs au centime | Première pose à la bonne seconde |
|---|---:|---:|---:|---:|
| Novembre | 79 | 46 | 38 | **26** |
| Début décembre | 24 | 9 | 7 | **6** |

Comparer au premier *essai tarifé* du run long (acceptation ou refus de volume) donne **44/55** premières clés au bon instant en novembre, **15/19** en décembre ; nombre de propositions inchangé. Tous les runs ne se valent pas comme sondes : 67/74 poses locales de novembre ont une tentative explicite identique (seconde, prix, signature) dans le run long contre seulement 12/74 dans l'autre archive OHLC de janvier. La disponibilité d'un message dépend de l'état du compte et de la journalisation. Aucun de ces comparatifs n'apporte de motif au silence individuel.

Sur 1 217 entrées dans la bande en novembre, il y a 66 épisodes avec pose de la même signature à ±5 c, 139 autres avec `Skip` du même côté, 40 autres avec une demande du même côté, 972 sans demande visible du même côté. En décembre : 9, 101, 6, 189, soit 305 épisodes. Parmi les 248 épisodes silencieux de novembre à marge et signature libres et pivot intact au début, 228 concernent un pivot physique sans pose correspondante dans **les épisodes identifiés**. En excluant les secondes à changement d'état concomitant, il en reste 239 ; dans **7** cas un autre run dépose une demande tarifée identique, refusée pour volume. Une absence de log n'est donc pas une preuve que le niveau serait interdit dans toutes les circonstances.

Contre-exemples : exiger un niveau vierge de toute touche depuis sa confirmation exclut **4 des 71** poses locales de novembre correspondant au proxy à ±5 c ; une session 06:00–22:00 en exclut **13**. Écarter les pivots cassés **dans la bougie en cours** élimine des répétitions (1 217 → 594 propositions de franchissement avec les mêmes 55 poses exactes au premier tick de l'épisode), mais ne résout pas la première sélection : même résultat sur les premiers niveaux distincts. Restreindre aux pivots dominants sur cinq séances approximatives donne 13 premières poses exactes sur 24 propositions au lieu de 26 sur 79 ; éliminer tous les pivots de plus de sept jours donne 21 sur 64. Aucun filtre universel établi. Il manque la sélection du pivot réellement suivi par chaque module et ce qui réarme ce module après une exécution ou une annulation ; l'audit n'a pas modifié les conclusions sur les sorties ni la branche 3/10.

## Un autre mécanisme isolé : le retrait pour marge

En rejouant le **carnet natif antérieur** et la marge libre marquée à la dernière cotation synthétique, une règle distincte de l'admission rend compte de tous les `[Margin] pending ... removed` : sur les échéances de 15 s, si la réservation d'un côté dépasse **95 % de la marge libre**, retirer en priorité le ticket au **prix d'entrée demandé le plus élevé**, puis le plus grand numéro si égalité ; répéter jusqu'au retour sous le budget. Ce n'est pas « le plus lointain » dans les deux sens : chez les ventes c'est le plus proche. Contrôles sur tous les quarts de minute avec pending préexistant durant les dates actives natives :

| | Épisodes exactement prédits | Échéances sans retrait, correctement prédites | Tickets retirés dans le bon ordre |
|---|---:|---:|---:|
| Novembre | 103/103 | 114 094/114 094 | 131/131 |
| Début décembre | 7/7 | 22 414/22 414 | 17/17 |

Exemple : le 2 décembre à 14:44:45, trois ventes en attente, #27 à 3 571,99, #28 à 3 572,99, #29 à 3 571,99 ; **#28** est retiré en premier, puis **#29** à prix égal avec #27. Limites d'identification : le seuil empirique de novembre est encadré par **94,8367–95,0216 %** ; 95 % est compatible. Le prix seul et le notionnel maximal ont ici le même classement. Un contrôle permanent toutes les 15 s ou un contrôle au premier quart suivant un changement sont indistinguables dans ces données ; cotation strictement antérieure ou de la même seconde non départagée. Le mécanisme ne vise pas les autres motifs d'annulation et reçoit un état du portefeuille effectivement observé, pas celui d'un clone autonome.

## Sources et vérification

Protocoles : [passages appariés](PASSAGES_PROTOCOLE.md), [archives et contrôles](PASSAGES_CONTREFACTUEL.md), [re-tentatives](PASSAGES_REESSAI.md), [retour + revue](PASSAGES_DOUBLE_HORLOGE.md), [règle par branche](PASSAGES_HORLOGE_MODULE.md), [succès et mémoire](PASSAGES_MEMOIRE_POSE.md), [première pose](PASSAGES_PREMIERE_POSE.md). Le CSV de novembre a été remplacé par le terminal en cours de recherche. [Le lecteur scellé](passage_source.py) reprend le bloc original par ses bornes, les deals du HTML et les IDs de magic déjà archivés ; la totalité des prix/P&L par position est contrôlée. Les agrégats des épisodes sont identiques avant/après cette substitution. Aucune écriture MT5.

Depuis `calibrain-harness`, lancer avec `.venv/bin/python -B -m research.ea_analysis.beaver.<module> --verify` : `passages`, `passage_twins`, `pivot_retries`, `pivot_clock_test`, `pivot_leg_clock`, `placement_latch`, `pivot_first`, `margin_sweep_clock`, `margin_sweep_tape`. [Re-tentatives par branche](results_pivot_leg_clock.json) · [premières poses](results_pivot_first.json) · [cas de mémoire de barre](results_placement_latch_cases.json) · [séquences de retrait à la seconde](results_margin_sweep_tape.json).
