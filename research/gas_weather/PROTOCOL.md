# X22 — révision de prévision météo et gaz naturel US : protocole gelé

Gel local le **6 décembre 2026**, avant toute extraction de prix ou calcul de rendement. Aucune donnée de marché du gaz n'a été consultée pour écrire ce protocole. Une seule règle, une seule fenêtre, un seul horizon. Aucune recherche de seuil sur la période de test.

## Question

Quand une nouvelle prévision météo opérationnelle devient **plus froide** que la précédente sur les mêmes dates à venir, le prix du gaz naturel américain monte-t-il encore **après** que le fichier est devenu public — assez pour couvrir les frais ? Le second objectif, aussi important, est **négatif** : le mouvement avait-il déjà eu lieu **avant** la publication ?

## 1. Population et sources

- Instrument exécuté : `NATGAS.pro`, CFD du compte **démo OANDA TMS**, lecture seule. Prix bid/ask natifs uniquement ; pas de bougie comme substitut de prix exécutable.
- Météo : archive opérationnelle **NOAA GEFS v12**, jeu `pgrb2ap5` (0,5°), membre **moyenne d'ensemble `geavg`**, champ **température à 2 m (`TMP:2 m above ground`)**. Bucket ouvert `noaa-gefs-pds` (us-east-1). Cycles utilisés : **12Z uniquement**.
- Heure de publication : `Last-Modified` de l'objet S3 **de chaque fichier de champ réellement nécessaire**, jamais l'heure d'initialisation du cycle. Le fichier `.idx` donne l'offset d'octet du message `TMP:2 m` ; on ne télécharge que ce message.
- Pondérations régionales : ensemble **fixe** de points CONUS, poids documentés à partir d'une source publique de consommation de gaz pour le chauffage (ou, à défaut explicitement nommé, population). Fichier figé, non réévalué sur les prix.

## 2. Signal

- Cible : jours calendaires américains `+1 … +7` après le cycle.
- Température journalière approchée par la **moyenne des quatre heures synoptiques** (18Z, 00Z, 06Z, 12Z locales UTC) au point considéré, aux échéances de prévision correspondantes.
- `GWHDD = Σ_poids w_i × max(0, 18,3 °C − T_moyenne_i)` sur la fenêtre `+1…+7`.
- Révision `Δ = GWHDD(cycle aujourd'hui) − GWHDD(précédent cycle 12Z)`, mêmes dates cibles. `Δ>0` = plus froid.
- Un cycle est **inutilisable** si un fichier requis manque, si un `.idx` ne contient pas le champ, si une valeur est non finie, ou si l'horodatage de publication est incohérent (voir §5).

## 3. Entrée, sortie, coûts

- **Heure d'entrée** : `T_release` = maximum des `Last-Modified` des fichiers requis, **plus 5 minutes** de marge de traitement. Entrée au premier tick bid/ask strictement après `T_release` (tolérance 10 s ; au-delà, la fenêtre est inconnue, jamais imputée).
- **Action** : achat si `Δ ≥` seuil haut, vente si `Δ ≤` seuil bas. Aucune autre condition.
- **Sortie** : premier tick bid/ask à `T_entrée + 2 h` (tolérance 10 s).
- **Coûts** : base = côtés exécutables (achat ask / vente bid, liquidation opposée) + 0,5 pb de glissement par jambe. Stress = délai 2 s, 1 pb de glissement par jambe + 1 pb de frais aller-retour. Unité : points de base par signal ; 1 pb = 1 USD par 10 000 USD de notionnel.

## 4. Seuil, partitions, témoins

- Seuil : quantile **80 % des |Δ|** calculé **uniquement** sur les hivers d'apprentissage disposant de variables. Appliqué tel quel en test.
- Apprentissage : hivers **2018-19 à 2021-22**. Test : hivers **2022-23 à 2024-25**. Saison de chauffage = 1ᵉʳ novembre → 31 mars, dates américaines. Aucun réglage sur le test.
- Témoins, mêmes dates et mêmes coûts : (a) **abstention** = 0 ; (b) **momentum au même horaire** = sens du rendement milieu sur `[T_release − 2 h, T_release]`, même fenêtre de détention ; (c) contrôle descriptif **dérive avant publication** = rendement milieu sur `[T_release − 2 h, T_release]` pour les jours X22 sélectionnés, qui mesure si le mouvement est déjà payé.

## 5. Intégrité des horodatages

- Le `Last-Modified` d'un objet S3 atteste l'écriture de **cet** objet. Il est considéré valable sauf si l'objet montre des signes de réécriture (horodatage postérieur de plus de 48 h au cycle). Ces cycles sont **écartés et comptés**, jamais corrigés à la main.
- On ne se sert jamais d'un fichier `.idx` d'un cycle pour un autre cycle. On ne remplace pas un champ manquant par un lead voisin.
- Toute séance sans cotation gaz dans la fenêtre d'entrée ou de sortie est **inconnue**, pas nulle.

## 6. Décision

Critères fixés à l'avance, sur le **test** :

1. couverture : ≥ 400 cycles de test avec variables, ≥ 90 % cotables, et ≥ **80 signaux** X22 dont les deux jambes sont cotées ;
2. **économique** : le net moyen par signal (base) est **positif**, borne basse d'un IC à 95 % par blocs de semaines > 0, et supérieur à l'abstention **et** au témoin momentum, et encore positif sous stress ;
3. **anti-anticipation** : sur les jours sélectionnés, le rendement avant publication ne porte pas l'essentiel du mouvement — le gain net post-publication ne doit pas disparaître une fois la dérive pré-publication prise en compte comme borne de contrôle.

Si le critère de couverture échoue → **indéterminé**. Si l'économique échoue ou si le mouvement est déjà dans la dérive pré-publication → **ne pas retenir**. Un échec ne réfute pas que la météo influence le gaz ; il écarte cette règle et cette fenêtre d'entrée.

## 7. Témoins de réfutation cités

- Révision GEFS ≠ surprise : d'autres modèles et les fichiers GEFS progressivement publiés peuvent déjà l'impliquer.
- Prix d'un CFD démo ≠ fill garanti ; heures de séance et roulement non observés.
- `geavg` est la moyenne d'ensemble de la **température** ; le HDD appliqué à la moyenne n'est pas exactement le HDD moyen attendu.

Sources conceptuelles : [EIA, facteurs de prix du gaz](https://www.eia.gov/energyexplained/natural-gas/factors-affecting-natural-gas-prices.php) ; [NOAA GEFS / NODD](https://registry.opendata.aws/noaa-gefs/).
