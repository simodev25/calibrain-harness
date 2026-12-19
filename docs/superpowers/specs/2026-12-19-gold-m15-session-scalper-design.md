# Conception — EA scalpeur de session, or M15

Date : 2026-12-19 · Branche `qlib` · Compte : OANDA TMS démo uniquement

## Intention

Construire un **Expert Advisor MT5 qui scalpe l'or en M15 de façon autonome** sur les ouvertures de
session (Londres et New York), pour l'utilisateur. Le robot décide et agit seul selon des
règles figées ; l'utilisateur veut un scalping (trades courts, plusieurs par jour).

Pourquoi ce design : la session a montré que la prédiction de prix M15 par ML ne passe pas
la validation (IC ≈ 0) et que les coûts (spread médian 3 points) tuent le scalping haute
fréquence. L'approche retenue mise sur le seul moment où l'or bouge franchement : les heures
qui suivent les ouvertures de Londres et de New York.

## Objectifs

- Un EA MQL5 avec des règles simples, explicables, aucune optimisation post-hoc.
- Validation **dans le simulateur Python corrigé** (réutilisation du replay de
  `2026-12-19-gold-m15-audit`) AVANT tout code EA : signal calculé uniquement à partir de
  bougies clôturées, stop vérifié dès la bougie d'entrée, exécution à la bougie suivante,
  coûts réels (demi-spread mesuré, glissement 0,25 pb).
- Calibration sur la première partie des données, validation sur la fin jamais vue.
- Déploiement final **sur le compte démo uniquement**.

## Non-objectifs et anti-objectifs

- **Non-objectif** : battre le buy-and-hold. Un scalpeur n'investit pas, il trade l'agitation
  de prix. Les critères de réussite sont : profitable net de coûts sur la période de
  validation, drawdown maîtrisé, pas de dépendance à un paramètre unique.
- **Anti-objectif** : activer Auto-trade ou trader du réel sans accord explicite de
  l'utilisateur à chaque étape.
- **Anti-objectif** : répéter l'erreur des runs précédents — tuner sur tout l'historique et
  annoncer un résultat non validé.

## Contraintes

- Données M15 or disponibles : `runs/qlib/2026-12-19-gold-m15-ranked/data/gold-m15-mt5.json`
  (100 398 barres, ≈ 2024→2026-12). C'est court pour un scalpeur — le rapport le dira.
- Fuseau serveur OANDATMS : Europe/Warsaw. Les ouvertures de session dépendent des heures
  d'été/hiver (DST) de Londres et New York.
