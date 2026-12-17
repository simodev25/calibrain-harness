# Jev 1.14 vs 1.16 — comparaison historique Forex

**Date :** 17 décembre 2026  
**Statut :** protocole à approuver avant tout appel comparatif.

## Intention

Déterminer si Jev 1.16 améliore le signal résiduel `choice-margin-v1` par
rapport à Jev 1.14 sur les mêmes états Forex historiques. Cette étude sert à
décider s'il faut préparer une migration ; elle ne modifie ni le moteur actif,
ni ses seuils, ni les ordres MT5.

## Cohorte figée

- Source : lignes primaires de `data/ctb.db`, 17 paires Jev Forex, M15,
  horizon 240 minutes, état et label disponibles.
- Éligibilité : l'état passe le même assainissement que le pilote
  `choice-margin-v1`, contient la référence historique requise et tient dans
  l'enveloppe de 12 000 octets.
- Cohorte constatée avant appels : **3 448 états**, 17 paires, 291 clôtures ;
  **36** décisions historiques `long`/`short` et 3 412 `flat`.
- La liste ordonnée des identifiants et son empreinte SHA-256 sont enregistrées
  avant la première réponse. Aucun ajout ou retrait après lecture des résultats.

## Bras

- **J14 :** modèle daté actuellement utilisé par le pilote
  (`typesafe/jev-1.14-20261014`).
- **J16 :** version datée résolue de Jev 1.16, acceptée seulement si le
  fournisseur retourné est TypeSafe et l'identité exacte a été vérifiée par un
  prétest.
- Même état assaini, même question `residual_direction`, même conversion
  `choice-margin-v1`, même référence et même seuil de marge de 0,03.
- Un appel par modèle et par état, sans retry, sans fallback. Une réponse
  invalide ou d'identité/coût incertain reste manquante et bloque le lancement
  si elle survient au prétest.

## Journal et budget

Un nouveau journal SQLite privé et append-only conserve la cohorte, le modèle
demandé et résolu, le fournisseur, l'identifiant de réponse, les poids bruts,
la probabilité convertie, la latence, le coût et le statut. Une réservation
empêche tout double appel après redémarrage.

- Maximum : 6 896 appels comparatifs, plus deux prétests.
- Plafond absolu : **3,40 USD** ; arrêt sur réservation/coût incertain.
- Aucun secret, état complet ou réponse privée n'est publié dans le rapport.

## Mesures

Mesures principales appariées sur les résultats à 240 minutes :

1. Brier directionnel de la probabilité convertie J14 et J16.
2. Log-loss, calibration par déciles et couverture des réponses valides.
3. Fréquence et amplitude des corrections par rapport à `p_base`.
4. Désaccords J14/J16 et sens réel observé.

Analyse opérationnelle séparée sur les 36 décisions `long`/`short` :

- pass/veto avec la marge 0,03 ;
- résultat historique du trade de base (`long_r` ou `short_r`) quand disponible ;
- P&L contrefactuel « entrée conservée ou zéro », clairement présenté comme
  historique sur bougies et non comme fill broker.

Les intervalles de confiance utilisent un bootstrap par blocs de journée UTC
afin de ne pas traiter les fenêtres M15 superposées comme indépendantes. Les
résultats globaux et par paire sont publiés ; aucune paire n'est exclue après
observation.

## Verdict

Recommander la préparation d'une migration seulement si :

- couverture J16 au moins égale à 99 % et sans anomalie d'identité/facturation ;
- Brier J16 inférieur à J14, avec borne supérieure à 95 % du delta apparié
  strictement sous zéro ;
- absence de dégradation significative sur les 36 entrées historiques ;
- latence et coût restent compatibles avec la fenêtre opérationnelle.

Sinon le verdict est `conserver 1.14` ou `inconclusif`. Aucun déploiement de
1.16 n'est inclus dans cette étude.

## Approches considérées

- **Historique complet — retenu :** meilleure puissance, coût encore borné.
- Entrées seules : directement opérationnel mais seulement 36 observations.
- Échantillon de 1 000 : plus rapide mais réduit inutilement la précision.

## Risques et limites

- Étude rétrospective : elle ne remplace pas une validation prospective.
- Les labels et rendements proviennent des bougies historiques, pas d'un chemin
  bid/ask ni de fills réels.
- Le grand nombre de fenêtres superposées impose l'inférence par blocs.
- Les probabilités de versions différentes peuvent nécessiter de nouveaux
  seuils ; cette étude interdit précisément cet ajustement ex post.

## Résultat figé

Exécution terminée le 17 décembre 2026, sans modification du moteur actif.

- Cohorte : **3 448** états, 17 paires, 291 clôtures, empreinte
  `950a725fabe45b8487877a6ffc5891620f8cc0197c6f200ef2166a170758bc98`.
- Identités : `typesafe/jev-1.14-20261014` et
  `typesafe/jev-1.16-20261216`, fournisseur TypeSafe.
- Collecte : **6 898/6 898** appels valides, aucune réponse manquante,
  aucun fallback, aucun retry, aucun verrou.
- Coût vérifié total : **0,268956702 USD** (prétests inclus).
- Brier : 1.14 = **0,24206** ; 1.16 = **0,24610** ;
  delta 1.16−1.14 = **+0,00404**. L'intervalle à 95 % par blocs de jours
  est **[+0,00207 ; +0,00588]** : 1.16 est significativement moins bien
  calibré sur cette cohorte.
- Log-loss : 1.14 = **0,67758** ; 1.16 = **0,68617**.
- Par paire : 1.16 améliore le Brier sur 2 paires sur 17 et le dégrade sur
  15 sur 17.
- Sous-ensemble opérationnel : 36 entrées historiques. 1.14 passe 29 et
  en refuse 7 ; 1.16 passe 27 et en refuse 9. Les deux refus supplémentaires
  de 1.16 sont deux pertes CADCHF, donnant un rendement contrefactuel moyen
  de 0,0658 R contre 0,0425 R. Cette différence repose sur deux observations
  seulement et son intervalle par jours, [0 ; 0,0932 R], ne suffit pas à
  compenser la dégradation directionnelle globale.
- Latence p95 : **280 ms** pour 1.14 et **276 ms** pour 1.16.

**Verdict préenregistré : `conserver 1.14`.** Jev 1.16 respecte les critères
opérationnels de couverture, coût et latence, mais échoue au critère principal
de Brier apparié. Aucun déploiement 1.16 n'est autorisé par cette étude.
