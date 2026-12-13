# E24 — sélecteur de niveau causal

**But.** Chercher pourquoi A/B/C sautent parfois le niveau le plus proche et pourquoi D le choisit moins souvent. Deux questions distinctes : le bon niveau figure-t-il dans le carnet *disponible* ? Si oui, une règle déterministe le choisit-elle ? Le diagnostic est conditionné à l’heure, au côté, au moteur et à la cotation d’une pose native réussie. Il ne teste ni le déclenchement, ni les occasions sans pose, ni le cycle d’ordre complet.

**Garde-fous.** Sources locales, lecture seule ; aucun lancement de MT5. Prix convertis en centimes entiers avant comparaison. Rapprocher les poses des CSV à la signature exacte `(seconde, type, prix, SL, TP)` si et seulement si elle est unique des deux côtés ; vérifier les fins par ticket. Séparer côté et moteur. SG-REF-2 pour reproduire E23, SG-REF-4 scindé en 2025 / 2026 pour diagnostic et contrôle de transfert. Les deux sont déjà consultés : aucun n’est une validation finale réservée. Figer les offsets existants. Une erreur de niveau n'autorise pas l’usage de l’ordre natif dans le modèle.

## Hypothèses à contrôler

| Supposition | Indice / risque | Contrôle |
|---|---|---|
| Un pivot symétrique H1 ±7 est connu dès la clôture de sa barre centrale | L’ancien code teste seulement `j <= i`; changer le futur peut changer un choix passé | Exiger `j+7 <= i`, suffixes synthétiques divergents |
| Les séries historiques sont alignées avec le testeur | Les archives ont les cotations aux poses, le cache est vivant | Recouper Bid avec l’ouverture M1 au même temps et empreinter l’extrait utilisé |
| Les 8 couples côté/bracket identifient bien A–D | Étiquettes HTML, mais anciennes jointures par prix | Jointure exacte unique et validation des transitions par ticket |
| Tous les résidus sont des seconds niveaux valides | E23 mélange rang, tolérance et carnet incomplet | Compter rangs distincts exacts et hors carnet séparément |
| Le prix calculé peut être le niveau d’un swing d’une autre famille | Décalages distincts ; un filtre peut retirer un pivot encore présent dans l’autre carnet | Garder l’offset et la famille fixes lors de chaque variante |
| Une différence de score identifies une règle de production | La pose et la cotation sont connues à l’avance dans ce diagnostic | Ne pas transférer au modèle autonome une règle non validée ; contrôler les silences ensuite |

## Choix des expériences

Options : **baseline** exacte / disponibilité des pivots ; **inversion** (résoudre l’ancre à partir du prix, borner le nombre de barres de chaque côté) ; **soustraction** (enlever les niveaux à moins de 10 USD, ou les niveaux trop jeunes) ; **transfert** (latence de confirmation d’un flux, invalidation par première touche façon barrière, censure de l’âge dans un carnet de survie) ; **recombinaison** (croiser annulation par ticket et position du candidat, comparer l’occupation entre moteurs) ; **paradigme** (contre-exemple au premier écart, décalage contrôlé du préhistorique en labo, confrontation à une sonde de cotations passive). Les variantes à données de testeur nouvelles sont reportées : l’ancien lanceur partagé ne constitue pas un labo isolé. Pas de recherche externe nécessaire pour ces contrôles de causalité et de jointure.

Score de priorité (impact, plausibilité, testabilité, faisabilité, nouveauté, réversibilité ; pondération 25/25/20/15/10/5) : correction de disponibilité `(5,5,5,5,3,5)` = 96 ; invalidation sur première touche du niveau projeté `(4,4,5,5,4,5)` = 88 ; inversion des bornes gauche/droite `(4,4,4,5,4,5)` = 84. Les seuils universels et le rang fixe sont des témoins, pas des règles acquises.

