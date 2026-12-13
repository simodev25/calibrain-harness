# Rejouer le fixing sans connexion

Le protocole est [PROTOCOL.md](PROTOCOL.md). Les données de reproduction sont les captures de frontières du répertoire `boundaries/` : un fichier JSONL gzip par mois, une ligne par date prévue et symbole, même si tous les prix manquent. Aucun téléchargement de ticks n’est nécessaire pour recalculer les résultats.

Depuis la racine du dépôt, Python 3.9+ avec NumPy et les zones IANA Londres/Varsovie :

```sh
D=research/global_audit/fixing
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 -B "$D/replay.py"
python3 -B "$D/verify.py"
python3 -B "$D/tables.py"
```

`replay.py` contrôle les SHA-256 de l’extracteur historique, du calendrier/protocole et de chaque mois avant le calcul. Il écrit `daily.csv.gz` (bras/jour observé), `summary.json` (effectifs, motifs de jours inconnus, moyennes, finances, ruptures, inférence) ; `tables.py` rend l’annexe française. Le hachage des **octets CSV décompressés** est enregistré dans `summary.json`, car les en-têtes gzip peuvent dépendre de l’interpréteur. `verify.py` reconstitue indépendamment les flux d’achat et de vente, en prix entiers, et les compare aux USD et pb exportés aux deux délais. Le développement et le test sont rejoués tels quels : ces commandes n’ajustent pas une règle.

## Lire une capture

- `capture.json` : serveur, identité de démo pseudonymisée, SDK, build, fuseaux, empreintes et ordre des frontières. `d` = date de Londres ; `s` = symbole. `utc0` = première frontière (14:30 Londres) en millisecondes UNIX UTC ; `shift` = écart en millisecondes de l’horloge murale brute du SDK par rapport à UTC ; `raw0 = utc0 + shift`. Les autres frontières ont les écarts de l’horloge londonienne indiqués dans `columns`, toutes le même après-midi. `split` indique la lecture par petites tranches en cas de réponse globale inadéquate.
- Chaque membre de `b` représente une frontière. `['ticks', n, pré, avant1, après1, avant2, après2]` : `n` est le nombre de ticks dans les 62 secondes entourant la frontière. Chaque témoin est `[indice_dans_la_tranche, décalage_ms_depuis_la_frontière, bid_entier, ask_entier]`. Diviser les prix par 100 000. `pré` = dernier tick strictement avant la frontière ; `avant1/après1` encadrent le délai de 1 s, `avant2/après2` celui de 2 s ; `null` = témoin absent. L’adjacence des indices préserve l’ordre des ticks à la même milliseconde. Les décalages sont identiques dans les horloges UTC et serveur à l’intérieur de ces courtes tranches. Une réponse sans ticks ou défectueuse porte un motif au lieu de prix ; l’analyse n’utilise pas de prix antérieur comme fill.
- `daily.csv.gz` : `mid`, `quote`, `net`, `stress`, `stress_fee` en pb/jour ; `usd`, `usd_stress`, `usd_stress_fee` en USD par nominal de 100 000 de devise de base ; `coef` est le coût en pb de rendement pour 1 pb de frais proportionnels supplémentaires sur **chaque** exécution. `both` et `pboth` sont les sommes des deux jambes correspondantes, pas des observations supplémentaires dans X4. Une ligne absente pour un bras signifie « journée non appariée pour cette famille », pas zéro. Retrouver son motif dans les frontières sources.

## Origine des données, pour une nouvelle extraction indépendante uniquement

Avec une copie vierge du répertoire d’étude (sans `boundaries` ni `capture.json`) sur le poste du projet, le lecteur Windows `capture.py` vérifie le serveur et le compte démo déjà connecté. Il ne comporte ni opération de marché, ni sélection de symbole, ni changement de compte. Il demande des ticks INFO à MT5 : le terminal peut synchroniser son propre cache auprès du serveur. Le calcul de P&L reste séparé et hors ligne. Commande d’acquisition utilisée depuis la racine :

```sh
env WINEDEBUG=-all WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
  '/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine' \
  ../.runtime/python-windows/python.exe -B -u research/global_audit/fixing/capture.py
```

Le serveur peut réviser son historique et des versions différentes de la compression peuvent donner des empreintes binaires différentes. Pour une seconde acquisition, comparer aussi les JSONL décompressés. Les cotes sont celles du serveur démo ; aucun prix observé n’est un reçu de transaction.
