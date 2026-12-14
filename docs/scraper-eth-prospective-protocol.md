# Protocole prospectif ETHUSD — figé le 14 décembre 2026

**Question.** Les niveaux de Scraper apportent-ils un avantage une fois
le filtre bid/ask et le coût de transaction identiques ? Le [rejeu
exploratoire](scraper-eth-execution-audit.md) a déjà vu les données jusqu'au
11 décembre. Le 12–14 décembre a aussi été consulté lors de tests antérieurs.

## Plan de validation

1. **Contrôle technique immédiatement** : fixtures et rejeu d'un court lot
   historique déjà vu, en lecture seule. Ne pas s'en servir pour retoucher
   le seuil, les sorties ou la latence.
2. **Période de test** : `[2026-12-15 00:00, 2027-02-09 00:00)` UTC,
   huit semaines civiles de mardi à mardi, samedis et dimanches compris.
   Collecter les cotations bid/ask OANDA TMS ETHUSD en UTC sur compte démo,
   avec séquence source, bornes, manifeste de couverture et empreinte.
   Distinguer une fermeture attestée d'une fenêtre manquante. Pas de service
   persistant ajouté dans ce lot ; import par fenêtres bornées en lecture
   seule quand l'historique est disponible. Ne pas interrompre Calibrain.
3. **Calcul après clôture** : conserver les placements de Scraper tels qu'ils
   sont produits et les rejouer en continu sur une chauffe de 45 jours et la
   série de test, sans repartir à zéro à minuit. Pivots calculés exclusivement
   sur les barres déjà closes. Geler les entrées/sorties prospectives si des
   données nécessaires manquent ; ne pas relier deux sessions par un faux tick.

## Deux bras, seul le niveau change

- Tous les événements `place_stop`, y compris ceux dont le stop original ne
  se déclenche jamais, fixent les décisions du test. Activer les deux bras au
  premier tick **après** la seconde journalisée du placement. Les bras partagent
  donc signal/side et distance de stop initiale `R`. On compare la **valeur du
  niveau conditionnellement à la décision du clone**, pas le clone à une
  stratégie autonome sans pivots.
- **Modèle** : niveau du stop candidat de Scraper. **Témoin** : niveau fixé à
  `ask + 0,5 R` pour un achat ou `bid − 0,5 R` pour une vente, à l'activation.
  Cette règle n'utilise ni pivots ni cours futurs.
- Surveiller le niveau au plus 60 min. Après le premier franchissement de
  l'ask (achat) ou du bid (vente), attendre au plus 60 s un franchissement par
  **les deux côtés** et un spread ≤ **0,10 R**. Exécuter sur le premier tick
  après 500 ms (principal), recontrôler le niveau et le spread ; si le contrôle
  échoue, pas d'entrée sur cette intention. Sensibilité figée à 3 s ; ne
  jamais la choisir a posteriori à la place du scénario principal.
- Une position maximum par bras. Le prochain signal disponible est traité
  par ordre de décision, pas par son rendement futur. Achat à l'ask / sortie
  au bid, inversement pour une vente. Sortie à −1R sur la première cotation
  liquidable qui franchit le seuil ou à 15 min. Les sauts ne sont pas plafonnés
  à −1R. Coût additionnel principal +1 pb aller-retour du nominal, stress
  +2 pb. Toutes les valeurs sont des R simulés, pas un résultat de compte.
- Séparer les non-déclenchements, les refus et les plages non mesurables.
  Toute discontinuité de plus de 30 s est signalée par le banc de rejeu,
  même si le marché peut être fermé. Une clôture non mesurée après entrée
  bloque ce bras jusqu'à l'expiration de l'horizon. Pas de score final si la
  couverture des heures ouvertes est <99 % ou si plus de 2 % des intentions
  par bras restent non mesurables. Sensibilité additionnelle à −2R par
  position entrée sans sortie mesurable, sans imputer les autres.

## Critères décidés avant lecture des résultats

Minimum **100 clôtures par bras** et activité sur au moins **6 des 8**
semaines pour chaque bras. Sinon verdict *échantillon insuffisant* (aucune
prolongation choisie d'après les résultats). Cumuler par semaine UTC en
incluant les semaines sans trade ; bootstrap **apparié par semaine** (20 000
rééchantillonnages, graine 20261214). Rapporter les totaux, le R/trade, le
drawdown du cumul journalier, les refus et les écarts de fréquence. Conditions
pour poursuivre en observation : borne basse IC95 >0 **à la fois** pour le
modèle et pour modèle − témoin au scénario principal, net et écart positifs
avec +2 pb, gain net positif sans la meilleure semaine, drawdown ≤20R.
Un résultat favorable reste une validation de recherche, pas une autorisation
de trading.

**Dépendances** : cache historique présent ; cotations prospectives pas
encore disponibles au gel ; pas de preuve native de liquidité/fills. La
référence doit être renouvelée via une source journalisant les fenêtres
non couvertes, pas en déduisant les fermetures à partir d'un cache vide.
Le marché démo, les ordres et l'Auto-trade ne font pas partie du test.

## Contrôle technique du 14 décembre (hors validation)

Le composant de comparaison est
[`eth_prospective_probe.py`](../research/ea_analysis/scraper_gold/eth_prospective_probe.py).
Contrôle sur le 7–11 décembre déjà étudié : **608 405 cotations**,
**85 placements** dont **6** activations sans cotation fraîche, **79**
intentions appariées. Scraper : 1 clôture, 70 niveaux jamais déclenchés,
5 non confirmés et 3 non mesurés. Témoin : 11 clôtures, 13 non déclenchés,
41 non confirmés, 11 recotations refusées, 1 signal ignoré pour chevauchement,
2 non mesurés. Les placements de ce contrôle proviennent du rejeu
historique journalier ; le comparateur garde son état entre jours. Ces
chiffres vérifient que le mécanisme est exercé et mettent en garde sur
le faible nombre d'entrées, pas sur la rentabilité.

Les tests automatisés contrôlent le bid/ask, la recotation, le stop franchi
avec saut de prix, l'ordre temporel et le signalement des trous. Le
collecteur prospectif et l'évaluation statistique finale ne sont pas
encore exécutés. Le filtre n'est activé dans aucun modèle.
