# Filtre dollar figé : première observation manquée

La première observation prospective avait été armée pour le **24 décembre
2026 à 09 h 30 Tokyo**, soit **01 h 30 à Varsovie/Paris** (00 h 30 UTC).
**Séance manquée** : aucun relevé ni journal de démarrage du laboratoire.
Le journal macOS montre une mise en veille à 01:24:25 et le réveil de
maintenance suivant à 01:40:42 (heure de Paris). Le lanceur a également
signalé l'arrêt du processus au terme de son délai. Il ne s'agit ni d'une
absence de signal ni d'un constat sur la disponibilité des cotations.
Pas de rattrapage historique présenté comme une observation prospective.

- Formule du plan 3 inchangée : `r_USDJPY + (r_EURUSD + r_GBPUSD)/2`.
  Les deux contrôles doivent précéder strictement chaque borne de la
  fenêtre 09:15–09:30 JST, avoir au plus cinq secondes de retard et être
  espacés de deux secondes au plus. Une donnée absente ou désynchronisée
  est journalisée comme telle, sans seuil élargi ni rattrapage après 09:30:05.
- Le script `arm-nikkei-residual-watch.py` ouvre seulement à l'approche
  de la fenêtre un terminal de laboratoire dans un préfixe Wine séparé,
  vérifie l'identité du terminal d'exécution sans le modifier, puis ferme
  uniquement son processus de laboratoire. Le script enfant désactive
  l'envoi d'ordres, vérifie le compte démo OANDA et publie le relevé via un
  fichier exclusif hors du terminal. Pas d'EA ni d'annonce dans cette
  observation. La v0.1 et ses voisins avec **2 % partagés** sont inchangés.
- Dossier local : `nikkei-residu-20261224-kHjli92u` sous le dossier
  temporaire OpenCode. Le fichier `signal-2026-12-24.json` n'a pas été
  produit ; le dossier est conservé en l'état.
- **Huit tests ciblés** : fenêtres, rejet des cotations futures ou non
  alignées, orientation du résidu, horaire et DST, absence des barres,
  garde du délai d'écriture et refus de remplacer un relevé existant.
  Le compte de laboratoire a déjà servi aux lectures historiques OANDA ;
  sa configuration sans trading a été vérifiée avant armement.

## Prochaine séance

Le [calendrier de Noël d'OANDA TMS](https://www.oanda.com/eu-en/news/trading-hours-during-the-holiday-season-2026/2027)
annonce la fermeture de tous ses instruments le vendredi 25 décembre.
La prochaine fenêtre visée est **lundi 28 décembre à 09 h 30 Tokyo**
(**01 h 30 Paris**, **00 h 30 UTC**). Elle n'est pas armée le 24 : le
lanceur accepte un armement entre **16 h et 2 min avant** la fenêtre.
Pour l'armer le dimanche soir, depuis le dépôt, utiliser un dossier neuf
et garder le Mac sur secteur, capot ouvert et connecté. `caffeinate -i`
évite la veille d'inactivité pendant cette commande, pas la fermeture
du capot. Si le lanceur est exécuté par un outil qui impose un délai,
choisir une limite supérieure à l'attente plus cinq minutes.

```bash
root='/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode'
out=$(mktemp -d "$root/nikkei-residu-20261228-XXXXXXXX") && \
  caffeinate -i python3 -B scripts/arm-nikkei-residual-watch.py \
    --temp-root "$root" --target '2026-12-28T09:30:00+09:00' --out "$out" \
    --holidays "$root/usdjpy-nikkei-observation-coZeDUHm/result-mtmm7p1n/japan-holidays.csv"
```

Un seul armement, dans le laboratoire en lecture seule ; aucun ordre ni
changement du terminal d'exécution. Un relevé éventuel décrit cette seule
séance, pas la performance de la stratégie.

## Lire la fraîcheur après la séance

Le journal garde les horodatages des cotations de contrôle quand le signal
de base existe. `scripts/nikkei_residual_report.py` les transforme en âge
pour chaque paire et en écart EUR/GBP aux deux bornes. Il ne consulte pas
MT5, ne remplace pas un journal et ne lance pas un autre observateur. Un
journal absent est affiché comme tel, pas comme un tick manquant ou un
rejet. Si le signal de base n'existe pas, le relevé ne
contient pas de comparaison de fraîcheur EUR/GBP pour cette séance.

```bash
python3 -B scripts/nikkei_residual_report.py \
  /private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode/nikkei-residu-20261224-kHjli92u/signal-2026-12-24.json
```

[Protocole avant observations](../superpowers/specs/2026-12-23-tokyo-nikkei-observation-residu-design.md).
Le script collecte la décision et la cote d'entrée seulement, pas encore
le P&L ; les sorties devront être rejouées sur les cotations après la
séance, sans utiliser celles-ci pour choisir l'entrée.
