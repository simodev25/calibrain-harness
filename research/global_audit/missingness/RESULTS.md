# A2 exécuté — EUR/USD à +15 min : que changent les issues manquantes ?

**Le classement contre la fréquence par heure résiste aux 111 labels inconnus sur cet échantillon ; le gain utile de +0,002 n'y résiste pas.** Sur les **1 411 fenêtres où les deux prévisions sont calculables**, le gain du candidat est dans **[+0,001743 ; +0,013682]** contre l'heure et **[−0,001930 ; +0,012461]** contre la fréquence globale. Les 29 autres fenêtres ont une prévision horaire, mais pas de spread causal pour les arbres : il n'existe pas de score du candidat gelé sur les 1 440 départs. Le test d'origine porte toujours sur 1 300 issues observées. Il ne s'agit ni d'un nouveau lot ni d'une preuve de P&L.

## 1. Ce qu'on peut vraiment reconstruire

Lot test figé du 12 octobre au 6 décembre 2026, 40 jours ouvrés, 36 départs M15 par jour, 07:00–15:45 UTC. Les [artefacts du modèle](../../../data/analyses/2026-12-06-forex-local-15m/) contiennent l'archive native à proximité des frontières, les 17 clôtures Last utilisées pour les rendements, le modèle boosté, les deux fréquences gelées et les probabilités des cas complets. Le [rapport initial](../../../docs/recherche/2026-12-06-forex-local-15m.md) et le [protocole original](../../../docs/superpowers/specs/2026-12-06-forex-local-15m-design.md) donnent la convention des coûts.

| Prévision des arbres à `t` | Entrée et sortie cotées dans les délais | Nombre | Ce que l'audit en fait |
|---|---|---:|---|
| Disponible | Oui | 1 300 | Probabilité candidate et deux témoins reproduits ; labels communs : 192 achat, 209 vente, 899 aucun. |
| Disponible | Non | 111 | **Deux prévisions reconstructibles sans le fill**. Entrée seule manquante : 55 ; sortie seule : 55 ; toutes deux : 1. |
| Indisponible | Oui | 25 | Labels observables : 2 achat, 3 vente, 20 aucun. Le label ne fournit pas le spread antérieur absent. |
| Indisponible | Non | 4 | Entrée seule manquante : 1 ; sortie seule : 3. Ni label ni prévision des arbres. |

Le masque original écartait d'abord les variables manquantes ; il ne distinguait donc pas les 25 des 4. Il y a **115 labels inconnus** en tout, et **29 prévisions candidates absentes**, avec 4 cas dans les deux groupes. Les probabilités des témoins sont disponibles sur 1 440/1 440. Les paires de prévisions sont disponibles sur 1 411/1 440 (97,99 %) ; 1 300/1 411 d'entre elles ont un label (92,13 %).

- **Avant la prévision :** 17/17 clôtures Last et horloge UTC disponibles même sur les 29 exclus. Le spread requiert la dernière mise à jour Bid/Ask strictement avant `t` et âgée de ≤5 s. Pour ces 29, l'archive ne contient **aucun** tick dans cet intervalle, pas un tick rejeté pour son prix. Pour les 111, la cotation antérieure et les sept variables sont présentes. Les témoins utilisent la seule référence gelée en entraînement.
- **Après la prévision :** pour le label seulement, premier Bid/Ask dans `[t+500 ms, t+2500 ms]`, puis même règle à +15 min ; 2 pb adverses par exécution. Une marge strictement positive donne achat ou vente ; deux marges non positives donnent `aucun`. Le script vérifie ces comparaisons en entiers. L'absence de tick dans le délai n'est ni un fill au dernier prix ni la classe `aucun`. Aucune cotation n'a été inventée ou empruntée à une fenêtre voisine.
- **Gel :** empreintes du modèle, du manifeste et des archives contrôlées avant lecture du modèle ; `scikit-learn 1.8.0`, aucune estimation de poids. Les 1 300 vecteurs `p1` de l'archive ont été reproduits avec un écart maximal de **0** sur les trois composantes. Les probabilités des 111 sont des **reconstructions hors ligne**, pas des émissions du système attestées à l'époque. Aucun passage de `NaN` au prédicteur pour les 29 ; la politique d'origine refuse le vecteur incomplet.

## 2. Bornes par fenêtre, gain agrégé et points de bascule

`p1` = arbres gelés ; `p0` = témoin. Ordre des composantes : **achat, vente, aucun**. Le Brier publié est la **somme**, pas la moyenne des trois carrés : `B(p,k) = Σ_j (p_j − 1{j=k})²`, dans `[0,2]`. Le gain est positif quand les arbres améliorent le Brier :

