# Qualité des données — audit indépendant du 12 décembre 2026

**Les archives sont utilisables pour la recherche historique sous une horloge modélisée. Elles ne prouvent pas la qualité des réceptions en temps réel.** Consultez le [journal de mesures avant](independent_20261212/data_before.json) et [après](independent_20261212/data_after.json), qui donne les effectifs, bornes, empreintes OHLC et trous de chaque symbole. Aucun identifiant de compte ni secret n'y figure.

## MT5 OANDA TMS démo : source et classes

Le vrai pont a confirmé `demo` et `read_only` avant accès au catalogue. L'identité a été vérifiée après chaque page. Sur le 10 décembre 22:00 → 11 décembre 22:00 UTC : **2 236 M5** sur huit symboles, **275 clôtures communes** ; second passage incrémental : **0** réinsertion et pas d'erreur de collecte. Le premier tour a dénombré **46 RPC applicatifs** après contrôle initial : 19 comptes, 3 catalogues, 8 métadonnées de symbole, 16 pages de bougies. Mesures, pas un SLA : 0,869 s / 0,795 s avant, 0,803 s / 0,679 s après. Le pont indique **Europe/Warsaw** et le stockage est UTC. Le compte n'a pas été modifié ; si l'adaptateur utilise `symbol_select` (`ctb/broker/mt5_bridge.py:112–120`), il s'agit de visibilité du symbole, pas d'un ordre ni d'une modification de stratégie.

| Classe / libellé du broker | Symboles | M5 sur 24 h | Observation / limite |
|---|---|---:|---|
| FX : EUR/USD, GBP/USD et USD/JPY | `EURUSD.pro`, `GBPUSD.pro`, `USDJPY.pro` | 287 / 284 / 287 | Devise de résultat USD, USD, JPY ; `trade_calc_mode=0` chez le broker alors que le registre de recherche les étiquette `CFD`. Cela ne qualifie pas leur nature juridique. GBPUSD : interruption interne unique de **15 minutes** ; sans calendrier exact, ne pas la classer comme panne. Exposition USD commune, aucune preuve d'indépendance économique. |
| Métaux : Gold Spot / Silver Spot | `GOLD.pro`, `SILVER.pro` | 275 / 275 | Métadonnées du courtier : USD, mode 4, expirations nulles ; deux flux distincts. « Spot » est le sous-jacent affiché, pas un flux de métal au comptant indépendant. |
| Indices référencés sur E-mini Nasdaq 100 / S&P 500 | `US100.pro`, `US500.pro` | 276 / 276 | Mode 4, USD, expiration 0 : ne pas traiter comme les contrats futures CME numérotés ni les indices cash. Roulement et ajustement non attestés. |
| Énergie référencée sur WTI NYMEX | `OILWTI.pro` | 276 | Mode 4, USD, expiration 0. Aucun calendrier de roll, écart entre contrats ou vérification de split n'est persisté. |

| Archive publique | Début (ouverture) → fin (clôture) UTC | Barres | Clôtures synchrones sur tous les flux de l'archive |
|---|---|---:|---:|
| LLM M5, 5 symboles | 19 oct. 00:00 → 16 nov. 00:00 | 27 720 | 5 488 |
| PoC M5, 8 symboles | 16 nov. 00:00 → 11 déc. 22:00 | 44 281 | 5 393 |
| Suivi M15, 8 symboles | 14 sept. 00:00 → 11 déc. 22:00 | 48 405 | 5 940 |

Contrôles agrégés avant/après : **120 406 lignes** distinctes dans leur archive, zéro null, zéro enveloppe OHLC/horloge invalide, zéro référence d'instrument orpheline, aucun flux entier aux mêmes OHLC et timestamps. Le décompte additionne trois bases, pas des observations indépendantes (cadences/périodes se recouvrent). **102 317 volumes réels à zéro** sur les trois archives ; **2 236/2 236** dans la collecte fraîche d'historique. Le volume réel ne doit pas être traité comme un volume d'échange complet ; le volume de ticks est distinct. Le code utilise des fréquences natives, ne resample pas une série journalière en intraday et n'impute pas les trous. Les plus longues interruptions atteignent **52 h 45** (indices), sans que l'audit leur attribue une cause. Un hachage de flux distinct exclut seulement la duplication exacte observée, pas les facteurs communs ou des permutations/transforms de flux.

## Autres fournisseurs et couverture

| Fournisseur / classes | Vérifié | Données manquantes / décision |
|---|---|---|
| U.S. Treasury, taux USD | Vrai XML public, effective 11 déc. 2026, 2/10/30 ans 4,74/4,88/5,26 %, pente **14 pb**. Publication inconnue, disponibilité = réception. Valeurs D1 d'observation seulement (`treasury.py:18–66`). | Aucun vintage ni surprise macro ; exclure des features historiques et des causalités d'annonce. Ne pas confondre niveau de taux (%) et changement (pb). |
| FRED/ALFRED : taux, macro, crédit, vol, dollar | Aucun adaptateur XASSET observé, clés/droits non exercés. Treasury n'est pas FRED. | `BLOCKED` pour données millésimées/horodatées ; ne pas substituer indice large/DXY ou répéter en M1. |
| Bybit, crypto ; Yahoo/OpenBB, actions/secteurs/futures/autres indices | Non intégrés au chemin XASSET exécuté ; pas de couverture empirique. | Provenance, cadence, ajustements, droits et restrictions à vérifier par fournisseur ; aucune extrapolation depuis MT5. |

## Fraîcheur, limites et reproduction

Zéro archive ni bougie rechargée en ≤45 s : collecte après clôture, donc **inapplicable comme taux de fiabilité réelle**. Le pilote existant est passé de source temporairement indisponible à connecté sans cotation fraîche pendant l'audit ; retour d'un RPC historique ne prouve pas la fraîcheur des cotations. Les fenêtres de réception **14 et 15 décembre, 08:00–10:00 UTC** sont futures à la date de l'audit. [Calendrier](BROKER_CALENDAR_R3.md) : Europe/Warsaw et l'observation du passage DST aident mais ne remplacent pas les sessions *quote/trade* exactes de chaque instrument, leurs jours fériés/exceptions et leur attestation. Sans ces preuves : pas de taux de trous sur bougies attendues, pas de séparation certaine fermeture/panne, ni qualification prospective.

Depuis `calibrain-harness`, `.venv/bin/python docs/cross_asset/audit/independent_20261212/data_check.py` profile les bases publiques en lecture seule ; `--remote` ajoute deux passes sur un journal jetable et le Treasury public. Les deux fichiers M5 sont d'anciennes archives sans schéma d'embargo, explicitement identifiées par nom ; l'archive M15 a zéro réservation. Aucun accès aux bougies réservées. `tests/cross_asset/test_independent_audit.py` vérifie disponibilité à l'import, rejets typés et fenêtre du compteur. Chronométrages et profils correspondent à cet état et pas aux services non redémarrés.
