# Rapport final — audit indépendant XASSET, 12 décembre 2026

**NO GO pour un moteur prédictif de marché. CONDITIONAL GO pour la recherche exploratoire locale en lecture seule, sous gardes actuelles.** Score pondéré **4,90 → 5,53/10**. Le code corrigé passe les tests décrits. L'avantage prédictif de XASSET n'est pas démontré et deux points critiques liés à la qualification restent ouverts. La cible de 9/10 ne justifie aucun crédit sans preuve.

## 1. Périmètre et méthode

- Référentiel exact : `~/Downloads/Calibrain-Cross-Asset-Intelligence-Master-Prompt.md` (564 lignes ; SHA-256 `6ef3040b9a30449872e85e9bce399d6ab0178bce76c5916dc59750b08fffa0cf`). Checkout `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` **et contenu de l'arbre local**, où XASSET n'est pas encore commité. L'[empreinte initiale](independent_20261212/initial.sha256) et la [matrice §§1–27](REQUIREMENTS_TRACEABILITY.md) priment sur le rapport historique et sur les affirmations des agents.
- Revue de code et de l'intégration Calibrain ; baseline puis contre-exemples ; références SciPy/NumPy et probabilistes indépendantes ; vraie collecte démo et Treasury ; agent et coffres dans des copies ; charge des noyaux et scénario Chromium sur un export neuf servi par le vrai backend local, moteur d'ordres neutralisé. Quatre dimensions de preuve : réel de courtier, réel archivé sous disponibilité modélisée, exécution sur fixture, constat statique. Tout score de marché reste conditionné par ses données.
- Pas de démarrage de l'exécuteur, pas d'ordre réel ou démo, pas de secrets affichés, pas d'appel LLM facturé neuf. Les PID, l'observateur et Auto-trade n'ont pas été changés. Les tests de l'ancienne instance ne prouvent pas le déploiement des nouveaux correctifs. Les rapports antérieurs ont été conservés.

## 2. Résultats d'exécution

| Volet | Résultat vérifié | Limite |
|---|---|---|
| [Données](DATA_QUALITY_REPORT.md) | MT5 démo confirmé par le vrai bridge. **2 236** M5 sur huit symboles, **275** clôtures communes, aucune réinsertion. **120 406** lignes sur les trois archives standards, aucun flux entier dupliqué ou OHLC invalide. Vrai Treasury D1. | De la récupération historique, pas de mesure de réception live à ≤45 s ; roll, exceptions et sessions propres au compte non attestés. |
| [Sciences](SCIENTIFIC_VALIDATION_REPORT.md) | **97 + 97** Pearson/Spearman contre SciPy (écarts ≲6 × 10⁻¹⁶), **582** décalages et **776** tests de repérage ; **72** plans rejoués, **0** admissible avant/après. Dix scénarios contrôlés dans les deux sens, plus placebos. Les injections +2 et leur signe inverse sont retrouvés, et la simultanéité ne devient pas d'elle-même un gain futur. | Un décalage d'horloge entier imite une avance, un facteur caché imite une cause ; les alertes de rupture font **30/128** faux positifs sous le nul simulé persistant. Pas d'inversion de direction du noyau démontrée, ni de preuve de causalité. |
| [Agent](RESEARCH_AGENT_REVIEW.md) | **12 campagnes initiales**, 141 calculs hors cache, 95 scorés, 15 réutilisations, 156 rejets. Reprise entre processus, mémoire qui modifie 10 rangs sur 12 dans une contre-épreuve, 3 propositions M5 archivées effectivement rejouées. Après : réutilisation exacte des 7 échantillons communs quand un flux inutilisé change. | Pas de LLM neuf, pas d'autonomie confirmatoire, pas de soumission automatique au coffre, peu de diversité économique ou de gouvernance des essais adaptatifs. |
| [Challenger et registre](BACKTEST_AUDIT.md) | Vérifications contre hasard, peu de points, train seul, surajustement, extrême isolé, futur et chevauchement. Verrou avant maturité, séparation de la vue recherche, suspension par version après dégradation, preuve incohérente refusée. | Une simulation de régimes persistants a produit 6/12 verdicts favorables pour un gain moyen nul. La perte de couverture ne déclenche pas encore la suspension. Rien n'a été activé dans un compte ou un marché. |
| [Valeur prédictive](MODEL_COMPARISON_REPORT.md) | Contrat ternaire sur rendements décalés, 5 plis purgés et **1 599 décisions appariées** de GOLD.pro : Brier `0,640595 → 0,642636` à 5 min, `0,595017 → 0,595367` à 15 min. `1 – Brier_contexte/Brier_cible` vaut **−0,319 % / −0,059 %**. L'IC de l'écart 5 min inclut zéro ; aucun gain après BY parmi 16 comparaisons. Le moteur E réentraîné n'améliore pas non plus la MSE contre commun. | Étude de développement rétrospective, pas de preuve universelle d'absence d'effet, pas de six bras réels ni de valeur économique après coûts. Pas de label probabiliste prospectif dans le moteur E. |
| [Performance](PERFORMANCE_REPORT.md) | Observations **682 → 655 ms** à 16, mission de 8 expériences **2,79 → 2,77 s**, émission synthétique du shadow **16,74 → 17,56 ms** et 620 issues maturées à chaque tour. Murs/CPU/RSS/stockage mesurés à 10/16 et noyaux à 50/100/250. À 250 après : Pearson **1,99 s**, timing **6,56 s**, grille **9,01 s**, pour 80 barres. | La configuration réelle refuse >16. Comparaison locale avant/après hors transport/latence marché, pas d'amélioration significative établie. Les frais modèle historiques sont observables, pas le nombre réel de tokens. |
| [Dashboard](DASHBOARD_REVIEW.md) et [tests](BEFORE_AFTER_COMPARISON.md) | **1 340** tests Python, **2** omissions de fixtures Beaver externes ; **108** Node. Export Next, TypeScript et Chromium sur 13 panneaux, filtres effectivement présents, mutations de campagnes, 503/reprise, mobile, replay et fin d'archive ; scripts et captures synthétiques. | Vues incomplètes, réglages et historiques non paginés, aucun service de marché activé ; pas de modèle réel sur Chromium. |

