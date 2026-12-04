# Mini-tableau de bord du P&L du replay

Afficher, sous le replay d’un run, la courbe du P&L net cumulé et quatre indicateurs : net, drawdown maximum, trades clôturés et taux de réussite. Ce récapitulatif est visible sans ouvrir le rapport détaillé, qui reste intact. Le mode aperçu de prix ne l’affiche pas.

**Approches :** rendre visible le rapport complet donnerait seulement un bilan de fin de run. L’option retenue alimente le tableau avec les événements déjà visibles au curseur ; elle fonctionne pendant le run et recule avec la frise. Aucun nouvel appel réseau ni changement des données du run.

Les mesures portent sur les sorties chiffrées de la stratégie originale et restent en R (unité de risque), avec une courbe en escalier et une ligne zéro. Les sorties indéterminées sont signalées, pas comptées comme gains, pertes ou zéro. Sans sortie chiffrée, afficher le compteur à zéro et les mesures indisponibles. L’axe temporel n’avance pas au-delà du curseur.
