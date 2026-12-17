# Jev Forex M15 — séparer le signal de la sortie

**16 décembre 2026 — diagnostic hors ligne, pas une validation.** Le but
n'est pas d'obtenir plus de signaux, mais de vérifier si Jev apporte une
information indépendante de la référence historique, puis si cette
information reste utile après exécution et coûts.

## Comparaison

1. **Signal** : sens de probabilité de Jev, sens de la référence historique,
   sens choisi par leurs espérances de gains respectives et sens opposé de
   Jev comme contrôle. Les directions et les sorties sont comparées sur les
   mêmes événements Forex.
2. **Sortie** : TP/SL d'origine contre stop inchangé avec sortie à l'horizon.
   Minutes MT5 complètes uniquement, aucun prix synthétique. Stop prioritaire
   si les deux niveaux sont touchés dans la même minute, exécution pénalisée
   si l'ouverture franchit le stop. Coûts enregistrés à la décision ;
   stress de +1 pb. R normalisé par le stop d'origine.
3. **Calibration** : mélange entre prévision et référence (poids 0, 0,25,
   0,50, 0,75, 1) ajusté sur le score de Brier avant chaque journée UTC.
   Fenêtre croissante contre fenêtre de sept jours, 30 fenêtres pour
   ajuster, labels déjà enregistrés, purge et embargo de 10 % de l'horizon.

Sur l'instantané du 16 à 16:42 UTC : 3 313 lignes M15 appariées, 41 écarts
de prévision nuls exclus pour comparaison commune. Analyse principale :
événement marché et aucun blocage dur enregistré, sélection des horizons
non chevauchants par paire. Période récente après le 12 à 00:00 UTC :
86 observations réparties sur quatre journées. Les quatre jours, déjà
consultés dans d'autres audits, ne constituent pas une réserve vierge.
Les chemins d'exécution ne sont pas un portefeuille ni des fills MT5.

| Choix du sens, période récente | TP/SL | Stop + horizon |
|---|---:|---:|
| Référence historique, meilleure EV | −0,0289 R | −0,0653 R |
| Jev, meilleure EV brute | −0,1560 R | −0,1732 R |
| Référence historique, probabilité de direction | −0,0591 R | −0,0816 R |
| Jev, probabilité de direction | −0,1012 R | −0,1237 R |

Jev et la référence donnent le même sens 82 fois sur 86. Sur les quatre
désaccords, Jev n'améliore pas le résultat agrégé. Calibration croissante :
−0,0978 R ; fenêtre de sept jours : −0,1012 R. La sortie à l'horizon
dégrade ici en moyenne la direction Jev de −0,0224 R ; avec +1 pb de coût,
elle atteint −0,1804 R. Sur le sous-ensemble à horizon fixe de 240 min
(84 observations), le signe des comparaisons ne change pas. Aucun résultat
ne justifie de remplacer TP/SL, de rendre Jev contrarien ou de baisser les
filtres. Les intervalles par jour sont descriptifs vu les quatre blocs :
ne pas conclure que tout futur signal Jev est impossible.

## Pistes pour de nouvelles prévisions

| Famille | Hypothèses à départager (non essayées sauf mention) |
|---|---|
| Amélioration classique | Recalage direction seul (testé, non retenu) ; prompt Forex à horizon fixe |
| Inversion | Sens opposé (contrôle testé) ; prédire le risque de faux départ plutôt que le sens |
| Soustraction | Direction sans prévision TP/SL (testée) ; référence + abstention plutôt que signal quotidien |
| Transfert | Test apparié type essai contrôlé ; prévision des résidus type correction météo ; budget de coût comme seuil de détection |
| Recombinaison | Direction indépendante et sortie au temps (testée) ; confirmation par force relative de la devise sur autres paires |
| Changement de cible | Prédire le rendement **supplémentaire net** contre la référence ; ne faire un appel que lorsque deux références mécaniques divergent |

Priorité : **prévision résiduelle en observation seulement** (impact 4,
plausibilité 3, testabilité 5, faisabilité 4, nouveauté 4, réversibilité 5 :
80/100, jugement de priorité). Comparer prévision Jev Forex actuelle et
variante qui ne prévoit que la correction de la probabilité historique,
sur les mêmes décisions fraîches, sans changer l'exécution. Un prompt
Forex prioriserait le même horizon pour les deux prévisions, mais ne
prouverait pas à lui seul l'information supplémentaire. Ajouter d'autres
paires comme variables multiplierait les dépendances et les risques de
fuite ; à reporter. Aucun nouvel appel ni test prospectif n'a été lancé.

À figer avant les données neuves : coût observé puis stress +1 pb,
TP/SL existants pour isoler l'effet du signal, référence sans Jev et
abstention, report du taux de couverture, mesure d'économie **par
opportunité** et non seulement par signal. Rejeter si la borne basse
de l'amélioration nette ne dépasse pas zéro sur la réserve prospective.
Garder toute variante hors exécution tant que la valeur absolue nette
et l'avantage sur la référence ne sont pas tous deux établis.

Artefacts locaux : `data/jev-fx-20261216-1641/direction-exits-exploratory.json`
et `direction-calibration-sensitivity.json`. Contrôles : identifiants
uniques, labels de bracket reproduits avant pénalité de gap, appariement
du périmètre, absence de chevauchement par paire, aucun entraînement
sur labels futurs. Analyse limitée aux données MT5 archivées, pas un
signal de marché ni une estimation macro.
