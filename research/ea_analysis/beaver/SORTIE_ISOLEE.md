# La sortie n'est pas reproduite exactement par un simple trailing d'extrême

Test V5 ([protocole figé](EXITS_PROTOCOL.md)) sur la branche stop `3,00 / 10,00` de **Combo Scalper (Mode 38)**, run PF 1,78. On ne teste **que** la sortie : chaque position est amorcée au temps, sens et prix **réels** du ticket ; on compare le stop prédit au stop natif de chaque `position modified`.

> Suite : le diagnostic [V6](SORTIE_STRUCTURE.md) montre que la **forme** de la règle est bonne (trailing à distance constante ≈ 0,80 $ sur l'extrême M1) ; ce qui bloque la reproduction **exacte**, c'est la résolution du chemin intra-minute M1, pas l'hypothèse.

## Verdict : reproduction exacte insuffisante

| Règle ajustée sur 2018–21 → évaluée | Éditions | Exact au centime | À ≤ 10 centimes | Positions dont **toutes** les éditions sont exactes |
|---|---:|---:|---:|---:|
| 2018–21 (ajustement) | 418 | 67 (**16,0 %**) | 181 (**43,3 %**) | 52 / 298 |
| **2022–25** | 758 | 117 (**15,4 %**) | 326 (**43,0 %**) | 77 / 504 |

Paramètres retenus : `initial_dist = 240`, `distance = 80`, `act = 0` — **tous sur une borne de la grille**. Les contrôles (activation figée à zéro ; distance initiale figée à 300) donnent **exactement les mêmes scores**, signe que la grille est mal spécifiée plutôt que bien réglée.

L'hypothèse « le stop suit l'extrême favorable atteint moins une distance fixe, après un seuil de profit » décrit donc **au mieux 43 % des stops natifs à 10 centimes** et **16 % au centime**. Elle est insuffisante.

## Ce que ça élimine, et ce que ça oriente

Éliminé : la reproduction **au centime** par un trailing d'extrême à distance constante ancré sur le prix de remplissage (16 % seulement). Conservé : les deux invariants (le stop ne fait que se resserrer, le TP ne bouge jamais) tiennent sur 1 370 positions.

Nuance apportée par [V6](SORTIE_STRUCTURE.md) : la distance est en réalité **constante ≈ 0,80 $** sur l'extrême M1, insensible à la volatilité. L'échec exact de V5 vient de la résolution du chemin intra-minute, non d'une mauvaise référence.

Trois pistes restent, à tester séparément (hypothèses **V6**) :

1. **Distance qui dépend de la volatilité** (type ATR) plutôt que constante — la dispersion résiduelle des résidus va dans ce sens.
2. **Extrême mesuré sur M15** (ou sur le bid tick) et non sur le high/low M1 — nos extrêmes M1 surestiment la pointe réellement utilisée.
3. **Ancrage sur le pivot/le niveau** (l'ancre de l'ordre) plutôt que sur le prix de remplissage, voire une phase « break-even » distincte avant le suivi.

Aucune de ces pistes n'a été essayée ici : les ajouter après avoir vu le score V5 entrerait en conflit avec le protocole figé. Elles feront l'objet d'un V6 séparé, ajusté sur 2018–21 et évalué sur 2022–25 sans réajustement.

## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.exits_sim --verify
```

Faits et scores par période : [results_exits_sim.json](results_exits_sim.json). Caractérisation amont : [SORTIE.md](SORTIE.md). Le test ne valide ni l'entrée, ni l'acceptation marge/volume, ni le P&L.
