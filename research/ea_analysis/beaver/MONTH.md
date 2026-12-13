# Un mois de Gold Beaver : le rapprochement agrégé à 0,9 % était trompeur

**Rectificatif.** L'[audit par ticket](AUDIT_COURT.md) invalide la conclusion initiale. 141 des 257 positions simulées correspondaient à des ordres en réalité annulés, et représentaient +3 850,20 USD. L'essai ci-dessous est conservé comme témoin ; il ne valide ni une reproduction autonome ni la règle de sortie.

Test natif **2026.11.03 → 2026.12.01** (GOLD.pro M15, Mode 38 Combo Scalper, qualité **100 %**) : **296 ordres stop** (222 en 3/10), **116 exécutés**, **136 trades**, **+5 996,56 $**, PF **6,589**, DD équité 1,95 %. Rapport : `gb_month_2026_11.htm` (produit par un run que j'ai lancé via `/config:`). Analyse reproductible : [month.py](month.py), [results_month.json](results_month.json).

## Reproduction du P&L

En rejouant les **296 placements natifs** sur les M1, avec un suivi **proportionnel** `trail = 0,03 % du prix` (exactement `inp_trailing_pct` de l'export des settings) :

| Modèle de la minute | Net simulé | Écart au natif |
|---|---:|---:|
| Ticks `O → H → L → C` | **+5 944,44** | **−0,9 %** |
| Ticks `O → L → H → C` | +1 255,68 | −79 % |
| *(natif)* | **+5 996,56** | — |

Le parcours `O→H→L→C` et une distance de suivi de 0,03 % donnent le total le plus proche dans cet essai. `inp_trailing_pct = 0.0300` est bien présent dans l'export ; ce chiffre ne décrit pas toutes les sorties. Le diagnostic d'extrême des 96 M15 couvre 57 % des niveaux à l'heure native, pas les décisions d'entrée.

## Réserve : la semaine contredit l'ordre des ticks

Le test d'**une semaine** ([WEEK.md](WEEK.md), 2026.12.01–12.06) exige l'ordre **inverse** :

| | Natif | `O→H→L→C` | `O→L→H→C` |
|---|---:|---:|---:|
| Mois (136 trades) | +5 996,56 | **+5 944** | +1 256 |
| Semaine (33 trades) | +924,91 | −669 | **+887** |

Les deux parcours **fixes** donnent des résultats contradictoires. Le contrôle ultérieur, fondé sur les cotations imprimées plutôt que le profit, identifie un parcours dépendant du sens de la bougie qui explique les cotations observées sur les deux périodes.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.month --verify
```

Le rapport natif est lu hors ligne ; l'historique M1 provient de la copie figée `data/research-lab/beaver_pending/2026.hcc` (le cache vivant change à chaque run).
