# Identification des niveaux par branche — plan d’expérience

**But :** séparer l’erreur d’arrondi du mauvais pivot et du mauvais moment. Ne pas optimiser le résultat financier.

**Périmètre :** GOLD.pro M15, Combo Scalper (38), 3–30 novembre puis 1–4 décembre 2026 ; octobre sert à initialiser les fenêtres. Sources de lecture locales uniquement. Pas de terminal, d’ordre, de décompilation ou de commit. Travailler sur la branche existante : les données et outils d’audit sont locaux et non suivis.

**Choix :** (1) réutiliser les pivots déjà identifiés et inférer l’intervalle de coefficients compatible avec chaque niveau au centime ; (2) comparer la sélection récente, la distance au côté exécutable, le suivi d’un pivot mémorisé à la clôture de M5/M15, et le choix du plus extrême dans la bande. Écarter l’option qui choisit le pivot le plus proche de **l’ordre natif** en production : c’est une mesure de couverture, pas une prévision. Auditer séparément les sorties déjà déclarées « complètes » pour préserver les contre-exemples.

- [x] Tester `coefficient_bounds`, `fit_ppb` et `project` sur des cas construits (arrondi au demi-centime, répétitions et observations incompatibles), puis implémenter après échec attendu.
- [x] Rejouer dans `pivot_coefficients.py` avec les mêmes pivots et horloges ; consigner dans le JSON les accords par niveau, par seconde et dans les deux périodes, ainsi que les cas hors couverture.
- [x] Auditer l’écart autonome et les branches 987–989, préciser les hypothèses réfutées dans `REGISTRE_PREUVES.md` et corriger les affirmations non démontrées de `BRANCHES.md`.
- [x] Tester l'effet autonome des retraits de marge et les contrôles négatifs pour les branches au marché. Après revue : recouvrement correct des intervalles d'arrondi et régression du timer avant minuit ; les décomptes n'ont pas changé. Baliser explicitement la portée du flux de cotations synthétique.

**Conditions de validation :** pas de fuite des niveaux cibles dans la génération ; pivots confirmés uniquement ; horodatage broker, en centimes ; les répétitions ne pèsent pas davantage dans la calibration ; l’attribution des doubles reste partielle et doit être signalée ; décembre déjà exploré, mais aucun ajustement de coefficient sur décembre. Une égalité à 100 % sur ces seules observations ne vaudrait pas preuve universelle du code. 

**Ruling :** l'analyse demeure sur la branche existante et sans commit. `REGISTRE_PREUVES.md` remplace le nom provisoire du rapport afin de distinguer les verdicts conditionnels et autonomes ; les anciens JSON sont conservés lorsque le code a évolué.
