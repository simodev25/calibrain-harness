# Backtest Jev — récupération du calendrier historique local

## Choix approuvé

Les décisions live déjà enregistrées contiennent parfois le contrôle de calendrier réellement vu par le terminal. Réutiliser ces contrôles, gratuitement et en lecture seule, plutôt qu’inventer un calendrier après coup. Une API historique point-in-time pourrait compléter une période sans observations locales, mais aucun fournisseur, accès ou abonnement externe n’est inclus.

## Comportement

- Exporter les observations d’un instrument exact, d’un compte/marché et d’une plage UTC donnés, depuis le journal SQLite ouvert en lecture seule. La commande écrit un **nouveau fichier** au format `CTB_BACKTEST_CALENDAR_ARCHIVE` existant et annonce la couverture obtenue. Elle n’écrit ni dans le journal source, ni dans les réglages, ni dans les runs déjà enregistrés.
- Chaque intervalle porte la source et l’heure de constat. Le début ne peut précéder ni le timestamp de décision enregistré ni l’heure du contrôle de calendrier (`fetched_at + age_s` quand présente), arrondie vers le futur à la milliseconde. Une observation ne peut pas éclairer le même chandelier si elle a été produite après sa clôture.
- Réutiliser au plus **15 minutes après le constat**, sans franchir la fraîcheur (`MAX_AGE_S`), la fenêtre de couverture du flux (`WINDOW_S` de marge), le prochain contrôle même invalide, ou la prochaine frontière d’un événement connu qui changerait le statut. Un blocage observé ne devient pas automatiquement un état clair à `resume_after`. Un état invalide, des données incohérentes, une ambiguïté ou un trou laissent le veto en place.
- L’archive indique qu’il s’agit d’observations locales échantillonnées, pas d’une source exhaustive. Ne pas importer les résultats de transactions ni les réponses Jev. N’utiliser que les contrôles du marché exact demandé ; aucun basculement automatique vers un autre compte.
- L’aperçu d’un nouveau run distingue les instants couverts, bloqués et inconnus. Le manifeste fige les lignes importées ; une modification ultérieure du fichier n’altère pas les runs en cours ou terminés. Les autres filtres de la stratégie restent identiques.
- Vérification de référence : `EURUSD.pro`, 27 novembre–3 décembre 2026 ; vérifier notamment le 2 décembre à 12:00 UTC sans utiliser le contrôle enregistré à 12:00:03, et signaler les périodes non couvertes. Aucun Jev payant, aucun abonnement et aucun redéploiement sans demande.
