# Robot Gold Beaver 962/963 — résultats d'acceptation (MQL5 dans le testeur)

**Date :** 2026-12-08
**Statut : acceptation atteinte.** L'expert MQL5 reproduit **à l'identique** les
rejeux gelés des branches 962 et 963, avec et sans le filtre calendaire.

## Ce qui a été exécuté

- **Compilation** : `MetaEditor64.exe /compile:... /log` sous Wine, en chemin
  relatif (un chemin avec espace empêche la compilation). Résultat :
  `Result: 0 errors, 0 warnings`.
- **Testeur** : `terminal64.exe /config:research/ea_analysis/tester_beaver962963.ini`
  — GOLD.pro, M15, **1 minute OHLC**, dépôt 10 000, levier 1:100, **lot fixe 0,01**,
  du **2026.08.01 au 2026.12.01** (l'échauffement démarre en août ; l'expert ne
  trade que du 23 octobre au 1er décembre via `InpFrom`/`InpTo`).
- **Comparateur** : `compare_ea.py`, qui confronte le journal de décisions de
  l'expert aux traces de `replay_962` / `replay_963`, seconde par seconde.

## Résultats (comparateur, trace complète = entrée + chaque édition + sortie)

| Branche | Fenêtre | Bras sans filtre calendaire | Bras NFP/FOMC |
|---|---|---:|---:|
| 962 | 23–31 oct. 2026 | **7/7** | **6/6** |
| 962 | 3 nov.–1er déc. 2026 | **18/18** | **17/17** |
| 963 | 23–31 oct. 2026 | **1/1** | **1/1** |
| 963 | 3 nov.–1er déc. 2026 | **7/7** | **7/7** |
| **Total** | | **33 exactes** | **31 exactes** |

**`ok: True`** sur les huit comparaisons : aucune trace manquante, aucune trace
en trop, **aucune différence** de seconde, de prix, de nombre d'éditions ou de
motif de sortie.

- Bras **avec filtre calendaire** = critère d'acceptation : **31 traces
  produites, toutes identiques au rejeu** (rejeu = 30 exactes vs natif + l'achat
  connu du 26 octobre).
- Bras **sans filtre** : 33 traces, dont les trois extras exploratoires connus
  (26 oct., 28 oct. — FOMC, 6 nov. — NFP), tous reproduits exactement.

## Traces produites (31, bras NFP/FOMC)

**962 — octobre (6) :** 23 01:48:40 v (1 éd.), 26 00:00:40 a, 26 00:45:40 v (1 éd.),
27 14:00:40 a, 29 06:55:40 v, 30 01:01:40 v (1 éd.).
**962 — novembre (17) :** 03, 04, 05, 09, 10, 11, 12, 16, 18, 19, 20, 23, 24, 25,
26, 27, 30 (éditions simples : 04, 05, 09, 12, 16, 19, 26, 30).
**963 — octobre (1) :** 30 08:50:00 v, éd. 08:51:00 et 08:53:00, sortie sl 08:57:40.
**963 — novembre (7) :** 05 01:31 a (1 éd.), 09 21:16 a, 10 17:21 v (2 éd.),
16 06:47 v (1 éd.), 18 01:24 v (1 éd.), 25 12:59 v, 30 00:26 a (sorties marché,
sauf une sl sur 963/oct).

*(a = achat, v = vente ; le détail complet est dans les CSV ci-dessous.)*

## Écarts

**Aucun.** La source de cotation étant le testeur lui-même, la bande de ticks
générée en « 1 minute OHLC » s'est révélée compatible avec l'hypothèse
`bull_low_first` des rejeux : les pivots H4 agrégés depuis les M1, les extrêmes
de veille, les franchissements à T−20 et les sorties de paliers tombent sur les
mêmes secondes et les mêmes prix.

## Preuves

- `research/ea_analysis/beaver/data/ea_runs/Beaver962963_Decisions_calendarON.csv`
  — SHA-256 `328dcc7a5e9966e3747097aada0ec86599af2cf0ad38147520c065a8d7177368`.
- `research/ea_analysis/beaver/data/ea_runs/Beaver962963_Decisions_calendarOFF.csv`
  — SHA-256 `180b4cd3b941580484323b8761fdbe5ab71128e4e0bdf79c77634083d82fde49`.
- Config testeur : `research/ea_analysis/tester_beaver962963.ini`.
- Source : `MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5` + `Journal.mqh`.

## Note d'exploitation

MT5 **sauvegarde et recharge automatiquement** les entrées du testeur dans
`MQL5/Profiles/Tester/Beaver962963.set`. C'est ce fichier qui gouverne
`InpCalendar` lors d'un run ; il faut donc le modifier (ou le supprimer) pour
changer de bras, indépendamment de la valeur par défaut compilée.

## Rappel des divergences non résolues (hors périmètre d'acceptation)

Restaient hors périmètre, donc non portées et non comptées : les stops 3/10
(987/988/989), la famille Hoggy 945–953, le micro-lot 909, l'assemblage Combo et
la marge partagée. Les trois inconnues (26 octobre, réessai du 9 octobre, pose
hors heure 987/988) ne sont jamais « rattrapées » par une exception : le 26
octobre est un extra attendu et listé.
