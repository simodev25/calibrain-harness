# Jev — audit de l'edge et du modèle de coût

**15 décembre 2026 · mesure hors ligne + sonde démo. Aucun ordre laissé ouvert,
aucun déploiement, aucune modification de production.**

> **But.** Après avoir disqualifié toute la ligne des clones d'or (crypto par le
> spread, US500 par le signal, US100 par les données), la seule famille encore
> ouverte est le FX de Jev. Sa question est différente : ce n'est pas un transfert
> de géométrie, c'est son propre modèle. Il faut mesurer son edge — et vérifier
> au passage le modèle de coût du moteur, qui décide de ses refus.

## 1. Méthode

Les décisions de Jev sont **déjà étiquetées par le prix futur** dans
`decisions.label_json` : sortie du bracket (long et short), retour au chemin
(`markout_bp` à 1/5/15 min), retour à l'horizon, MFE/MAE, et le **R réalisé de
chaque sens, net du coût**. Aucun rejeu du modèle n'est nécessaire.

- **21 jours** : 2026-11-24 → 2026-12-15 · **21 370 décisions étiquetées**.
- Comparaison **appariée** : à chaque décision, on oppose le sens que Jev préfère
  (EV la plus haute) au sens opposé. C'est un contrôle gratuit.
- IC par **bootstrap de blocs** (symbole × jour, 20 000 tirages) : les décisions
  sont regroupées, un IC i.i.d. serait optimiste.
- Deux coûts appliqués côte à côte : **celui du modèle** (ce que publient les
  étiquettes) et le **spread réellement mesuré au courtier**.

## 2. Jev a un edge directionnel réel

| mesure | valeur | IC95 |
|---|---:|---|
| Edge directionnel, sens préféré − sens opposé (FX/métaux) | **+0,111 R** | **[+0,025 ; +0,197]** ✓ |
| R brut du bracket, **avant tout coût** | **+0,068 R** | **[+0,015 ; +0,123]** ✓ |
| Expectation absolue du sens préféré, coût du modèle | −0,141 R | — |

**Les deux intervalles excluent zéro.** C'est la première mesure positive et
significative de tout le chantier. Jev prédit le sens, mieux qu'un tirage.

### Où est la compétence

- **Compétence démontrée** (IC > 0) : **EURUSD +0,53 R**, **GBPUSD +0,43 R**,
  **AUDCAD +0,29 R**.
- **Incompétence démontrée** (IC < 0) : **JP225 −0,37 R**, **FR40 −0,82 R**,
  **CH20 −1,00 R**. Sur les indices, Jev se trompe systématiquement.

### Le défaut le plus grave : la confiance est inversée

| écart d'EV | décisions | edge réalisé |
|---|---:|---:|
| 0,00–0,10 R | 5 187 | +0,100 |
| 0,10–0,25 R | 5 752 | +0,080 |
| **0,25–0,50 R** | 2 638 | **+0,284** ✓ |
| 0,50–1,00 R | 355 | −0,146 |
| **> 1,00 R** | 85 | **−1,483** ✗ (11,8 % de gagnants) |

**Quand Jev est le plus sûr de lui, il est le plus faux.** C'est un défaut de
calibration directement dangereux, parce que c'est précisément là qu'il décide.

## 3. La politique de sortie décide du signe

Mêmes décisions, mêmes coûts, seule la sortie change (10 247 décisions dont le
spread réel a été mesuré) :

| politique | R moyen (coût modèle) | R moyen (spread réel) | IC95 réel |
|---|---:|---:|---|
| **brut, avant coût** | **+0,068** | — | [+0,015 ; +0,123] ✓ |
| bracket actuel (SL 1R / TP 1,5R) | −0,124 | **−0,033** | [−0,087 ; +0,024] |
| sortie à 1 min | −0,240 | −0,097 | [−0,104 ; −0,090] |
| sortie à 5 min | −0,238 | −0,095 | [−0,103 ; −0,087] |
| sortie à 15 min | −0,231 | −0,088 | [−0,101 ; −0,076] |
| **sortie à l'horizon (240 min, sans stop)** | −0,073 | **+0,070** | [−0,010 ; +0,151] |

**Deux lectures.**

1. **L'edge n'est pas dans l'immédiat.** Les sorties à 1, 5 et 15 minutes sont
   franchement négatives. Jev prédit une dérive lente sur 4 heures, pas une
   impulsion. C'est cohérent avec un modèle qui lit du contexte.
