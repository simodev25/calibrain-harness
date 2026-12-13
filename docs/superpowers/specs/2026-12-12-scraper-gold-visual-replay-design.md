# Scraper Gold — replay visuel historique

Le replay Backtest de Scraper Gold doit permettre d'examiner le même cycle de
vie visuel que celui de Jev : entrée, niveaux SL et TP, modification du SL,
sortie, P&L réalisé par trade et cumulé. On réutilise le graphique et son
curseur, pas les prévisions de Jev. Dans le rejeu actuel, déduire les entrées à
partir des trades déjà clôturés perd les positions encore ouvertes, les
niveaux et l'heure des modifications. Ajouter des champs au seul rapport ne
suffit donc pas ; on archive les événements du moteur dans leur ordre exact.

Le replay reste une simulation, sans appel de modèle ni ordre MT5. Les dates
UTC sont choisies librement dans l'historique disponible, pour GOLD.pro M15
et de 1 à 93 jours terminés par run. Aucun prix ni résultat ultérieur ne doit
apparaître au curseur avant son horodatage. Les anciens runs restent lisibles,
mais doivent être relancés pour obtenir les nouveaux détails.

Pour Scraper Gold, Play cadence les bougies affichées et non les événements
isolés ; les flèches restent à la granularité des événements. Le calcul d'un
run ne déplace pas le curseur vers la fin. On peut mettre en pause, reprendre
ou relancer la lecture depuis la fin. Le comportement de Jev/Laya est conservé.