- [x] Réconcilier archives/étiquettes ; isoler puis tester le cas où une bougie future change un pivot passé.
- [x] Mesurer témoin E23 avec et sans tolérance, puis n’autoriser que les pivots confirmés. Prévision : si l’ancien score est causal, fixer le suffixe ne change aucun résultat antérieur ; un seul contre-exemple suffit à réfuter cette propriété.
- [x] À carnet causal identique, mesurer séparément le deuxième niveau, un seuil de 10 USD et l’invalidation au franchissement du niveau projeté par une H1 **après** la barre de confirmation. Prévision de l’invalidation : elle récupère des rangs ≥ 1 sans éliminer le niveau natif ; contre-exemple décisif : pose native sur un niveau supprimé par cette règle. Reporter aussi les accords perdus, pas seulement le net.
- [x] Tester les largeurs gauche et droite séparément sur 2025, puis mesurer le modèle retenu sur 2026, sans utiliser le prix natif pour choisir à l'instant du signal. À défaut de 100 % exact, garder le premier contre-exemple et ne rien porter comme règle démontrée.
- [x] Vérifier les tests et documenter mesures, entrées, limites et prochaine expérience dans `MISSION.md`.

**Revue contradictoire.** Être dans le carnet ne prouve pas la sélection ; être premier dans la liste ne prouve pas la pose. Proximité au centime et heure native ne constituent pas une trace autonome. Des niveaux dupliqués ne sont pas des rangs supplémentaires. Un test qui réussit grâce à la droite d’un pivot encore invisible est invalide même si la décision native coïncide.

## E25 — distinguer un réarmement du prix d’un autre pivot

Le premier contre-exemple C sur SG-REF-2 (4 juin à 00:30) prend un prix plus lointain après le fill du prix proche. Hypothèses : **H0**, le plus proche reste candidat après un fill ; **H1**, le dernier prix exécuté du même moteur/sens est écarté. À carnet et cotation identiques, H1 doit retrouver le niveau du témoin, sans supprimer une pose ultérieure au prix du dernier fill. Tester d’abord cette règle sans horloge ajoutée, puis la restriction simple à la même date courtier comme témoin séparé. Un seul contre-exemple réfute une exclusion systématique. Lier l’exécution à l’ordre par `DEAL_ORDER`, non par prix ; à l’instant d’une pose, n’utiliser que les exécutions **déjà vues dans le journal**. Les sorties natives servent uniquement à reconstruire un état témoin, pas à produire des ordres Python. Inclure après classement le premier exemple favorable et le premier contre-exemple, plus les accords gagnés et perdus.

## E26 — franchissement de l’ancre pendant l’heure en cours

E25 donne à la fois un succès et une réfutation de l’exclusion du dernier fill. Le premier témoin distingue autre chose : le creux H1 d’origine, 4 426,58, est franchi pendant les minutes **déjà closes** de l’heure 00:00. Ajouter uniquement ce préfixe M1 à l’invalidation de l’ancre (pas à sa confirmation) : si H1 complète suffit, les deux bras prédisent le même prix ; sinon, le bras M1 doit supprimer 4 429,08 à 00:30 et laisser 4 368,79 sélectionnable. Mesurer les accords gagnés et perdus sur toutes les poses, conserver le premier désaccord. Pas d’OHLC de la minute en cours avant la pose.

## E27 — horloge de renouvellement de C

Sur les tickets C à sort connu, comparer deux bras : **15 heures civiles** à compter de la pose, ou **60 bougies M15 existantes** après la bougie de la pose. Les deux bras évaluent la date au premier M1 disponible d'une M15 ; seul le mode de comptage change. Exemple qui départage : une coupure de session ou un week-end crée un délai plus long pour 60 bougies. Pour chaque bras : séparer les expirations exactes, les annulations ou fins de test avant l'échéance, les expirations prédites avant annulation ou exécution (faux positifs), et les fills préalables (censure). Les dates de pose et de fin sont des observations natives, pas des entrées d'un générateur autonome. Si aucun bras n'explique tout, garder un témoin précis de chaque désaccord ; ne pas déduire une durée du seul mode statistique.

## E28 — recalage H1 des ordres de vente de C

