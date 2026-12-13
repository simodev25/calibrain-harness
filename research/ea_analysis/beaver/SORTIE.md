# La sortie, pas l'entrée, fabrique le résultat

Objet : **Combo Scalper (Mode 38)**, branche stop `3,00 / 10,00` sur `GOLD.pro M15`, run achevé PF 1,78. Analyse **hors ligne** du rapport et du journal ; aucun accès compte, aucun ordre. Les prix viennent des caches M1 locaux ; les extrêmes M1 sont une approximation des ticks réels.

## Pourquoi regarder la sortie

L'[attribution](ATTRIBUTION.md) dit déjà l'essentiel : **94,25 % du net vient d'entrées sur ordre stop**, et **82,60 % du gain brut** vient de positions dont le **stop a été déplacé du côté gagnant**. Le take-profit n'est presque jamais touché (33 positions sur 10 472). Autrement dit, l'original ne gagne pas en trouvant la bonne cible : il gagne en **resserrant le stop au fur et à mesure que le prix va dans son sens**.

La comparaison des deux runs récents confirme que ce n'est pas le niveau d'entrée qui fait la différence :

- Run 2018–2025 (PF 1,78) et run 1995–2026 (PF 2,63), même `Mode=38` : **3 411 des 3 492** ordres acceptés de la branche 3/10 du second se retrouvent **à la même minute, même sens, même prix** dans le premier.
- Sur les 496 ordres acceptés seulement dans le premier, **205** correspondent à une tentative **refusée pour limite de volume** dans le second (même niveau, lot différent). Exemple : même sell-stop à **1 845,55**, accepté à **1,84 lot** d'un côté, refusé à **4,04 lots** de l'autre.

Conséquence : **le choix du niveau est largement déterministe en fonction du prix** ; une partie de l'écart de résultat vient de la **couche d'acceptation** (marge, volume) et de la **gestion de sortie**.

## La règle de sortie observée

Le module [exits.py](exits.py) reconstitue, position par position, la suite des `position modified` du journal. Sur la branche 3/10, deux **invariants** tiennent :

- **Le stop ne fait que se resserrer**, jamais l'inverse (0 relâchement sur 1 370 positions révisées).
- **Le take-profit n'est jamais modifié.**

| Branche 3/10 | Positions | Révisées | 1ᵉʳ resserrement à la seconde du remplissage | Délai médian |
|---|---:|---:|---:|---:|
| 2018–21 | 636 | 517 | 932 / 1 370 (52 %) | 0 s |
| 2022–25 | 1 046 | 853 | — | 0 s |

Deux régularités ressortent des nouveaux stops :

- Le **premier** resserrement place souvent le stop vers **entrée − 2,6 $** (mode à −262/−270 centimes), parfois près de l'équilibre : distribution **bimodale**.
- Ensuite, la distance entre l'**extrême favorable** atteint et le stop vaut très souvent **≈ 0,80 $** (mode net à +80 centimes sur les deux périodes).

C'est cohérent avec le vocabulaire de l'interface : la protection **Smooth = « earlier break-even »** — un seuil de rentabilité atteint plus tôt, puis suivi du prix par petits pas. Le menu complet est décrit dans [INTERFACES.md](INTERFACES.md).

## Où la réplication échoue

Le témoin [run.py / model.py](README.md) ne dépasse pas **PF 0,58** sur 2022–25, avec **3,41 %** d'entrées communes à la même minute et au même sens. Deux causes distinctes :

1. **Le calendrier d'entrée.** Le modèle propose un ordre à presque chaque ouverture M5 admissible (des milliers), alors que l'original n'en garde que **~2–3 par sens** et ne repose qu'à leur libération ([CARNET.md](CARNET.md)).
2. **La sortie.** Le témoin utilisait un trailing **supposé** (« activé après +2,10, distance 2,10, pas de 0,10 »), jamais calé sur les stops réels.

## Prochain test proposé (non lancé)

**Isoler la sortie en gardant les entrées natives.** Amorcer chaque position au temps, sens et prix **réels** du ticket, puis faire tourner une petite famille de règles de trailing (distance, activation, pas) et comparer, ticket par ticket, le stop final et le motif de sortie à l'original. Si une règle reproduit la sortie **conditionnellement aux entrées**, alors le seul écart restant est l'entrée — un problème nettement plus net à traiter. Sinon, la règle de sortie elle-même est incomprise.

## Reproduction

```sh
python3 -B -m research.ea_analysis.beaver.exits --verify
```

Concordance des deux runs (calcul ponctuel, journal lu en UTF-16) :

```sh
# 3411/3907 placements 3/10 identiques (minute, sens, prix) ; 205 divergences
# du run 2018–25 correspondent à un refus « Volume limit reached » du run 1995–2026.
```

Sorties reproductibles : [results_exits.json](results_exits.json) (faits par position + distributions par période) et [native_book.json](native_book.json) (cycle de vie des tickets).
