# V5 : la sortie isolée, entrées natives fournies

Objet : branche stop `3,00 / 10,00` de **Combo Scalper (Mode 38)**, run achevé PF 1,78 sur `GOLD.pro M15`. Test **conditionnel** : on ne prédit pas l'entrée, on la **reçoit** (temps, sens, prix de remplissage et SL/TP initiaux réels). On ne cherche qu'à reproduire la **trajectoire du stop**. Hors ligne, aucun accès compte, aucun ordre.

**Hypothèse figée avant calcul.** Après le remplissage, le stop suit une règle de *trailing* à deux paramètres : tant que le profit favorable reste sous un seuil d'activation, le stop vaut une distance initiale fixe sous l'entrée ; au-delà, le stop vaut l'**extrême favorable atteint** moins une distance de suivi. Le stop ne fait que se **resserrer** (il n'est jamais desserré), et le take-profit reste inchangé — deux invariants déjà vérifiés sur 1 370 positions révisées ([SORTIE.md](SORTIE.md)).

**Protocole.**
1. Ne lire que les caches M1 locaux et le couple rapport/journal déjà utilisés. Les extrêmes M1 approchent les ticks réels ; l'ordre intra-minute n'est pas connu.
2. Pour chaque **édition native** (ligne `position modified`), calculer l'extrême favorable atteint depuis le remplissage jusqu'à l'instant de l'édition, puis comparer le stop **prédit** au stop natif, au centime.
3. Ajuster trois paramètres — `initial_dist`, `distance`, `act` — sur **2018–2021 uniquement**, sur une grille fixée d'avance (`initial_dist ∈ {240…320}` pas 10 centimes ; `distance ∈ {60…140}` pas 10 ; `act ∈ {0,50,100,150,200,210,220,250,300}`). Critère : maximiser le nombre d'éditions reproduites **au centime**. Aucun réajustement après.
4. Évaluer **2022–2025** sans retoucher les paramètres, et le run distinct 2026 si ses tickets sont disponibles. Rapporter : part d'éditions exactes, à ≤10 centimes, et part de positions dont **toutes** les éditions sont reproduites.
5. Contrôles négatifs : `distance` figée vs `act` figée (une seule dimension), et une variante « pas fixe » pour montrer la sensibilité sans choisir le meilleur a posteriori.

**Limites.** Le test ne valide ni l'entrée, ni l'acceptation marge/volume, ni le P&L. Il dit seulement si la **règle de sortie** est comprise *conditionnellement aux entrées natives*. Les sorties `market_close` explicites ne sont pas prédites par un trailing et sont comptées à part. Aucun réglage ne sera choisi parce qu'il rend le profit séduisant.
