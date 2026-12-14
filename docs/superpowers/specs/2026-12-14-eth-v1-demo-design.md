# ETH V1 — pilote MT5 démo

**Périmètre demandé : ordres démo, tous les signaux admissibles.** Objectif : faire fonctionner une
V1 stable sur ETHUSD et analyser, à partir du lundi 21 décembre 2026,
les signaux, les refus et les fills courtier. Ce n'est pas une validation
de rentabilité. Le témoin à 0,5 R et le protocole prospectif demeurent
simulés, dans des journaux séparés.

## Approche

Le pilote **ETH uniquement**, isolé de l'exécution Calibrain normale,
utilise les pivots Scraper et une confirmation bid/ask avant tout envoi.
Ne pas ajouter `scraper-eth` à la liste des modèles validés : le service
actuel lit une fenêtre arrêtée 10 secondes dans le passé et peut attendre
la clôture de la M1. Ses événements servent à la recherche, pas à
déclencher des ordres au prix actuel. Le pilote lit et vérifie des quotes
fraîches à l'instant de l'envoi. S'il ne sait pas les vérifier, il
journalise un refus, jamais un ordre de rattrapage.

## Règles du pilote

- **OANDA TMS ETHUSD, démo hedging uniquement**, identité verrouillée
  avant toute mutation. Scope indépendant des autres routes, aucun
  changement de Jev, Gold, des autres clones, d'Auto-trade global, ou
  d'un ticket préexistant. Respecter l'arrêt utilisateur des ordres.
- Pivots calculés sur bougies déjà closes ; seuls des ticks postérieurs
  à l'armement peuvent confirmer une entrée. Double confirmation bid/ask,
  spread ≤10 % de la distance au stop. Au plus près de la soumission,
  revérifier un signal confirmé depuis deux secondes au plus et une
  cotation âgée d'une seconde au plus, mesurés sur une horloge vérifiée,
  avec un spread, un prix, une equity et une exposition encore admissibles.
  Une quote fraîche ne réarme pas un vieux signal. Le délai et le spread
  réellement observés sont journalisés ; les 500 ms historiques ne sont
  pas une promesse de latence. La V1 ne place pas de stop d'entrée
  qui contournerait la double confirmation.
- **Pas de quota quotidien, de micro-lot forcé ni de plafond supplémentaire
  à 0,10 %.** Évaluer tous les signaux admissibles à partir du volume normal
  du modèle (`instrument.volume_for`) sans utiliser 100 % du solde ni
  augmenter le volume pour consommer la marge. Appliquer les limites de
  volume et de marge du courtier et le budget de risque déjà configuré dans
  Calibrain ; si le volume normal ne passe pas, journaliser le refus.
  Ne pas autoriser le cumul sur le même symbole si la voie d'ordre le
  refuse déjà ; un signal non exécuté reste visible dans le témoin.
  Un gap réel peut dépasser le risque calculé.
- Ordre au marché **avec SL natif et TP de secours à +10R inclus à la
  soumission**, pour rester compatible avec les contrôles de protection
  du portefeuille ; ne pas relâcher ces contrôles. Sortie à 15 minutes
  depuis le fill ou sur protection native. Le TP de secours est une
  différence du pilote courtier par rapport au témoin figé ; journaliser
  les cas où il joue. Aucun stop virtuel seul.
  L'exécuteur doit distinguer soumission, fill réel, refus et statut
  incertain. Un fill sans SL entraîne mise en pause et tentative de
  protection/sortie du seul ticket confirmé du pilote, jamais une
  intervention globale. Une coupure peut retarder la sortie horaire :
  le SL natif doit rester au courtier.
- Journal durable par compte, symbole, référence et ticket avant chaque
  envoi. Aucun renvoi sur réponse inconnue ; rapprochement avant toute
  reprise. Ne pas rejouer les confirmations ou les entrées ratées au
  démarrage ou après une coupure. Si une position ou un ordre ETH externe apparaît, suspendre
  les nouvelles entrées sans le modifier. Afficher l'arrêt sur trou de
  données, réponse perdue, protection manquante ou problème de marge.
- Démarrage après contrôles et aucune entrée après **20 décembre à
  23:59 UTC**. À échéance, arrêt des nouvelles entrées ; terminer ou
  signaler uniquement le reliquat du pilote. Ne pas remplacer un manque
  de signaux par des entrées forcées pour obtenir un chiffre.

## Vérification avant activation et bilan

Vérifier sur fixtures puis flux lu en mode sans écriture : signaux,
marché non démo refusé, quote périmée ou spread trop large refusés,
plafond de risque, stop non attaché, réponse incertaine, coupure,
reprise et fin de fenêtre. La voie d'ordre doit rester inerte tant que
ces garanties ne sont pas prouvées. Après activation, vérifier que les
autres routes et ordres n'ont pas changé. Reporter la semaine suivante
les ordres, refus, ticks de confirmation, décalages de fill, pertes au
stop, P&L effectivement comptabilisé, et écarts au témoin. Une poignée
de trades permet d'auditer l'exécution, pas d'inférer un avantage rentable.
