# Combo Scalper : douze magics observés sur les entrées par stop

> **Statut corrigé après nouveau rejeu.** [Le registre des preuves](REGISTRE_PREUVES.md) remplace les interprétations historiques ci-dessous : 987/988 n'ont pas une distance de suivi fixe, 989 est reproduit **conditionnellement aux fills** sur cet échantillon, et l'horloge de pose des 3/10 n'est pas toujours M5. Les branches au marché (909, 962, 963) ne sont pas incluses dans les douze. Aucun « 100 % de la logique » n'est établi.
>
> **Attribution par preset (tests isolés, nov. 2026) :** [quel magic vient de quel scalper](DECOMPOSITION_SCALPERS.md). **945–953 et 959 = Hoggy Scalper** ; **962 et 963 = Titan Scalper** ; **987/988/989 = UBS Scalp C Plus**, exécuté après bascule automatique depuis le mode 35 retiré.

**Une sous-stratégie par magic.** Les 116 ordres stop exécutés de novembre portent **12 identifiants distincts** ; on peut reconstruire leur cycle complet (pose → fill → stop → clôture) uniquement pour les **ordres exécutés**. Les **180 stops annulés** n'ont pas de magic lisible : ils sont laissés de côté, pas attribués au hasard. Analyse hors ligne : [branch.py](branch.py), [results_branch.json](results_branch.json).

## Deux familles nettes

| | Branches **3/10** (987, 988, 989) | Branches **pivot** (945–953) |
|---|---|---|
| Stop / cible | **3,00 / 10,00** exactement | 1,80/16 · 1,90/15 · 2,00/14 · 2,00/15 · 2,10/13 · 2,20/14 · 2,20/21 · 2,30/14 |
| Seconde de pose | `:00` en novembre ; `:20` également début décembre | `:40` le plus souvent, avec ou sans autre événement |
| Grille | M5 dominante (23/25, 21/22, 29/30 en novembre) | ticks synthétiques, avec revue M5/M15 pour les réessais observés |
| Niveau | extrême moins décalage signé ; fenêtre exacte non établie | pivot H1/H4 et décalage par signature |

## Décalage observé au moment de la pose et hypothèses de suivi 3/10

| magic | décalage sous l'extrême 96-M15 | distance de suivi (après fill) | sorties nov |
|---|---:|---:|---|
| **987** | **2,00 $** (22/25) | **variable selon la séance** | 22 SL · 1 TP · 2 marché |
| **988** | **1,00 $** (20/22) | **variable selon la séance** | 18 SL · 1 TP · 3 marché |
| **989** | **1,00 $** (22/30) | **0,80 $** (19/19) | 25 SL · 5 marché |

Preuve directe que 988 ≠ 989 malgré l'entrée identique — **24 nov. 12:00**, vente 3 608,51 : même fill à 16:07:40, mais 988 sort à **3 606,50** et 989 à **3 605,96**. Au même pic favorable, 988 verrouille `pic − 1,34`, 989 `pic − 0,80`.

## La famille pivot (945–953) : un bracket par branche, un suivi propre

Chaque magic porte **son** bracket ; deux magics partagent la même signature vente `1,80/16` (**950** et **953**), ce qui interdit d'attribuer un magic à partir du seul bracket. Suivi après fill estimé par branche (peu d'échantillons, à confirmer) : 945 ≈ 1,65 $ · 948 ≈ 1,15 $ · 949 ≈ 1,19 $ · 950 ≈ 1,31 $ · 952 ≈ 1,50 $ · 953 ≈ 1,17 $. Elles sont posées à la seconde `:40`, souvent juste après un fill ou une annulation, et leur premier stop au fill peut déjà être **loin en profit** quand le prix a sauté (ex. 945, 5 nov. 01:30).

## Pourquoi c'est la bonne façon de chercher

Traiter ces douze branches comme une seule stratégie mélange des décisions qui n'obéissent pas à la même règle : on l'a vu avec 988 et 989, entrée identique et sortie différente. **Le programme doit donc être reconstruit branche par branche**, puis testé **ensemble** pour la seule partie commune — la réservation de marge, qui décide quelle branche obtient son ordre quand plusieurs se disputent le même capital ([LOGIQUE_DECISION.md](LOGIQUE_DECISION.md)).

## Ce qui reste ouvert

Pour la famille pivot, la **règle de niveau exacte** (quel pivot, quel décalage) et la **première pose** ne sont pas établies. Pour 987/988/989, le calendrier autonome n'est pas identifié non plus. Le magic direct des ordres annulés n'est pas disponible dans cet audit.

