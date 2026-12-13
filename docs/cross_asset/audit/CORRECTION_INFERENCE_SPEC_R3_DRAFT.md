# R3 — Plan de puissance sous sessions vérifiées (brouillon non exécuté)

**But :** évaluer le risque de faux verdict et la puissance d'un gain d'erreur de 5 % lorsque les symboles ne sont pas toujours observables. Ne pas réutiliser l'évaluation R2 comme cible d'ajustement. Ce fichier ne devient un préenregistrement qu'après empreinte d'un calendrier de compte complet et gel avant analyse de la nouvelle évaluation.

## Entrées bloquantes

1. Calendrier MT5 démo vérifié ([dossier](BROKER_CALENDAR_R3.md)), exact pour source(s), contrôles et cible. Conserver provenance, version et empreinte. Séparer données reçues en temps réel, historiques récupérés et indisponibilité non prévue.
2. Cadence M1 (distincte du pilote M5), horodatage et horizon/latence du contrat fixés avant test, chauffe exclue, aucun chemin de rendement passant par une fermeture.
3. Tableau de capacité : **93 jours → 2 092 blocs bruts de 64 minutes au mieux** ; après calendrier, compter séparément blocs disponibles sur horloge et décisions effectivement possibles sans chevauchement. Ne pas traiter des barres supplémentaires d'une même période dépendante comme des blocs indépendants. R2 retenait 3 072 blocs au point de puissance, pas une règle universelle.

## Qualification proposée

- Figer avant simulation : liste des profils, tailles admissibles, effets, méthode de comparaison, graine de développement et graine d'évaluation inédites. Les méthodes sont comparées sur les mêmes réplications. Utiliser le calendrier réel en UTC comme masque d'attente, sans transformer les absences imprévues en fermetures. Les exclusions de chauffe et d'horizon doivent être déterminées sans les rendements.
- Tester sous **gain nul et gain vrai frontière de 0,1 %** ; dépendance longue, fermeture admise, variance changeante et **perte contiguë** d'une séance en scénarios distincts. Sur le scénario positif, croiser un gain utile de **5 %** avec dépendance série + masque de fermeture, pour un candidat et une famille. Les abstentions comptent comme non-détection. Mesurer les faux verdicts par famille, pas seulement par règle active.
- Ne modifier ni la condition **borne supérieure simultanée ≤ 7,5 %** pour les profils nuls acceptés ni la condition **borne inférieure ≥ 80 %** sur la puissance utile. Prévoir au moins 1 000 réplications d'évaluation par profil comme R2, sauf protocole plus exigeant fixé avant exécution. Reporter les incohérences de couverture indépendamment de la puissance.
- Choisir la taille et la méthode sur développement seulement, évaluer une seule fois sur graine indépendante. Une méthode ne peut être candidate au marché que si ses deux critères passent et qu'elle tient dans les séances vérifiées sous le plafond. Sinon documenter un protocole plus efficace ou une cohorte plus longue à autoriser ; garder le `NO GO`, sans prolonger a posteriori.

Aucun calcul de puissance R3 ne peut être présenté comme calendrier-réel tant que l'entrée 1 manque. Aucun passage à `QUALIFIED` ni holdout scellé par ce brouillon.
