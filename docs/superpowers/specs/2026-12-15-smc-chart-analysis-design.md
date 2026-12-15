# Analyse SMC dessinée sur le graphique du Monitor (réplique EXUNU)

Date : 2026-12-15 · Branche : `feature/jev-backtest` · Statut : à approuver

## Intention

L'utilisateur veut, dans le graphique du Monitor (`web-next`, panneau `a-chart`), un bouton qui
lance une analyse de marché « smart money » et la dessine sur le graphique **exactement comme
EXUNU** (https://www.exunu.com/signals) : mêmes objets, même ordre d'apparition, mêmes animations,
mêmes couleurs, même suivi du trade en pips. L'analyse doit être produite par **son propre
système** à partir des bougies MT5 (compte démo OANDA), et pas recopiée d'EXUNU.

Pourquoi : avoir chez soi la lecture de marché d'EXUNU (liquidités, zones, structure, plan
Entrée/SL/TP) sur ses propres symboles et ses propres données, et pouvoir la tester.

## Objectifs

1. Un moteur Python déterministe qui, à partir des bougies MT5, produit une analyse **au même
   format que l'objet `result` d'EXUNU** (voir `research/exunu/last_analysis.json`).
2. DeepSeek V4.1 Flash (`deepseek/deepseek-v4.1-flash` via OpenRouter, clé existante
   `OPENROUTER_API_KEY`) rédige uniquement les textes : `setupName`, `headline`, `insights`,
   `recommendationDetail`, `marketStatus.title/headline/detail/waitingFor`.
3. Un bouton dans l'en-tête du graphique du Monitor qui lance l'analyse du symbole et de
   l'unité de temps affichés, puis joue la même séquence animée qu'EXUNU.
4. Le même rendu qu'EXUNU sur le graphique, porté depuis leur code client (lightweight-charts v5,
   déjà utilisé par `web-next`).
5. Des tests : unitaires sur le moteur, et un harnais de comparaison avec de vraies analyses
   EXUNU capturées.

## Non-objectifs

- Aucun ordre MT5. Le bouton ne fait que de l'analyse ; il ne touche ni au trading auto, ni aux
  positions, ni au superviseur.
