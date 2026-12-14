# Scraper BTC — verdict sur ticks réels (comparé à ETH)

> **Mis à jour.** Le verdict complet, sur 2025 (indépendant) et sur les cinq
> clones, est dans [`scraper-clones-tick-verdict.md`](scraper-clones-tick-verdict.md).
> Résumé : BTC est positif dans **les deux** fenêtres (+71 R en 2025, +123 R en
> 2026) ; ETH est positif en 2025 (+109 R) mais **plat en 2026** (−2 R) ; SOL
> perd (−89 R) ; US500 stagne ; US100 est non mesurable.

**Question.** BTC est-il le clone identique d'ETH — même géométrie, même
route, même défaut ? L'intuition structurelle le suggère ; il fallait le
mesurer sur des cotations exécutables, pas sur la reconstruction M1.

**Méthode.** Même harnais que le verdict ETH
(`research/ea_analysis/scraper_gold/clone_tick_verdict.py`), mêmes paramètres
par défaut, **même fenêtre** : 2026-02-16 → 2026-12-11, 215 jours ouvrés.
Ticks BTC réels collectés par fenêtres de 10 min vérifiées
(`data/tick-cache/BTCUSD`, hors dépôt, 23,8 M cotations). M1 du testeur en
chauffe de 45 j pour les pivots. Aucun ordre.

**Contrôle du harnais.** Rejoué sur la fenêtre ETH, il reproduit le verdict
connu : 1 081 trades, 52,6 % de gagnants (doc phase 2 : 1 077 trades, 52,5 %).

## Identité structurelle — confirmée

`params_digest('scraper-eth') == params_digest('scraper-btc')` =
`ca908f6d…`. Même géométrie or, mêmes offsets, mêmes seuils ; seul le
symbole change. Les cinq clones partagent ce digest. BTC passe par le même
`GoldLiveService` (fenêtre retardée de 10 s, attente de clôture M1, intents
`place_stop`) ; le pilote V1 est **ETH-only**, donc BTC garde l'ancienne
route — mais reste **observation-only** (`validated` = faux), 0 ordre.

## Résultat — BTC n'a pas le défaut d'ETH

| 215 jours, ticks | **BTC** | ETH (même fenêtre) |
|---|---:|---:|
| Trades | **1 001** | 1 081 |
| Net | **+123,06 R** | −1,59 R |
| R moyen / trade | **+0,1229** | −0,0015 |
| IC95 du R moyen | **[+0,0801 ; +0,1655]** | [−0,0461 ; +0,0446] |
| Gagnants | 58,9 % | 52,6 % |
| Sorties au stop | 92,8 % | 87,6 % |
| 1re / 2e moitié | **+70,6 / +52,5 R** | +14,3 / −15,9 R |
| Moteurs positifs | **4 / 4** (A +57,7 · B +21,6 · C +22,9 · D +20,9) | 3 / 4 (B −36,8) |

**Le retour signé de l'entrée à la sortie** — le test que l'ETH échoue —
distingue clairement les deux :

| | BTC | ETH |
|---|---:|---:|
| Retour signé moyen | **+0,0292 %** | +0,0010 % |
| IC95 | **[+0,0192 ; +0,0388]** | [−0,0119 ; +0,0143] |
| % positifs | 58,9 % | 52,6 % |

BTC a un **edge directionnel faible mais significatif** ; l'IC d'ETH contient
zéro. ETH était instable d'une moitié à l'autre ; BTC est **positif dans les
deux moitiés et sur les quatre moteurs**.

## Après coûts

Risque médian = **0,387 %** du prix. Une commission de **1 pb aller-retour**
coûte **0,026 R** en médiane. Net BTC après coûts ≈ **+0,097 R/trade**, IC
toujours au-dessus de zéro. L'edge ne vient pas du spread (les fills
utilisent bid/ask réels) ni de quelques gros coups : 4 trades >2 R, le plus
gros à +3,7 R (le trailing plafonne) ; sans eux, +19,4 R.

## L'illusion M1, pour mémoire

Sur le même historique M1 2026, BTC affiche **+338 R** et ETH **+366 R**.
Les ticks démentent les deux, mais **différemment** : ETH retombe à plat,
BTC reste positif. Le M1 surestime ; il ne dit pas le signe.

## Limites

1. **Couverture** : 1 115 / 30 960 fenêtres de 10 min non vérifiées (3,6 %),
   concentrées **20h–23h UTC** (rollover courtier). Les heures manquantes
   peuvent déplacer le net de quelques R, pas de quoi renverser +123 R.
2. **Pas de test prospectif** : ce rejeu est rétrospectif, sur la fenêtre
   déjà vue pour ETH. Une validation exige des données indépendantes.
3. **État réinitialisé chaque jour** (pas de continuité hebdomadaire comme
   l'A/B ETH). Les horizons de 15 min traversent rarement minuit.
4. R **avant commission** ; après 1 pb, toujours positif.

## Verdict

> **BTC ne partage pas le défaut d'ETH.** Sur la même géométrie et la même
> méthode, le signal prédit BTC (edge directionnel significatif, stable,
> après coûts) et ne prédit pas ETH. L'échec d'ETH n'était donc **pas**
> inhérent au transfert or : il est propre au symbole.

**Conséquence :** `scraper-btc` reste **non validé** et en observation. Ce
rejeu soutient une piste, il ne valide pas : il faudrait une fenêtre
indépendante (2025) et un test prospectif avant tout ordre. Les autres
clones (SOL, US100, US500) n'ont pas été mesurés sur ticks.
