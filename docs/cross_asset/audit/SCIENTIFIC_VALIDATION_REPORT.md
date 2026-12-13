# XASSET — validation scientifique indépendante du 12 décembre 2026

**Verdict : calculs reproduits ; découverte directionnelle partielle.** Aucun P0 observé dans ce périmètre. Aucun des 72 plans publics rejoués ne franchit tous les critères exploratoires actuels. Deux risques scientifiques prioritaires : un décalage d’horloge entier imite une forte avance ; le détecteur de ruptures alerte sur 30/128 paires indépendantes très persistantes. Ces expériences ne qualifient ni une relation de marché ni une stratégie.

**Réaudit sur sources corrigées.** Le parent a reproduit des cas de fuite à la frontière des API de calcul et d'écriture hors de ce périmètre initial (XA-01–02). Le panel avec réception tardive et la clôture non encore publiée sont désormais rejetés par les filtres de calcul pertinents. Le [rejeu après](independent_20261212/quant_after.txt) reproduit les mêmes 97 Pearson, 97 Spearman, 582 mesures de réaction, 776 lignes de repérage et encore **0/72** plan admissible. [Empreintes initiales de la reproduction](independent_20261212/before/quant_summary.json). Aucune correction ne transforme les ruptures en test qualifié ni n'établit l'horloge broker sur les fenêtres futures.

Référentiel : `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md` §§8–13, lignes 135–217. Les références courtes ci-dessous sont dans `ctb/cross_asset/`, sauf indication. État de travail local, HEAD `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` **insuffisant pour identifier les sources non suivies** : voir [empreintes SHA-256 et résultats agrégés](independent_20261212/quant_summary.json). Audit hors ligne, calculs numériques locaux uniquement. Aucun service, terminal, appel de modèle externe, coffre prospectif ou écriture dans les bases.

## 1. Comparaison sur archives publiques

[Preuves par archive, paire et règle](independent_20261212/quant_archives.json) · [Calcul indépendant](independent_20261212/quant_audit.py), lignes 42–103 (features, corrélations), 105–195 (cibles, plis et régression), 198–242 (lecture). Six campagnes terminées, dans `data/{xasset-evidence,xasset-audit-evidence}/2026-12-12/`. Lecture SQLite `mode=ro&immutable=1`, WAL absent ou vide, contrôles des volumes du manifeste et du hash avant/après, limites `[début, fin[` sur début de barre et disponibilité. Exclusion des plages sous embargo selon `data.py:185–197` quand la table existe ; les deux anciennes archives LLM et POC n’ont pas cette table. Aucun élargissement aux autres données. La copie `market-sample` sans campagne est exclue.

| Campagne | Cadence | Barres | Plans | Calculs de corrélation |
|---|---:|---:|---:|---:|
| LLM historique | M5 | 27 715 | 12 | 160 |
| POC | M5 | 44 281 | 16 | 448 |
| Followup | M15 | 48 405 | 20 | 448 |
| Autumn | H1 | 7 059 | 8 | 160 |
| Décembre | M5 | 9 954 | 8 | 96 |
| Qualification | H1 | 8 364 | 8 | 240 |

Les 145 778 barres incluent des périodes communes. 1 065 discontinuités entre barres adjacentes, fermetures possibles comprises ; aucun remplissage. Les 1 552 comparaisons ne sont pas indépendantes. Les corrélations couvrent les fenêtres publiques entières, pas seulement la première moitié utilisée par le criblage automatique.

| Référence indépendante vs code local | Contrôles | Écart absolu maximal |
|---|---:|---:|
| Différences de log-prix / accélérations / z robuste sur les 24 rendements précédents, MAD SciPy × 1,4826 | 144 677 / 143 578 / 119 235 | 0, même primitive `math.log` pour préserver les ex æquo |
| Pearson / Spearman SciPy simultanés, hors diagonale, paires uniques | 97 / 97 | 5,56 × 10⁻¹⁶ / 1,67 × 10⁻¹⁶ |
| Pearson directionnel descriptif −1, 0, +1 / grille post-délai (1,3) × (1,3) | 582 / 776 | 5,56 × 10⁻¹⁶ / 6,94 × 10⁻¹⁷ |
| Gain de MSE, apprentissage croissant / glissant, NumPy | 56 / 55 scores définis sur 72 | 3,65 × 10⁻¹⁴ / 2,91 × 10⁻¹⁴ |

