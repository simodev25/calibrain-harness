# Conception — auto-réparation du client MCP de l'app (2026-12-07)

Petit changement. Approuvé par l'utilisateur : « auto-réparation du client MCP » recommandée.

## Intention et pourquoi

L'app `:8800` reste définitivement déconnectée après un timeout : `Mt5McpClient` se marque `connected = false` (`ctb/broker/mt5_mcp.py:102`) et **rien** ne le relance — `engine.start()` ne l'appelle qu'une fois (`ctb/engine.py:150`). Une contention Wine passagère devient donc une panne permanente. But : transformer une panne en une **interruption d'environ 40 s**, sans jamais toucher au trading ni aux seuils.

## Objectifs / non-objectifs

- **Objectif** : reconnecter automatiquement le bridge du moteur après une déconnexion, journaliser chaque tentative, avec temporisation pour ne pas boucler.
- **Non-objectifs** : changer la logique de décision, les seuils, l'exécution ; traiter la contention (2ᵉ correctif, non retenu ici) ; auto-réparer le client *profondeur de marché* (`ctb/market/mt5_depth.py`), hors périmètre de cette version.

## Approches considérées

1. **Surveillant dans le moteur (retenu)** : une tâche `asyncio` ajoutée à `self.tasks` teste périodiquement `mcp.connected` et relance le client. Simple, annulée proprement au `stop()`, testable.
2. Redémarrer tout le service sur déconnexion : rejette — lourd, perd le run en cours, réactive/désactive des états.
3. Reconnecter à l'intérieur de `call()` : rejette — mêle récupération et appel normal, risque de boucles par appelant.

## Conception retenue (approche 1)

- `ctb/broker/mcp_guard.py` (nouveau) : classe `McpGuard(client, *, interval, min_down, base_backoff, max_backoff, on_event, clock, sleep)` avec `async def run()`. Débounce : n'agit qu'après `min_down` secondes de déconnexion consécutive ; backoff exponentiel borné entre tentatives ; `on_event(kind, detail)` pour la journalisation. Entièrement injectable (horloge et sommeil) donc testable sans attente réelle.
- `ctb/broker/mt5_mcp.py` : ajouter `async def restart(self)` = `await self.stop(); await self.start()`, idempotent et sûr si appelé pendant une déconnexion.
- `ctb/engine.py` : après le démarrage, ajouter `asyncio.create_task(McpGuard(self.mcp, on_event=...).run(), name="mcp-guard")` à `self.tasks`. `on_event` écrit un événement DB (`mt5_reconnect`/`mt5_reconnect_failed`). Après une reconnexion réussie, si l'exécuteur n'est pas démarré et que le compte est démo, appeler `_start_executor()` (miroir de la ligne 185).
- Constantes proposées : `interval=10 s`, `min_down=20 s`, `base_backoff=30 s`, `max_backoff=300 s`.

## Ce qui est laissé au constructeur

Les noms exacts des événements, le placement précis de l'appel `_start_executor` (éviter le double démarrage), et la façon d'écrire la tâche dans `self.tasks`.

## Déploiement

Le service tourne depuis un **release** (`data/deploy-backtest-mps-zb9acw38/release`). Après tests verts dans le dépôt : copier les fichiers modifiés dans le release (sauvegardes horodatées des originaux), puis relancer l'app avec la procédure déjà utilisée. Réversible.

## Vérification

- Tests unitaires du `McpGuard` avec un faux client (connecté → pas de relance ; déconnecté → relance après `min_down` ; backoff respecté ; arrêt propre).
- Après déploiement : `/api/overview` `connected:true`, un seul bridge moteur, et un redémarrage manuel simulé du bridge qui doit se relever seul (test réel).

**Résultat (2026-12-07)** : implémenté, testé (8 tests unitaires), suite complète 953 passés, déployé dans le release et app relancée (`connected:true`). Le test réel de rupture s'est révélé impraticable : `kill`/`SIGSTOP` sur le pid Wine affiché n'atteint pas le processus Windows du bridge, et les appels MT5 du moteur sont espacés (clôtures de bougie), donc `connected` ne bascule pas dans une courte fenêtre. La validation finale est laissée au prochain blocage authentique.

## Suite (2026-12-08) — la vraie cause racine

Enquête du 8 décembre : le terminal MT5 **mourait et restait absent** (fenêtre 11:48→12:18), et l'app restait `connected:true` alors que **chaque appel échouait** (`/api/universe` → 503). Deux défauts distincts :

1. **Le client ne se marquait déconnecté que sur un timeout** (`mt5_mcp.py`), pas quand un appel échouait autrement. Terminal mort → appels en erreur → `connected` reste vrai → **ni l'app ni le garde ne déclenchent de reconnexion**. C'est la raison directe de « MT5 ne se redémarre pas ».
2. **Le terminal était possédé par des clients transitoires** : `initialize(chemin)` **lance** le terminal s'il est absent (doc MT5 officielle), et `shutdown()` à la sortie ; avec plusieurs clients (moteur, profondeur, harnais), le terminal clapotait.

Correctifs ajoutés :

- `Mt5McpClient` : `mark_down()`, `_note_failure()` (2 échecs consécutifs ⇒ déconnecté) et `probe()` (sonde de vivacité bon marché). `call()` note désormais tout échec, pas seulement le timeout.
- `McpGuard` : **sonde active** — si le client se dit connecté, un appel `account` est tenté à chaque tour ; l'échec déclenche la reconnexion.
- `scripts/mt5_keeper.py` + agent launchd `local.calibrain.mt5-keeper` : garde le terminal vivant, **détaché** (propriété launchd), sans jamais l'éteindre.
- `mt5_mcp_server.connect()` : **s'attacher d'abord**, ne lancer le terminal qu'en secours — le bridge cesse d'en être propriétaire.

Résultat : suite complète **1069 passés, 2 ignorés** ; 18 tests ciblés sur ces comportements.

## Revue adverse (2026-12-08) et corrections

Un relecteur indépendant a trouvé des défauts réels, corrigés :

- **H1 (régression que j'avais introduite)** : toute erreur d'appel comptait comme une panne ; deux erreurs **métier** consécutives (symbole inconnu, pas de cotation, lot sous le minimum) auraient fait redémarrer un bridge **sain**. Corrigé : `Mt5TransportError` vs `Mt5ToolError` ; seules les défaillances de transport comptent.
- **M1** : `probe()` ne sonde plus pendant qu'un appel est en cours (sinon il faisait la queue derrière un ordre et pouvait tuer une connexion saine).
- **M5** : le backoff ne se réinitialise plus juste après un `restart()` réussi mais **après confirmation de santé** au tour suivant — un bridge qui clapote ne redémarre plus à cadence fixe.
- **M2** : `restart()` est borné par un délai.
- **Keeper** : vérifie d'abord la **présence** d'un processus terminal, et ne sonde que dans ce cas — le probe ne peut donc plus lancer un terminal ; le cas « présent mais muet » est tracé. Réduit le risque H2/M4.
- **M3** : après reconnexion, l'app réchauffe le contexte courtier avant de (re)démarrer l'exécuteur, sinon un échec au démarrage laissait `market_id` non lié et l'exécuteur ne partait jamais.

Reste **non résolu / à vérifier** : H2 (le `initialize()` sans chemin pourrait encore lancer un terminal — doc non confirmée empiriquement sur ce poste ; atténué en sondant seulement si un terminal existe) et M4 (escalade après N passages « présent mais muet » non implémentée). Suite complète après corrections : **1078 passés, 2 ignorés**.
