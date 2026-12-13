# E147 — B achat : frontière de l'ancre brute à 13 h

Le premier écart SG-REF-2 restant est le **16/06/2026 à 13:00**, dans les bras chaud et froid. Après une expiration C, MT5 place **B vente 4 308,41** ; le témoin place B achat 4 365,16. Les deux ne peuvent pas être financés ensemble à ce tick. La suite a une autre explication falsifiable que l'ordre de priorité ou le budget : le comparateur de prix dans la bande Bid/Ask.

## Diagnostic sans changer le modèle

La H1 juste close est un pivot achat `13/0` dont le haut est **4 349,14**, exactement le Bid d'ouverture. L'Ask est **4 349,28**. Avec une recherche brute strictement au-dessus de l'Ask, le témoin ignore ce pivot et retient l'ancien **4 369,66**, soit le stop 4 365,16. Une recherche au-dessus **ou égal au Bid** retient **4 349,14** ; après l'offset de 4,50, le stop à 4 344,64 n'est pas valide. De plus, cette ancre n'a aucune H1 close derrière elle. Une référence à la clôture Bid précédente donne la même égalité : elle est aussi à 4 349,14. Aux **288 poses B achat** déjà observées dans SG-REF-4, ces différentes règles retrouvent toutes le prix natif ; seules des interventions avec des silences permettent de trancher. Une cassure ancienne du stop décalé n'explique pas le cas : aucun haut post-pivot ne l'a atteint et de nombreuses poses natives surviennent après un tel franchissement.

## Contraste prioritaire apparié sur le même flux de juin

Garder l'ancre et le préfixe natif froid E92 (contrôle personnalisé E146, **520/520**). Modifier uniquement le **Bid d'ouverture** de la M1 du 16/06 à 13:00, de **4 349,14** à **4 349,15** dans un bras, et **4 349,13** dans l'autre. Les deux prix sont dans l'OHLC d'origine ; spread **14 c**, extrêmes et clôture inchangés. Le Bid d'ouverture franchit le pivot de 1 c sans changer le capteur de l'Ask, qui reste au-dessus du pivot dans tous les bras. La M1 de 12:59 est inchangée. Vérifier entier le préfixe, le budget, l'expiration C à 13:00 et les cotations attendues pour chaque variante : un changement avant ou au moment de l'expiration rend l'interprétation ambiguë.

| Hypothèse | Bid au-dessous du pivot | Bid au pivot (contrôle) | Bid au-dessus |
|---|---|---|---|
| Recherche brute inclusive au Bid de décision | Pivot jeune invalide ; B vente | Pivot jeune invalide ; B vente | Pivot ancien ; B achat possible avant la vente |
| Recherche au Bid de la clôture M1 précédente, état mémorisé, ou priorité indépendante du prix | B vente | B vente | B vente encore possible, test du budget distinct si inchangé |
| Recherche strictement à l'Ask courant, aucune garde supplémentaire | B achat possible | B achat possible (déjà contredit comme explication unique) | B achat possible |

Si le prix ne fait rien, séparer ensuite le prix de référence du budget : alléger les lots B dans un bras dont le préfixe reste apparié ou comparer une intervention de chauffe gardant le même pivot. Ne pas conclure à un seuil de spread à partir d'un changement du Bid.

**Témoin hors ligne, en attendant le natif.** Changer uniquement la présélection B achat, de `pivot > Ask` à `pivot ≥ Bid` sur la première cotation H1, laisse janvier à **502/502** et **491/491**. Sur les E92 déjà ouverts, les préfixes projetés passent de **183 à 462/599** (chaud) et de **104 à 382/519** (froid). Les premières nouvelles divergences sont dans les deux cas le nettoyage férié du **3 juillet à 18:00**. Le premier constat motive le test natif ; ni ces préfixes ni les contrôles de prix observés ne prouvent que le Bid inclusif est la règle réelle.

## Résultat natif et décision

Le contrôle reproduit **520/520 événements étendus**, le solde **12 220,95 USD**, **135 436 ticks**, **2 268 M15** et 95 entrées effectives. Les variantes gardent en ordre les **105 premiers événements**, y compris l'expiration C, et exactement le même carnet avant celle-ci. À **4 349,13**, **4 349,14** et **4 349,15** de Bid, MT5 ne pose que la même **vente B 4 308,41, 0,103 lot** à 13 h. Dans chaque variante, l'événement de pose ne diffère que par les trois cotations imprimées Bid/Ask/Last ; les **519 autres événements** et le solde restent identiques. La présélection au Bid courant comme seule cause du silence est donc réfutée : elle prédit à tort l'achat dans le bras +1 c. Ne pas retenir le préfixe 462 comme amélioration démontrée.

**Contraste de reprise.** Avec les mêmes entrées et une quote contrôlée, chercher un bras où le renouvellement du cumul réduit le coût de B sans changer les autres décisions avant 13 h. Sur le bras froid, tester d'abord une hausse limitée de `InpBalanceRefScrapB`, et aligner le préfixe en temps/moteur/sens/prix, hors volumes et montants qui en découlent. Si l'état n'est pas comparable, ce bras ne départage pas les hypothèses. Le contraste doit rendre **les deux** candidats finançables après C ; mesurer aussi l'achat **avant** C pour séparer horaire de décision et veto. Si la vente reste seule alors que l'achat est finançable dans les deux états et la trajectoire est comparable, le veto ne se réduit pas au budget. Si l'achat apparaît, l'état et l'ordre des poses doivent permettre de décider quelle hypothèse est réellement éliminée.

Sur le contrôle froid et avec le budget indicatif, avant le retrait C l'achat exige un lot d'au plus **0,064** ; après le retrait, les deux candidats pourraient passer avec **0,084 lot chacun** au maximum. Préréglage utile : **1250** (≈0,082 lot si le solde reste proche) maintient l'achat seul bloqué avant C tout en rendant les deux finançables après ; **1650** (≈0,062) teste aussi l'achat avant C, mais risque d'altérer les poses antérieures, notamment le refus B déjà sensible à 1500 le 8 juin. Recalculer avec le solde effectif ; aucun de ces chiffres n'est un résultat d'intervention. Un écart précoce de carnet doit faire abandonner ce contraste, pas être ignoré jusqu'à 13 h.

Le preset dédié a été restauré après suppression des trois symboles E147 ; les empreintes des éléments protégés sont inchangées. Aucun ordre connecté, SG-V1 non utilisée. Les **36 fichiers** du bundle `sg-e147.J7tY4N/native-evidence` sont scellés et vérifiés.
