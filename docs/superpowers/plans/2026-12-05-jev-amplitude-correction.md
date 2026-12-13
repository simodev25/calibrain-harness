# EURUSD.pro M15 — validation d'une correction d'amplitude Jev 1.14

Expérience locale approuvée : le filtre Explore/EV+ et les probabilités TP/SL sont hors périmètre. Pas d'ordre, pas de déploiement, Auto-trade et archives existantes inchangés. Source : OANDA TMS démo, sondée en lecture seule ; aucun calendrier archivé.

- [x] Estimer un seul décalage des log-cotes sur les 37 fenêtres `Last` déjà notées du 13 juillet au 31 août exclu, avec Jev 1.14 symétrisé. Fixer `sigmoid(logit(p)+b)`, avec `p` bornée à [0,000001 ; 0,999999] uniquement pour le logit. Trouver `b` par bissection pour égaler la fréquence des franchissements dans le lot d'apprentissage. Conserver l'ordre des probabilités intérieures ; aucune régression par séance, aucun nouvel appel pour l'ajustement. Écrire le paramètre et le hash du plan source avant de noter la validation.
- [x] Réserver la période **11 mai 00:00–29 juin 00:00 UTC, fin exclue**, sept semaines séparées, antérieures à l'apprentissage et aux fenêtres déjà utilisées par Jev. Ce test rétrospectif sur une période plus ancienne n'est pas une validation dans le sens du temps ni une validation live. N'utiliser aucun résultat de cette période pour choisir le paramètre. Reconstruire les minutes `Last` à partir des ticks, contrôler les OHLC contre M5 natives et écarter les minutes non vérifiées ; garder l'historique M15 clôturé et la chauffe habituelle. Même question `big_move`, profil et règle de sélection que juillet–août : six fenêtres au plus par semaine et deux par jour, maturité la plus proche, disjointes et intégralement couvertes. Au moins 30 fenêtres et cinq semaines avant tout appel. Ne pas déplacer les dates ni retoucher les poids selon les résultats.
- [x] Figer les entrées puis réutiliser le runner borné (journal neuf). Une paire originale/miroir par fenêtre au maximum, sans nouvelle tentative, version résolue `typesafe/jev-1.14-20261014`, maximum 84 appels et 924 924 µUSD confirmés ou réservés.
- [x] Comparer **historique seul, Jev miroir non corrigé, Jev miroir corrigé, mélange 50/50 d'origine** sur les mêmes paires. Critère primaire : gain de Brier binaire de Jev corrigé contre l'historique ; intervalle descriptif de 90 % par blocs hebdomadaires, au moins 30 paires et cinq semaines. La constante figée `12/37` est un témoin secondaire de l'information contenue dans le classement de Jev, sans ajustement sur le test ; elle ne remplace pas le témoin primaire. Rapporter aussi fréquence observée et moyenne prédite, couverture et dépenses. Si le gain est incertain, ne pas promouvoir la correction.

Artefacts séparés : `data/analyses/2026-12-05-jev-amplitude-correction/`. Réutiliser les scripts de juillet–août en paramétrant seulement les chemins, les dates et le digest de la nouvelle archive ; les sources et fichiers de l'ancien test restent en lecture seule.

Vérifications de préparation : rapprochement des 74 réponses d'apprentissage aux requêtes, contrôle de la version du modèle ; **b = −1,226365**, multiplicateur des cotes **0,293357**. Moyenne d'apprentissage Jev brute 61,527 %, corrigée 32,432 %, taux observé 12/37. Essais synthétiques du logit, classement, limites et refus des probabilités invalides réussis. SHA-256 de la correction gelée : `c725b4add90a31df0c939487342a1f7a0a59e5c9b56be8247b6379b68447ef9f`. Import de validation : **9 008 671 ticks**, **50 114 minutes Last** et **10 037/10 037** groupes M5 concordants, sept lignes sans bid/ask exécutable exclues de tout usage d'exécution ; digest de l'archive M1 `a95dc05c70a2af3e78d984f7e71563b63f9a0980695a735b474314270991df99`. Aucun ordre ni lecture du score de validation à cette étape.

Diagnostic d'apprentissage seulement : Brier 0,266605 (historique), 0,292495 (Jev miroir), 0,208220 (Jev corrigé), 0,254748 (50/50), 0,219138 (constante d'apprentissage). Les trois scores existants sont reproduits exactement ; les deux nouveaux scores sont sur l'échantillon qui a servi à l'ajustement. Aucun appel supplémentaire. Les journaux principaux ne contiennent ni décision Jev EURUSD M15 ni replay EURUSD M15 antérieur à la fin du nouveau lot propre à cette étude. Suite Python : **769 tests réussis**.

