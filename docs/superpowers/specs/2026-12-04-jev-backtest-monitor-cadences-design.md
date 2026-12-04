# Backtest Jev — mêmes cadences que le Monitor

Le choix du Backtest doit proposer **M1, M5, M15 et H1**. Le choix reste local au run, sans changer le Monitor, les réglages live ou Auto-trade. Le style et le graphique de replay existants sont conservés.

## Approches

- Changer seulement l’échelle graphique : utile en relecture, mais ne permet pas de faire décider Jev plus ou moins souvent. Hors périmètre de cette demande.
- Ajouter des profils indépendants au Backtest : introduirait deux définitions d’une même cadence.
- **Choix approuvé :** utiliser les cadences et profils de référence du Monitor (`TF_PROFILES`), dans un manifeste de simulation isolé. Reprendre le profil actif si la cadence sélectionnée est déjà celle du Monitor, comme aujourd’hui. Les profils par défaut proposent des horizons de 30 min, 2 h, 4 h et 12 h, respectivement.

## Contrat

- Un run M1 accepte au plus **7 journées UTC complètes**, dates inclusives. Les autres cadences gardent la limite actuelle de 93 jours. Ne jamais raccourcir silencieusement les dates ; expliquer le blocage avant l’aperçu et le contrôler aussi côté serveur.
- Le calcul de couverture, les instants candidats et le plafond d’appels se fondent sur la cadence sélectionnée. L’aperçu reste gratuit et tout changement de cadence invalide l’estimation. Aucun élargissement des plafonds serveur.
- Préparer suffisamment de bougies M1 clôturées avant la période, sans compter la fenêtre de préparation dans les appels. Borner le volume de données M1 importées et conserver le refus des plages temporelles ambiguës ou non vérifiées.
- Le replay suit les bougies de la cadence du run sans dupliquer les M1 déjà archivées. Les H1 courants ou incomplets ne sont pas dévoilés. Aucun coût de relecture.
- Ni changement du graphique live, ni nouveau style ou dépendance. Vérification en local sans appel payant ni déploiement.
