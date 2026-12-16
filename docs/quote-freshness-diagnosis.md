# Diagnostic — cotations périmées (`stale_quote`)

**16 décembre 2026.** Enquête de cause racine. Un correctif, testé.

## 1. Le symptôme, chiffré

| | |
|---|---|
| blocages `stale_quote` en 20 jours | **13 552** |
| par jour | 340 à 1 668 |
| âge médian au moment du rejet | **33,7 s** |
| âge minimal observé | **30,0 s** — exactement le seuil |

Le moteur refuse de décider sur une cotation de plus de 30 s
(`ctb/engine.py`, `_analysis_ready`). C'est un blocage **chronique**, pas un
incident isolé : il touche **tous les modèles**, pas seulement Gold.

## 2. Cause racine

`ctb/market/mt5.py`, `poll_once` : la boucle de sondage lit, pour chaque symbole,
la cotation **puis** les bougies. Une fois par minute elle lit en plus **les cinq
timeframes** de chaque symbole (23 symboles → ~138 appels).

**La cotation est donc sondée en tête de cycle et ne l'est plus avant le cycle
suivant.** Le symbole lu en premier attend tout le cycle pour sa cotation
suivante.

Mesure sur le système en marche (`/api/monitor`, 18 échantillons sur 90 s) :

| | |
|---|---|
| âge médian des cotations | **2,3 s** |
| âge **maximal** atteint | **29,2 s** |
| symboles périmés au moment de la mesure | 0 |

**L'âge maximal frôle le seuil de 30 s.** La marge est d'environ **une seconde** :
un appel lent, une lecture de bougies un peu plus longue, et le symbole lu en
premier dépasse 30 s → le modèle est bloqué.

C'est exactement ce que montrent les journaux : des âges de 30,3 à 36,4 s, jamais
moins de 30,0.

## 3. Correctif

Sonder de nouveau **toutes les cotations en fin de cycle**, quand le cycle lit les
bougies. L'âge maximal passe ainsi d'environ un cycle entier à environ un
demi-cycle.

`tests/test_mt5_market.py::test_every_symbols_quote_is_refreshed_after_the_bar_reads`
échoue sur le code d'origine (« TEST0 waited a whole cycle for its quote ») et
passe avec le correctif. Suite complète : **1 775 réussis, 7 ignorés, 0 échec.**

## 4. Ce que ce correctif ne fait pas

- Il **ne relève pas** le seuil de 30 s : la garde reste telle quelle, c'est la
  cause qui est traitée.
- Il **ne supprime pas** les 23 appels supplémentaires par cycle (~0,2 s au total,
  négligeable).
- Il **ne garantit pas** l'absence totale de blocage : si le pont entier ralentit,
  toutes les cotations vieillissent ensemble. Ce cas-là reste possible et devra se
  voir dans les journaux.

## 5. État

Correctif dans l'arbre source, suite verte, **pas encore déployé** — le déploiement
est piloté par l'opérateur.
