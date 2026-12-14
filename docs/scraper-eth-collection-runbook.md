# Collecte prospective ETHUSD — exploitation

Objectif : importer `[2026-12-15 00:00 UTC, 2027-02-09 00:00 UTC)` sans
redémarrage, sans modifier Jev, le modèle, ni les ordres. Le protocole et
les critères restent dans [le plan prospectif](scraper-eth-prospective-protocol.md).

## Plan

- [x] Valider un import de dix minutes via une connexion séparée, strictement
  en lecture seule, sans lancer MT5. Comparer les identités démo du pont et
  de Calibrain avant de collecter.
- [x] Journaliser les réponses par fenêtre UTC fermée, avec état, empreinte
  SHA-256, bid/ask en ordre source et reprise locale. Ne jamais déduire une
  fermeture d'une réponse vide. Garder les tentatives non vérifiées.
- [x] Programmer l'import de nouvelles fenêtres et des rattrapages en lots
  limités sur le Mac, sans processus MT5 supplémentaire entre les passages.
- [ ] Vérifier la première journée après sa clôture ; la base ne certifie pas
  des fenêtres non couvertes et ne mesure aucune performance pendant le test.

Collecteur : `scripts/eth_tick_collect.py`, un processus ponctuel par passage.
Cadence prévue : 5 minutes, au plus 6 fenêtres de 10 minutes par passage,
avec délai de 90 secondes après fermeture de la fenêtre. Après un incident,
un créneau non vérifié peut être relu deux fois espacées d'au moins une heure.
Le rattrapage est ouvert jusqu'au 11 février à 00:00 UTC ; il ne collecte pas de
cotations en dehors de la période. MT5 fermé, mauvais compte, manque de place ou
perte d'accès : le collecteur s'abstient, aucune relance de MT5.

État : `data/eth-prospective/ETHUSD.sqlite3` (hors Git). Les tentatives contiennent
le statut `covered`, `unverified` ou `error`, la date d'observation, le nombre
de cotations et le SHA-256 du JSON UTF-8 avant compression. Les ticks à la
borne finale appartiennent à la fenêtre suivante. Les occurrences à timestamp
identique sont conservées dans l'ordre restitué par le pont. `covered` signifie
que le pont a vu les deux bornes ; ce n'est pas une garantie d'absence de trou
interne. Une réponse vide n'est jamais considérée couverte.

Consulter sans lire les cotations :

```sh
.venv/bin/python -B scripts/eth_tick_collect.py --status
```

Le journal d'activité et les erreurs sont dans `data/eth-prospective/`.

Le programmateur utilisateur macOS est `local.calibrain.eth-tick-prospective`
(`~/Library/LaunchAgents/local.calibrain.eth-tick-prospective.plist`).
La première fenêtre peut être demandée à partir du **15 décembre à 00:11:30 UTC**,
au prochain passage pendant que le Mac, Calibrain et MT5 sont disponibles.
Le 11 décembre, une fenêtre témoin de dix minutes a livré 963 cotations ; elle
ne fait pas partie du test prospectif. Pour arrêter le programmateur sans toucher
à Calibrain ou MT5 :

```sh
launchctl bootout "gui/$(id -u)/local.calibrain.eth-tick-prospective"
```

Le `bootout` ne supprime ni les données ni le fichier de configuration ;
celui-ci doit être désactivé ou retiré séparément si le programmateur ne
doit plus être chargé aux prochaines connexions macOS.
