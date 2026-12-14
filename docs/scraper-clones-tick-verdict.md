# Clones Scraper sur ticks réels — quel symbole a un edge ?

**Question.** Les clones (ETH, BTC, SOL, US100, US500) partagent la géométrie
or de Scraper Gold. Le défaut d'ETH — « le signal ne prédit pas le symbole » —
est-il partagé par tous, ou propre à ETH ?

**Méthode.** Un seul harnais (`research/ea_analysis/scraper_gold/clone_tick_verdict.py`),
paramètres par défaut, **mêmes fenêtres pour tous**, ticks réels collectés par
fenêtres de 10 min vérifiées (`data/tick-cache/`, hors dépôt). M1 du testeur en
chauffe de 45 j pour les pivots. Aucun ordre. Le retour signé de l'entrée à la
sortie isole l'edge **directionnel** du bruit du stop.

## Identité structurelle — confirmée pour les cinq

`params_digest` identique (`ca908f6d…`) pour tous : même géométrie, mêmes
offsets, mêmes seuils ; seul le symbole change. Seul `scraper-gold` est
`validated` ; les clones restent en observation (0 ordre).

## Résultat — 2026, 215 jours (2026-02-16 → 12-11)

| Clone | Trades | Net | Edge directionnel (IC95) | Gagnants | Verdict |
|---|---:|---:|---|---:|---|
| **BTC** | 1 001 | **+123,06 R** | **+0,029 % [+0,019 ; +0,039]** | 58,9 % | edge positif, stable |
| ETH | 1 081 | −1,59 R | +0,001 % [−0,012 ; +0,014] | 52,6 % | plat |
| **SOL** | 1 142 | **−88,63 R** | **−0,025 % [−0,040 ; −0,011]** | 46,8 % | **perdant, significatif** |
| US500 | 212 | −19,93 R | −0,005 % [−0,011 ; +0,002] | 45,3 % | plat/négatif |
| US100 | — | — | — | — | **non mesurable** |

**US100 est non mesurable** : son historique tick ne remonte qu'à ~2 semaines
(2026-11-25 et avant = 0 tick), contre 2025 pour BTC/SOL/US500.

## Résultat — 2025, 228 jours (2025-02-16 → 12-31), fenêtre indépendante

| Clone | Trades | Net | Edge directionnel (IC95) | Gagnants |
|---|---:|---:|---|---:|
| BTC | 906 | **+70,96 R** | +0,022 % [+0,011 ; +0,032] | 56,7 % |
| ETH | 1 205 | **+108,94 R** | +0,036 % [+0,021 ; +0,051] | 57,8 % |

## Lecture

| Clone | 2025 | 2026 | Stabilité |
|---|---:|---:|---|
| **BTC** | **+71 R** (edge ✓) | **+123 R** (edge ✓) | positif dans les deux |
| ETH | +109 R (edge ✓) | −2 R (plat) | **régime-dépendant** |
| SOL | — | −89 R (edge ✗) | négatif |
| US500 | — | −20 R (plat/négatif) | faible |

> **Le symbole décide, pas le code.** Le transfert or n'est ni uniformément bon
> ni uniformément mauvais : BTC a un edge dans les deux fenêtres indépendantes,
> ETH seulement en 2025, SOL perd, US500 stagne. L'identité structurelle ne
> prédit donc **pas** le résultat.

**Nuance sur ETH.** Le verdict ETH initial (« le signal ne prédit pas l'ETH »)
portait sur 2026. Sur 2025 l'ETH est **fort** (+109 R, edge +0,036 %). ETH n'est
pas sans edge : son edge a **disparu en 2026**.

## Limites

1. **Avant commission** : coût 1 pb ≈ 0,026 R (BTC), 0,018 R (ETH). Après coûts,
   BTC 2026 reste **+0,097 R/trade** et SOL reste franchement négatif.
2. **Couverture** : ~3,6 % des fenêtres de 10 min non vérifiées, concentrées
   20h–23h UTC (rollover courtier).
3. **Rétrospectif**, sans test prospectif. Deux fenêtres ne valident rien.
4. **SOL instable** : +21 R (1re moitié 2026) puis −110 R (2e).

## Conséquence

Aucun clone n'est validé ; tous restent en observation. **BTC est le seul
candidat crédible à un test prospectif** (edge positif dans deux fenêtres
indépendantes, après coûts). SOL et US500 ne le méritent pas. US100 exige
d'abord une source de ticks.