- Coordonnées courtier : point or = 0,01, contrat 100 oz.
- Environnement MT5 via Wine ; la compilation MQL5 peut nécessiter MetaEditor (à tester ;
  à défaut, l'utilisateur compile en un clic dans le terminal).
- Les tests Python du dépôt : `.venv/bin/python -m pytest -q tests`.

## Approches considérées

1. **Scalpeur de session (CHOISIE)** — ordres stop sur cassure du range des premières
   bougies de session. Beaucoup de trades, profil « vrai scalping ». Le plus proche du
   désir de l'utilisateur.
2. Suiveur de tendance H1 avec entrées M15 — moins de trades, plus lent, écarte du scalping
   demandé. Écartée.
3. Prédiction ML de prix M15 — rejetée cette session (IC ≈ 0, 17/18 configs perdantes).

## Règles de la stratégie (figées avant validation)

Paramètres de base, calibrables uniquement sur la période d'entraînement (voir plus bas) :

- **Deux fenêtres par jour**, en heures du serveur, calculées en fonction de l'heure d'été :
  - Londres : range = les 4 bougies M15 après l'ouverture de Londres (08:00 Europe/London)
  - New York : range = les 4 bougies M15 après l'ouverture de New York (09:30 America/New_York)
- **Entrée** : ordre stop au plus haut du range (achat) + au plus bas (vente). Si les deux
  sont déclenchés, la seconde position remplace la première (inversion), jamais deux en même temps.
- **Stop** : côté opposé du range. **Objectif** : 1,5 × le risque. **Sortie temporelle** :
  fin de session + 2 h au plus tard.
- **Maximum 2 trades par session et par jour** ; aucun trade si le range est plus petit que
  2 × le spread mesuré (l'ordre serait mangé par les frais).
- **Risque** : 0,5 % de l'équité par trade ; **arrêt de la journée** à −1,5 % cumulé.
- Coûts : demi-spread de la bougie clôturée précédente (export `spread.json` de l'audit),
  glissement 0,25 pb, pas de financement (trades intrajournaliers).

## Plan de validation (avant tout code EA)

1. Rejouer les règles dans le simulateur corrigé (`2026-12-19-gold-m15-audit/src/replay.py`)
   sur les 100 398 bougies M15.
2. Calibration des SEULS paramètres libres (taille du range en bougies, multiple d'objectif,
   seuil de range minimal) sur **2024 → mi-2025** ; validation froide sur **mi-2025 → 2026-12**.
3. Robustesse : Londres et New York rapportés séparément ; stress coûts ×2 ; résistance aux
   jours de non-trading (arrêt journalier atteint).
4. **Critère de passage** : profitable net sur la période froide, profit factor > 1,3,
   drawdown < 10 %, aucun paramètre dont le retrait change le signe du résultat.
   Si échec : rapport honnête, pas d'EA déployé, l'utilisateur décide de la suite.
5. Si passage : EA MQL5 fidèle aux règles figées, backtest MT5 Strategy Tester sur les
   mêmes dates, comparaison du nombre de fills avec le replay Python.

## Livrables

- `runs/qlib/2026-12-19-gold-session-scalper/` : `report.md`, métriques JSON, `src/` (étude
  et replay), `ea/` (fichier `.mq5`).
- Un déploiement démo **seulement après** accord explicite de l'utilisateur sur le rapport.

## Décisions prises à la relecture (builder check)

1. **Plafond de trades** : 2 trades **par session** (donc jusqu'à 4 par jour). Une inversion
   (cassure haussière stoppée, puis déclenchement bas) consomme une unité du budget de la
   session. L'arrêt journalier à −1,5 % reste atteignable (3 pertes de 0,5 % sur 4 trades).
2. **Sortie temporelle** : au plus tard **2 h après l'entrée**, c'est la règle qui prime.
   Un trade de Londres (entrée au plus tard ~12:00, sortie ~14:00) est clos avant
   l'ouverture de New York (15:30) — aucune position ne chevauche l'autre session.
3. **Durée de vie des ordres stop** : posés à la clôture de la 4ᵉ bougie du range,
   **annulés 2 h après la fin de la fenêtre** de cassure s'ils n'ont pas été touchés.
   Aucun ordre dormant en fin de journée.
4. **Capital de référence** : le replay Python et le Strategy Tester utilisent tous deux
   **10 000 USD** de dépôt initial (le solde réel du démo est de 50 804 € ; la taille suit
   l'équité, donc la comparaison est inchangée). Le replay signalera tout ticket sauté par
   arrondi au lot minimal.
5. **Critère de parité fills** : la comparaison du nombre de trades se fait en mode
   **M15/OHLC** (bougie par bougie, comme le replay Python). Le mode « ticks réels » est
   rapporté en complément comme test de robustesse, jamais comme critère de parité.
6. **Frontière et critère de sélection** : la période froide commence le **2025-07-01
   inclus**. La sélection dans la grille des trois paramètres libres maximise le profit
   factor sur la période d'entraînement, sous contrainte d'au moins 40 trades
   d'entraînement — critère documenté ici AVANT le premier résultat froid.

## Ce qui reste à l'ingénieur

- Le chemin de compilation MQL5 (MetaEditor via Wine ou compilation manuelle par l'utilisateur).
- Le calendrier DST : convertir les ouvertures de session en heures serveur jour par jour
  (Python : `zoneinfo` ; EA : heures saisies en paramètres, ajustées deux fois par an).
- Le format des logs et du journal de trades de l'EA.