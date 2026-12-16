# Gold — diagnostic : pourquoi le moteur live ne trade pas comme le rejeu

**16 décembre 2026.** Enquête de cause racine (méthode : une hypothèse à la fois,
éliminée par la mesure). Lecture seule sur le compte ; un seul correctif appliqué.

## 1. Le symptôme, chiffré

| | trades | gagnants | R/trade | total |
|---|---:|---:|---:|---:|
| rejeu 01/11 → 16/12 (moteur) | **79** | 80 % | +0,55 | **+43 R** |
| live 17/11 → 16/12 | **7** | 14 % | −0,86 | **−6 R** |

Le live prend **15 fois moins de trades** que le moteur. C'est le fait à expliquer.

## 2. Hypothèses éliminées par la mesure

| # | hypothèse | test | verdict |
|---|---|---|---|
| H1 | Le live ne reçoit que 1 000 bougies (`count: 1000`) | appel réel | **éliminée** — le courtier renvoie 44 323 bougies sur 45 j |
| H2 | Les données live diffèrent de l'archive du testeur | comparaison horodatage par horodatage | **éliminée** — décalage d'une heure (UTC vs heure serveur), corrélation **0,99981** ; rejeu identique : **48 vs 49 entrées** |
| H3 | La fenêtre de chauffe est trop courte | rejeu à 1 j / 2 j / 5 j … 300 j | **éliminée** — 75 à 79 entrées dans tous les cas |
| H4 | Le chemin de ticks live (1 tick/min observé) tarit le moteur | rejeu à 1 tick/min | **éliminée** — **71 à 74 entrées** |
| H5 | `TickSampler` refuse les lots et jette la fenêtre | sonde à la cadence réelle (15 s) | **éliminée** — `accept OK` à chaque passe |
| H6 | Les appels du cycle sont trop lents (> 60 s) | latences mesurées | **éliminée** — `candles` 3–4 s, ticks 0,02 s |
| H7 | L'exécuteur bloque les ordres | journal des intents | **éliminée** — 10 poses, **aucun blocage** |

## 3. Cause trouvée : le service est détruit à chaque reconnexion

`ctb/engine.py`, `_scraper_pass` :

```python
routed = [sym for sym in self.s.symbols if self.s.model_for(sym) in symbol_routing.LIVE_MODELS]
if not (self.mcp and self.mcp.connected):
    routed = []                      # ← vide la liste…
...
for sym in list(services):
    if sym not in routed:
        services.pop(sym)            # ← …donc détruit tous les services
```

Le service est **le** porteur de l'état du moteur live :

- le curseur de ticks (`self.ticks`) et la fenêtre de rejeu (`start_ms`) ;
- l'ensemble `emitted`, qui garantit qu'un intent n'est posé **qu'une fois** ;
- le facteur d'échelle.

Le détruire à chaque micro-coupure du pont remet le rejeu à « maintenant » et
ré-émet des intents déjà posés. Or la base enregistre **198 reconnexions** du pont
entre le 08/12 et le 16/12, et **125 recréations du service Gold** en 4 jours
(52 le 13/12, 20 le 14/12, 8 le 16/12). Les événements du 14/12 montrent la
conséquence directe : les mêmes cinq intents ré-émis avec `duplicate: True`.

### Correctif

Le service sait déjà gérer une coupure tout seul (`lose_coverage`, `gap_halt`,
`sync`). La liste `routed` n'a donc pas à être vidée : on saute la passe tant que
le pont est en bas, et le service reprend au retour.

`tests/test_symbol_models.py::test_a_bridge_disconnect_keeps_the_scraper_service_alive`
échoue sur le code d'origine et passe avec le correctif. Suite complète :
**1 767 réussis, 7 ignorés, 0 échec.**

## 4. Cause trouvée, non corrigée : Auto-trade se désarme à chaque redémarrage

`ctb/config.py:591` force `trading_enabled = False` à chaque chargement. Un test
existant (`test_mt5_settings_ignore_legacy_venue_symbols_and_resume_flags`)
**exige** que `CTB_TRADING_ENABLED=1` soit ignoré : le démarrage en observation
est une **propriété de sécurité délibérée**, pas un oubli.

Conséquence mesurée : **285 changements d'état en 22 jours**, et **16 % du temps
(82,6 h) le système est en observation** — pendant lequel le moteur Gold ne peut
poser aucun ordre. Chaque redémarrage désarme, l'opérateur réarme à la main.

**Non corrigé volontairement** : toucher à une garde de sécurité testée demande
une décision explicite, pas une initiative. Deux options, à trancher :
persister le choix de l'opérateur dans `.env` (le redémarrage d'un même compte le
conserve), ou réduire la fréquence des redémarrages.

## 5. Ce qui reste inexpliqué

Le correctif du §3 supprime les recréations de service, mais **je n'ai pas
démontré qu'il explique à lui seul l'écart de 15×**. Les deux causes réunies
(16 % du temps désarmé + recréations) ne couvrent pas l'écart. La prochaine mesure
est directe : instrumenter le service pour enregistrer son mode à chaque cycle
(`execute` / `warming` / `gap` / `closed`) et compter, sur une heure, combien de
créneaux de décision atteignent réellement le moteur.

## 6. État

- Correctif §3 appliqué dans le code, **pas encore actif** : le moteur tourne
  toujours l'ancien code. Il faut un redémarrage.
- Compte démo vérifié, Auto-trade ON, 0 position, 2 ordres Gold en attente.
- Sonde de ticks en cours (`research/gold_tick_probe.py`) : mesure la cadence
  réelle du pont.
