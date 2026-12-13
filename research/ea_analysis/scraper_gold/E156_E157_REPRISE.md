# E156–E157 — transfert du pivot et budget avec position

## E156 — reporter E155 sur le preset complet

- [x] Vérifier les références scellées E150/E155. Reprendre le preset entier d'E150, sans changer ses entrées, et le flux personnalisé validé par E155. Fenêtre du **15/06 au 11/07/2026** (fin exclue), GOLD.pro M15, 1 minute OHLC, 100 ms, dépôt 10 000 USD, levier 1:100.
- [x] Vérifier hors ligne les quatre bras à Bid/Ask **4 349,14 / 4 349,28** : contrôle (stop B hypothétique **4 365,16** ; âge 19 H1), puis sommet **4 360,00** à **09:59 / 10:59 / 11:59** (stop B **4 355,50**, âges **3 / 2 / 1**). Le candidat C reste **4 365,76**. Le flux âge 3 a la même empreinte que la variante E155 déjà passée.
- [x] Rejouer le contrôle et obtenir la trace entière d'E150. Jouer âge 3. Exiger préfixe exact jusqu'au retrait C, mêmes volumes, carnet, solde, absence de position et cotations au créneau cible.
- [x] Si le même retrait donne **B achat 4 355,50** plutôt que **B vente 4 308,41**, mesurer ensuite la sensibilité par les bras âge 2 et âge 1. Un succès sur âge 3 seul ne justifie pas un minimum universel de trois H1. Un changement avant retrait invalide la comparaison au tick cible.

### Résultat E156 : effet transféré au preset complet

| Bras MT5 | Premier ordre après le retrait C de 13 h | Préfixe exact contre le contrôle, refus observables compris |
|---|---|---:|
| Contrôle | B vente **4 308,41** | **456/456** contre le contrôle E150 archivé |
| Pivot de 3 H1 | B achat **4 355,50** | **44** (retrait C inclus) |
| Pivot de 2 H1 | B achat **4 355,50** | **44** (retrait C inclus) |
| Pivot de 1 H1 | B vente **4 308,41** | **48** ; l'achat **4 355,50** n'apparaît qu'à **21:00** |

Les quatre bras ont les mêmes 95 entrées, 107 956 ticks, 1 808 M15 et les mêmes carnet, solde de **10 151,18 USD** et cotation au retrait. Volume B **0,101 lot** dans chaque bras. Les traces étendues âge 2 et âge 3 coïncident à **458/458** événements. L'âge 1 conserve la vente au créneau étudié : le prix du candidat et la cotation instantanée sont les mêmes qu'aux âges 2/3, mais le haut a été déplacé d'une heure. Le test établit une sensibilité locale à cette antériorité ; il ne sépare pas l'âge du pivot de son temps de présence en tête du classement. Ni un minimum universel (contre-exemples de janvier), ni la cause du veto sur l'ancien pivot du contrôle ne sont démontrés par ce seul passage.

### Témoin Python : rechercher un pivot jeune qui masque l'ancien

Le témoin existant classe B achat à l'Ask du début de H1. Une variante de recherche classe à la **clôture Bid de la dernière M1 déjà fermée au début de H1**, égalité incluse, puis conserve les contrôles d'âge et de validité sur le premier pivot, sans repli. À 13 h, elle sélectionne l'ancre jeune **4 349,14** plutôt que **4 369,66**.

- E156 contrôle : **43 → 318/455** événements de marché projetés (refus natifs exclus), jusqu'au prochain écart, le nettoyage du **03/07 à 18 h**. Les trois variantes E156 restent à **320/457** ; janvier E85 conserve **502/502** et **491/491**.
- E147 : cette clôture précédente survit aux trois variantes de cotation **382/519** chacune. Le Bid du premier tick H1 s'arrête à **104/519** lorsque le Bid est relevé de 1 c ; cette dernière variante demeure réfutée. La clôture précédente est une hypothèse robuste sur ces contrôles, pas encore une règle du moteur.
- SG-REF-2 complet : **183 → 462/2 786** événements de marché consécutifs, premier écart au nettoyage férié du **03/07 à 18 h**. **14 refus/échecs observables** restent hors projection. Aucun résultat de validation indépendante.

Le premier essai avait été bloqué avant lancement par une autre instance portable, sans fenêtre démo identifiable. Après autorisation, seule l'instance `MT5-sg` a été arrêtée et le testeur dédié relancé. L'interruption du nettoyage a laissé deux historiques de labo déjà absents du catalogue ; seuls les résidus E156 authentifiés ont été déplacés. Preset restauré et empreintes vérifiées ; aucun ordre connecté, aucune action sur le terminal principal.

