# Modèle par symbole — Markets / Edit list

## Comportement demandé

- Ajouter une colonne **Model** dans la liste des symboles. `Default (Jev 1.14)`
  affiche le modèle actuellement choisi en haut de l’écran, pas un modèle codé
  en dur. Un symbole sans surcharge suit les prochains changements du modèle
  global. Les modèles Jev pris en charge peuvent aussi être fixés par symbole.
- `Scraper Gold` est une option uniquement pour `GOLD.pro` sur MT5 démo.
  Elle utilise son propre moteur local sur M15, indépendamment de l’horizon
  de Jev. Le choix du modèle global, la watchlist, les autres symboles et
  le Backtest restent inchangés quand seule une surcharge est modifiée.
- Le même bouton **Auto-trade** garde son état et son rôle : OFF interdit les
  nouveaux ordres ; ON les permet seulement si le moteur concerné est prêt
  et les protections du compte les autorisent. Aucun deuxième interrupteur.

## Approche retenue

Le parcours Jev actuel (`ctb/engine.py`) traite des bougies closes, envoie des
questions au modèle et décide d’une entrée au marché. Faire passer Scraper Gold
par ce parcours changerait ses règles. Lancer l’EX5 depuis le sélecteur
introduirait un second contrôleur de trading hors des garde-fous de Calibrain.
Le sélecteur dirige donc vers **le modèle Python local**, avec un parcours
distinct pour les cotations, ordres en attente, exécutions, stops et sorties.
Il n’appelle ni Jev, ni OpenRouter, ni leur calibration pour ce symbole.

Aujourd’hui, Scraper Gold ne sait que rejouer un historique M1 hors ligne
et certaines fenêtres divergent du natif. Le test du 7 au 11 décembre 2026
change même de signe entre M1 et ticks historiques. Il faut donc valider le
parcours tick par tick et le rapprochement des ordres et positions avant
toute exécution démo. Le modèle affiche un état explicite s’il est indisponible
ou en observation ; aucun ordre Gold et aucun repli sur Jev dans cet état.

## Contrats de sécurité et de non-régression

- Valider et sauvegarder le modèle par symbole côté serveur. Un changement
  de modèle seul se fait sans redémarrage ni modification de l’Auto-trade ;
  ne pas emprunter la route de modification de la watchlist qui redémarre le
  service. Bloquer les bascules avec une décision en cours, un ordre en attente
  ou une position gérée sur le symbole. Ne pas transférer la gestion d’un ordre
  d’un moteur à l’autre.
- Router les analyses manuelles et automatiques vers le même modèle effectif,
  sans ordre pour une analyse manuelle. Journaliser le modèle réellement utilisé.
  Les appels, budgets, calibrations et attributions Jev restent cohérents ;
  Scraper Gold ne consomme aucun quota de requêtes Jev.
- Vérifier le compte démo et l’identité des ordres, rester bloqué en cas
  d’incertitude sur cotations, synchronisation ou propriété et respecter les
  protections communes. Tester d’abord sans nouveaux ordres : flux, redémarrage,
  absence de doublons, prise en compte des refus et rapprochement MT5. Aucun
  déploiement sur compte réel, aucun lancement d’EX5 depuis l’interface.
- Vérifier que l’absence de surcharge conserve le comportement actuel,
  que la sélection persiste, qu’elle ne s’applique pas aux autres symboles
  et que l’Auto-trade garde les mêmes états avant et après sauvegarde.
