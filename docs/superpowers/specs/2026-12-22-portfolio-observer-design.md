# Observateur du risque des robots MT5 — V1

## Objectif et périmètre approuvés

Suivre les robots sur le compte OANDA TMS démo, sans modifier MT5, et
journaliser ce que des budgets dynamiques de 1,50 % et 2,00 % auraient
recommandé. Le calendrier produit des alertes, pas des blocages. Demain on
doit pouvoir ajouter un robot en modifiant la configuration seulement.

## Approche retenue

Un observateur externe en lecture seule, initialement sous forme de commande
locale avec mode de suivi optionnel. Il réutilise la conversion horaire MT5
et le parseur calendrier de Calibrain ; il ne remplace ni le superviseur de
positions Jev ni un robot existant. L'auto-enrôlement sur le seul magic est
écarté : un identifiant inconnu, une réutilisation ou une position manuelle
ne doit pas être attribué à tort. Une intégration capable d'autoriser ou de
bloquer les ordres est hors périmètre.

## Contrat V1

- Registre : compte et serveur attendus, nom du robot, magic strictement
  positif, symboles broker exacts, devises calendrier, date de début du
  suivi. Un robot peut couvrir plusieurs symboles et avoir un `.ex5` fermé.
  Les doublons de clés `(magic, symbole)` sont refusés ; des trades hors
  registre restent séparés. Les sorties suivent l'identifiant de position
  et son entrée, pas uniquement le magic du deal de sortie.
- Source : démo `62644067`, `OANDATMS-MT5`, horloge du serveur `Europe/Warsaw`.
  Lecture de l'instance déjà ouverte, sans identifiants ni login ni ordre.
  Vérifier compte et connexion avant et après lecture et distinguer un
  historique vide d'une erreur. Ne jamais afficher « tout est normal » sur
  des données manquantes ou mélangées. Évaluer uniquement les transactions
  dont l'origine, la clôture complète et le risque initial sont vérifiables.
- Mesure : P&L net dans la devise du compte, puis multiple du risque initial
  (R). Pour un montant en devise de cotation différente, exiger un taux
  historique traçable, connu au moment de l'entrée ; afficher estimation et
  source. En l'absence de stop initial, tick de conversion ou contrat pris en
  charge, afficher R inconnu, sans remplacer le stop initial par l'actuel.
- Dynamique : révision le lundi à 00:00 heure serveur, sur les 20 derniers
  trades complètement clôturés avant la révision. Une série incomplète dans
  cette fenêtre donne « données insuffisantes », pas un score sur un
  sous-échantillon choisi. Parts neutres `budget / nombre de robots`,
  baisse de 10 % du budget global si score < −0,10 R, hausse plafonnée et
  financée uniquement par les baisses, comme dans le rejeu des trois. Pour
  un registre plus grand, limiter la modulation à 30 % de la part neutre
  pour ne pas rendre une part négative. Une pause est une suggestion
  distincte, jamais intégrée au calcul d'exposition comme si elle était
  exécutée. Point de départ proposé : deux révisions successives en baisse
  avec au moins trois nouvelles clôtures valides entre les deux.
- Calendrier : alertes sur annonces importantes horodatées et devises
  déclarées ±15 minutes, en distinguant exposition ouverte et risque sur
  une nouvelle entrée. Réutiliser la vérification de fraîcheur et de
  couverture déjà en place ; signaler l'indisponibilité ou une période hors
  couverture, et ne pas extrapoler les événements non programmés.
- Journal local horodaté : statut, raisons et tailles théoriques pour les
  deux budgets, entrée observée vs proposition non exécutée, positions et
  ordres en attente séparés. Risque non mesurable jamais assimilé à zéro ni
  présenté comme une fraction fiable de l'équité. Pas de service permanent
  installé automatiquement, de modification de position, d'Auto-trading,
  d'appel à un modèle ni de réutilisation d'un canal d'écriture. Les signaux
  privés d'un `.ex5` restent inconnus : aucun trade contrefactuel inventé.

## Acceptation

Une fixture ajoute un quatrième robot sans changer le code. Les tests
démontrent l'attribution de sorties au bon robot, le traitement des données
manquantes, l'absence de fuite temporelle, la coexistence des deux budgets
et l'absence d'action MT5 même lorsqu'une pause est suggérée. Une lecture
ponctuelle de l'instance démo sous Wine valide le format du rapport, sans
en faire une preuve de performance ou d'efficacité d'une pause.
