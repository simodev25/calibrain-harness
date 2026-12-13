# XASSET R2 — taille, puissance et décision

**Conclusion : succès synthétique au point de taille retenu, NO GO prédictif inchangé.** L'étude ne qualifie ni l'ancien validateur v5 ni un calendrier de marché. Aucun ordre, déploiement, scellement MT5, mise à jour des droits OS ou modification de secrets.

## Résultat du protocole figé

[Protocole R2](CORRECTION_INFERENCE_SPEC_R2.md), [développement](CORRECTION_STRESS_R2_DEVELOPMENT.json), [évaluation indépendante](CORRECTION_STRESS_R2_EVALUATION.json). La recherche de taille a été faite uniquement en développement : 7 tailles, 13 profils, 192 réplications par profil/taille. Première taille passant les critères : **3 072 blocs de 64 minutes en M1**. À 2 048 blocs, la puissance observée en développement n'atteignait que 77,6 % (un candidat) et 67,2 % (famille de cinq). Ces chiffres ne sont pas des bornes et ne justifient pas une activation à 2 048.

Évaluation : **1 000 réplications par profil**, graine différente. La même réplication est partagée par les deux méthodes (HAC isolé et lots UTC fixes), sans utiliser l'évaluation pour choisir une taille ou un paramètre. Pour l'alternative par lots longs :

| Cas | Résultat | Borne fixée par protocole |
|---|---:|---|
| Nul AR(.98) | 39/1 000 faux verdicts | Borne supérieure simultanée ≈ **5,79 %** ≤ 7,5 %. |
| Famille de 5 candidats, tous nuls | 3/1 000 avec au moins un faux verdict | Borne supérieure simultanée ≈ **1,11 %**. |
| Effet utile de 5 %, seul | **912/1 000** | Borne basse unilatérale ≈ **89,58 %** ≥ 80 %. |
| Effet utile de 5 %, un vrai candidat sur cinq | **888/1 000** | Borne basse ≈ **87,02 %** ≥ 80 % ; 8/1 000 sélections d'au moins un faux candidat. |
| Effet modéré de 15 %, seul | 1 000/1 000 | Résultat séparé, pas un critère de remplacement du 5 %. |

Le nul à fermeture connue conserve seulement ~17 535 points en moyenne au lieu de 24 576 ; les séances manquantes inattendues déclenchent une abstention. Les deux ne sont pas interchangeables. La puissance mesurée ne porte **pas** sur un effet utile avec fermetures/maintenance ; il faudra un tel scénario avec le calendrier vérifié pour dimensionner le marché. Cette preuve porte sur des processus simulés de pertes, prévisions fixes, horizons déterministes, ni exécution ni profit de trading. Le comparateur HAC est isolé et n'est pas tout v5 ; ne pas mettre en parallèle les fréquences R1/R2 comme s'il s'agissait d'un essai apparié. L'étude ne valide pas la robustesse à des sauts non stationnaires, à un facteur inobservé de plus longue mémoire ni à un flux révisé.

La revue indépendante a reproduit les 208 lignes de résultats. Elle relève que le HAC isolé aurait aussi satisfait les seuils chiffrés sur la graine d'évaluation (pire borne nulle **7,08 %**), mais avait échoué au critère de sélection de développement sur AR(.98) (**6,25 %** dans ce dernier). On ne conclut ni que les lots longs sont nécessaires, ni que le test est calibré au niveau nominal de 5 % sous dépendance arbitraire. Les nuls simulés ont un gain vrai nul, pas le gain frontière de 0,1 % ; le HAC applique en pratique un plancher de variance au lag zéro. Le profil `missing_sessions` retire des blocs de 64 min indépendamment ; son zéro faux verdict est une abstention totale, pas un traitement probant d'interruptions de séances contiguës.

## Incompatibilité de taille avec le marché courant

`python -m ctb.cross_asset.feasibility --required-blocks 3072 --step-seconds 60 --block-bars 64 --decisions-per-block 8` donne **11 796 480 secondes = 136,53 jours d'horloge**, et 24 576 décisions pour le scénario complet, hors fermetures. Le plafond de **93 jours** laisse au plus **2 092** blocs bruts, même sans une seule fermeture. L'outil ne calcule pas la puissance et retourne explicitement `EXCEEDS_HOLDOUT_CAP` (ou `CLOCK_CAP_ONLY`, jamais un GO).

Le champ de sortie courant `nominal_decisions_full_occupancy` remplace le libellé initial `minimum_decisions` encore conservé dans le JSON d'évaluation **immuable** ; 24 576 est bien un effectif nominal à occupation complète, pas un minimum observé.

Le runtime affiche `market_policy_status=NOT_QUALIFIED` indépendamment de la fraîcheur des données. Ne pas prolonger artificiellement les sessions, remplir les trous ou substituer une haute fréquence pour franchir ce seuil. La méthode R2 reste dans le banc d'essai ; pas de modification active du moteur d'inférence. Options à instruire avant nouveau test : **protocole réellement plus long** avec historique et calendrier autorisés, puis stabilité multi-périodes évaluée sur développement ; ou **protocole spécialisé** capable d'augmenter l'efficacité de collecte, validé sur nouvelles graines et fenêtres. Aucune extension du plafond dans ce lot.

## Reproduction

Depuis `calibrain-harness`, avec les mêmes NumPy/SciPy du banc d'audit local :

```sh
python docs/cross_asset/audit/correction_stress_r2.py --stage development > /chemin/temporaire/r2-developpement.json
python docs/cross_asset/audit/correction_stress_r2.py --stage evaluation --development-file /chemin/temporaire/r2-developpement.json
python -m ctb.cross_asset.feasibility --required-blocks 3072 --step-seconds 60 --block-bars 64 --decisions-per-block 8
```

Les conditions externes de R1 restent ouvertes : calendrier approuvé sur le compte, séparation réelle des identités, vrai candidat et cohorte prospectivement observable, source Kairos distincte pour A–F. La note d'audit n'est pas réattribuée par le simulateur.

**Vérifications locales :** 1 282 tests Python réussis et 2 ignorés ; 101 tests frontend réussis ; build et test navigateur sur fixture réussis. Les 13 empreintes d'archives utilisées comme référence dans R1 sont inchangées. Le nouveau banc d'essai conserve la sélection de développement et l'empreinte de son fichier dans l'évaluation distincte.
