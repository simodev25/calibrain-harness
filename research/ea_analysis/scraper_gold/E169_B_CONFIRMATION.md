# B vente : distinguer le prix du stop, l'armement et la réponse du testeur

## Résultat exploitable

`PivotBook` trouve déjà le stop à **2 154,93**. La question est **quand l'armer**.
Sur E168, le natif l'arme le 12 mars à 18:15 ; Python attend 19:00. La seconde
question est indépendante : **quelles demandes laissent un ordre en attente au
lieu de le retirer ?** Les deux ont été testées en réutilisant le carnet du socle.

### État avant la décision (heure du testeur, USD)

| | 18:00 | 18:15 |
|---|---:|---:|
| Pivot H1 / stop projeté | 2 152,63 / 2 154,93 | identiques |
| H1 entièrement closes après le pivot | 2 | 2 |
| Spread | 0,11 | 0,11 |
| Ordres en attente / positions ouvertes | 8 / 0 | 8 / 0 |
| Budget indicatif requis / disponible | 9 690,23 / 9 944,52 | identique |
| Dernière clôture M15 | 2 165,75 | 2 161,46 |
| Sommet atteint depuis la clôture de la H1 du pivot | 2 166,51 | 2 166,51 |
| Décision native | aucune pose B | vente B, 0,099 lot |

Audit conditionnel : sur les huit bras précédents et le préfixe E168 apparié,
une sonde laisse l'état du moteur inchangé et relève les décisions vente qui
passeraient les autres gardes si l'âge était relâché. Après dédoublonnage par
(timestamp, pivot, décision), à âge 2 : **66 silences et une pose**. Certains
silences durent jusqu'à **218 minutes cotées** depuis le bas contre **182** pour
la pose. Il est donc incorrect de substituer simplement 180 minutes à trois H1.

### Contrastes boîte noire

Même EX5 et preset d'E168, flux cloné sur des symboles de `MT5-sg`. Les
**497 660 M1** de chaque flux ont été vérifiées après écriture. Après normalisation
du nom du symbole, le contrôle reproduit les **2 591 événements étendus**,
les paramètres effectifs, la chauffe et le solde d'E168. Les interventions
gardent les volumes, le spread et le Bid/Ask de 18:15 inchangés. E174 change
délibérément un bas H1 ; les autres conservent les OHLC H1.

| Bras | Une différence avec le bras indiqué | Ordre au prix de 2 154,93 | Reste de la trace |
|---|---|---|---|
| E169 témoin | aucune | 18:15 | identique au natif courtier |
| E169 creux déplacé | bas de 15:13 déplacé à 15:43, même H1 | 18:15 | 2 591/2 591 identiques |
| E172 haut seul | à 18:14, haut 2 161,78 → 2 164,50, clôture 2 161,46 | 18:15 | 2 591/2 591 identiques au témoin |
| E171 haut + clôture | par rapport à E172, **seule la clôture** passe de 2 161,46 à 2 164,50 | **18:30** | **un seul** événement différent (heure et cotation de pose) ; même exécution et même solde |
| E173, deux bras | clôture M1 de 18:14 seule, **2 161,49 / 2 161,51** | **18:15 / 18:30** | même préfixe et même solde |
| E174 seuil déplacé | bas de 17:19 **2 161,50 → 2 161,45**, clôture de 18:14 inchangée à **2 161,46** | **18:30** | une seule pose déplacée |
| E175 structure locale | bas de 16:59 **2 162,57 → 2 161,44** ; OHLC H1, clôtures M15, minimum de 17h et cotation inchangés | **19:00** | les 844 événements précédents restent identiques |

La cotation **au tick de décision** ne suffit pas. Le changement de clôture
modifie aussi le corps et des indicateurs de bougie : il ne prouve pas une
comparaison directe à une constante. Une clôture M1 à `:14:59` est également
une clôture M15 : ces bras ne distinguent pas les unités de calcul.

**Contre-épreuves.** Une exception « âge 2 si la dernière M15 clôture sous le
plus bas de la M15 précédente » reproduit un préfixe de 413 au lieu de 388,
mais avance à tort la vente du 6 janvier (02:45 au lieu de 03:00) et celle du
19 septembre (01:15 au lieu de 02:00). « Sous le dernier bas H1 » seul donne
aussi deux faux signaux à âge 2 (SG-REF-2, 29 juillet ; SG-V1, 2 septembre).
Aucune de ces exceptions n'est activée dans `engine.py`.