### Cadence des branches pivot — ce que le journal montre

Sur 39 poses pivot de novembre : **29 à la seconde `:40`**, 5 à `:20`, 3 à `:59`, 2 à `:00`. Ces secondes sont exactement celles des **ticks synthétiques** générés par le testeur (`0/20/40/59`). Autrement dit, ces branches ne sont **pas** sur une grille M5 : elles réagissent à un **tick**, quand leur condition se présente.

Et ce n'est **pas** un simple enchaînement à une autre branche : dans **34 des 39 cas**, rien d'autre ne se produit à la même seconde, et le délai depuis le fill précédent est dispersé (0 s : 5, 60 s : 5, puis 100-52 000 s). La pose vient donc d'une **condition propre** à la branche (approche d'un niveau), pas d'un événement voisin. C'est cohérent avec l'essai de bande (précision ~5 % au tick) : la condition « niveau dans la bande » est **nécessaire mais pas suffisante**, et le filtre manquant n'est pas identifié.

## État de la logique, branche par branche

| Branche | Niveau | Grille | Bracket | Suivi | Statut |
|---|---|---|---|---|---|
| 987 | 96 M15 − 2 $ vers l'intérieur, modèle incomplet | M5 principalement | 3/10 | variable | **pose et distance exacte inconnues** |
| 988 | 96 M15 − 1 $ vers l'intérieur, modèle incomplet | M5 principalement | 3/10 | variable | **pose et distance exacte inconnues** |
| 989 | 96 M15 − 1 $ vers l'intérieur, modèle incomplet | M5 principalement | 3/10 | 0,80 $ dans les modifications post-fill | **sortie reproduite si le fill est fourni** |
| 945–953 | pivot H1/H4, décalage par signature | réessai au retour dans la bande / revue M5 ou M15 | 1,80/16 … 2,30/14 | variable selon le groupe | **première sélection inconnue** |

**Règles communes mesurées :** à l'admission, maximum des besoins directionnels ≤ marge libre ; au **retrait**, seuil compatible avec 95 % et priorité au prix le plus haut puis au plus grand ticket (voir [LOGIQUE_DECISION.md](LOGIQUE_DECISION.md)). Lots des stops = `solde réalisé × 0,0000116` au centième sous ce réglage. Les sorties et réessais ne se généralisent pas à toutes les branches.

## Références de niveau testées puis éliminées (famille pivot)

Pour les 39 poses de 945–953, l'écart à chacune de ces références a été mesuré ; **aucune ne forme un cluster** — donc la référence n'est aucune de celles-ci :

| Référence testée | Écarts (centimes), modes |
|---|---|
| Extrême 96-M15 même côté | −2900, −850, −5100, −4675 (dispersés) |
| Extrême 96-M15 côté opposé | −2275, −6875, −2250 (dispersés) |
| Ouverture du jour | −2050, −2100, −1600, −8300 |
| Plus haut / plus bas du jour courant | 400, 350, −7225, −2250 |
| Plus haut / plus bas de la veille | 250, 225, −7650, −4150 |
| Pivot non cassé le plus **proche** | 1,5–2,6 $ dispersés |

Ce qui reste : ce sont bien des **pivots H1/H4 confirmés non cassés**, à ~2 $ près, avec une **dispersion d'environ ±0,5 $** que je n'arrive pas encore à refermer. La bonne référence est **locale au pivot**, pas une statistique de session.

**Comparaison a posteriori, non prédictive.** Le diagnostic qui cherche le pivot le plus proche **du prix natif** ne valide aucun sélecteur. Comparés sans accès à l'ordre natif, les sélecteurs récent et proche du côté exécutable donnent 58 placements corrects à la seconde en novembre avec respectivement 1 216 et 1 276 propositions (franchissement seul), avant tout filtre de carnet. Le choix du « plus proche » n'est pas justifié par ces chiffres.

**Cadence conditionnelle.** Sur le sous-ensemble des 39 ordres pivot exécutés, 37 tombent au premier tick de leur excursion dans la bande du **niveau connu** (deux contre-exemples). Cela n'explique pas la sélection initiale ni les approches ignorées.

**Blocages actuels :** [sélection, distance dynamique de 987/988 et logique des branches au marché](REGISTRE_PREUVES.md). Aucun score agrégé de compréhension.




## Reproductible

```sh
python3 -B -m research.ea_analysis.beaver.branch --verify
```
