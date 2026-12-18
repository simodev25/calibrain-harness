# `choice-margin-v1` — shadow prospectif ciblé

**Statut : proposition à approuver. Aucun appel, ordre ou déploiement autorisé par
ce document.**

## Objectif

Déterminer sur de nouvelles données si `choice-margin-v1` apporte une information
directionnelle au-delà de la probabilité historique déjà présente dans l'état
Forex. Le shadow est un observateur : sa réponse n'est jamais relue par le moteur
de trading et ne peut donc ni autoriser, ni bloquer, ni créer un ordre.

Le moteur ne produit actuellement aucun candidat `long` ou `short`. Cette première
phase mesure donc la **valeur prédictive** de Choice. La valeur du filtre
`pass/veto` sur de vrais candidats restera une question distincte.

## Population et calendrier

- Compte : identité OANDA TMS **démo** vérifiée avant chaque démarrage.
- Univers : les 17 paires Forex `.pro` routées vers Jev 1.14.
- Fenêtre : les 20 séances UTC déjà prévues du 4 au 29 janvier 2027.
- Horizon de résultat : 240 minutes.
- Une observation au plus par paire et par horizon de 240 minutes.
- Aucune observation si le résultat ne peut pas mûrir avant le rollover prévu.

Une observation est admissible seulement si :

1. l'état M15 a été visible au plus tard à clôture +20 secondes ;
2. l'état contient au moins un événement marché reconnu ;
3. les gardes opérationnelles dures disponibles au snapshot sont franchies :
   compte démo, identité attendue, route Jev 1.14, calendrier non bloquant,
   cotation et spread valides ;
4. tous les champs nécessaires au prompt ont été observés à cet instant, sans
   reconstruction future ;
5. aucune fenêtre non mûrie n'existe déjà pour cette paire.

La dérive modèle et les autres gardes de qualité sont enregistrées comme
diagnostics, mais ne rendent pas le snapshot inadmissible. Elles bloquent
actuellement 100 % des états dans le moteur ; les appliquer au shadow rendrait
la collecte vide. Cette exception ne concerne que le journal d'observation et ne
modifie pas leur effet dans le moteur de trading.

## Traitement d'une observation

Le processus autonome lit un snapshot scellé depuis l'API loopback, puis :

1. enregistre l'état, la cotation exécutable et `p_base` avant tout appel ;
2. réserve durablement un appel Jev
   `typesafe/jev-1.14-20261014`, TypeSafe seul, sans fallback ;
3. pose uniquement la question Choice figée de `choice-margin-v1` ;
4. enregistre la réponse brute, `p_choice`, la latence, les tokens, le coût et
   toute erreur ;
5. 240 minutes plus tard, calcule le résultat avec des cotations déjà archivées,
   sans réinterroger le passé.

Le journal de recherche est séparé de `ctb.db`. Aucun composant de trading
n'importe ce journal. Aucun ordre MT5 et aucune mutation de configuration ne sont
permis.

## Budget et arrêts

- Maximum théorique : 17 paires × 5 fenêtres par séance × 20 séances =
  **1 700 appels**.
- Plafond nominal : **1,70 USD**, avec le coût unitaire réservé à 0,001 USD.
- Toute facturation inconnue, dépassement, identité de compte différente,
  compte réel, modèle différent, fallback, horloge incohérente ou journal
  corrompu bloque immédiatement les nouveaux appels.
- Une réservation interrompue n'est jamais rejouée automatiquement.
- Le lancement payant reste verrouillé jusqu'à trois clôtures consécutives où au
  moins 16 des 17 états arrivent complets dans le délai.

## Mesures et décision

Mesure principale :

- différence de Brier `Choice − p_base`, avec intervalle à 95 % par bootstrap de
  journées UTC ; une valeur négative favorise Choice.

Mesures secondaires :

- différence de log-loss ;
- calibration par déciles ;
- taux de déplacement de probabilité et de franchissement des seuils
  `0,47/0,53` ;
- couverture, erreurs, latence et coût ;
- analyse par paire et par type d'événement uniquement comme diagnostic.

Verdict pré-enregistré :

- **prometteur** : amélioration du Brier et borne supérieure de l'intervalle
  strictement sous zéro ;
- **neutre / insuffisant** : intervalle contenant zéro ;
- **dégradant** : Brier plus mauvais avec borne inférieure strictement au-dessus
  de zéro ;
- **non interprétable** : qualité de source, couverture ou protocole insuffisants.

Aucun réglage de marge, seuil ou sélection n'est effectué à partir des résultats
de ces 20 séances. Si Choice est prometteur, une seconde phase shadow sur de
véritables candidats `long/short` sera nécessaire avant toute activation du veto.

## Séquence de réalisation

1. Adapter par tests le journal, le sélecteur d'événements et le budget à un seul
   appel Choice.
2. Vérifier les invariants de non-intervention et les arrêts de sécurité.
3. Faire tourner la qualification gratuite de la source.
4. Sceller le manifeste et son empreinte seulement après qualification.
5. Lancer la collecte, faire tourner la capture de maturité en continu pendant
   les séances, puis lancer l'évaluation après maturation de la dernière fenêtre.

## Risques et limites

- Un filtrage sur les événements réduit le bruit mais limite la généralisation
  aux états sans événement.
- Les fenêtres non chevauchantes réduisent fortement la taille effective de
  l'échantillon.
- Le coût réel peut être inférieur au plafond, mais aucune qualité minimale ne
  peut être garantie avant la collecte.
- Cette étude ne mesure ni P&L réel, ni slippage d'ordre, ni efficacité directe
  d'un veto de trade.
