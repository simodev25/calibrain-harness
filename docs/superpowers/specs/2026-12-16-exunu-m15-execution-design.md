# Exécution EXUNU sur les confirmations SMC M15

Le [placement anticipé du LIMIT](2026-12-17-exunu-early-limit-design.md) remplace le moment d'envoi décrit ici, sans modifier les protections ni les plafonds de risque.

## Comportement

EXUNU transmet au plus un ordre pour chaque nouveau plan M15 automatique et confirmé. Pas d'ordre pour une projection, une analyse manuelle, un plan conservé, un historique rattrapé ni un plan confirmé pendant qu'Auto-trade était OFF. L'analyse et le voyant restent actifs quand Auto-trade est OFF. DeepSeek n'intervient ni dans la décision d'envoyer ni dans les prix ou la taille.

Compte démo MT5 couvert par Calibrain uniquement : même identité de compte à la confirmation et à l'envoi, compte couvert par les contrôles du pont. Un `BUY LIMIT` attend l'entrée sous l'ask ; un `SELL LIMIT` attend l'entrée au-dessus du bid. Le stop et TP1 sont des protections natives jointes à l'ordre. Si l'entrée est déjà atteinte, les prix sont périmés, les niveaux invalides ou le courtier ne permet pas l'ordre, ne pas convertir en ordre au marché. Le commentaire natif est `cb:EXUNU SMC:<16 hex>` : le préfixe `cb:` conserve la convention Calibrain, et l'identifiant distingue les plans.

## Paramètres et protections

Lire les **Settings de Calibrain** à l'envoi : risque par trade, risque cumulé, limite de perte journalière, marge, spread, nombre maximal de positions et d'expositions du même côté, ainsi que l'autorisation de vendre. Appliquer le calendrier et les autres blocages de l'exécuteur. Aucun lot fixe, aucun mode exploration ni contournement des limites si le lot minimum dépasse le budget. Valoriser le risque en devise du compte au prix exact de l'ordre, arrondi à la grille du courtier, et inclure les ordres en attente dans l'exposition. Si l'exposition d'une autre stratégie est inconnue, ne pas envoyer. Symétriquement, ne pas laisser les autres routes d'entrée ignorer une réservation EXUNU.

Vérifier Auto-trade à la confirmation et au dernier point d'autorisation avant la transmission. Un résultat MT5 incertain ne doit jamais provoquer un renvoi ; la réservation est durable et rapprochée par identifiant, symbole et compte. Un ordre terminé, rejeté ou expiré ne ranime pas le plan.

Pour choisir le volume, prendre le plus petit des deux budgets (risque par trade et risque total encore disponible), puis chercher le plus grand pas de lot dont la perte native au stop tient dans ce budget. Une extrapolation à partir du lot minimum peut dépasser le plafond à cause de l'arrondi du courtier. Recontrôler le volume choisi après `order_check` ; ne pas envoyer si le budget s'est réduit entre-temps. En cas de refus, journaliser le plafond contraignant, le risque et le budget disponible.

## Durée et arrêt proposés

Ordre valable jusqu'à la clôture M15 suivante (expiration native obligatoire). Si le plan est retiré ou invalidé, ou si Auto-trade passe OFF, annuler uniquement les ordres EXUNU encore en attente. Un ordre déjà transmis peut se déclencher avant la confirmation d'annulation ; le journal garde cet état visible. Un OFF normal ne ferme pas une position déjà ouverte : le SL/TP natif reste en place. Le bouton KILL conserve sa sémantique complète et ne doit pas oublier les expositions EXUNU.

## Approches

- **Retenue :** déclencher depuis l'événement de plan M15 confirmé et faire exécuter par une voie EXUNU distincte, sous les protections communes et avec un LIMIT natif. Cela distingue l'ordre des stratégies déjà actives sans ouvrir un deuxième chemin non contrôlé.
- **Non retenue :** réutiliser l'ordre STOP de Scraper Gold ou envoyer directement au marché. Le premier ne représente pas le prix de retracement du plan ; le second abandonne son prix d'entrée.

## Vérification et mise en service

Tester d'abord hors courtier : écritures MT5 simulées, contrôle des appels et des refus, reprise SQLite et non-régression des autres stratégies. Préparer une release distincte sans embarquer les modifications locales d'autres stratégies. Vérifier la démo, les capacités et le compte avant toute activation ; ne pas créer un faux signal sur le Monitor pour présenter un test comme un vrai ordre. Ne pas activer Auto-trade si le réglage était OFF.
