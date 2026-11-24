# MT5 MCP — remplacement de Bybit

## Accord et objectif

L'utilisateur a validé le remplacement complet des données et de l'exécution Bybit
par MT5 via MCP, en conservant OpenRouter/Jev, sur `feat/mt5-mcp`, en démo uniquement
et avec trading désactivé au démarrage. Exécution inline comme pour OpenRouter.
Le présent document explicite cette direction approuvée ; aucune opération de
trading ni activation d'auto-trade n'est autorisée pour les tests.

## Approche

- Un client MCP autonome dans le backend : l'application ne dépend pas de la
  conversation OpenCode. Transport stdio, SDK officiel MCP 1.x compatible avec
  le runtime Windows/Wine existant (version installée : 1.30.0).
- Un pont MT5 dédié livré dans ce dépôt utilise la session déjà ouverte, sans
  login ni changement de compte. Le lanceur réutilise Wine/Python Windows
  existants sans modifier les scripts de l'utilisateur dans le dossier parent.
- L'accès SDK natif direct depuis le backend macOS ne convient pas à cette
  installation. Conserver Bybit comme source de prix contredirait le périmètre.

## Contrats et sécurité

- Démo vérifiée côté pont ET côté exécuteur ; compte réel/contest/indéterminé :
  aucune écriture. Identité serveur/login verrouillée à la connexion ; un changement
  de compte provoque un arrêt sûr, pas une reconnexion automatique transparente.
- Lecture seule par défaut. Les écritures nécessitent à la fois
  `CTB_MT5_ALLOW_TRADING=1` au lancement et AUTO-TRADE activé explicitement dans
  l'interface. Tout redémarrage remet AUTO-TRADE à off.
- Première version : exécution automatique sur compte hedging démo uniquement.
  Les comptes netting restent observables mais ne sont pas négociables : le
  mélange de positions manuelles et automatiques y empêcherait leur isolation.
- SL et TP natifs inclus dans la requête initiale `order_send`, contrôlée par
  `order_check` ; aucun ordre nu suivi d'une modification.
- Volumes en lots, calcul du risque en devise du compte par `order_calc_profit`,
  arrondi inférieur au pas du symbole, limites min/max, marge disponible,
  spread, fraîcheur du tick, distances de stop et contraintes de trading du broker.
- Limites de positions, risque cumulé, même direction, perte quotidienne et
  kill switch conservés. Ne jamais fermer ni modifier des positions manuelles.
  Magic/comment réservés et identifiant de requête persistant pour réconciliation.
- Aucun retry automatique d'une écriture après timeout ; état ambigu bloquant
  les nouvelles entrées jusqu'à réconciliation. Fermetures par ticket détenu
  par ce bot uniquement. KILL ne ferme que ces positions.
- Si le pont est indisponible, afficher l'erreur et bloquer les entrées ; jamais
  de secours Bybit ou de fausses données.

## Données et évaluation

- Watchlist par défaut issue du `desk.json` parent quand il existe, sinon
  EURUSD/GBPUSD/USDJPY ; sélection exclusivement parmi les noms exacts du broker.
  `CTB_MT5_SYMBOLS` est la configuration dédiée ; anciennes sélections USDT ignorées.
- Bougies et quotes issues du même compte/broker MT5 ; toutes les échéances
  interrogées et labellisées avec cette source. Pas de données futures introduites
  dans les bougies clôturées ; aucun callback de décision pendant le warmup.
- Le volume de ticks est étiqueté comme tel, pas comme un volume USD.
  Carnet central, taker flow, liquidations, funding et open interest sont
  indisponibles sauf source effectivement exposée ; ni simulation ni zéros fictifs.
- Les périodes de fermeture de marché sont des lacunes explicites. Une fenêtre
  sans assez de bougies reste non labellisable, jamais comptée comme succès.
- Les décisions, positions et runs portent la source et l'identité du compte ;
  calibrations/validations MT5 n'héritent pas des données Bybit ni d'un autre compte.
- Historique Bybit préservé en lecture, sans appeler Bybit pour le compléter.
  Les positions historiques d'un autre broker ne sont jamais réconciliées comme MT5.
- Coûts estimés explicites : spread observé et commissions/slippage configurés ;
  P&L réel, commissions et swaps proviennent des deals MT5 en devise du compte.

## Interface et configuration

- MT5 Demo remplace les sélecteurs/clefs Bybit. État MCP, compte démo/lecture seule,
  devise, permissions et erreurs visibles ; aucune saisie de login/mot de passe MT5.
- Carnet/flow/liquidations crypto remplacés par une indication d'indisponibilité.
  Symboles et montants sans présupposés USDT ; lots et devise du compte affichés.
- OpenRouter/Jev et son isolation de versions restent inchangés.
- Dépendance externe MT5/Wine documentée : le paquet Electron n'embarque ni ne
  télécharge MT5 ; les tests du packaging ne prétendent pas certifier le terminal.

## Vérification

Tests fake SDK de tous les gardes et de l'ordre atomiquement protégé ; tests
client MCP sur serveur stdio factice ; tests feed/évaluation sans réseau ;
tests risque/exécuteur/réconciliation ; API et UI ; suite Python/TypeScript/build.
Vérification MT5 réelle uniquement en lecture, si le terminal est disponible.
Une revue indépendante finale examine les limites de sécurité et les erreurs.
