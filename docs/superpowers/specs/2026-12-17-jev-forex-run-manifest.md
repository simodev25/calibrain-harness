# Jev Forex — manifeste de lancement (brouillon, **non scellé**)

**17 décembre 2026. Ce document n’est pas encore scellé.** Il le sera
seulement après que la source a passé la qualification (≥16/17 états
complets à clôture M15 +20 s sur trois clôtures consécutives). Tant
qu’il porte cette mention, aucun appel payant n’est autorisé.

Autorité : [protocole prospectif](2026-12-17-jev-forex-prospective-preflight.md)
et [conversion `choice-margin-v1`](2026-12-17-jev-forex-choice-conversion.md).

## Identité et fenêtre

| Champ | Valeur figée |
|---|---|
| Compte | OANDA TMS **démo**, empreinte `mt5:cbd305f6fad56c182f45`, horloge `Europe/Warsaw` |
| Univers | 17 paires `.pro` de Jev 1.14 (liste du précontrôle) |
| Séances UTC | 4–8, 11–15, 18–22, 25–29 janvier 2027 |
| Clôtures admises | M15 de 00:00 à 17:30 UTC incluses |
| Horizon | 240 min ; dernière maturité 21:30 UTC, avant le rollover de Varsovie |
| Cadence | M15, `decision_tf="15"` |
| Modèle | `typesafe/jev-1.14-20261014`, fournisseur TypeSafe seul, aucun fallback, aucun retry |
| Une fenêtre à la fois | par paire ; sélection sur événement présent et gardes dures satisfaites |
| Miroir | désactivé pour ce premier essai |

## Textes de questions (exacts, à sceller tels quels)

**Bras A** — `direction`, une question `noul` :

```text
instructions: "Will the price 240 minutes from now be higher than last_price? historical_base_rates in the state gives how often each outcome happened for this exact question on this instrument recently. Start from those frequencies and move away from them only as far as specific evidence in the state justifies; if the evidence is mixed or weak, stay close to them. (key: price_higher_at_horizon)"
criteria.true:  "The price 240 minutes from now is above last_price."
criteria.false: "The price 240 minutes from now is at or below last_price."
```

**Bras B** — `residual_direction`, une question `choice` :

```text
instructions: "Using only the observations available at the snapshot, judge whether the probability that the price is higher in 240 minutes should be revised relative to historical_base_rates.price_higher_at_horizon. Do not estimate an absolute probability or perform arithmetic."
criteria.revise_down: "The current observations are clearly more bearish than historical conditions and support lowering the probability of finishing higher."
criteria.keep_base:   "Current evidence is weak, absent, or conflicting, so keep the historical probability unchanged."
criteria.revise_up:   "The current observations are clearly more bullish than historical conditions and support raising the probability of finishing higher."
```

**Bras C** — aucun appel : `p = historical_base_rates.price_higher_at_horizon`.

Conversion de B (figée, non recalibrable ici) : voir le contrat
`choice-margin-v1`. Aucun paramètre n’a été ajusté sur les données Forex
passées ni sur les trois états fictifs.

## État envoyé

L’état est celui de la ligne primaire de production, horodaté
(`as_of_utc`), filtré pour retirer positions, titres d’actualité,
tickets, comptes et labels. Champs autorisés : instrument, `last_price`,
`decision_timeframe`, `trend_by_timeframe` (blocs numériques),
`volatility_forecast` (blocs numériques), `historical_base_rates`,
`change_24h_pct`, `range_position_24h_0_to_1`. Enveloppe JSON ≤ 12 000
octets, sans troncature silencieuse.

## Échéances et coûts

- État complet et gardes visibles **au plus tard à clôture +20 s**.
- Réponses A/B **au plus tard à clôture +30 s** ; une réponse tardive
  échoue et n’est pas imputée.
- Départ simulé : premier bid/ask non croisé à ou après l’échéance, avec
  au plus 30 s de délai pour tous les bras ; horizon fixé par la clôture.
- Long acheté à l’ask, revendu au bid ; short vendu au bid, racheté à
  l’ask. Stop rempli au prix observable si défavorable ; cible limite
  sans prix amélioré. Aucun spread ajouté deux fois.
- Chemin encadré par les cotations, sans trou > 60 s, les deux côtés
  valides, sortie au terme cotée dans les 30 s, sans rollover.
- Net **simulé sur cotations**, 0 pb de commission directe au tarif
  actuel, stress **+1 pb** par entrée achevée. Ce n’est pas un résultat
  d’ordres remplis.

## Plafond

- Au plus **5 fenêtres par paire et par jour** dans le créneau, soit
  **1 700 fenêtres** et **3 400 appels** A+B sur 20 journées.
- Réserve unitaire **0,001 USD**, plafond **3,40 USD**, tarif plafond
  0,05 USD/M tokens d’entrée, sortie à zéro.
- Coût ou identité inconnue, ou réponse hors bornes : **arrêter**,
  ne pas réexpédier. Aucune reprise ne réémet une réservation.

## Seuils de préparation (avant toute lecture de résultat)

- ≥ 80 % des opportunités ont un chemin évaluable.
- ≥ 90 % de réponses valides par bras, et ≥ 90 % de réponses appariées
  sur chemins évaluables.
- ≥ 15 journées UTC scorables.

## Règle de verdict

Gain absolu de B et les deux gains appariés (B−A, B−C) **positifs aux
bornes basses** du bootstrap par blocs de jours, après stress +1 pb.
Sinon : ne pas retenir, ou déclarer « données insuffisantes ». Aucun
ajout de paires, de jours, ni réglage ex post. Pas de résultat
intermédiaire ouvert pendant la fenêtre.

## Verrou de démarrage

`research/jev_forex_runner.py` refuse de démarrer sans
`JEV_FOREX_RUN_APPROVED=1` **et** trois clôtures qualifiées dans le
journal. Le déblocage n’est posé qu’après scellement de ce manifeste.
