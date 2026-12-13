# Rapport final d'audit local indépendant — XASSET

**NO GO pour un système prédictif opérationnel. CONDITIONAL GO pour une plateforme de recherche locale en lecture seule et explicitement exploratoire.** **4,40 → 5,55/10** pondérés, sous la cible de 9/10. Le contre-exemple critique d'inférence est désormais mis en abstention, mais la robustesse du nouveau test à d'autres scénarios de dépendance reste ouverte ; il n'y a pas de qualification prédictive ou de trading.

## Périmètre et provenance

`calibrain-harness` sur `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` plus modifications locales. Le fichier `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md` était introuvable ; seul le cahier des charges original de la conversation (§§1–27) a servi de référentiel. Une comparaison avec le fichier exact est donc impossible. Sont audités XASSET, l'intégration serveur/terminal, le broker démo et le catalogue de modèles ; pas le code de stratégie Jev, l'installateur Electron ni leurs mécanismes d'exécution. Aucun ordre ni modification des secrets ou des prestations voisines.

L'[état initial](INITIAL_AUDIT_REPORT.md), les [empreintes](INITIAL_SOURCE_SHA256.txt), les [échecs initiaux](BASELINE_TEST_FAILURES.txt) et la [preuve numérique de référence](BASELINE_QUANT_EVIDENCE.json) ont été conservés avant remédiation. Deux relectures indépendantes ciblaient la science et le frontend/intégration. Les résultats et affirmations ont été recoupés par reproductions locales, sans traiter une citation de code comme preuve de comportement global.

## Essais et résultats

- **MT5 démo en lecture seule réel** : vérification de 8 instruments et collecte H4/M15 avec vrai transport, puis smoke XASSET loopback en `SHADOW`, qui s'abstient effectivement faute d'évidence. Le démarrage du module d'ordres est volontairement neutralisé dans le smoke. Ingestion 2 947 barres M15 et 725 H4 ; zéro réinsertion. **Trésor US** XML quotidien vérifié ; FRED non activé. [Qualité](DATA_QUALITY_REPORT.md) et [mesures](PERFORMANCE_REPORT.md).
- **Recherche autonome réelle** : deux nouvelles campagnes, M5 et H1, 9 954 et 7 059 barres ; **16 rejets**. DeepSeek deux appels, dont un fournissant des règles testables. Pas d'effet confirmatoire mesuré ni de rendement économique. [Agent](RESEARCH_AGENT_REVIEW.md).
- **Sciences** : 132 comparaisons SciPy; 48/48 expériences historiques indépendamment reproduites ; le nouveau calcul donne encore 48 rejets sur la même cohorte. Injections synthétiques dans les deux sens, nulls dépendants, vecteur affine redondant, révisions de disponibilité, scellement, maturité et drift. [Scientifique](SCIENTIFIC_VALIDATION_REPORT.md), [biais](BACKTEST_AUDIT.md), [avant/après](BEFORE_AFTER_COMPARISON.md).
- **Runtime et UI** : **1 244 tests Python passés, 2 ignorés ; 97 tests frontend**. Build Next et Playwright sur plusieurs preuves archivées, panne `/macro` isolée, déclaration d'indisponibilité/vault et modèle. Aucune prédiction probabiliste affichée faute de preuve. [Dashboard](DASHBOARD_REVIEW.md).
- **Sécurité et dépendances** : pas d'outils LLM d'ordre ni texte exécuté, vérification du mode démo réel et des sorties, scanners npm/pip, constat du manque de séparation OS. Les vulnérabilités signalées de l'outil `pip` sont laissées au mainteneur de cet environnement. [Sécurité](SECURITY_REVIEW.md).

## Remédiations et limites

Le registre [FINDINGS_REGISTER.json](FINDINGS_REGISTER.json) fournit pour chaque anomalie la gravité, la preuve, le test, l'impact, le diagnostic et l'état. Correctifs : disponibilité transitive, ortho-ridge, sensibilité bootstrap/version de coffre renforcées, couverture manquante, anti-alias, pages mal formées, H4 natif, file qui ne se bloque plus sur un import invalide, pannes UI isolées et états modèles/coffre sans ambiguïté. Les anciens contrats prospectifs ne produisent pas d'artefact d'inférence. Le mécanisme ne donne pas à l'IA générative accès au test final ni aux ordres.

Restent notamment : garantir la taille du test pour plus de scénarios plausibles, calendrier/sessions/roll et vintages, véritables contrôles économiques, diversité des méthodes lead–lag, mémoire inter-campagnes complète et révision automatique, isolation système du validateur, graphe/monitoring complets, cohorte probabiliste appariée et Kairos distinct. Les coûts d'exécution ne sont pas modélisés dans le contrat close-to-close actuel et n'ont pas été inventés. L'ablation réelle est bloquée et aucun modèle live n'est enrichi. [Plan](REMEDIATION_PLAN.md) et [traçabilité](REQUIREMENTS_TRACEABILITY.md).

## Reproduire

Depuis `calibrain-harness`, avec la venv projet et un dossier de dépendances d'audit isolé contenant NumPy/SciPy (versions dans le JSON) :

```sh
.venv/bin/python -m pytest -q tests --tb=short
(cd web-next && node --test --test-reporter=dot tests/*.cjs)
npm --prefix web-next run build
.venv/bin/python tests/browser_xasset.py data/xasset-evidence/2026-12-12/xasset-m15-followup-2026-12-12.xasset.sqlite3
.venv/bin/python docs/cross_asset/audit/live_smoke.py
PYTHONPATH=/chemin/vers/reference-numpy-scipy .venv/bin/python docs/cross_asset/audit/probe.py --after --large-scan
.venv/bin/python -m ctb.cross_asset.ablation --readiness
```

Pour comparer les campagnes de marché manuellement, archives d'audit (ignorées par Git) `data/xasset-audit-evidence/2026-12-12/`. `campaign --start 2026-12-01 --stop 2026-12-12 --minutes 5 --symbols gold-cfd,silver-cfd,eurusd-pro,us500-cfd --budget 8 --seed 193 --key audit-m5-dec --llm` et `campaign --start 2026-09-21 --stop 2026-12-12 --minutes 60 --symbols eurusd-pro,gbpusd-pro,usdjpy-pro,gold-cfd,silver-cfd --budget 8 --seed 217 --key audit-h1-autumn --llm` via `.venv/bin/python -m ctb.cross_asset --database <nouveau-fichier.xasset.sqlite3>`. Option `--llm` payante et réponses non déterministes ; les objets gelés dans les preuves permettent le recalcul sans appel. Ne pas écraser de journal existant.

Prochaine décision utile : **geler un protocole avec sessions et facteurs justifiés**, vérifier les nuls et la puissance, puis constituer une cohorte réelle scellée sous une identité de validation séparée. Une nouvelle relation devrait battre les références sur cette cohorte avant toute comparaison Kairos/Jev/ensemble.