Les 72 plans, dont 36 conditionnels, reprennent règles et contrôles archivés. Jointure, conditions, chemin complet, dates de décision/entrée/disponibilité et effectifs par pli reconstruits ; accords vérifiés, erreur des labels ≤ 3 × 10⁻¹⁵. Référence : projection par moindres carrés SVD puis ridge augmenté, λ = 0,01 × taille train, standardisation sur train ; code : orthogonalisation séquentielle et équations normales (`quant.py:284–353`). Les cas sans pli admissible ne valent pas zéro. Les anciens `archived_skill` sont conservés à titre de comparaison ; 47 valeurs définies des deux côtés diffèrent du recalcul actuel de plus de 10⁻¹⁰. Cet écart historique est distinct de l’erreur vis-à-vis de NumPy ; causes par version non isolées ici.

**Exemples réels.** POC US100/US500 : Pearson simultané +0,95031 (5 393 paires), puis +0,00497 et −0,02670 dans les deux sens à `(k,h)=(1,1)`. Plan POC `a9df0d7a…` : gain +0,04038 sur 133 tests, sous le seuil de 200 et instable. Les challenges rejoués utilisent la graine par défaut 42 et les seuils de `research.py:17–20,417–430` ; le journal réel dérive sa graine du hash d’essai (`research.py:484–493`). Les IC de rééchantillonnage et décisions historiques ne sont donc pas certifiés à l’identique.

## 2. Temps, disponibilité et fuites

`t` désigne la **clôture**, Δ la durée native. `quant.py:32–60,152–220,252–281` : rendement de A finissant à `t`, décision à `t+5 s` en développement, entrée à `t+kΔ`, cible `log(B[t+(k+h)Δ]/B[t+kΔ])`. Pour `h=1`, le rendement révélé est celui de **t+k+1** en unités de barre. Ainsi en M5, `t=10:00`, `k=h=1` : décision 10:00:05, référence 10:05, fin 10:10, label disponible au plus tôt 10:10:05. Le signe du rendement est indépendant du sens A→B. Les diagnostics ±1 (`lead_lag.py:9–25`) sont descriptifs, sans promotion. Le filtre `as_of` ne prouve pas une disponibilité historique à chaque `t`.

Le parcours observé utilise les dépendances d’ingestion et une décision à +45 s (`validation.py:29,487,523`) ; les archives utilisent la disponibilité **modélisée**, pas une preuve d’observation en direct. Les cinq plis testent la seconde moitié, train purgé jusqu’à `label_end < début_test − Δ`, tests actifs sans chevauchement jusqu’à disponibilité du label (`quant.py:394–421`). Cela écarte aussi deux rendements adjacents partageant une clôture quand le label est reçu cinq secondes après celle-ci.

Tests [`clock_checks`](independent_20261212/quant_synthetic.json), [code lignes 57–82](independent_20261212/quant_synthetic.py) : mutation du futur sans effet sur le préfixe ; retard d’une ancienne barre du MAD bloquant la condition observée mais pas le rendement courant ; barre d’entrée manquante exclue ; disponibilité égale à la borne finale exclue, +1 s admise ; zéro, prix négatif et NaN rejetés par `normalize`. Pas de fuite détectée sur ces fixtures ; elles ne certifient pas les horloges fournisseur.

## 3. Dix scénarios dans les deux sens