- Pas de chat vocal, de partage, d'alertes push, de multilingue (anglais par défaut, textes FR
  possibles plus tard). Pas d'écran d'historique (l'historique est seulement stocké).
- Pas de reproduction du site EXUNU en dehors du graphique et de la carte de suivi du trade.

## Anti-objectifs (échec même si « ça marche »)

- Des prix inventés par le modèle : tout prix affiché doit sortir du moteur. Le texte DeepSeek
  est vérifié et rejeté s'il cite un prix absent de l'analyse.
- Un bouton qui déclenche un trade ou modifie la configuration du bot.
- Un rendu « inspiré de » au lieu du même rendu : couleurs, durées, easing, étiquettes et ordre
  doivent correspondre au code EXUNU.
- Un résultat qui change à chaque clic sur les mêmes bougies (hors texte).

## Contraintes

- Backend : `ctb/server.py` (aiohttp). Bougies dans `engine.store[sym].bars[tf]`, unités
  `["1","5","15","60","240"]`, 1000 barres max. Pas de 1D : la construire par agrégation du 240.
- Frontend : Next 16 / React 19 dans `web-next` (lire `node_modules/next/dist/docs/` avant
  d'écrire, cf. `web-next/AGENTS.md`). Graphique : `components/Charts.tsx` `PriceChart`, en-tête
  `ChartHeader` dans `components/Monitor.tsx`.
- Appel modèle : reprendre le transport de `ctb/supervisor/provider.py` (OpenRouter,
  `response_format` json_schema strict, `reasoning: {effort: "none"}`, plafond de prix, timeout).
- Compte démo seulement (`AGENTS.md` racine). Rien n'est poussé ni fusionné.
- Le code EXUNU sert de référence locale (`research/exunu/`), il n'est pas livré tel quel.

## Approches envisagées

- **A. Moteur Python déterministe + DeepSeek pour le texte** — retenue par l'utilisateur.
  Prix exacts, reproductible, comparable à EXUNU, coût minime.
- B. Le code propose des candidats, DeepSeek choisit — écartée : non déterministe, plus dur à
  tester, s'écarte d'EXUNU dont le moteur est déterministe côté serveur.
- C. DeepSeek fait tout depuis les bougies brutes — écartée : prix hallucinés, invérifiable.

## Ce qu'EXUNU fait (référence relevée)

Sources dans `research/exunu/` (bundles client dé-minifiés, récupérés le 2026-12-15) :

- `chart-primitives.js` : rendu graphique. Module `91053` = boîte de trade animée (`n$`, 26
  bougies de large, chemin en 2 jambes, étapes entry → risk → reward → path, pastilles SL/TP1/TP2,
  « R:R 1:x », étiquettes d'axe colorées). Module `81895` = composant graphique : création des
  primitives `lv:` (niveaux), `pb:`, `zn:` (zones OB/FVG), `rg:` (range + équilibre + OTE),
  `mk:` (marqueurs BOS/MSS), `lq:` (liquidités, en 15m seulement), avec révélation animée `e4`
  (sens ltr/rtl/ttb et durées 550/650/700/850/900/320 ms). Module `29711` = calcul pips, étape
  du trade, progression. Palette sombre : `trade 255,255,255`, `tradeRed 246,70,93`,
  `tradeGreen 46,189,133`, `tradeFill [.015,.2]`, `bull 52,211,153`, `bear 240,92,108`,
  `ob 96,165,250`, `fvg 148,163,184`.
- `signals-page.js` : orchestration. Fonction `y` (≈ l.5595) qui transforme `result` en couches
  `{liquidity, markers, zones, range, levels, plannedOnly}` ; ordre de révélation
  `liquidity 0 → markers 1 → zones 2 → range 3 → levels 4` et `entry 0, sl/be 1, tp1 2, tp2 3` ;
  curseur d'agent (`cursor.place`, `cursor.range`, `cursor.entryZone`, `cursor.leg`,
  `cursor.path`) ; fusion avec l'analyse précédente (≤ 4 zones et 4 liquidités par côté
  conservées si encore valides, tolérance 0,04 % du prix).
- `signal-card.js` : carte de suivi (fonctions `ee`, `et`, ≈ l.4496-4935) : pips en direct
  `(prix − entrée)/pip` signé, compteur animé 900 ms, piste Stop/Entrée/TP1/TP2 avec point
  pulsant, étapes running/tp1/tp2/stopped/breakeven, « X pips to TP1 ».
- Pip : 1e-4 pour EUR/USD, 0,1 pour l'or ; repli 1e-4.

Format `result` (exemple réel or 15m, `last_analysis.json`) : `symbol, timeframe, direction
(BUY|SELL|NEUTRAL), entry, stopLoss, takeProfit1, takeProfit2, riskReward, htfBias, trend,
setupName, headline, decimals, insights[], zones[], entryZone, pendingZone, levels[],
markers[], ote{low,high}, recommendation, verdictLabel, plannedLevels, basedOnClose, createdAt,
liquidityTargets[{price,label BSL|SSL,side,timeframe,primary,state,time,external}],
dealingRange{high,low,equilibrium,from,highFrom,lowFrom,timeframe}, marketStatus{htf,
direction, drawLabel, drawPrice, drawSide, stage awaiting_zone|awaiting_sweep|awaiting_shift|
awaiting_retrace|ready|none, waitingFor, title, headline, detail, focus, statusTag, phases[4],
structureShift{direction,confirmed,kind,sweepTime,sweepLevel,raidExtremeTime,raidExtreme}}}`.

Leur détection est côté serveur (`runAnalysisAction`) et invisible : le moteur est donc à
**réécrire**, sa fidélité se mesure par comparaison.

## Conception

### 1. Moteur `ctb/smc/` (Python, pur, sans I/O)

Entrée : bougies fermées par unité de temps (15, 60, 240, 1D agrégé), prix courant, pip,
décimales. Sortie : dict au format `result` ci-dessus (champs texte remplis par des gabarits
par défaut, que DeepSeek remplace ensuite).

Étapes, dans cet ordre, chacune testable seule :
1. Swings (fractales) par unité de temps → liquidités BSL (sommets) / SSL (creux), état
   `untapped|swept`, `external` = unité supérieure à celle du graphique, `primary` = cible la
   plus proche dans le sens du biais.
2. Biais HTF (4H) et tendance (unité du graphique) : `bullish|bearish|sideways`.
3. Structure : BOS (cassure dans le sens) et MSS/CHoCH (changement) avec `time`, `fromTime`,
   `price`, `bias`.
4. Zones : order blocks et FVG non mitigés, `bull|bear`, `primary`.
5. Dealing range (dernier swing haut/bas significatif), équilibre, OTE (62–79 % du range).
6. Étape `marketStatus.stage` : zone → sweep → shift → retrace → ready, avec niveau à
   confirmer (`detail` « needs a close below X »).
7. Plan quand `ready` : entrée dans la zone, SL au-delà de la zone/extrême du sweep, TP1 =
   liquidité interne, TP2 = liquidité primaire ; `riskReward` ; sinon `plannedLevels` ou rien.

Les seuils (taille des fractales, ATR minimal, etc.) sont des paramètres réglés pour se
rapprocher d'EXUNU via le harnais de comparaison.

### 2. Narration DeepSeek `ctb/smc/narrate.py`

Un appel par analyse, schéma JSON strict avec seulement les champs texte. Entrée : l'analyse
calculée (sans texte). Validation : tout nombre cité doit être un prix présent dans l'analyse
(à la tolérance des décimales) ; sinon on garde les gabarits. En cas d'erreur, de clé absente
ou de timeout (20 s), on renvoie l'analyse avec les gabarits et `narration: "fallback"` : le
dessin ne dépend jamais du modèle.

### 3. Routes

- `POST /api/smc/analyze` corps `{symbol, tf}` : lance le moteur, applique la fusion « analyse
  précédente » d'EXUNU, enregistre et renvoie `{result}` immédiatement (textes = gabarits,
  `narration: "pending"`). L'animation démarre sur cette réponse.