L'intervalle contre la constante figée est aussi calculé en secondaire par le même tirage en blocs ; il distingue une bonne moyenne d'un classement des situations utile. Cas synthétique sur sept semaines : l'intervalle autour d'un gain identique de 0,11 est ponctuel à 0,11. La vérification finale relit les réponses enregistrées, recalcule le contact par le labeler de barrières symétriques et les cinq Brier en arithmétique décimale.

Exemple d'interprétation du réglage figé : une réponse brute de 60 % devient 30,6 %, une réponse de 70 % devient 40,6 %. Ce n'est ni une soustraction constante de 29 points ni un changement de classement ; le décalage constant s'applique aux log-cotes.

Lot d'évaluation figé avant lancement : **42 fenêtres, 6 dans chacune des 7 semaines** ; SHA-256 `778c8bbeb49281d77e6bfd75b2d5f7025acb5d1cea69aae84925af6413e79176`. `validation-lock.json` lie définitivement ce lot au SHA de la correction, à celui de la source de ticks et au nombre de fenêtres. Ordinals, réservation si coût inconnu et plafond ont été vérifiés en local sans fournisseur.

Fenêtres sélectionnées : premier départ le 11 mai à 00:00 UTC ; dernière maturité le 24 juin à 18:30 UTC ; horizons de **240 à 960 minutes**, médiane 652,5. Les 42 paires gardent le même seuil, le même horizon et la même fréquence historique dans la requête originale et la requête miroir. Le protocole retient des chemins complets ; il ne mesure pas les trajectoires interrompues ni le résultat d'une opération en euros.

Contrôle indépendant post-gel : les horizons mai–juin, juillet–août et septembre–novembre sont deux à deux disjoints, même manifeste de référence dans les trois, historiques de prix distincts pour le test et son apprentissage. Les anciens plan et rapport juillet–août sont intacts octet pour octet.

## Résultat : correction non validée

**42/42** fenêtres évaluable sur sept semaines, **21 franchissements (50,0 %)** contre **12/37 (32,4 %)** dans l'échantillon d'apprentissage. Brier inférieur = meilleur. Gain positif = diminution du Brier contre l'historique. Aucun réglage réajusté.

| Prévision | Moyenne prédite | Brier | Semaines devant l'historique | Gain avec intervalle descriptif à 90 % |
|---|---:|---:|---:|---:|
| Fréquences historiques | 45,21 % | 0,284699 | — | — |
| Jev miroir brut | 63,30 % | 0,264582 | 4/7 | +0,02012 [−0,02471 ; +0,06332] |
| Jev miroir corrigé | 34,07 % | 0,272319 | 5/7 | +0,01238 [−0,00502 ; +0,02954] |
| 50 % historique, 50 % Jev miroir brut | 54,25 % | 0,263836 | 5/7 | +0,02086 [−0,00274 ; +0,04400] |
| Constante d'apprentissage 12/37 | 32,43 % | 0,280862 | 4/7 | +0,00384 [−0,01998 ; +0,02664] |

Le déplacement fixe ramène le modèle trop bas sur une période où les franchissements sont plus fréquents. L'intervalle primaire inclut zéro ; Jev corrigé n'améliore pas non plus le Brier de Jev brut. Son gain sur la constante vaut +0,00854 [−0,00841 ; +0,02316] : le classement n'apporte pas de valeur démontrée au-delà de cette référence simple sur ce lot. Le 50/50 a le meilleur point estimé et fait mieux sur les deux lots connus (dont l'ancien a servi à proposer les comparateurs), mais son intervalle sur le nouveau lot inclut aussi zéro. Pas de promotion, pas de deuxième ajustement sur ce lot. Une suite utile serait de mettre une référence dépendant du contexte au premier plan plutôt qu'un niveau global fixe, puis de vérifier si Jev ajoute de l'information à la même référence sur un troisième lot, hors sélection.

**84/84** appels réussis, **0,014136 USD** confirmés, 0 incertain, journal séparé, mode démo/modèle/Auto-trade inchangés. `verify.py` reproduit les 42 labels et les cinq Brier, les digests et le budget sans envoyer de requête. Cette expérience n'a mesuré ni P&L ni exécution.