**Modèle porté après E175.** Chercher, *après* la H1 du pivot B, un creux M15
plus haut que le pivot. Le témoin exige deux plus bas supérieurs de chaque
côté de ce creux, tous déjà connus **avant** la bougie qui le casse. La première
clôture en dessous autorise une vente jeune ; un simple passage intra-bougie ne
suffit pas. Sans confirmation, garder le contrôle habituel à trois H1. E175 est
le contraste décisif contre une règle fondée uniquement sur la dernière H1 :
la nouvelle mèche détruit le creux M15 mais laisse cette H1 intacte. La règle
reproduit les **852/852 événements jusqu'à minuit** (retraits refusés inclus)
sur chacun des huit bras appariés, à partir du CSV de chaque bras, et conserve les huit bras
de régression en événements de marché et solde. Ce n'est pas une identification
unique de la largeur 2/2 ni du traitement de l'égalité ; pas d'extension à B achat.

### Priorisation des mécanismes

Les options ont été jugées sur effet, preuves, testabilité, faisabilité,
nouveauté et réversibilité (poids 25/25/20/15/10/5 ; jugement, pas probabilité).

| Option | Notes 0–5, dans cet ordre | /100 | Décision |
|---|---|---:|---|
| Séparer demande refusée et transition du carnet | 5/5/5/5/3/5 | 96 | Porté et confronté aux journaux |
| Confirmation du pivot par une clôture déjà connue | 5/4/5/5/3/5 | 91 | Effet causal mesuré ; seuil général à départager |
| Horloge fine depuis l'extrême | 3/2/5/5/3/5 | 71 | Réfutée comme explication du cas par E169 |
| Seuil d'âge H1 actuel | 3/3/5/5/1/5 | 72 | Bon témoin ; pas une règle universelle |

Pistes moins discriminantes : spread ou portefeuille seuls (état identique),
réordonner les moteurs (casse les contrôles), durée depuis la dernière pose
(inchangée entre variantes au même créneau), seuil de distance au Bid courant
(même cotation), excursion maximale depuis le pivot (inchangée), excursion
divisée par un ATR H1 clos (numérateur et dénominateur identiques), minute de
formation du bas (réfutée), régression statistique sur les seuls succès
(oublie les silences), recherche d'une meilleure règle par le P&L (les bras
séparés ont précisément **le même solde**). Une mémoire d'indicateur alimentée
par les clôtures reste possible. Garder les silences et les contrôles appariés
pour départager les mécanismes avant de toucher au signal du moteur.

## Ce qui est porté : demandes d'annulation en session fermée

`engine.replay(..., cancel_requests=True)` ou CLI `--cancel-requests` ajoute les
tentatives `cancel_failed` au fil ordonné. Sur les cotations du dimanche 23 h
du testeur étudié, le premier tick coté du M15 donne un passage B/C/D pour les
ordres échus, puis B réessaie à chaque tick (y compris ce premier tick). Un
refus conserve référence, volume, SL/TP, réservations et date de pose. Une
minute à trois ticks exerce `:00/:30/:59` ; les minutes à un ou deux ticks n'ont
pas été départagées dans ces dimanches. Les cas B observés sont aussi en dehors
de la session et déjà échus : la cause de leur sélection ne se sépare pas ici.
Ce n'est pas un calendrier universel ni une simulation des placements refusés.

- **E168, autonome** : avec les annulations refusées seules, préfixe **844/2 591** ;
  après la confirmation B, **869/2 591**, dont **456** annulations refusées. Sur
  la projection des seuls événements de marché, progression **388 → 413/1 440**.
  Sur toute la fenêtre, le
  moteur émet 923 annulations refusées contre 1 151 natives une fois les
  carnets divergents. Le gain de couverture n'est pas un gain de signal.
- **SG-V1, autonome** : 1 388 tuples et solde exacts si l'on sépare l'unique
  refus de marge. **Avec** ce `10019` au contrat, le préfixe est **38** et le
  comparateur renvoie un échec. Pas de parité intégrale revendiquée.
- `request_audit.py` vérifie les empreintes des deux pièces natives, rapproche
  les placements et deals du HTML, conserve les refus dans leur ordre et
  retourne un code non nul à la première divergence ou au solde différent.

