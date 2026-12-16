# Analyse SMC M15 automatique et alertes dans Markets

## Résultat attendu

Surveiller toute la liste MT5, y compris les symboles non sélectionnés et sans navigateur ouvert. Chaque nouvelle bougie M15 clôturée et reçue en direct déclenche une analyse locale quand la cotation est fraîche. Sans nouvelle clôture exploitable (marché fermé, flux coupé, cotation périmée, historique insuffisant), ne pas fabriquer de signal. `New analysis` reste disponible.

Une ligne de **Markets** signale un nouveau plan confirmé seulement si ce plan possède une entrée, un stop et au moins un objectif valides dans le bon sens. Achat : voyant vert et libellé `BUY`. Vente : voyant rouge et libellé `SELL`. Le symbole pulse environ 45 secondes à partir de la création du plan, puis reste coloré tant que le plan est actif et que la cotation est fraîche. Le même plan ne relance pas le clignotement à chaque bougie. Le voyant ne clignote pas si l’utilisateur a activé la réduction des animations. Biais seul, niveaux prévisionnels, plan terminé, annulé, retiré ou cotation périmée : pas d’alerte.

## Approches

- **Retenue :** traiter les clôtures M15 dès que la cotation et le contexte H1/H4 ont été rafraîchis, sans attendre la lecture de toutes les autres unités. Exposer une synthèse par ligne dans `/api/monitor`. La cadence suit le marché et ne dépend pas du navigateur.
- **Non retenue :** minuteur navigateur ou minuteur indépendant côté serveur. Le premier s’arrête si le Monitor est fermé ; les deux risquent de retraiter la même bougie ou de lancer une analyse hors séance.

## Compatibilité et limites

Le service stocke aujourd’hui une seule analyse par symbole : ne pas écraser un plan H1/H4 actif. Un ancien résultat manuel sans plan actif peut être remplacé par le prochain passage automatique M15. Un calcul automatique sans nouveau plan utilise les commentaires locaux ; DeepSeek ne rédige que les nouveaux plans issus du scan, avec au plus deux appels simultanés. Les analyses lancées à la main gardent leur fonctionnement. Rien ne crée ni ne modifie un ordre MT5 et le scan est indépendant de l’Auto-trade.
