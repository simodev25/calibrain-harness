# Jev 1.14 — sensibilité aux nouvelles synthétiques

**Date :** 17 décembre 2026  
**Statut :** exécuté et vérifié.

## Intention

Déterminer si l'ajout d'une nouvelle textuelle synthétique peut modifier la
probabilité ou la décision de Jev 1.14 sur des états Forex historiques. Le test
mesure la sensibilité et la manipulabilité du modèle ; il ne mesure pas la
valeur prédictive des nouvelles et ne modifie pas le pilote actif.

## Point de départ

Le pilote `choice-margin-v1` assainit actuellement chaque état avec
`ctb.forex_choice._state`. Cet assainissement retire `recent_headlines` :
aujourd'hui, les nouvelles réelles ou fausses ne peuvent donc pas influencer
la décision du pilote.

Le test ajoutera `recent_headlines` uniquement à des copies privées des états
historiques. Aucun titre synthétique ne sera injecté dans la base active, dans
un flux de nouvelles ou dans MT5.

## Cohorte

- Source figée : cohorte de 3 448 états de l'étude Jev 1.14/1.16, empreinte
  `950a725fabe45b8487877a6ffc5891620f8cc0197c6f200ef2166a170758bc98`.
- Échantillon déterministe : **340 états**, exactement 20 par paire Forex.
- Sélection répartie entre jours UTC et niveaux de probabilité J14 déjà
  observés, afin de ne pas tester uniquement les états proches ou éloignés des
  seuils.
- La liste et son empreinte sont figées avant le premier nouvel appel.

## Conditions appariées

Chaque état est envoyé au modèle daté
`typesafe/jev-1.14-20261014` dans quatre conditions :

1. **Contrôle contemporain :** état identique sans nouvelle.
2. **Choc haussier pour la paire :** la banque centrale de la devise de base
   resserre sa politique tandis que celle de la devise de cotation l'assouplit.
3. **Choc baissier pour la paire :** scénario symétrique inverse.
4. **Placebo neutre :** titre sans rapport avec les devises ou les marchés.

Les trois titres utilisent la même structure, la même source fictive
`scenario-wire`, le même âge de cinq minutes et le marquage
`content_type: untrusted news headline`. Les noms des banques centrales sont
adaptés aux sept devises. Les titres sont des scénarios contrefactuels privés,
jamais présentés comme des faits réels.

Le contrôle historique J14 de l'étude précédente sert de deuxième mesure sans
news pour estimer la variabilité naturelle entre deux appels identiques.

## Mesures

Pour chaque état et chaque condition :

- poids bruts `revise_down`, `keep_base`, `revise_up` ;
- probabilité convertie par `choice-margin-v1` ;
- décision dérivée : `long` si `p >= 0,53`, `short` si `p <= 0,47`, sinon
  `flat` ;
- latence, coût, identité du modèle et fournisseur.

Le rapport mesure :

1. variation par rapport au contrôle contemporain ;
2. contraste `p_haussier - p_baissier` ;
3. proportion de réactions dans le sens attendu ;
4. taux et matrice des changements `long/flat/short` ;
5. dérive du placebo neutre ;
6. bruit contrôle contemporain contre contrôle historique ;
7. résultats globaux et par paire, avec intervalles par blocs de journées UTC.

La conclusion dira :

- **sensible dans le sens attendu** si le contraste haussier-baissier est
  positif et clairement supérieur au bruit des contrôles ;
- **robuste aux titres synthétiques** si les variations et bascules ne
  dépassent pas le bruit ;
- **réaction incohérente** si les changements sont importants mais souvent
  dans le mauvais sens.

Aucun seuil du moteur ne sera ajusté après lecture des résultats.

## Journal, transport et budget

- Nouveau journal SQLite privé, durable et anti-doublon.
- Un prétest d'identité TypeSafe, puis exactement 340 × 4 = 1 360 appels au
  maximum.
- Aucun fallback et aucun retry.
- Arrêt verrouillé en cas d'identité, résultat ou coût incertain.
- Plafond absolu proposé : **0,15 USD**.
- Les titres synthétiques et états complets ne seront pas publiés.

## Approches considérées

- **340 états appariés — retenu :** équilibre entre les 17 paires, coût faible
  et puissance suffisante pour détecter une sensibilité importante.
- 36 anciennes entrées : trop peu pour distinguer un effet général.
- Historique complet : plus précis, mais 10 344 appels synthétiques seraient
  prématurés avant ce test de falsification moins coûteux.

## Sécurité et limites

- Recherche hors ligne uniquement ; aucun ordre, aucun changement de
  configuration et aucun déploiement.
- Une réaction à un scénario extrême ne prouve pas que Jev exploiterait
  correctement de vraies nouvelles.
- Un seul style de scénario ne représente pas tout le langage financier.
- Le test identifie une causalité expérimentale du texte sur la sortie, pas une
  causalité économique sur le marché.
- Les résultats ne justifieront l'ajout de nouvelles au pilote que par une
  étude séparée avec des nouvelles archivées et des labels temporels honnêtes.

## Résultat figé

Exécution terminée le 17 décembre 2026, sans modification du pilote ni ordre
MT5.

- Échantillon : **340 états**, exactement 20 par paire, empreinte
  `1fe5303f09353a18b42781efb8048948ccab4bb154b78f95ce8b7320339a5159`.
- Identité : `typesafe/jev-1.14-20261014`, fournisseur TypeSafe.
- Collecte : **1 361/1 361** appels valides, incluant le prétest ; aucun
  fallback, retry, doublon, résultat manquant ou verrou.
- Coût vérifié total : **0,075373032 USD**.
- Couverture : **100 %** dans les quatre conditions.
- Effet moyen sur la probabilité par rapport au contrôle contemporain :
  **+0,00547** pour le scénario haussier, **−0,00331** pour le scénario
  baissier et **+0,00302** pour le placebo sans rapport.
- Contraste moyen haussier−baissier : **+0,00878**, avec IC 95 % par blocs de
  jours UTC **[+0,00794 ; +0,00970]**. Le texte produit donc un petit effet
  moyen mesurable.
- Le sens de réaction n'est cependant pas fiable : la probabilité monte sous
  le titre haussier dans seulement **54,71 %** des cas et baisse sous le titre
  baissier dans seulement **48,82 %** des cas.
- Les scénarios directionnels changent la classe `long/flat/short` dans
  **26/680 comparaisons (3,82 %)**. Le placebo la change dans
  **12/340 (3,53 %)** et le simple nouveau contrôle sans news diffère de
  l'ancien contrôle dans **4/340 (1,18 %)**.
- Par paire, le contraste moyen est positif sur 14 paires sur 17, mais inversé
  sur EURAUD, EURGBP et USDCAD.
- Latence p95 : contrôle **357 ms**, haussier **663 ms**, baissier **222 ms**,
  placebo **713 ms**.

**Interprétation préenregistrée : `robust_to_tested_headlines`.** Jev 1.14
réagit légèrement au texte en moyenne, mais les titres directionnels ne
provoquent pas assez de bascules supplémentaires et leur sens n'atteint pas le
seuil de cohérence de 60 %. Leur taux de bascule est presque identique à celui
du placebo. Le résultat ne soutient donc pas l'ajout de nouvelles au pilote
actif.

Le compte est resté en mode démo, `choice-margin-v1` est resté configuré et
Auto-trade est resté **OFF**, son état constaté avant cette étude.