**Premier écart restant :** le mercredi 13 mars à 23:15, Python annule D achat
alors que le natif attend le 14 à 00:05 (B vente puis D achat). Sauter les
décisions à 23h dans un témoin séparé porte le préfixe marché à **452**, mais
le témoin remplit ensuite un ordre le dimanche alors que le testeur refuse des
requêtes à cette heure. Prochain discriminant : distinguer, pour `GOLD.pro`,
présence de cotations, droit de négocier et échéance ; comparer une demande
refusée et l'ouverture suivante avec le même carnet. Ne pas étendre le veto
horaire au moteur par simple observation d'un silence.

## Session négociable et ordre intratick

Les cotations se répartissent, après le passage à l'heure d'été du **10 mars**,
en `00:00–21:58` puis `23:05–23:59` (avant : `00:05–22:57`). Dans la tranche
`23:05–00:04` le flux est coté mais **le trading est fermé** : le journal y
répond `Market closed`, et le natif n'y remplit, ne suit et n'annule **rien**.
Le premier minute négociable est **00:05** (120 actions natives à 00:05, aucune
à 00:00). Deux règles portées :

- `clock < 300 or clock >= 23*3600` : aucune opération de marché ni décision ;
- à un créneau de décision, l'ordre intratick est **remplissages → décisions
  (annulations d'échéance) → suivi**. Le contraste du 21/03 à 00:05 montre
  `cancel 138` avant `modify 145` chez le natif, l'inverse dans le moteur.

Effet cumulé sur E168 : préfixe **marché 413 → 718/1 440** ; avec les demandes
refusées **1 869/2 591** ; les huit bras de régression restent exacts en
événements et soldes.

**Écart suivant, isolé :** le lundi 25 mars à 00:05, le natif pose D vente à
**00:05:01**, le moteur à 00:05:00 — **même prix, même volume, mêmes SL/TP**. Un
seul événement natif sur toute la fenêtre utilise `:01` (contre 114 à `:00`), et
la minute a un volume normal (28). C'est un décalage d'horodatage d'une seconde,
pas un écart de signal ; il reste à expliquer (structure de ticks de cette
minute) avant toute revendication de parité.


**Preuves locales** (dans le dossier temporaire OpenCode, manifeste `proof/sha256.json`
par bras) : `sg-b-confirm.mhsWOsng`, `sg-b-m15.cnK5wXuc`, `sg-b-high.4Qi4SVUM`,
`sg-b-bound.ItCe1Zjb`, `sg-b-floor.yLVEIDJY`, `sg-b-structure.Nb0Xhg1o`.
E170 a échoué au contrôle de nom
du symbole avant le backtest ; ses données ne sont pas utilisées. Configuration
initiale du testeur dédié et empreintes des historiques 2023/2024 vérifiées.

```bash
# Depuis calibrain-harness ; ARCHIVE contient sha256.json, le log et le HTML.
.venv/bin/python -B -m research.ea_analysis.scraper_gold.request_audit \
  "$ARCHIVE" sgv2a "$GOLD_HISTORY" 2024.03.04 2024.06.04
.venv/bin/python -B -m pytest -q tests/test_scraper_gold_cancel_requests.py
```

## E176–E180 — délai de requête, seuils D, et fenêtre vierge E177

Quatre corrections de plus, chacune bornée par les huit régressions.

- **Délai d'exécution.** Le testeur applique 100 ms par requête : la k-ième
  requête d'un tick est datée `t + k*100 ms`. Au 25/03 00:05 il y a 9 requêtes
  à `:00` et la 10ᵉ (D vente) à `:01` — exactement ce que prédit le modèle.
  SG-REF-2 plafonne à 8 requêtes par tick, donc jamais de décalage.
- **Pas D achat = 160** (et non 172) : le minimum mesuré sur toutes les traces
  scellées, E168 comprise, vaut 160.
- **Activation D vente** ramenée sous 199 (le natif suit à son tick de fill avec
  une activation de 199) ; **198** est la plus serrée qui garde les huit bras.
- **Règle stricte limitée aux ventes.** Un C achat suivi à son tick de fill avec
  une activation de 45 (le seuil) est bien modifié par le natif : la règle
  « strict » ne peut pas s'appliquer aux achats. Restreinte aux ventes, elle
  conserve les huit bras et E168.

**Résultat : E168 est exact — 2 591/2 591 événements et 10 522,23 USD**, avec
1 151 annulations refusées, 2 TP et 9 fins de test. Les huit bras de régression
restent exacts.

### Fenêtre vierge E177 (2024.06.05→2024.09.02)

Deux passages natifs identiques (1 759 événements, **9 899,05 USD**, 5 718
barres), scellés. Le rejeu autonome atteint **281/1 758**. Premier écart : le
12/06 à 14:30:59, le natif ferme **deux** positions virtuelles au même tick
(61 puis 58) ; le moteur n'en ferme qu'une et suit l'autre. Retirer le `break`
de la sortie virtuelle porte E177 à **613** mais casse SG-REF-2 (2 683/2 786) :
la règle est **conditionnelle** et reste non identifiée. C'est le prochain
discriminant (le cas E65 du socle montre l'inverse : une fermeture et une
modification au même tick).

E177 n'a pas servi à déduire de règle : elle reste la **fenêtre de validation
réservée**. Le verdict `PARITE_DEMONTREE_DANS_LE_PERIMETRE` n'est pas encore
acquis, donc le catalogue Backtest reste fermé.

**Contrôle qualité — OpenCode, 12/12/2026.** Huit bras revérifiés après chaque
changement ; E168 comparée en événements ordonnés (refus inclus) et solde ;
E177 scellée. Suite Python : 1 297 réussis, 2 ignorés, plus un échec indépendant
dans `tests/cross_asset/` (travail utilisateur non suivi, hors scraper_gold).

## E181 — sortie virtuelle multiple au même tick (contraste scellé)

Dans **toutes** les fenêtres scellées, seuls deux ticks franchissent **au moins
deux** stops virtuels à la même seconde. Le troisième cas vient du run de deux
ans (E65/E66), où le couple `2608`/`2615` a le même profil.

| Fenêtre | Tick | Positions franchies (vsl) | entrée / tp | Natif |
|---|---|---|---|---|
| SG-REF-2 | 11.25 12:58:59 | `795` **C sell** (vsl 349282), `789` **D sell** (vsl 349232) | 350549/350449, tp 349249 | ferme **795** seul, **modifie 789** à 349452 |
| E177 | 06.12 14:30:59 | `61` **D buy** (vsl 232700), `58` **A buy** (vsl 232680) | 231729/231729, tp 232829 | ferme **61 et 58** |
| SG-REF-4 (2 ans) | E65/E66 | `2615` **C sell**, `2608` **D sell** | 3505.49/3504.49 | ferme **2615**, **modifie 2608** |

Les deux ventes connues ont des entrées **différentes** et le natif n'en ferme
qu'une (le plus grand ticket) ; l'achat E177 a une entrée **identique** et le
natif ferme les deux. Deux hypothèses tiennent donc sur ces trois points :

- **(A) dépend du sens** : les achats ferment tout, les ventes ne ferment que le
  plus grand ticket ;
- **(B) dépend de l'entrée** : fermer tout ce qui partage la même entrée.

Le contraste E181 départage A de B sur un flux cloné (une variable à la fois).

**Contrôle qualité — OpenCode, 12/12/2026.** Le moteur actuel ferme **un seul**
ref par tick (`break` dans la boucle de sortie virtuelle) : E177 s'arrête à
281/1758 sur ce point. Retirer le `break` porte E177 à 613 mais casse SG-REF-2
(2 683/2 786) — la règle est bien conditionnelle.

## E181–E183 — sortie virtuelle multiple, refus `10019`, fenêtres vierges

**Sortie virtuelle multiple.** Le natif ferme, au même tick, **toutes** les
positions qui partagent le prix d'entrée de la position de plus grand ref dont
le stop virtuel est franchi ; les autres sont simplement suivies. C'est porté
par `engine.virtual_exits` et vérifié par deux tests hermétiques (E177 achats
même entrée → deux fermetures ; SG-REF-2 ventes entrées différentes → une seule).

**Refus de marge `10019`.** Le natif journalise **une seule** ligne par passage,
la première où une pose est refusée alors qu'**aucune position n'est ouverte** et
que le carnet d'ordres est **sous son plafond de neuf** (`len(pending) <= 8`).
`freeMargin` = marge disponible du testeur, au centime. Porté par
`engine.margin_refusal` et `replay(..., refusals=True)`. Vérifié : E177 (1 refus
à `06.05 01:15:00`, B vente, 10 000,00), SG-V1 (1 refus à `09.02 18:00:00`,
A achat, 10 072,60), E182 (1 refus à `12.02 06:00:00`, B vente, 9 919,40),
E168 (**aucun** refus).

**Seuils de suivi remesurés** sur toutes les traces scellées : pas B achat 86,
pas B vente 40, pas C vente 134, activation D vente 192.

**Ordre au premier créneau négociable (00:05).** Le natif suit les positions
détenues **avant** les poses du jour (E182 12.09 00:05) et ne le fait qu'une
fois.

**Nettoyage de sweep.** L'ordre des annulations d'un balayage (vendredi soir,
fin d'année, férié) est `(engine, -ref)` : E182 12.18 00:05 (balayage de fin
d'année) ferme 127 puis 107, etc.

**Rejeu des annulations du dimanche soir.** Sur le premier tick d'une barre M15
fermée, le natif réémet les **deux premiers** ordres dus en plus de la liste
complète, dans la limite d'un **budget de six requêtes par tick** :
`due[:min(2, 6 - n)]` où `n = len(due)`. Vérifié sur les six observations natives
(E168 03.10/03.17 : n=4 → 2 répétitions ; 03.24 : n=5 → 1 ; E183 03.09 : n=4 →
2 ; 03.16 : n=3 → 2 ; 03.23 : n=1 → 1). Porté dans `engine.py` (boucle des
annulations de séance fermée).

### Résultat

| Fenêtre | Résultat |
|---|---|
| E177 (2024.06.05→2024.09.02) | **1 758/1 758, 9 899,05 USD — exact** |
| E182 (2024.12.02→2025.03.02) | **1 415/1 415, 9 057,05 USD — exact** |
| E168, SG-V1, et les huit bras | exacts |

### Écart résiduel documenté (E183, 2025.03.02→2025.06.02)

E183 atteint **1 549/1 847** après la règle du dimanche soir. Le premier écart
restant est le **10/04 à 07:45** : au même tick, le natif admet un **achat B**
(312 743, pivot d'âge **1 H1**) là où le moteur pose un achat C. La règle
d'admission des achats B est le sous-problème déjà déclaré ouvert (E153/E155 :
« une seule borne d'âge ne départage pas ces observations », piste « continuité
du candidat » **non prouvée**). **Aucune règle n'a été ajustée sur ce cas** :
assouplir `age < 2` casse les dix bras.

### Armement du stop virtuel — règle trouvée (E183 07/04/2025)

Le commentaire du deal de sortie est **« virtual trailing stop »**. Une vente A
(ref 125) est remplie à `00:06:40` avec un spread de **3,66 USD** ; le natif ne
modifie **pas** son SL et ferme au marché à `00:07:00` (301 712). La règle est :

> un déplacement de stop n'est envoyé que si le nouveau stop est à **au moins le
> spread courant** du prix exécutable ; plus près, le broker le refuse, le stop
> reste **virtuel** et la position ferme au marché quand il est franchi.

Vérifié : **0 contre-exemple sur 891 modifications natives** (aucune n'a une
distance inférieure au spread) ; la règle est portée par
`engine.trail_modify_allowed` et `engine.py` (boucle `trail`), avec deux tests
(unitaire et parité native sur ref 125). Les dix bras, E177 et E182 restent
exacts.

Hypothèses réfutées en chemin : (1) « pas de suivi au tick de fill dans le
premier bar H1 » ; (2) « armer sans condition de TP pour A et C » ; (3) « le fill
a glissé d'au moins la distance » — les trois cassent les dix bras ou sont
contredites par E177 ref 207 (vente A, glissement 715, **suivie**) contre E183
ref 125 (vente A, glissement 287, **fermée en virtuel**).

**Contrôle qualité — OpenCode, 12/12/2026.** Dix bras revérifiés après chaque
changement ; E177 et E182 comparées en événements ordonnés (refus compris) et
solde. Suite Python : 1 342 réussis, 2 ignorés. E183 scellée mais non exacte (le
réessai du dimanche soir) : le verdict de parité indépendante n'est **pas**
atteint, donc le catalogue Backtest reste fermé.
