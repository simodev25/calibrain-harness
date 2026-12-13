# E86 — diagnostic des poses libres C vente

**Question.** Un arbre court retrouve-t-il des poses et des silences que les témoins calendrier, budget et réarmement ne séparent pas ? Essai hors ligne, pas un portage du moteur ni une preuve de parité.

| Étape | Source / dépendance | Budget indicatif | État |
|---|---|---:|---|
| Authentifier la période classable | Bundles E80, SG-REF-4, rapport HTML, cache GOLD.pro copié | 5 min | Vérifié |
| Construire et auditer les créneaux C vente | Poses et sorties jointes, horloge, niveaux causaux | 15 min | Vérifié |
| Comparer témoins et arbre | Table auditée ; entraînement avant le 01/03/2025, évaluation ensuite jusqu'au premier désaccord natif E80 | 10 min | Mesuré |
| Inspecter faux positifs et faux négatifs | Prédictions sur la partie ultérieure et témoin du 13/01 | 10 min | Mesuré |

**Données.** Le premier désaccord ordonné entre les trois traces du preset entier fixe la borne exclusive. Le bras C seul sert de contrôle avec les modèles figés : pas de mélange avec le preset entier. La période est déjà connue de la recherche et ne constitue pas la future validation indépendante du portage.

**Cohorte principale.** Une ligne par première M1 cotée d'une M15, restreinte à la grille principale `:00/:15/:30/:45` ou `00:05`. Cohorte des poses initialement libres de C vente, sans position ouverte et avec candidat causal. Les renouvellements, les poses hors grille et les seconds où l'état d'admission dépend de l'ordre des événements sont comptés à part. Pour une pose, exiger l'état déjà présent avant la seconde jusqu'à sa demande ; pour un silence, aucun changement de portefeuille dans la seconde. Conserver la trace de ces filtres et les taux de couverture des poses. Un silence veut dire « aucune pose observée », pas « aucune tentative ».

**Témoins fixés avant l'essai.** Tous les créneaux de la cohorte ; calendrier + budget cumulatif E37 ; même témoin avec un front d'admission entre deux revues classables consécutives. Arbres `max_depth=3`, `min_samples_leaf=8`, seuil `.5`, deux variantes fixées (sans pondération et poids équilibrés) ; aucun réglage sur la fin du préfixe ni sur C seul. Variables causales : heure de séance, distances au niveau, changement du candidat, état des ordres, budget hypothétique, temps depuis sortie/annulation/pose de C vente. Aucune date absolue, ticket, prix de pose cible, action future, solde futur ni issue d'ordre en entrée. Les états natifs antérieurs sont un intrant du **diagnostic conditionné uniquement**.

**Sorties.** Couverture des deux classes, précision/rappel et comptes d'erreurs, règle de l'arbre, premiers écarts horodatés, prédiction au témoin du 13/01 à 14:45 par un bras ajusté uniquement avec les dates antérieures au 13/01. Contrôler strictement l'ordre temporel et l'invariance des niveaux passés sous modification du futur. L'arbre n'est pas intégré au modèle de trading ; aucune relance MT5, aucun accès compte et aucun envoi de données.

**E87 — contrôle des erreurs et de la couverture (après E86, exploratoire).** Décomposer les poses exclues lors d'un changement du carnet selon les transitions réellement antérieures à leur pose : annulation C vente, sortie C vente, annulation d'un autre ordre, ou autre changement. Ne pas prendre le dernier état de la seconde comme état disponible avant une pose. Relire la séquence et le budget au premier faux positif commun du témoin et de l'arbre équilibré, sans ajouter d'exception ni réentraîner sur ce créneau. Si les renouvellements dominent les exclusions, la prochaine classification doit traiter séparément leur phase d'annulation, et non élargir la classe « pose initialement libre ».

**E88 — renouvellements conditionnés à une annulation C vente.** Sur le même préfixe, prendre les annulations ordinaires dont l'ordre est réconcilié, y compris sans renouvellement. Exclure les fins forcées, les annulations hors grille, les seconds avec plusieurs annulations ou poses C vente, et la présence d'une position dans les états comparés. Le candidat vient uniquement de la première cotation M1 et du H1 causal. Vérifier la cotation et le prix quand le natif renouvelle. Comparer le budget cumulatif (et son témoin directionnel) immédiatement après l'annulation, puis à la pose pour les renouvellements observés, et en fin de seconde pour les silences. Un statut qui change reste sensible à la priorité ; un silence au budget compatible aux deux bornes réfute le budget comme explication exhaustive. Le budget de fin de seconde n'est jamais une entrée d'un modèle causal.