[Générateurs et exécution](independent_20261212/quant_synthetic.py#L30) · [Résultats complets](independent_20261212/quant_synthetic.json). Graine 20261212, 2 400 innovations M5, log-rendements × 0,001, bruit gaussien, mêmes innovations entre variantes. Contrôle C indépendant sauf variante « facteur observé ». `r₂` = Pearson entre source à t et rendement cible finissant deux barres après. Gain = `1 − MSE_complet/MSE_cible+contrôle`, sans unité, apprentissage croissant, 596 tests par sens hors désynchronisation. `Q` ajoute les carrés individuels, y compris au socle cible/contrôle ; pas de produits croisés. Toutes les règles sont évaluées explicitement, même si non sélectionnées. Erreurs maximales vs SciPy/NumPy, variantes comprises : 3,34 × 10⁻¹⁶ / 2,71 × 10⁻¹⁴.

| Scénario | r₂ A→B / B→A | Gain linéaire A→B / B→A | Gain Q A→B / B→A |
|---|---:|---:|---:|
| Indépendants | +0,0034 / +0,0304 | −0,0023 / −0,0042 | −0,0038 / −0,0058 |
| Simultané, r₀=+0,9949 | +0,0023 / +0,0050 | −0,0021 / −0,0017 | −0,0019 / −0,0017 |
| Positif +2 | +0,9950 / +0,0498 | +0,9899 / +0,0055 | +0,9898 / +0,0058 |
| Inverse +2 | −0,9950 / −0,0437 | +0,9898 / +0,0045 | +0,9897 / +0,0037 |
| Carré centré +2 | +0,0253 / +0,0039 | −0,0247 / +0,00005 | +0,9949 / −0,0006 |
| Facteur caché | +0,9897 / +0,0292 | +0,9771 / −0,0004 | +0,9772 / −0,0013 |
| Disparition linéaire | +0,7562 / +0,0302 | −0,5298 / +0,0011 | −0,5192 / +0,0014 |
| Inversion à mi-parcours | −0,0237 / −0,0365 | −1,2930 / +0,0026 | −1,2923 / +0,0037 |
| Horloge B +17 s | aucune paire | 0 test / 0 test | 0 test / 0 test |
| Deux AR(1) indépendants, ρ=0,97 | −0,0248 / −0,0106 | −0,0046 / −0,0098 | −0,0070 / −0,0239 |

## 4. Constats numérotés et corrections proposées

P1 = risque élevé d’interprétation scientifique ; P2 = couverture ou robustesse incomplète. Les contre-tests complémentaires sont [reproductibles](independent_20261212/quant_stress.py) et [chiffrés](independent_20261212/quant_stress.json).

1. **P1 — Avance apparente par erreur d’horloge.** `quant.py:175–219,267–280`, `lead_lag.py:13–24`. Avec B simultané décalé artificiellement de +600 s, `clock_2_bars` donne r₂=+0,99493 et gain +0,98969 ; challenge exploratoire favorable, contre zéro paire à +17 s. Les timestamps seuls ne distinguent pas retard économique et erreur de datation. Exiger une vérification d’horloge indépendante, tester des décalages placebo entiers et suspendre l’interprétation directionnelle si ambiguë.
2. **P1 — Fausses ruptures sur séries persistantes.** `monitoring.py:14–16,79–124`. Un examen final par paire, 620 innovations, graines 81000–81127 : 0/128 alertes sous bruit blanc, **30/128** sous AR(0,97) indépendant. Graine 81001 : +0,358→−0,407, IC du delta [−1,142 ; −0,110]. Blocs fixes de 16, 399 tirages, pas d’ajustement multiple ; sortie explicitement exploratoire. Calibrer taille de bloc et abstention selon persistance, tester plusieurs résolutions, corriger la surveillance répétée. Ce taux est spécifique à ce nul, pas au coffre prospectif.
3. **P2 — Couverture des retards et du sens inverse.** `research.py:350–353,383–414`, `quant.py:96–97`. Réaction +1 : r₁=+0,99495, gain post-délai ≈0. Réaction +3 : `(2,1)` donne +0,99032 de gain mais manque dans la grille ; `(1,3)` dilue la réponse (r préfixe +0,579). Pour +2, la règle inverse exacte n’est pas planifiée au budget 12 ; forcée, elle passe même le challenge graine 42 avec +0,0055 sans effet injecté inverse. Réserver les paires aller/retour avant épuisement du budget, distinguer délai d’entrée et clôture de réaction, préenregistrer une grille native et ses placebos.
4. **P2 — Sélection quadratique dépendante du classement linéaire.** `research.py:357–365,393–397`. Sur 32 graines 31000–31031, budget 12, 3 actifs, gain quadratique forcé ≥0,9933 ; règle exacte sélectionnée **15/32**, bonne paire quadratique tous horizons confondus 17/32. Graine 31001 : +0,99349 sans sélection. Réserver un criblage des carrés dans le train et comparer au linéaire sur le même support avec correction de famille.
5. **P2 — Facteur omis et instabilité.** `research.py:369–381,417–430`, `quant.py:169,217`, `monitoring.py:82–101`. Le vrai facteur en contrôle fait tomber +0,9771 à −0,00104. La sélection prospective exige déjà un contrôle déclaré (`validation.py:466`), sans garantir sa suffisance. Sur les 400 premières/dernières paires : disparition +0,949→+0,177, inversion +0,995→−0,995. Le moniteur simultané n’alerte sur aucun de ces deux cas retardés ; il détecte l’inversion contemporaine de contrôle +0,994→−0,995. Tester des contrôles économiques distincts, suivre le gain et le signe retardés par fenêtre, abstention lors d’une rupture.

## 5. Couverture réelle des §§8–13

| Section | Présent et limites dans le chemin XASSET inspecté |
|---|---|
| §8 | `data.py:20–21,64–74,119–136`, `quant.py:17–59,223–249`, `ctb/quant.py:361–370` : M1/M5/M15/H1/H4, prix strictement positifs, log-rendements, accélération, MAD passé, Pearson/Spearman par fenêtre (minimum 20, effectif brut). Pas de M30/D1 prix, Kendall, EWMA, corrélation partielle explicite, MI, cointégration ou DCC-GARCH identifiés. La fenêtre courante n’est pas une trajectoire d’IC. Treasury D1, pente 2–10 ans en pb, observation seule (`treasury.py:42–47`). |
| §§9–10 | Corrélations décalées, règles conditionnelles et ridge ; pas de Granger, VAR/IRF, transfer entropy, PCMCI(+), étude événementielle complète, contrôle de stationnarité ou coût d’exécution dans ces scores. `data.py:77–86,89–98` : univers par défaut de huit prix, pas les treize hypothèses intégrales ; contrôle d’identité fournisseur ≠ indépendance économique. Aucune causalité déduite. |
| §11 | `runtime.py:41,128–133,315–329` : choc de rendement à \|z\|≥3,5, identifiant, amplitudes, horodatage et temporisation fixe trois barres ; `monitoring.py:32–52,79–124` : rupture simultanée, 384/192 barres et intervalle de 16. Pas de seuil adaptatif par session, ATR, volume relatif, CUSUM ou typologie macro complète dans ce chemin ; contexte qualité/régime absent du choc persisté. |
| §12 | `runtime.py:104–127`, `ctb/quant.py:327–355` : rang de volatilité réalisée sur 12 rendements, ratio d’efficacité et direction, fraîcheur et état inconnu. Risque/macro toujours `unknown` ; pas de probabilités calibrées ni HMM filtré démontré. |
| §13 | `quant.py:78–99,130–136,284–296,388–390` : 1–3 sources et ≤3 conditions, asymétrie, carrés et gain vs sources linéaires. `runtime.py:520–531` : arêtes validées informatives, ID/état/lag, sans signe, régime ni niveau de preuve explicite ; pas de contagion multi-sauts testée. |

Les méthodes facultatives absentes ne constituent pas toutes des anomalies. Avant d’en ajouter, privilégier les tests d’horloge, les nuls persistants, l’appariement inverse et la stabilité hors échantillon. `validation.py:25–29,66–71,287–288` : politique prospective 5, qualification marché désactivée. Ni faux positif exploratoire ni gain synthétique n’autorise une activation.

## Reproduction

Depuis `calibrain-harness`, dépendances isolées hors dépôt (première commande inutile si déjà présentes) :

```bash
export PYTHONPATH="$TMPDIR/opencode/calibrain-audit-stats"
.venv/bin/python -B -m pip install --no-cache-dir --disable-pip-version-check --no-compile --only-binary=:all: --target "$PYTHONPATH" numpy==2.5.5 scipy==1.18.1
D=docs/cross_asset/audit/independent_20261212
.venv/bin/python -B "$D/quant_audit.py"
.venv/bin/python -B "$D/quant_synthetic.py"
.venv/bin/python -B "$D/quant_stress.py"
```

Python 3.12.11, NumPy 2.5.5, SciPy 1.18.1. Les scripts régénèrent uniquement `quant_*.json`. Comparer les erreurs en tolérance numérique (10⁻¹⁰ sur les gains), pas les derniers bits selon BLAS. Références : [SciPy Pearson](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html), [Spearman](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html), [MAD](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.median_abs_deviation.html), [NumPy least squares](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html).