## 3. Anomalies et corrections

Le [registre](FINDINGS_REGISTER.json) fournit pour **24 anomalies** gravité, emplacement, preuve, reproduction, impact, cause, correctif, test et état. **11 corrigées/vérifiées en local** : trois P0 aux frontières d'import, de disponibilité et de cohérence des preuves ; calendrier shadow ; DSL/identité du trial ; unicité du holdout dans la même base ; suppression de la projection holdout en recherche ; comparateurs du challenger ; compteur/états UI ; overflow/reprise de sonde ; contexte replay DeepSeek. Le scan complet des dépendances signale aussi un avis critique **dans l'outillage Windows**, pas dans le périmètre de runtime audité ; aucune mise à niveau des environnements n'a été entreprise. Conserver la version initiale des preuves et les échecs ; aucun seuil d'effet, de FDR ou de puissance n'a été abaissé. Voir [avant/après](BEFORE_AFTER_COMPARISON.md).

**Restent bloquants :** XA-09, indépendance réelle et attestation du producteur du coffre ; XA-10, politique d'inférence non qualifiée et calendrier/ponctualité à démontrer. Le profil R2 nécessitait 3 072 blocs de 64 minutes en M1, soit au moins 136,53 jours continus contre 93 autorisés (2 092 blocs bruts au plus). Ce n'est pas un dimensionnement pour M5 ni un seuil à modifier postérieurement. R3 requiert une décision avant collecte, des nuls persistants, des cohortes futures distinctes et un modèle contrôlé. Autres lacunes : synchronisation indépendante, comparatif A–F, contrôles économiques, stabilité des ruptures, couverture du shadow, cycles adaptatifs et coûts d'exécution. [Recommandations](REMEDIATION_PLAN.md) · [recherche bibliographique](independent_20261212/alternatives.md) · [hypothèses et priorités](independent_20261212/ASSUMPTIONS.md).

## 4. Notation pondérée

