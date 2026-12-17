# Jev Forex — précontrôle et protocole prospectif

**17 décembre 2026 — préqualification bloquée. Sonde en lecture seule ;
aucune collecte payante, aucun ordre ni appel d’inférence de recherche.** Une seule variante :
[`choice-margin-v1`](2026-12-17-jev-forex-choice-conversion.md).

## Cotations et coûts

| Contrôle | Constat | Limite |
|---|---|---|
| Compte et univers | OANDA TMS **démo**, même identité que l’archive ; 17/17 paires encore sur Jev 1.14, M15. Auto-trade constaté ON avant/après, inchangé. | Revérifier identité, horloge et routes à chaque reconnexion du futur observateur. |
| Bid/ask sur les 17 paires | 16 décembre, 10:00–10:10 UTC : 17/17 fenêtres encadrées, 17 611 cotations valides. Spreads médians par paire entre 0,185 et 0,920 pb. | Un seul créneau ; les témoins aux bornes n’établissent pas l’exhaustivité future. |
| Horizons 240 minutes | EURUSD, EURJPY, GBPCAD, 10:00–14:00 UTC : 72/72 tranches de 10 min encadrées, 85 475 lignes, aucun prix croisé ou invalide. Plus grand intervalle entre ticks : 42,417 s sur GBPCAD. Un même horodatage EURJPY porte deux cotations distinctes. | Pas d’interpolation ni de dédoublonnage par horodatage seul. Conserver l’ordre broker et les deux prix ; une ambiguïté d’exécution non résolue ne doit pas améliorer le résultat. |
| Frais | 66 transactions Forex démo existantes depuis le 26 novembre, 14 paires : commission et frais directs à zéro sur 66/66 ; swap non nul sur 4. Cohérent avec le paramètre local à 0 pb et le [tarif CFD retail OANDA TMS du 21 novembre, p. 2](https://oanda.com/eu-en/document/53). | Le tarif professionnel est différent. Le spread réel reste dû ; l’échantillon ne mesure pas un glissement fiable. |
| Disponibilité des champs | Dernière décision primaire M15 complète retrouvée pour 17/17 paires : heure de clôture, référence, événements et gardes. Plus grand état des 17 après retrait des positions et des titres d’actualité : 6 869 octets. | Test de lecture rétrospectif ; il ne mesure ni la fraîcheur ni la latence de publication. Les champs non autorisés ne seront pas envoyés au modèle. |

Journaux locaux : `data/jev-fx-preflight-20261217/broker-audit.json`
et `available-state-fields.json`.
Lecture via une session dédiée sans capacités d’ordre ; vérification
indépendante des totaux, compte contrôlé avant et après. Les cotations
ci-dessus ne sont pas un test de signal et n’entrent pas dans la réserve.

## Fenêtre et budget à geler dans le manifeste de lancement

- **20 journées UTC fixes :** 4–8, 11–15, 18–22 et 25–29 janvier 2027.
  Après les [horaires spéciaux d’OANDA TMS](https://oanda.com/eu-en/news/trading-hours-during-the-holiday-season-2026/2027).
  L’admission se fait sur les clôtures M15 de **00:00 à 17:30 UTC**
  incluses, horizon 240 min. Dernière maturité au plus tard 21:30 UTC,
  avant le rollover de Varsovie. Pas de report d’un jour manquant.
  Si le collecteur n’est pas prêt avant le 4 janvier, définir une
  autre fenêtre **avant** toute observation.
- **Un seul horizon en cours par paire**, sélection avant les réponses,
  sur événements et gardes opérationnelles historiques satisfaites.
  Pas de miroir pour A/B dans ce premier essai, pas de réutilisation
  du questionnaire de production comme témoin A. A = `direction`
  seule, B = `choice` seul, C = référence sans appel. Même état
  horodaté A/B, sans données personnelles ni positions.
- Maximum mécanique de 5 fenêtres par paire/jour dans ce créneau, soit
  **1 700 fenêtres et 3 400 appels** A+B sur 20 journées. Pas de
  retry ni fallback, Jev `typesafe/jev-1.14-20261014`, TypeSafe seul.
  Budget réservé : **3,40 USD** (0,001 USD par appel), arrêt avant
  dépassement, tarif plafond 0,05 USD/M tokens d’entrée, sortie à
  zéro, enveloppe JSON au plus 12 000 octets, sans troncature silencieuse.
  Coût ou identité inconnue : arrêter, ne pas réexpédier.

## Règles à respecter par l’observateur

- Ne compter que les états réellement visibles avant clôture M15 +20 s,
  historique inclus. Le `ts` de la décision est préparé avant l’appel
  Jev de production, mais sa ligne n’est écrite **qu’après**. En
  lecture seule, journaliser l’heure de première observation de la
  ligne complète et des gardes, sans les antidater. A/B ont la même
  échéance, clôture +30 s. Une réponse tardive échoue.
- Fixer le départ simulé au premier bid/ask non croisé à ou après
  cette échéance, avec au plus 30 s de délai pour tous les bras.
  Horizon toujours fixé par la clôture M15, pas par l’entrée. Long
  acheté à l’ask et revendu au bid ; short vendu au bid et racheté
  à l’ask. Stop inchangé, rempli au prix observable au franchissement
  si défavorable ; une cible limite ne reçoit pas de prix amélioré.
  Si l’ordre des événements est indéterminé, conserver le résultat
  défavorable si les prix sont prouvés, sinon déclarer le chemin
  non évaluable. Aucun spread ajouté une seconde fois.
- Exiger un chemin encadré par les cotations, sans trou de plus de
  60 s pendant l’ouverture, et les deux côtés valides. La sortie
  au terme doit avoir une cotation dans les 30 s qui suivent, sans
  passage au rollover. Net nominal **simulé sur cotations**, 0 pb
  de commission directe au tarif actuel ; stress +1 pb par entrée
  achevée. Ne pas appeler ce net un résultat d’ordres remplis.
- Sceller avant les observations : texte réel des questions A/B,
  dénominateurs et seuils. Seuils de préparation : au moins 80 % des
  chemins évaluables, 90 % de réponses valides par bras et de réponses
  appariées sur chemins évaluables, au moins 15 journées scorables.
  Ne pas ouvrir les résultats intermédiaires. Le verdict reprend le
  protocole : gain absolu et deux gains appariés positifs aux bornes
  basses prévues, après stress, sinon ne pas retenir ou déclarer
  insuffisant. Pas d’ajout de paires, de jours ou de réglage ex post.

## Feu vert restant

Les données broker ont passé le contrôle ponctuel : elles sont
exploitables pour préparer le test, pas pour garantir sa couverture.
L’observateur de qualification existe, mais la clôture du **17 décembre
à 10:15 UTC** n’a produit **aucune décision** pour les 17 paires : ce
n’est pas un retard mais une interruption de la liaison MT5 du moteur
(barre clôturée figée à 10:00, cotations périmées, aucun événement
Forex). Les clôtures saines du même jour rendent les 17 décisions
visibles entre 5 et 16 s après la clôture, donc dans l’échéance de +20 s.
La qualification échoue sur une clôture réellement manquée, pas sur une
lenteur générale. Le contrôle rétrospectif de 10:00 (17 états complets)
ne remplace pas la preuve prospective. Le chemin EURUSD vérifié dans
`path-smoke.json` documente seulement la faisabilité du rejeu
sur un échantillon passé.

L’observateur lui-même a été corrigé : il revérifiait un point lourd à
chaque tour, ce qui gonflait la latence mesurée. Il utilise désormais
l’identité légère à chaque tour et un contrôle complet au départ et à
la fin. Aucun seuil n’a été assoupli.

Avant de sceller et de démarrer : qualification complète de la source
(≥16/17 états complets à +20 s sur trois clôtures consécutives),
branche de collecte payante et budget vérifiés de bout en bout, version
datée dès la requête et contrôlée en réponse. Le transport de recherche
l’impose lors des tests hors réseau ; aucun POST daté n’a été envoyé au
fournisseur après cette modification. Le prochain
diagnostic sépare la visibilité de la bougie, l’état de la liaison et la
publication de la décision. Il ne répare pas rétroactivement 10:15.
Aucune modification du moteur, des protections, du terminal principal
ou des autres stratégies.