2. **Le bracket actuel détruit ce que Jev voit.** Le brut est positif ; le
   bracket le rend négatif, parce que son stop est touché bien plus souvent que
   sa cible (étiquettes : **769 stops pour 30 objectifs**).

> Réserve : la sortie « sans stop » à l'horizon n'est **pas déployable** — elle
> expose à une perte non bornée. Elle indique où chercher, pas quoi faire.

## 4. Le modèle de coût — ce qui a été trouvé, et ce qui reste incertain

Le moteur construit le coût par décision ainsi (vérifié sur la base) :

| composante | valeur observée | verdict |
|---|---|---|
| `reference_bp` (spread de référence) | **≈ le spread live mesuré** (ratio 0,9–1,2 sur 28 symboles) | **exact** |
| `entry_bp` | ≈ reference / 5 | favorable, plausible (limite) |
| `target_bp` | ≈ reference / 2,5 | favorable, plausible (limite) |
| `time_bp` | ≈ reference − 0,5 | cohérent |
| **`stop_bp`** | **= reference + 2,50 bp, sur tous les symboles** | **non validé** |

**Tout repose sur une seule hypothèse : un stop coûte 2,50 bp de glissement.**

- Sur un R de 14 bp (EURUSD), 2,5 bp = **0,18 R**. C'est ce qui sépare le brut
  positif (+0,068) du bracket négatif (−0,124).
- Or la seule mesure dont on dispose (4 fills sur BTC, stops à 0,20 du marché,
  déclenchement très doux) donne **0,04 à 0,18 bp** — 20 fois moins.
- Mais 4 fills doux ne testent pas un déclenchement par approche. **L'écart est
  donc non concluant, pas établi.**

Une sonde mesure actuellement ce glissement dans les conditions réelles
(EURUSD, stops à 5 bp du marché, choisis dans le sens du momentum, 12 essais) :
`research/slippage_probe.py`, résultats dans `research/slippage_probe.json`.

**Si la sonde confirme ≪ 2,5 bp** → le modèle sur-facture, et il **explique
pourquoi Jev ne trade jamais** : son filtre d'EV rejette des décisions dont
l'edge réel est meilleur de ~0,18 R qu'il ne le croit.
**Si la sonde confirme ≈ 2,5 bp** → le modèle est juste, et l'edge de Jev ne
survit pas au coût. Le verdict est alors négatif, proprement.

## 5. Verdict

> **Piste réelle, candidat non démontré.**

- Positif : edge brut directionnel **significatif** (+0,068 R, IC excluant zéro),
  discriminé par symbole (EURUSD, GBPUSD, AUDCAD).
- Négatif : après le spread réel, le bracket est à −0,033 R (IC contenant zéro) ;
  la meilleure politique est à +0,070 R (IC contenant zéro encore).
- **21 jours** seulement. Insuffisant pour trancher.
- Deux défauts indépendants de l'edge : **calibration de confiance inversée**, et
  **incompétence démontrée sur les indices**.

## 6. Recommandations

1. **Ne rien déployer.** Rien de ce qui est routé aujourd'hui n'est un candidat.
2. **Trancher l'hypothèse de coût** (sonde en cours). C'est le levier unique le
   plus important : il décide du signe de tout le reste.
3. **Ne jamais router d'indice vers Jev** — l'incompétence y est démontrée
   (IC < 0 sur JP225, FR40, CH20). US100/US500 sont déjà chez Scraper, c'est bien.
4. **Traiter la confiance inversée** : plafonner ou ignorer les signaux à écart
   d'EV > 1 R, où 11,8 % seulement gagnent. À valider sur une fenêtre neuve.
5. **Ne pas retenir la sortie « sans stop »** : elle est positive dans les
   étiquettes mais non bornée. Tester des variantes bornées (stop large, sortie
   temporisée) sur des données neuves, avec walk-forward purgé.

## 7. Limites

- 21 jours, sans fenêtre indépendante. Toute conclusion est provisoire.
- Le contrôle « sens opposé » est simulé, pas tradé.
- Le bracket mesuré est celui des étiquettes, pas celui qui serait réellement passé.
- Le prix de sortie des étiquettes vient de barres M1 ; le glissement d'exécution
  n'y est présent que par l'hypothèse du modèle de coût.
- L'intervalle de confiance porte sur les blocs symbole-jour ; la dépendance
  intra-bloc est traitée par grappes, pas éliminée.