**E89 — première transition de budget et témoin apparié.** Parmi les silences E88, attribuer le premier dépassement observé du budget cumulatif à la transition exacte du portefeuille (pose B, autre moteur, autre changement), sans supposer une requête C. Sur le seul silence commun à budget compatible dans les deux bras, comparer l'âge, le niveau de l'ordre annulé, son échéance à +15 h arrondie à la revue, le nouveau candidat et le prochain instant de pose. Si les deux bras restent silencieux au même retrait malgré des carnets distincts, la concurrence ne suffit pas pour ce cas. Les prochains événements sont consultés pour expliquer, jamais pour prédire.

**E90 — échéance de week-end ou règle à prix inchangé ?** Les silences E89 suggèrent une attente après une expiration de week-end lorsque le candidat est inchangé. Fixer trois témoins emboîtés (prix inchangé seul ; prix inchangé à l'échéance ; prix inchangé à une échéance du lundi à 00:05 dont le terme non arrondi est passé pendant la coupure de week-end). Tester leurs faux refus sur *tous* les renouvellements E88 à budget stable et compatible. Témoin négatif hors entraînement : le 13/01/2025 à 00:05, pour distinguer un silence universel de reprise d'une règle qui nécessiterait un autre état. Ce test porte sur une règle choisie après inspection des silences ; il ne valide pas sa généralisation.

**E91 — état du côté opposé à la réouverture.** Seulement sur le sous-ensemble `weekend_due_same` d'E90, opposer le modèle « renouveler si C achat est déjà en attente » et son inverse. Comparer l'état au début de la seconde et immédiatement après l'annulation C vente, deux états disponibles sans connaître l'issue. Au contrôle du 20/01 le bras C seul a un budget largement compatible ; la présence d'un achat doit séparer ses silences des renouvellements pour constituer une règle suffisante. Ne pas apprendre d'exception ni exploiter une pose achat ultérieure dans la seconde.

## Résultats — 09/12/2026

**Conclusion.** L'arbre n'améliore pas le témoin de budget sur la partie ultérieure. Le filtre conservateur retire la majorité des poses natives, principalement des renouvellements. L'intérêt de l'essai est de séparer les cas, pas de retenir l'arbre comme modèle de l'EA.

### E86 — couverture et évaluation chronologique

Les deux bundles E80 et leurs empreintes ont été vérifiés ; le premier désaccord ordonné fixe la borne exclusive au **26/05/2025 15:06:59** (heure de marché). Le rapport est réconcilié séparément pour chaque bras. Les candidats de tous les créneaux avant cette borne sont invariants lorsqu'on retire du carnet les H1 non closes à cette borne. Le label est limité à la seconde examinée : il ne comporte pas d'horizon de rendement à purger. Pas de mélange de dates ou de bras, ni de réglage après lecture du score. Les lignes se suivent au sein d'une même simulation et ne sont pas indépendantes.

| Population | Créneaux de la grille | Lignes scorées | Poses scorées / poses C vente |
|---|---:|---:|---:|
| Tous moteurs | 9 246 | 6 623 | 21 / 73 |
| C seul | 9 246 | 581 | 95 / 288 |

Pour le preset entier, **1 949 lignes / 18 poses** avant le 01/03 et **4 674 lignes / 3 poses** ensuite. Dans le contrôle C seul, **271 lignes / 59 poses** après la coupure d'entraînement. Les métriques ci-dessous sont des décomptes exacts sur cette cohorte, non des estimations fiables de généralisation.

| Méthode | Tous moteurs : poses justes / fausses / manquées | C seul : poses justes / fausses / manquées (sans réentraînement) |
|---|---:|---:|
| Toujours poser | 3 / 4 671 / 0 | 59 / 212 / 0 |
| Calendrier + budget cumulatif | 3 / 1 / 0 | 59 / 212 / 0 |
| Front d'admission | 0 / 0 / 3 | 25 / 1 / 34 |
| Arbre non pondéré | 3 / 6 / 0 | 58 / 209 / 1 |
| Arbre équilibré | 3 / 1 / 0 | 56 / 210 / 3 |

Le premier faux positif commun du témoin budget et de l'arbre équilibré est le **02/04 à 22:30** : candidat **3 103,46 USD**, besoin estimé **9 443,08960** pour **9 700,94 USD** de solde, aucun changement de portefeuille à cette seconde. La séquence comporte une annulation à 22:15 puis une pose à 22:45 ; ne pas déduire un couvre-feu de cet exemple. Au **13/01 à 14:45**, les deux arbres réentraînés sur les seuls jours antérieurs (229 lignes, 4 poses) prédisent le silence, dans les deux bras. Un cas retrouvé avec quatre exemples d'entraînement ne valide pas une règle de réarmement.

**Contrôles des données.** Pas de doublon sur la clé instant par bras ni de valeur hors domaine pour la cible, l'heure, l'écart au Bid et les effectifs du carnet. Les valeurs manquantes d'historique sont attendues avant la première action antérieure, pas remplacées par des zéros. Les prix absolus sont fortement corrélés avec la date sur ce préfixe et ont été exclus des entrées. Les rapports EDA sont descriptifs ; pas de sélection de caractéristiques à partir des corrélations ou des données postérieures. Le contrôle automatisé QA donne zéro échec pour les deux CSV. L'absence de données après la coupure est intentionnelle ; la condition de fraîcheur est l'empreinte d'un snapshot, pas un historique à jour. Le test de couverture reste négatif pour un portage : le filtre retient seulement 21/73 poses et l'arbre fait encore des erreurs.

### E87–E91 — où se situent les renouvellements manqués

- **E87.** Sur les 50 poses exclues pour changement de portefeuille dans la seconde (tous moteurs), **38** sont effectivement précédées d'une annulation C vente ; **8** reposent au même prix. C seul : **183/192**, dont **77** au même prix. Le reste ne doit pas être assimilé à des renouvellements C. Aucun des deux bras ne peut être représenté par un seul état de carnet par minute.
- **E88.** Sur **56** annulations C vente (tous moteurs), six ne sont pas classées à cause de positions ouvertes. Les **32 renouvellements classés** restent compatibles avec le budget cumulatif ; sur **18 retraits sans repose**, **17** changent de statut d'admission dans la seconde et **un** reste admissible. Avec le maximum directionnel, seulement **4** silences changent de statut, **14** restant admissibles. C seul : 190 annulations, huit exclusions pour position et une hors grille ; **175 renouvellements et six silences** sont tous compatibles avec le budget cumulatif.
- **E89.** Sur les **17 transitions de budget** du preset entier, la première action qui le fait dépasser est une pose **B dans 16 cas**, **C dans un**. Cela appuie le rôle de la concurrence au même instant sans prouver une demande C vente. Le contrôle sans concurrence du **20/01 à 00:05** est silencieux dans les deux bras, sur un ordre expirant à la reprise avec candidat inchangé à **2 692,63 USD** ; la prochaine pose C vente est à **00:45** dans les deux bras. C seul dispose d'un bien plus grand excédent de budget estimé (besoin 1 319,3887 pour un solde 9 813,63 USD).
- **E90–E91.** Tous les silences à budget classable du bras C seul sont à la réouverture du lundi, après expiration de week-end et à prix inchangé ; mais la même condition produit aussi **neuf vraies reposes** (plus deux dans le preset complet). La présence d'un achat C avant la seconde ne sépare pas les classes et, juste après l'annulation, **aucun de ces 15 cas C seul** n'en possède. Ne porter ni une interdiction générale de renouvellement à reprise, ni une règle liée à la présence de l'achat.

**Reprise.** Le prochain test discriminant reste E85 dans le testeur dédié : répéter le preset complet sur une courte période avant mai, puis désactiver seulement B et vérifier que l'état de C **avant** la décision est resté identique. Hors ligne, privilégier les divergences du 20/01 (renouvellement sans concurrence) et du 13/01 à 14:45 (pose libre). Pour apprendre une règle plus robuste, il faut davantage de créneaux positifs et une référence stable ; faire varier les hyperparamètres sur trois poses ultérieures n'est pas ce contrôle. Aucune règle de production modifiée, aucune instance MT5 relancée.

### Reproduction locale

Artefacts exploratoires non intégrés au simulateur : `/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode/sg-e86.sAuIBx/`, script `pose_spike.py`, `run-01/` avec tables auditées, arbres, `errors.csv` et extraits E88–E91 en JSON. M1 2024–2026 normalisé : SHA-256 `39ab0f64d8321fe04d61eb37278d928c5a03c3b5859dc9330efbddfe198de23a`. Python 3.12.11, scikit-learn 1.9.1 et pandas 3.1.2 dans un venv isolé. Depuis `calibrain-harness`, après définition de `S` sur ce dossier et `E` sur le bundle E80 `evidence/`, avec un nouveau répertoire de sortie :

```sh
M="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/MT5-sg/Bases/OANDATMS-MT5/history/GOLD.pro"
PYTHONPATH="$PWD" "$S/venv/bin/python" -B "$S/pose_spike.py" \
  --evidence "$E" --history "$M" --out "$S/run-reproduction"
```

Les six sorties principales (`all.csv`, `solo.csv`, `result.json`, `errors.csv`, `tree.txt`, `balanced_tree.txt`) étaient identiques octet pour octet lors de deux exécutions. Pas de dépôt global ni d'envoi de données. Les garde-fous viennent des skills ML4T (copie locale : `.opencode/skills/ml4t-temporal/`) et de la skill scikit-learn : Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel et Aubrey M. Brueckner (2026), [Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents](https://doi.org/10.48550/arXiv.2609.00065).