Jugement d'audit, pas une mesure probabiliste ; notation initiale fixée avant les correctifs. **0** = absent, **5** = partiel exercé, **8** = intégré avec limites, **10** = qualifié dans l'usage demandé. Table : score non pondéré sur 10. Le total arrondit 5,525 à 5,53. Les preuves init./fin plus détaillées sont dans [état initial](independent_20261212/initial.md) et [avant/après](BEFORE_AFTER_COMPARISON.md).

| Dimension | Poids | Initiale | Finale | Justification finale |
|---|---:|---:|---:|---|
| Couverture fonctionnelle | 10 % | 5 | 5,5 | Matrice : ingestion/DSL/observer exercés ; pas de contagion complète, probabilités ou six bras. |
| Architecture et intégration | 10 % | 6 | 6 | Réemploi backend/bridge/front ; intégrations prédictives et atelier distinct attesté absents. |
| Qualité des données | 10 % | 5 | 5,5 | Contrat d'import corrigé et échantillon reproduit ; pas d'attestation de session/roll ou couverture live. |
| Validité scientifique | 20 % | 4 | 5 | Garde-frontières, références indépendantes exactes et contrôles en sens inverse ; faux positifs d'horloge et dépendance persistante. |
| Autonomie réelle | 15 % | 5 | 5,5 | Plusieurs cycles, reprise, mémoire et essais équivalents ; arrêt au développement et pas d'admission indépendante automatisée. |
| Validation quantitative | 15 % | 4 | 5 | Vérification des preuves, baselines renforcées, séparation en recherche ; effet supplémentaire non observé et pas de cohortes futures. |
| Code et tests | 5 % | 7 | 8 | Contre-exemples supplémentaires, suites et navigateur verts. E2E sur fixtures, pas qualification externe complète. |
| Sécurité | 5 % | 6 | 6 | Ordres hors périmètre d'agent ; isolation au niveau identité et attestation des preuves non démontrées. |
| Performance | 5 % | 5 | 5 | Mesures bornées ; seuil 16 réel et coût quadratique demeurent. |
| Dashboard et exploitation | 5 % | 5 | 6 | 503, fenêtre, états et replay revérifiés ; filtres, supervision et historique partiels. |
| **Total** | **100 %** | **4,90** | **5,53** | Les P0 non résolus imposent un NO GO, indépendamment du total. |

## 5. Reproduction et décision

Depuis `calibrain-harness`, avec la venv projet et les dépendances SciPy/NumPy isolées indiquées par le rapport scientifique. Ces commandes n'émettent aucun ordre. Les archives d'entrée doivent avoir les empreintes consignées. Certains extraits de collecte des expériences sont dans `$TMPDIR/opencode`, non inclus dans le dépôt ; à défaut de ces fichiers, le rejeu de ces extraits est bloqué jusqu'à récupération, pas remplacé par des données générées.

```sh
D=docs/cross_asset/audit/independent_20261212
.venv/bin/python -m pytest -q tests -rs --tb=short
npm --prefix web-next test
.venv/bin/python -B "$D/data_check.py"          # ajouter --remote pour lecture seule démo/Treasury
.venv/bin/python -B "$D/challenge_replay.py"
.venv/bin/python -B "$D/agent_probe.py"
.venv/bin/python -B "$D/ui_audit.py"
PYTHONPATH="$TMPDIR/opencode/calibrain-audit-stats" .venv/bin/python -B "$D/quant_audit.py"
PYTHONPATH="$TMPDIR/opencode/calibrain-audit-stats" .venv/bin/python -B "$D/model_audit.py"
.venv/bin/python -B "$D/verify_audit.py"
```

Les contrôles de la couverture des rapports, des liens, des empreintes et de la notation sont consignés dans le [contrôle de livraison](independent_20261212/QA_SIGNOFF.md).

**Décision opérationnelle : maintenir le verrou.** Continuer collection démo et recherche en lecture seule, clairement labellisées, sans signal ni ordre. Superviser les deux fenêtres de réception avant d'évaluer R3. Avant tout réaudit de qualification : prouver le calendrier et la gouvernance des données, l'isolation du validateur, la robustesse/puissance prospective, puis mesurer l'apport sur cohorte appariée. Aucun résultat de rentabilité ni GO implicite.
