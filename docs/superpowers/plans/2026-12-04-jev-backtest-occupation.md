# Correctif de l’occupation en replay

**Décision approuvée :** une sortie devenue indéterminée ne doit plus bloquer les entrées pour tout le run. Garder son prix et son résultat inconnus. Préserver le verrou jusqu’au premier open M1 exploitable (prix et spread) à partir de l’échéance, comme pour le time-stop normal. Sans donnée de reprise, ne pas libérer le verrou.

L’échéance part de l’entrée observée ou, si l’entrée elle-même est indéterminée, de sa dernière heure d’exécution possible. La reprise du verrou n’est pas une sortie comptabilisée. Le replay affiche l’événement indéterminé à cet instant et ne dessine pas de sortie. Les trois scénarios et les reprises de runs suivent la règle figée ; les manifestes antérieurs gardent leur fonctionnement initial. Ne pas supprimer le verrou, le lever avant l’échéance ou inventer un P&L.

- [x] Reproduire sur des fixtures le cas d’un trou M1 puis d’un spread manquant avant la reprise ; vérifier les signaux pendant et après le verrou ainsi que la reprise de run. Vérifier la notification du replay sans sortie fictive.
- [x] Versionner la règle pour les nouveaux aperçus ; calculer et persister l’instant de libération uniquement pour les issues indéterminées.
- [x] Vérifier la suite et les données du run JP225 en lecture seule, sans nouvel appel Jev : 745 tests Python, reprise du verrou à 23:01 UTC le 29 novembre, 47 décisions occupées contre 100 initialement.
- [x] Déployer sur `8800` : 7 runs inchangés, 6 positions préservées, Auto-trade inchangé (OFF), nouvel aperçu JP225 H1 à 112 instants, règle v2, aucun nouvel appel Jev.
