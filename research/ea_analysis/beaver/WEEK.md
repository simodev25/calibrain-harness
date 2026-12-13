# Une semaine de Gold Beaver, ticket par ticket

> **Rectificatif :** le chiffre 57 ci-dessous compte des combinaisons heure/sens/prix distinctes. Le dernier passage contient **65 tickets stop**, dont 29 exécutés et 36 retirés. Voir l'[audit court](AUDIT_COURT.md) pour le chemin synthétique et le rapprochement exact ; le montant agrégé du premier rejeu ne constitue pas une reproduction.

Test du **2026.12.01 → 2026.12.06** (GOLD.pro M15, Mode 38 Combo Scalper, qualité d'historique **100 %**). Petit périmètre volontaire : **57 placements**, **33 trades**, **+945,71 $** (PF **4,39**, DD équité 1,47 %). Reproductible : [week.py](week.py), [results_week.json](results_week.json).

## Le pattern des niveaux

Chaque stop posé tombe sur l'**extrême des 96 M15 closes** (le plus haut/plus bas des 24 h), décalé de **1 ou 2 $ à l'intérieur** :

| Fenêtre d'ancrage | Niveaux reproduits |
|---|---:|
| 96 M15 (24 h) | **35 / 57 = 61 %** |
| **144 M15 (36 h)** | **40 / 57 = 70 %** |
| 192 M15 (48 h) | 31 / 57 = 54 % |

Sur 2022–25 le même modèle donnait 60 % ([NIVEAUX.md](NIVEAUX.md)) — cohérent. Les ratés restants réutilisent des **niveaux plus vieux** que 24 h (ex. le plus-bas de la semaine, 3570,99, réutilisé à **3571,99** deux jours plus tard).

## Ce que la semaine révèle : plusieurs brackets à la fois

Le run ne fait pas tourner **une** signature mais **plusieurs**, posées au même instant sur le même niveau :

| Signature (SL / TP) | Placements de la semaine |
|---|---:|
| `3,00 / 10` | 48 |
| `1,90 / 15` | 4 |
| `2,10 / 13` · `1,80 / 16` · `2,20 / 14` · `2,00 / 15` · `2,20 / 21` | 1 chacun |

Exemple décisif, **3 déc. 10:57:40** : quatre buy-stops quasi au même prix (**3702,17 / 3702,39 / 3702,64 / 3702,79**) avec **quatre brackets différents** (`1,90/15`, `2,20/14`, `2,00/15`, `2,20/21`). C'est la preuve directe que **Combo Scalper = plusieurs sous-stratégies** posant chacune son ordre au même niveau — ce qui explique les lots et magics distincts (`945…989`).

## Rythme des poses

- Les poses tombent surtout sur les **heures rondes et demi-heures** (01:02, 04:00, 05:00, 14:30, 15:00, 16:00, 09:00…).
- Après un **déclenchement** (fills à la seconde `:40`), les ordres périmés sont **annulés à `:45`** puis reposés — c'est le recalage décrit dans [SWEEP.md](SWEEP.md).

## Verdict de reproduction

Le **niveau** est reproduit à **61–70 %** sur cette semaine avec la seule règle « extrême M15 ∓ 1/2 $ ». Le reste demande (a) une fenêtre plus longue, (b) la prise en compte de la M15 en cours, (c) le choix **du bracket et du moment** par sous-stratégie.

### Déclenchements et P&L

En rejouant les **57 placements natifs** sur les M1 (suivi à 0,80 $, sortie au stop ou au TP), le résultat dépend **entièrement** de l'ordre des ticks intra-minute que MT5 fabrique :

| Ordre des ticks M1 | Trades déclenchés | Net simulé |
|---|---:|---:|
| `O → H → L → C` | 37 | **−626,88 $** |
| **`O → L → H → C`** | 37 | **+998,40 $** |
| *(natif)* | 33 | **+924,91 $** |

Avec **O → L → H → C**, l'agrégat colle au natif (**+998 vs +925**). Avec O → H → L → C, la même règle **perd 627 $**. C'est le point dur : sur une semaine où le prix fait des pointes d'une minute, **le chemin intra-minute décide du signe du résultat**, pas la règle.

**Réserve honnête :** au niveau **ticket par ticket**, la reproduction reste partielle (le simulateur ne capte pas les mêmes extrêmes M1 que le testeur sur les gros gains du 3/12 : +72 contre +128). L'agrégat tombe juste, le détail non — les M1 du testeur et ceux du cache actuel ne sont pas identiques.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.week --verify       # niveaux (61-70%)
python3 -B -m research.ea_analysis.beaver.week_sim --verify   # déclenchements + P&L
```

Sources : journal de l'agent `Tester/Agent-127.0.0.1-3001/logs/20261207.log` (3 exécutions dédupliquées) et export `Bober_GOLD.pro_Mode38_r01_*.csv` (settings, stats, trades, equity).