## E157 — localiser un contraste entre deux calculs de marge

Sur **2 437 poses observées** dans les archives E84 normal, E85 complet, E92 chaud et E150, **63** ont au moins une position ouverte (certaines fenêtres se recouvrent). Pour ces 63 poses, les deux hypothèses admettent l'ordre : pas de départage observationnel. Les budgets utilisent le prix du deal d'entrée lié par identité, pas le prix présumé du stop.

Le meilleur cas trouvé est la **vente A 3 353,86 à 10:00 le 25/07/2025**, E84 normal, avec une vente C ouverte à **3 353,96** (`0,101` lot), quatre ordres en attente et **10 112,94 USD** de solde. Reprendre le flux du testeur et changer **uniquement l'ouverture de cette M1**, dans son OHLC existant. Spread **20 c**, historiques H1 fermés et prix du stop proposés inchangés. Aucun ordre en attente ni SL/TP de la vente C ne serait franchi par ces ouvertures. Comparaison exacte sur les carnets observés :

| Bras | Bid/Ask | Reste si marge à l'entrée | Reste si marge à l'Ask exécutable |
|---|---|---:|---:|
| Contrôle | 3 354,14 / 3 354,34 | +2,37330 USD | +2,18140 USD |
| Discriminant | 3 354,36 / 3 354,56 | **+0,15130 USD** | **−0,15170 USD** |
| Témoin négatif | 3 354,38 / 3 354,58 | −0,05070 USD | −0,36380 USD |

Au discriminant, les deux calculs prédisent donc des décisions opposées. Exiger **deux contrôles natifs stables jusqu'à cette pose** : E84 a déjà montré une divergence de nettoyage sensible au temps réel en mai, avant ce cas. Si les contrôles ne reproduisent pas le même carnet, solde, position et pose, chercher un démarrage à froid apparié avant tout verdict. Si le test passe, il départage ces deux hypothèses locales ; une autre assiette de marge ou un veto hors budget restent possibles.

**Vérification de reprise.** Le passage E84 ralenti n'est pas un second contrôle : à 10 h il a **10 651,86 USD**, six pendings, aucune position et aucune pose à ce créneau, contre **10 112,94 USD**, quatre pendings et une vente C ouverte dans E84 normal. Le plus ancien pending du carnet normal a été posé le **01/07/2025 à 12:00** ; un contrôle froid visant à conserver ce carnet doit démarrer avant sa pose ou démontrer son réarmement naturel au même état. Comparaisons dans `sg-e156.xizq8c/margin-repeat-audit.txt` et `margin-book-origins.txt`.

**Deux contrôles natifs E157 exécutés, intervention abandonnée sur ce carnet.** Les contrôles ont les mêmes 2 687 703 ticks, 45 011 barres et entrées. Après **1 711 événements exacts**, le même ordre achat à **3 412,04** est annulé le **29/05/2025 à 11:00:20** dans l'un et **10:11:20** dans l'autre (archive E84 normal : **28/05 à 21:22:40**). Les deux nouveaux contrôles retrouvent les mêmes prix et côtés le 25/07 à 10 h, mais **10 020,55 USD** et des lots `0,100` au lieu du carnet de référence. **Aucun ne pose A** au créneau. Sur leur carnet, même le meilleur Bid dans la M1 qui laisse le stop vente valide donne seulement **−3,30 / −3,35 USD** avec les deux assiettes de marge. Changer la cotation comme prévu n'aurait donc pas départagé les formules. Ne pas exécuter le bras modifié sans nouveau contrôle apparié.

**Reprise prioritaire.** Reproduire et modéliser le nettoyage férié du 03/07 sur SG-REF-2 sans date codée en dur ; conserver à part la dépendance au temps réel de mai. Pour la marge, chercher un contrôle plus court et stable à partir d'avant le 01/07/2025, ou un autre carnet où les deux assiettes divergent réellement. La non-répétabilité E157 ne peut pas être imputée au rejeu Python.

**Contrôle qualité — OpenCode, 12/12/2026.** Les archives sources et les preuves E155 ont été vérifiées par empreinte. **54 fichiers E156** et **21 fichiers E157** sont scellés dans `sg-e156.xizq8c/native-evidence` et `sg-e157.OU6WlN/native-evidence`. Les rangs utilisent les H1 closes ; les états et les refus observables restent rapprochés dans l'ordre. `qa_runner.py` : 0 échec sur les tableaux d'admission et de marge. Suite Python : **1 175 réussis, deux ignorés**. Rapport approuvé comme preuve locale E156 et diagnostic de non-répétabilité E157, pas comme parité complète. Aucun changement de code de production ; SG‑V1 et Backtest inchangés.