- La narration DeepSeek tourne en tâche de fond ; `GET /api/smc/{symbol}` renvoie l'analyse
  courante (textes remplacés quand prêts, `narration: "done"|"fallback"`) et l'état du suivi.
  Le front interroge cette route (comme EXUNU, 8–15 s) ; pas de flux dédié.
- `DELETE /api/smc/{symbol}` : efface l'analyse et arrête son suivi.
- Erreurs : 404 symbole inconnu, 409 pas assez de bougies ou unité non supportée. Aucune
  écriture MT5.

### 3 bis. Suivi complet côté serveur (décision utilisateur)

Comme EXUNU, le serveur suit chaque analyse active :
- **Persistance** : analyses et plans dans un fichier SQLite dédié `smc.db`, dans le même
  dossier de données que la base existante (même modèle que le journal des backtests), une ligne
  active par symbole, historique des états conservé ; survit au rechargement de page et au
  redémarrage du serveur.
- **Relance automatique** : à chaque bougie fermée de l'unité de l'analyse, pour les symboles
  ayant une analyse active (bouton cliqué, non effacée), le moteur est relancé et fusionné avec
  la précédente (règle EXUNU). Tant qu'un plan est en cours, il n'est pas remplacé ; seules
  les couches de contexte sont rafraîchies.
- **Cycle du plan**, sur le prix MT5 en direct (bid/ask selon le sens) : `pending` (entrée pas
  atteinte) → `running` → `tp1` → `tp2` | `stopped`. Après TP1, SL déplacé à l'entrée
  (`breakeven{movedAt, previousStopLoss, barAtMove}`) ; un stop ensuite donne
  `stopped` + breakeven (« partialThenStopped »). Plan non déclenché invalidé si le prix
  touche le SL ou TP1 avant l'entrée (`cancelled`), ou si une nouvelle structure l'annule
  (`withdrawn`). Champs alignés sur ceux d'EXUNU (`outcome`, `hitPrice`, …).
- Purement analytique : aucun ordre, aucune interaction avec le bot ou le superviseur.

### 4. Frontend `web-next`

- `ChartHeader` : bouton « Analyse » (même style `mini` que le reste), état en cours / erreur.
- `lib/smc.ts` : port fidèle de la fonction `y` (résultat → couches), de l'ordre de révélation
  et de la logique pips/étapes (`29711`).
