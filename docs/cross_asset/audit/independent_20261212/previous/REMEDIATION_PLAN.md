# Plan d'audit et de correction — XASSET

Référentiel : mission initiale §§1–27 reçue dans la conversation ; le fichier `Calibrain-Cross-Asset-Intelligence-Master-Prompt.md` est recherché mais non trouvé dans le dépôt. Audit local, sans ordre, sans démarrage du robot utilisateur et sans déploiement. Le commit de référence du dépôt est `c59019c7c68f6b1b179468da70c3cb0eadebcbb7` ; XASSET est du travail local non indexé, donc consigner aussi l'empreinte des fichiers réellement testés.

1. Collecter le baseline Python/UI, relire les chemins d'exécution et vérifier le référentiel. Témoin : journaux MT5 sur copies locales, données synthétiques et vérification indépendante SciPy/NumPy en environnement temporaire.
2. Tester les invariants temporels, les pannes contrôlées et les cas défavorables. Geler `INITIAL_AUDIT_REPORT.md` et les preuves avant toute modification produit.
3. Réparer d'abord les violations causales et les défaillances majeures réellement reproduites, par tests rouges puis verts. Aucune baisse de seuil, aucun changement de politique d'ordres ou de permissions sensibles.
4. Rejouer les sondes, la suite complète et le navigateur ; produire les quinze livrables demandés. Distinguer développement, prospectif, simulation et réel. Un comparatif sans données appariées reste bloqué.

Budget initial : deux campagnes nouvelles locales, au plus deux appels LLM, univers MT5 démo confirmé et lecture seule. Les tests de charge hors limites configurables sont des microbenchmarks hors runtime. Les lacunes de produit nécessitant de nouveaux fournisseurs, comptes techniques ou preuves futures restent au backlog ; ne pas les déclarer corrigées par la seule existence d'un test.

## Backlog priorisé post-réaudit

1. **Avant toute qualification prédictive** – XA-03/08/10 : simulations de taille et puissance sur scénarios dépendants encore inédits (dont saisonnalité, valeurs influentes, nuls à autocorrélation variable), contrôle des décisions non scorables à partir du calendrier cible, journaux séparés matériellement, preuve de marché prospective. Pas d'assouplissement des contrôles pour accélérer cette étape.
2. **Science et données** – XA-12/15 : facteurs économiquement motivés, placebo et grilles t+1 diagnostiques, économie des frais/latences seulement avec données d'exécution, contrôle des roll et calendriers ; étude multiscale sans inventer la liquidité. Univers/fournisseur élargi uniquement sous licence vérifiée.
3. **Modèles** – XA-11 : contrats/versions A–F équivalents et gouvernés ; expérience dédiée, ne pas remplacer Kairos par un nom d'adaptateur. Aucun enrichissement par défaut.
4. **Exploitation** – XA-13/14 : mémoire inter-campagne et audit des revisites, quotas CPU et globaux, monitorer échecs et révisions, automatiser le smoke approprié en CI, achever le contrôle des dépendances du poste et du packaging. Prioriser les optimisations avec les mesures, pas un changement de plateforme.

Les corrections et preuves de l'incrément suivant sont détaillées dans [QUALIFICATION_FOLLOWUP.md](QUALIFICATION_FOLLOWUP.md) ; ce document d'audit conserve le verdict précédent plutôt que de le réécrire rétrospectivement.
