# EUR/USD à une heure — Jev, signaux inter-marchés et FlyTrader

**But approuvé :** demander une prévision à Jev, puis mesurer séparément l'apport des autres symboles et d'un signal directionnel de FlyTrader. Le modèle simple et la fréquence de hausse par heure restent des témoins, pas des substituts à Jev. La seule cible est `Last(EURUSD.pro, t+60 min) > Last(EURUSD.pro, t)` ; égalité = pas de hausse. Pas de conclusion sur l'amplitude, les sorties, les ordres ou le P&L.

**Découverte :** du 13 juillet au 27 septembre 2026 UTC. Rendements déjà observables sur 15, 60 ou 240 minutes de GBP/USD, USD/JPY, USD/CAD, USD/CHF, de l'or et du Brent ; les deux matières premières constituent des groupes séparés. Regarder la corrélation décalée, mais choisir sur le gain Brier d'une validation chronologique locale contre EUR/USD seul. Retenir au plus un couple symbole/durée par groupe, au moins quatre semaines de gain sur les six dernières semaines de découverte et un gain moyen positif, avec un départage déterministe. Aucun regard sur le lot final pour choisir les symboles, durées et coefficients. Si aucun signal n'est admissible, conclure sur ce blocage sans consommer d'appels.

**FlyTrader :** reprendre l'olfaction, la valence et l'apprentissage par dopamine de FlyTrader `4ae5c12`. Remplacer le retour de trade par une récompense directionnelle (+0,01 hausse, −0,01 sinon) rendue disponible après l'horizon d'une heure ; aucune récompense manquante imputée. L'adaptation voit les rendements EUR/USD et inter-marchés que reçoit le bras B. Elle ne prétend pas reproduire le bot Solana ou transformer un score de sortie en probabilité. Figer les paramètres et l'état final après la découverte ; pas d'apprentissage ni de mise à jour de la mémoire sur le lot final. Envoyer la valence comme un score borné, pas comme une probabilité.

**Évaluation :** du **19 octobre au 4 décembre 2026 UTC**, sept semaines, 42 créneaux réservés. Fixer six créneaux par semaine : lundi 09 h, mardi 11 h, mercredi 09 h et 15 h, jeudi 13 h et vendredi 15 h UTC. Uniquement des barres Last M15 closes et contiguës, entrées alignées par heure UTC, aucun horizon chevauché, aucune fenêtre de remplacement. Vérifier l'horloge du courtier avant et après le changement d'heure ; écarter un manque de données en commun. Certaines dates ont été utilisées par d'autres études, pas pour entraîner ou choisir ces variantes. N'envoyer à Jev ni date absolue, ni barres futures, ni accès web, actualités ou calendrier. Ce test rétrospectif n'est pas une validation prospective.

| Bras | Ce que reçoit Jev |
|---|---|
| A | EUR/USD et heure de séance : probabilité de hausse à 60 min + une raison |
| B | Dossier A + signaux inter-marchés retenus |
| C | Dossier B + score directionnel FlyTrader |

**Appels :** `typesafe/jev-1.14-20261014` uniquement ; une seule question directionnelle identique et même modèle/configuration pour les trois bras. Maximum 126 appels principaux et sept renvois strictement identiques de A (premier créneau admissible de chaque semaine, réservé dès le gel), soit **133 tentatives**. Réservation unitaire au plus **11 011 µUSD**, plafond **1 464 463 µUSD** ; ce n'est pas une estimation du coût réel. Sans retry ni fallback, journal dédié, arrêt sur identité ou prix non conforme. En dessous de 36 fenêtres à dossiers complets sur six semaines, ne pas lancer les appels.

**Jugement :** Brier (plus bas = meilleur) sur les mêmes triplets complets. Comparaisons principales B versus A, puis C versus B ; C versus A et les témoins locaux en complément. Rapporter l'ampleur des variations aux renvois identiques. Résultat encourageant seulement avec ≥36 triplets, ≥6 semaines, ≥8 issues de chaque classe, gain absolu de Brier ≥0,002 et borne basse de l'intervalle apparié hebdomadaire à 95 % strictement positive. Si un bras amélioré ne dépasse pas aussi le témoin par séance, le dire : amélioration relative à Jev seulement. Ce pilote ne peut pas justifier une mise en production.

**Exclusions :** aucune opération sur un compte autre que l'OANDA TMS démo vérifié, aucun ordre, aucun changement Jev/Auto-trade, aucun déploiement, fusion ou push.