`d_i(k) = B(p0_i,k) − B(p1_i,k) = ||p0_i||² − ||p1_i||² − 2(p0_ik − p1_ik)`.

Quand le label manque, on énumère les trois valeurs de `d_i` avec **la même classe pour les deux bras**. L'intervalle par cas est `[min_k d_i(k), max_k d_i(k)]` ; les classes possibles sont discrètes. Par exemple, le **12 octobre à 11:00 UTC**, la sortie manque : `p1 = (0,063786 ; 0,099018 ; 0,837196)` et `p0_heure = (0,088072 ; 0,121767 ; 0,790161)`. Les trois gains sont respectivement **−0,116405, −0,113329, +0,026238** : on ne substitue aucune de ces classes à l'issue inconnue. Les vecteurs et bornes individuels non arrondis à l'affichage figurent dans le [CSV des 140 exclusions](fenetres_exclues.csv).

Soit `S` la somme observée sur les 1 300 cas et `m=111`. Les extrêmes sur les 1 411 sont `(S + Σ_i min_k d_i(k))/1411` et `(S + Σ_i max_k d_i(k))/1411`. Ces extrêmes sont exacts pour la sensibilité qui laisse les catégories libres **par fenêtre**, conditionnellement aux prévisions et aux 1 300 labels observés. Ils ne sont pas des intervalles de confiance. Deux fenêtres voisines peuvent partager un tick frontière : les extrêmes n'affirment pas qu'il existe un chemin de cotations unique réalisant toutes les classes extrêmes. Dans le protocole d'exécution littéral, un fill absent ne définit pas un rendement réalisé.

| Grandeur | Fréquence **par heure** (A2 primaire) | Fréquence **globale** (autre témoin original) |
|---|---:|---:|
| Gain moyen sur les 1 300 labels observés | +0,00882845 | +0,00813988 |
| `S`, gain cumulé sur ces 1 300 | +11,47698947 | +10,58184889 |
| Gain **moyen des 111** : extrêmes admissibles | [−0,08124012 ; +0,07053034] | [−0,11986845 ; +0,06306576] |
| Gain **moyen des 1 411** : extrêmes admissibles | **[+0,00174297 ; +0,01368239]** | **[−0,00193023 ; +0,01246077]** |
| Moyenne nécessaire sur les 111 pour égalité à zéro (`−S/111`) | −0,10339630 : **inatteignable** | −0,09533197 : le classement peut basculer |
| Moyenne nécessaire sur les 111 pour arriver à +0,002 | −0,07797288 : bascule possible | −0,06990855 : bascule possible |
| Minimum de gains individuels négatifs parmi les 111 pour ramener le total à **≤0** | Impossible, même avec 111 | 74/111 (66,7 %) |
| Même minimum pour ramener le total à **≤+0,002** | 97/111 (87,4 %) | 53/111 (47,7 %) |

Pour le décompte minimal, on laisse chacun des `111−k` autres cas prendre **son plus petit gain non négatif réellement possible**, pas un zéro fictif. Passer un cas à son pire gain négatif procure une baisse connue. Trier ces baisses par ordre décroissant donne le minimum exact de cas défavorables permettant de franchir le seuil, dans cette analyse par classes. Ce sont des possibilités, pas des nombres de pertes observées. Les extrêmes des deux colonnes sont calculés séparément : ils ne supposent pas que les mêmes classes minimisent les deux comparaisons simultanément.

**Incertitude entre semaines.** Rééchantillonnage apparié des 8 semaines complètes (5 000 tirages, graine 23, même convention de quantiles que le rapport original) sur la **borne inférieure** des 1 411 : IC descriptif à 95 % **[−0,004301 ; +0,007498]** contre l'heure et **[−0,009331 ; +0,005460]** contre la globale. Ils ne sont pas les intervalles des anciens cas complets. L'ordre horaire est robuste aux labels inconnus dans ce lot précis, pas démontré sur de nouvelles semaines. Le minimum de 12 semaines inédites suggéré pour une confirmation A2 n'est pas atteint.

## 3. Les 29 sans prévision : ce que permettent les bornes universelles

