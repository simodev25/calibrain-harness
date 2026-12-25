# Vérification de l’observateur du risque — 22 décembre 2026

- **Simulation locale :** ajout d'un quatrième EA par configuration seule.
  Les deux budgets restent bornés, un trade à l'heure exacte de révision
  ou après ne compte pas dans le score, une pause proposée ne modifie
  pas l'exposition constatée.
- **Rapprochement :** attribution par position, sans supposer que le magic
  de sortie est identique. Un stop d'origine absent, une cotation future
  ou une transaction incomplète ne donnent pas de R inventé. Un compte
  non conforme ou un historique indisponible ne donne pas un compte vide.
- **Lecture ponctuelle du prototype sous Wine :** compte OANDA TMS démo vérifié en EUR,
  une position du registre, aucun ordre en attente du registre. Les trois
  robots ont un nombre de clôtures insuffisant pour un score. Après usage
  du contexte TLS vérifié de Calibrain, la source calendrier était saine
  pour les trois profils. Aucun ordre, aucun réglage et aucun service
  permanent n'ont été modifiés ou démarrés.
- **Revue indépendante :** le contrôle du processus avant connexion ne
  garantit pas que le SDK n'ouvrira jamais MT5. La connexion directe a donc
  été retirée. Le livrable final lit une fixture ou un instantané normalisé
  fourni par une source autorisée ; aucune collecte directe n'est activée.
- **Suite Python :** `python3 -B -m pytest -q -p no:cacheprovider tests` :
  **2 152 réussis, 10 ignorés** dans la version finale, après copie en lecture
  seule des deux fichiers de recherche ignorés par Git dont la suite dépend.
  L'exemple hors ligne sort les trois robots et les deux budgets ; un lancement
  sans source renvoie `unavailable` et le code 2, sans tenter de lancer MT5.

Le contrôle valide la collecte et l'isolation, pas la rentabilité d'une
allocation ni l'efficacité des pauses sur les EA dont les signaux ne sont
pas accessibles.

## Corrections de la seconde revue

- Une sortie orpheline signale tous les robots candidats du symbole, quel
  que soit le magic de sortie. L'exposition ouverte exige le sens et le
  volume résiduel rapprochés. Un ordre sans stop ne peut pas publier un
  montant de risque fourni à tort par l'export.
- Les exports incohérents ont un statut `unavailable` sans recommandation.
  Un instantané ancien ou un recul d'horloge ne fait pas remonter le suivi
  dans le temps. L'horloge de suivi est contrôlée même sans calendrier.
- Un historique dont la complétude n'est pas déclarée, ou qui ne couvre pas
  la période depuis `since` jusqu'à la révision, ne donne aucun score ni
  ajustement. Les cibles neutres restent théoriques. **2,00 % partagé** est
  le scénario de référence ; 1,50 % reste un comparatif.
- Régressions reproduites avec des données synthétiques ; suite finale
  `python3 -B -m pytest -q -p no:cacheprovider tests` : **2 170 réussis,
  10 ignorés**. La fixture peuplée produit un rapport sans accès à MT5.
