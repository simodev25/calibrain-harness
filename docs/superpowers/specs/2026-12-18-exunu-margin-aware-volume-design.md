# EXUNU : adapter le volume à la marge disponible

Sur un nouveau signal admissible, EXUNU retient le plus grand pas de lot MT5 autorisé qui respecte à la fois le risque au stop et les limites de marge de Calibrain. Le plafond de marge n'est pas relevé ni désactivé.

## Approches

- **Dimensionner avec les deux contraintes dès le départ** : réutiliser la recherche par pas de lot et les calculs MT5 pour le risque et la marge. Un seul volume est soumis au contrôle natif. C'est l'approche retenue.
- **Choisir par le risque, puis retenter après chaque refus de marge** : ajoute des appels et risque d'assimiler un changement de compte, de prix ou d'exposition à un simple problème de taille. Non retenu.
- **Augmenter le plafond partagé** : modifierait la politique de risque au-delà d'EXUNU. Non retenu.

La marge disponible pour le nouvel ordre est le plus petit des deux budgets actuels : 90 % de la marge libre, ou le plafond de marge Calibrain en pourcentage de l'equity moins la marge utilisée. Dans les deux cas, on soustrait la marge estimée des ordres en attente. Le risque au stop reste limité par les plafonds par trade et pour le portefeuille. Les montants sont calculés par MT5 à l'entrée prévue.

Si le lot minimum dépasse le budget ou que MT5 ne peut pas calculer la marge, aucun ordre n'est envoyé. Après `order_check`, recalculer les budgets sur l'exposition courante, utiliser la dernière lecture du compte avant l'envoi et vérifier **le même volume** ; en cas de dépassement, ne pas envoyer ni lancer une deuxième tentative. Les règles démo, Auto-trade, LIMIT, SL/TP1, expiration et non-rejeu sont inchangées. Aucun rattrapage de l'ancien signal GBPCHF.pro.
