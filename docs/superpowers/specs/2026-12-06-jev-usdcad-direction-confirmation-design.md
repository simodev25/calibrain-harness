# EUR/USD à une heure — confirmation du signal USD/CAD

**But :** confirmer ou infirmer, sur un lot neuf, si le mouvement d'USD/CAD sur l'heure écoulée améliore la prévision de hausse d'EUR/USD à une heure, au-delà de Jev seul et des références simples. FlyTrader est écarté de ce test. Aucune conclusion sur l'amplitude, les sorties, le P&L ou la rentabilité.

**Contexte :** le pilote du 19 octobre au 4 décembre 2026 a montré un gain de Brier de Jev + USD/CAD sur Jev seul (+0,00605, intervalle entièrement positif), mais Jev restait derrière la fréquence par heure et le modèle local. Ici on teste la même règle gelée sur des dates différentes, sans la retoucher.

**Lot réservé :** **du 5 janvier au 30 mars 2026 exclusif, UTC** (12 semaines, dernière séance vendredi 27 mars). Période non utilisée par les études directionnelles Jev/inter-marchés précédentes. Aucun déplacement ou prolongement selon les résultats ou la couverture.

**Signal gelé :** repris à l'identique du pilote — **USDCAD.pro**, rendement log des 60 dernières minutes, normalisé par centre `−0,09069374477880555` et échelle `6,573719330814375`, z-scores écrêtés à ±3. Aucune nouvelle sélection de symbole, de durée ou de normalisation. L'or et le Brent ne sont pas réexaminés.

**Créneaux figés :** 10 par semaine, 12 semaines, 120 créneaux. Jours ouvrés et heures UTC fixes : lundi 08 et 11, mardi 09 et 13, mercredi 09, 11 et 15, jeudi 13, vendredi 09 et 15. Uniquement des clôtures Last M15 closes et contiguës ; aucun chevauchement d'horizon ; aucune fenêtre de remplacement. Vérifier l'horloge du courtier avant et après le changement d'heure. Une donnée manquante retire la fenêtre, sans imputation.

**Références sans Jev :** fréquence de hausse par heure, lissée de Laplace, apprise sur **2025-09-01 à 2026-01-05** (fenêtre d'entraînement antérieure, séparée) ; et modèle local `ctb.forex_direction` (EUR/USD seul, six variables) entraîné sur la même fenêtre. Ces références n'utilisent aucune issue du lot réservé.

**Bras Jev :**
- **A :** dossier EUR/USD seul — rendements 15/60/240 min, RMS 4 h, heure de séance, fréquence de hausse de référence ; question binaire identique (Last strictement supérieur dans 60 minutes).
- **B :** dossier A augmenté du rendement normalisé USD/CAD 60 min.

Même modèle `typesafe/jev-1.14-20261014`, une seule question, même configuration. Dossiers sans date absolue, sans niveau spot, sans label.

**Appels :** maximum **252 tentatives** (120 × 2 bras + 12 renvois identiques de A, un par semaine). Réservation unitaire **11 011 µUSD**, plafond **2 774 772 µUSD**. Sans retry ni fallback, journal dédié, arrêt sur identité non conforme ou prix hors borne. En dessous de **100 fenêtres appariées sur 10 semaines**, ne pas lancer les appels.

**Jugement (Brier, plus bas = meilleur), intervalles appariés par semaine UTC à 95 % (5 000 tirages, graine 23) :**
- **Primaire :** B − A, gain ≥ 0,002 et borne basse strictement positive.
- **Secondaire :** B − fréquence par heure et B − modèle local, gain > 0 au point estimé et borne basse strictement positive.
- **Confirmation complète** (déclenche un backtest Bid/Ask avec frais) seulement si B bat A **et** les deux références : gain > 0 et borne basse > 0 pour les trois.
- **Battre Jev seul sans battre les références** = meilleure information pour Jev, pas de changement de trading.
- **Ne pas reproduire le gain sur Jev seul** = arrêt de la piste.

Rapporter la stabilité des renvois identiques et la couverture. Aucune opération hors OANDA TMS démo vérifié, aucun ordre, aucun changement Jev/Auto-trade/moteur, aucun déploiement, fusion ou push.