Sans `p1`, « Brier du modèle gelé » est **indéfini**. Pour montrer la limite de la métrique, considérons uniquement un **prolongement quelconque** qui aurait produit un vecteur de probabilités, sans en choisir un. La différence de deux Brier sommés est dans **[−2,+2]**, et non [−1,+1]. Pour une classe connue `k`, connaître `p0` resserre l'intervalle du prolongement à `[B(p0,k)−2, B(p0,k)]`. Pour les 4 classes inconnues, utiliser `[min_k B(p0,k)−2, max_k B(p0,k)]`. Ces calculs n'ajoutent pas de prédiction au journal.

| Encadrement sur la grille des 1 440, conditionnel à l'idée d'un prolongement | Heure | Globale |
|---|---:|---:|
| Borne grossière : 1 300 gains connus, [−2,+2] appliqué aux 140 autres | [−0,186474 ; +0,202415] | [−0,187096 ; +0,201793] |
| Borne informée : 111 paires exactes + `p0` des 29 + 25 labels disponibles parmi ces 29 | **[−0,032736 ; +0,023100]** | **[−0,036035 ; +0,022016]** |

Aucune colonne n'identifie le signe sur les 1 440. Une politique qui remplace un modèle absent par la fréquence horaire aurait un autre sens et un autre score ; ce n'est pas la politique évaluée.

## 4. Sensibilité MNAR : si les classes manquent de manière sélective

On varie **les poids** des trois issues pour les 111, sans jamais leur attribuer de label. Point d'ancrage descriptif : les fréquences de classe parmi les cas complets **de la même heure UTC** (toutes strictement positives). Pour chaque fenêtre `i` et classe `k`, la fréquence d'ancrage `π_hk` est multipliée par un poids `w_ik ∈ [1,Γ]`, puis renormalisée. Cela permet aux rapports de fréquences de deux classes de varier d'un facteur jusqu'à `Γ` relativement à l'ancre ; les poids peuvent dépendre de la fenêtre et de son désaccord. Les extrema de la moyenne pondérée des trois `d_i(k)` sont aux sommets de la boîte de poids : 8 cas calculés, pas de simulation de labels. `Γ=1` suppose la même composition conditionnellement à l'heure, **pas** que cette hypothèse est vraie. `Γ→∞` redonne les bornes libres de la section 2.

| Facteur Γ | Gain des 1 411, heure | Gain des 1 411, globale |
|---:|---:|---:|
| 1 | +0,007730 | +0,006658 |
| 2 | [+0,006383 ; +0,009061] | [+0,004872 ; +0,008208] |
| 5 | [+0,004768 ; +0,010640] | [+0,002527 ; +0,009776] |
| 10 | [+0,003798 ; +0,011596] | [+0,001070 ; +0,010631] |
| Sans limite | [+0,001743 ; +0,013682] | [−0,001930 ; +0,012461] |

Dans cette famille de sensibilités seulement, la borne basse touche +0,002 à **Γ ≈ 161,58** contre l'heure et **Γ ≈ 6,30** contre la globale ; la borne globale touche zéro à **Γ ≈ 19,78**, la borne horaire jamais. Ces facteurs ne mesurent pas la sélectivité réelle du courtier. La famille MNAR borne une **moyenne de scénarios pondérés** ; elle ne remplace pas l'analyse discrète sans hypothèse ci-dessus.

## Reproduction hors production

Depuis la racine, sans MT5, sans API de modèle et sans réentraînement :

```bash
# Contrôle indépendant des données et du score d'origine (bibliothèque standard).
.venv/bin/python -B data/analyses/2026-12-06-forex-local-15m/audit_15m.py

# Environnement isolé ; --offline est utilisable si les paquets sont déjà en cache.
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run --no-project --isolated --python 3.12 \
  --with scikit-learn==1.8.0 --with joblib==1.6.0 --with numpy==2.5.5 --with scipy==1.18.1 \
  python -B research/global_audit/missingness/audit.py
```

Le [script](audit.py) n'écrit que [le CSV](fenetres_exclues.csv) et [la synthèse JSON](summary.json) dans ce répertoire. Le JSON donne les empreintes SHA-256 des entrées, les décomptes hebdomadaires, les résultats plus précis et les IC descriptifs des deux extrémités. Les 1 300 lignes complètes, non recopiées, sont dans [`predictions.json`](../../../data/analyses/2026-12-06-forex-local-15m/predictions.json). Les 111 lignes `paire_sans_label` du CSV donnent `p1`, les deux `p0`, les gains dans l'ordre des trois classes, puis leurs bornes. Les 29 lignes `sans_p1_*` laissent `p1` et les gains par classe vides ; leurs deux bornes se réfèrent uniquement au prolongement universel décrit en section 3.
