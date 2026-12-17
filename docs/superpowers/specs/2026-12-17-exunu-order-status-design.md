# Carte EXUNU : prix suivi et exécution MT5 séparés

La carte doit afficher « Entry level reached » quand seul le moteur SMC a vu le prix atteindre l'entrée. Une ligne MT5 distincte affiche « No MT5 order sent » avec le motif en cas de refus vérifié, « MT5 order submitted » pour un ordre accepté, ou « MT5 position open » uniquement si le journal a confirmé la position et son ticket. Sans preuve, afficher « No MT5 order recorded » ; un résultat incertain ne vaut ni refus ni exécution. Le résultat en pips reste celui du plan.

Réutiliser le journal plutôt que déduire l'exécution du badge ou de la dernière cotation. Associer l'exécution au compte et à la clôture qui a donné naissance au plan, pas à sa dernière mise à jour. Retrouver les plans automatiques déjà journalisés à partir de leur premier enregistrement ; ne pas réutiliser un ticket pour une nouvelle analyse manuelle. Rendre explicites les futurs motifs prix/spread au pont, sans réinterpréter rétroactivement les motifs génériques.

Le changement est informatif : aucun replay, aucun nouvel ordre de test, aucune modification du moteur, des seuils ou d'Auto-trade.
