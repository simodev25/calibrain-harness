# Gold — analyse des dernières entrées réelles

**16 décembre 2026.** Lecture seule : aucune écriture, aucun ordre, aucune
modification de production. Ce document compare les entrées Gold réellement
passées au rejeu du moteur sur la même fenêtre.

## 1. Les entrées réelles, une par une

Sept entrées depuis le 17/11 (source : deals MT5, `GOLD.pro`) :

| date | sens | entrée | sortie | motif | résultat | risque (entrée→SL) | R |
|---|---|---:|---:|---|---:|---:|---:|
| 11-17 14:50 | sell 0,01 | 3864,59 | 3873,85 | `[sl]` | −8,52 | 8,91 | −1,04 |
| 11-23 01:05 | sell 0,068 | 3592,10 | 3612,12 | `[sl]` | −125,36 | 19,90 | −1,01 |
| 12-09 15:18 | buy 0,1 | 3812,66 | 3812,95 | manuel | **+2,63** | — | — |
| 12-14 10:18 | sell 0,1 | 3685,83 | 3695,20 | `[sl]` | −88,12 | 9,35 | −1,00 |
| 12-15 17:54 | buy 0,1 | 3714,56 | 3704,61 | `[sl]` | −93,44 | 9,76 | −1,02 |
| 12-16 09:21 | sell 0,1 | 3653,94 | 3660,34 | `[sl]` | −60,39 | 6,05 | −1,06 |
| 12-16 09:21 | sell 0,1 | 3653,94 | 3664,01 | `[sl]` | −95,01 | 10,00 | −1,01 |

**Total : −468,21 USD.** Six pertes sur sept, **chacune exactement −1 R** — la
signature d'arrêts touchés les uns après les autres, pas d'un mauvais
dimensionnement.

Détail qui saute aux yeux : le **12-16 à 09:21, deux ordres différents se
remplissent au prix identique 3653,94** et sont tous deux arrêtés dans les treize
minutes.

## 2. Le rejeu, sur la même fenêtre, dit l'inverse

| | trades | gagnants | R/trade | total |
|---|---:|---:|---:|---:|
| rejeu 2026 complet | 356 | 77 % | +0,82 | **+245 R** |
| **rejeu 01/11 → 16/12** | **79** | **80 %** | **+0,55** | **+43 R** |
| **live réel 17/11 → 16/12** | **7** | **14 %** | **−0,86** | **−6 R** |

Deux écarts, tous les deux énormes :

1. **L'activité.** Le rejeu prend **79 trades** sur la fenêtre ; le live en a pris
   **7**. Un facteur 11.
2. **Le résultat.** 80 % de gagnants dans le rejeu, **14 % en réel**. Sept trades
   perdants sur sept (hors le seul fermé à la main).

Avec un taux de réussite de 80 %, la probabilité d'obtenir ≤ 1 gagnant sur 7 est
inférieure à 0,01 %. **Le live ne se comporte pas comme le rejeu.**

## 3. Pourquoi — l'état du moteur live

Le moteur n'est pas dans un état sain. Relevé dans la base :

- **redémarrages** de la boucle : **52** le 13/12, **20** le 14/12, 6 le 15/12, 8 le 16/12 ;
- **avertissements `decision slot(s) missing from the warm-up rows`** : **65** le
  14/12, 16 le 15/12 — les créneaux de décision n'ont pas leurs données de chauffe ;
- **`model_blocked [stale_quote]`** : cotations rejetées, avec des âges allant
  jusqu'à **42 768 s — 11,9 heures** ;
- **`model_drift — drift detected on big_move, direction, long_bracket,
  short_bracket; action: base`** : le modèle dérive et retombe sur sa base.

Autrement dit : **le moteur live décide sur des données périmées ou incomplètes,
et redémarre en boucle.** C'est l'explication la plus probable de l'écart — pas
une défaillance du signal.

## 4. État à l'instant

- **0 position** Gold. **2 ordres en attente** : buy stop 3744,96 (+224 bp) et
  sell stop 3643,12 (−54 bp). Or à **3662,76**.
- Trois des cinq ordres du cycle (refs 1, 2, 3) ont été consommés — refs 1 et 3 ce
  matin, ref 2 le 15/12.
- Auto-trade **ON**. L'univers vient de passer à **23 symboles** (16/12 09:41),
  ce qui a redémarré le moteur.

## 5. Ce qu'il faut en retenir

- **Ce n'est pas un verdict sur le moteur.** Sept trades ne prouvent rien sur le
  signal.
- **C'est un verdict sur l'exécution live.** Le rejeu et le live divergent d'un
  facteur 11 en activité et de 80 % à 14 % en réussite : le moteur live ne
  reproduit pas le moteur testé. Tant que ce n'est pas réglé, aucun résultat live
  de Gold n'est interprétable.
- **La cause probable est identifiée et mesurable** : données de chauffe
  manquantes, cotations périmées, redémarrages en boucle.
- **À faire avant tout réglage du modèle** : rendre la boucle stable et les
  données fraîches, puis re-mesurer l'écart rejeu/live sur une fenêtre propre.