Conditionner l'expérience à l'ordre C vente déjà posé, sans donner l'heure de sa fin au sélecteur. Comparer E27 (bras civil) et ce même bras avec annulation anticipée au premier début d'heure coté où le niveau recalculé (H1 7/5 ; bid d'ouverture M1) change. Essayer ce bras d'abord sans condition sur le sens de la révision, puis avec un recalage **uniquement vers un prix de vente plus haut**. La première occasion doit compter, même si aucun ordre n'est annulé là dans le natif. Pas de score de parité autonome : le risque d'annulation devant un fill n’est ici vérifié que jusqu'à la fin observée du ticket. Gel de la règle et des paramètres de C, aucune estimation de l'Ask pour extrapoler à l'achat.

## E29 — départager 00:05 et 00:15

Remplacer, uniquement pour le recalage H1 d'un ordre en attente, le premier M1 coté de l'heure par la première frontière M15 cotée dans cette même heure. L'échéance civile reste inchangée. Le ticket 1775 (SG-REF-4) doit passer de 00:05 à 00:15 ; il faut aussi vérifier que les autres annulations exactes et les fills préalables ne régressent pas. Classer indépendamment les neuf écarts E28 en rapprochant chaque fin du ticket et des messages de session/fin de test disponibles. Ces messages sont des observations du natif, pas un calendrier pour le modèle.

## E30 — silences de la vente C

Conditionner l'audit à l'état natif **avant la pose** : les fins des ordres en attente et les clôtures de positions sont distinctes. Bras de contrôle : à chaque première minute cotée d'une M15, s'il n'y a ni ordre C vente en attente ni position C vente ouverte, le niveau le plus proche est candidat à une pose. Une occasion permise mais sans ordre est un faux positif de ce bras, pas « aucun signal natif ». Compter à part les poses hors de la grille et les clôtures non réconciliées. Sur le témoin du 1er juin, distinguer niveau déjà disponible (4 368,79) et nouveau niveau disponible à 22:00 (4 450,36) ; la présence d'un niveau, ou son changement seul, ne suffit pas si le natif attend 22:15. Refus successifs non observés ≠ pas de demande.

## E31 — comparer la conjonction avec la marge au témoin initial

Garder le sélecteur et l'heure de revue inchangés. Rejouer le carnet observé dans son ordre natif jusqu'au premier fill ; comparer état, total de lots en attente et besoins *si* l'on retenait un plafond associant toutes les réservations, ou le maximum par sens. Contrôles : refus explicite B à 01:15, admission de C à 15:15 après deux retraits, silence C vente à 22:00, admission à 22:15 après le retrait de B. Les archives ne montrent pas forcément la demande de C à 22:00 : une compatibilité avec un budget ne prouve pas un refus. Aucune spécification de marge ne sera inventée à partir de ces quatre points.

## E32a — contrôler le lot sur le solde comptable réel du testeur

Alternative en lecture seule à une sonde de marge : vérifier que la taille n'est pas déjà erronée. Joindre les deals du HTML aux deals du journal par identifiant de deal **et** heure, prix, volume et ordre. À chaque événement garder le dernier solde réalisé vérifié, sans utiliser une ligne classée après la pose dans le journal. Comparer `solde / 100 000` tronqué ou arrondi à 0,001. Compter les écarts et les deux bras séparément ; ce n'est qu'un diagnostic conditionné et il ne mesure pas la marge libre.

## E33 — premier niveau B manquant : ancre récente ou autre définition ?

Au premier écart B achat de SG-REF-2, retrouver la barre H1 qui contient l'ancre native (niveau + 4,50 $), puis mesurer son âge et le rang qu'elle aurait avec la fenêtre gauche actuelle. Tester si une diminution d'une seule barre à gauche suffit ; faire le même contrôle sur tout B achat (gains et pertes en 2025/2026 séparés). Ne pas accepter un changement qui résout un ordre en régressant ailleurs, et ne rien conclure sur l'armement. Vérifier à part si un pas de lookback en heures civiles peut être distingué d'un pas en barres cotées au premier témoin qui traverse un week-end.

## E34 — unité de la fenêtre de B achat

À largeur 14 constante, opposer les 14 barres existantes, et les barres des dernières 14 h civiles (borne inférieure incluse puis exclue). La comparaison porte sur le premier prix proposé, au centime, à l'heure et à l'Ask de la pose. Si l'unité est civile, le ticket 534 doit être récupéré ; le 1251 distingue la convention de borne. Exiger les gains **et** pertes sur toutes les poses B achat, pour ne pas fabriquer une exception qui colle aux deux exemples.

## E35 — B achat : inclure la barre H1 en formation

Comparer le modèle B achat à 14 H1 closes à gauche et droite zéro au même modèle auquel on ajoute **un seul** candidat : le haut déjà connu de l'heure en cours, s'il excède les hauts des 14 H1 closes précédentes. Ce haut utilise seulement le préfixe M1 et le Bid de la pose. Le reste du carnet est identique. Un progrès au premier écart et sur d'autres heures est attendu si B a besoin de ce candidat. Une détérioration écarte cette variante sans réfuter toutes les variantes intrabar.
