# Jev Backtest — simulation sans filtre calendrier

L’utilisateur a choisi le mode de simulation sans filtre calendrier, plutôt que de réactiver l’archive locale ou de dépendre d’une autre source historique. Les bougies et les cotations MT5 restent la base de la simulation.

## Approches

- **Mode explicite par aperçu, puis figé par run (retenu).** L’option enlève seulement le veto du calendrier pour ce nouveau backtest. L’aperçu et le run annoncent la dérogation ; le mode strict reste le défaut.
- **Désactivation globale ou automatique lorsqu’il manque des données (écartée).** Elle ferait passer des runs pour des reproductions de la stratégie complète et changerait le sens des requêtes existantes.
- **Nouvelle source historique (écartée pour ce lot).** Elle ne répond pas au choix de travailler sans calendrier.

## Contrat

`Calendar: Strict / No calendar filter (simulation only)` dans la barre du Backtest. Changer de mode invalide l’aperçu. En mode désactivé, l’archive n’est ni lue ni requise ; l’aperçu affiche `Calendar filter disabled — simulation only` et ne présente ni chiffres de couverture du calendrier ni avertissement de veto calendrier. Les lacunes de prix restent visibles séparément.

Le choix est accepté uniquement lors de la création d’un aperçu (`calendar_mode: "strict" | "disabled"`). L’absence du champ signifie `strict`, y compris dans les anciens manifestes. Le lancement, la reprise et l’affichage lisent le choix figé, sans pouvoir le remplacer. Les trois scénarios simulés partagent le même mode. Le mode désactivé ne fournit pas de calendrier inventé à Jev et n’est pas assimilé à un calendrier vérifié clair.

Ni le calendrier ou la politique live, ni les anciens runs, ni les garde-fous de budget, coûts, cotations, stratégie et validation ne changent. Les résultats sans calendrier ne représentent pas la stratégie live complète et aucune entrée n’est garantie. Vérifier avec des fixtures de modèle et un aperçu gratuit uniquement.