- `components/smc/` : primitives lightweight-charts portées depuis `chart-primitives.js`
  (niveaux, zones, range+OTE, marqueurs, liquidités, boîte de trade animée, révélation `e4`,
  curseur d'agent avec ses libellés). Attachées à la série bougies de `PriceChart` ; retirées
  quand on change de symbole/unité ou qu'on efface.
- Carte de suivi du trade (pips en direct, piste, étapes) affichée sous le graphique quand
  l'analyse a un plan, alimentée par le prix live du store.

### 5. Tests

- `tests/test_smc_*.py` : fixtures de bougies synthétiques pour chaque étape (swing, sweep,
  BOS/MSS, OB/FVG, range/OTE, plan, stage), déterminisme (même entrée → même sortie), schéma.
- Narration : client OpenRouter simulé (succès, prix inventé rejeté, timeout → fallback).
- Route : test aiohttp comme `tests/test_backtest_routes.py`.
- Suivi : cycle pending→running→tp1 (breakeven)→tp2/stopped, cancelled/withdrawn, relance sur
  bougie fermée sans écraser un plan en cours, persistance après redémarrage (SQLite temporaire).
- Frontend : `node --test` sur `lib/smc.ts` (couches, ordre, pips, étapes) ; un test
  navigateur dans le style de `tests/browser_*.py` qui clique le bouton et vérifie que les
  primitives apparaissent.
- Comparaison EXUNU : `research/exunu/capture.py` lit via Safari (AppleScript, onglet
  connecté) les analyses `exunu:last-analysis:*` et les enregistre avec leur horodatage ;
  `research/exunu/compare.py` rejoue notre moteur sur les bougies MT5 du même instant et
  rapporte les écarts (liquidités appariées à ±0,04 %, range, OTE, étape, direction, plan).
  Les flux de prix différant (EXUNU vs OANDA), c'est un rapport de fidélité, pas un test
  bloquant.

## Décisions prises par l'utilisateur

- Moteur déterministe + DeepSeek pour le texte (approche A).
- Bouton dans le graphique du Monitor ; même animation qu'EXUNU.
- Modèle : DeepSeek V4.1 Flash.
- Tests autorisés, y compris avec son onglet EXUNU connecté.
- Suivi complet du trade côté serveur, persistant, avec relance automatique (§3 bis).

## Choix faits par l'assistant (à vérifier)

- **Unités** : bouton actif en 15m, 1H, 4H (ensemble EXUNU), désactivé en 1m/5m avec info-bulle.
  Liquidités dessinées en 15m uniquement (comme EXUNU). Hiérarchie HTF : 15m→4H, 1H→4H,
  4H→1D (1D agrégé depuis le 240). Liquidités « external » = unités au-dessus du graphique.
- **Symboles** : tous les symboles MT5 du Monitor (forex `.pro`, `GOLD.pro`, indices). Pip
  déduit des décimales du symbole (`digits` 5/3 → 10 points, 2 pour l'or → 0,1, etc.,
  table explicite dans le code et testée), décimales d'affichage = `digits`.
- **Format complet** : le moteur produit aussi `no_direction`, `drawnWait`,
  `awaitingSweepLabel/Price`, `nextSession`, `confidence`, `confluences`, `headlineFrom`, et les
  liquidités de session (hauts/bas Asie, Londres, New York, définis en heure de New York, libellés
  `AS H/L`, `LO H/L`, `NY H/L`) en plus des `Swing H/L`. C'est une 8e étape de détection.
- **Textes** : gabarits moteur (`headlineFrom: "engine"`) remplacés par DeepSeek quand la
  narration réussit (`headlineFrom: "model"`).
- **Animation** : démarre immédiatement sur le résultat du moteur ; les textes se mettent à jour
  quand la narration arrive.
- **Comparaison** : faite en direct — `capture.py` enregistre l'analyse EXUNU et, au même
  moment, appelle notre moteur sur les bougies MT5 courantes. Calibrage sur `EURUSD.pro` et
  `GOLD.pro`. Rapport d'écarts, pas de seuil bloquant ; on arrête le réglage quand les
  liquidités, le range et l'étape concordent sur la majorité des captures.

## Laissé au constructeur

- Algorithmes exacts de détection et leurs seuils (à régler par la comparaison).
- Découpage des fichiers à l'intérieur de `ctb/smc/` et `components/smc/`.
- Gabarits de texte par défaut.
