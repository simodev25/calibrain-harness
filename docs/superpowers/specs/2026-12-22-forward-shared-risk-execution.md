# 2 % dynamiques partagés — garde des entrées MT5 démo

## But

Appliquer aux **nouvelles entrées** des trois Forward le scénario de référence
de la Vigie, sans transformer la Vigie en exécuteur. Compte strictement
`OANDATMS-MT5:62644067` démo. Le 2 % est un budget théorique réservé aux
stops ; ce n'est pas une garantie de perte ni un objectif FTMO.

## Approche

Ajouter un garde commun au trajet d'entrée des trois EA, avant toute requête
au courtier. Chaque EA reste seul responsable de son entrée et de ses sorties.
Le garde sérialise la réservation entre graphiques et recoupe les positions et
ordres déjà acceptés sur le **même compte, même terminal**. Une simple lecture
du panneau ou une baisse de `InpRiskPercent` par EA ne garantit pas la somme.
Ne pas faire trader silencieusement les EA non inscrits ou des `.ex5` fermés ;
ils sont hors du contrôle de ce garde, ce qui doit rester visible.

- Une allocation versionnée et fraîche donne les cibles par EA. Le profil de
  départ proposé est **neutre : 2 % / 3** tant qu'il n'y a pas d'historique
  attesté, marqué comme tel. Aucun score n'est déduit de l'export actuel.
  Une recommandation de « pause » reste indicative en V1.
- Réserver le risque au stop en EUR, marge de prix comprise, avant envoi ;
  arrondir les lots vers le bas et refuser si aucun lot valide ne rentre.
  Les deux ordres d'entrée de l'EURUSD comptent tant que leurs annulations
  respectives ne sont pas confirmées. Ne pas supposer que deux ordres opposés
  s'annulent atomiquement. Un résultat incertain conserve la réservation.
- Identité, fichier, historique broker ou verrou non vérifiables : **pas de
  nouvelle entrée**, mais laisser les positions existantes, stops, objectifs,
  sorties horaires et annulations prévues fonctionner. Aucun secours à 1 %
  par robot en mode partagé. Remettre en état les réservations après reprise
  avant d'autoriser une entrée ; pas d'instance d'exécution doublée.
- Le mode historique des EA reste inchangé lorsqu'il est explicitement choisi.
  Aucun déploiement du nouveau mode avant validation sur copies et approbation
  de la bascule. Ne pas activer ce mode par un simple redémarrage.
