# Synthèse exécutive — Calibrain XASSET

**CONDITIONAL GO** pour une plateforme locale de recherche en lecture seule. **NO GO** pour les prévisions de marché, l'enrichissement Kairos/Jev, le paper trading et toute exécution. **4,90 → 5,53/10** sur le Master Prompt retrouvé. **11 anomalies corrigées et retestées localement sur 24 recensées** ; deux points critiques restent ouverts pour l'exploitation. Aucun service n'a été redémarré et aucun ordre n'a été envoyé.

L'audit a vérifié le code, le vrai transport MT5 démo, des campagnes sur données de courtier et une instance avec frontend réellement compilé. Il sépare le fonctionnement du logiciel et la valeur prédictive, ainsi que l'étude sur archives et la validation future.

| Ce qui change la décision | Preuve |
|---|---|
| **Pas d'avantage prédictif démontré.** | Sur **1 599** décisions GOLD.pro, l'ajout de contexte obtient un Brier skill inférieur à la cible seule de **0,319 %** à 5 min et **0,059 %** à 15 min. Les IC contre la cible contiennent zéro. **0/72** plans historiques franchissent le challenger. Aucun match de six bras Kairos/Jev/XASSET/ensemble. |
| **La plateforme fait de vrais calculs.** | 12 campagnes initiales d'audit, **141** calculs distincts hors cache et **156** décisions de rejet, reprise et mémoire exercées. Trois propositions M5 archivées ont été rejouées, sans nouveau coût modèle. Temps d'observation **682 ms** à 16 instruments dans le benchmark sur 1 000 barres, pas un délai de marché. |
| **Historique utilisable, live non attesté.** | **2 236** bougies M5 réellement récupérées sur huit instruments, **0** réinsertion ; **120 406** lignes d'archives, toutes récupérées au-delà de 45 s. Des tests sur données après clôture ne justifient pas une activation. |
| **Des risques que les anciens tests ne voyaient pas.** | Clôture visible trop tôt sur import invalide, preuves incohérentes, double réservation, source hors session, compteurs trompeurs ou pannes présentées comme absence. Après correction, **1 340** tests Python et **108** frontend passent, Chromium également. Cela ne résout ni la robustesse du protocole prospectif ni l'attestation indépendante du coffre. |

**Décision immédiate :** garder la qualification marché bloquée. L'exploitation peut poursuivre la collecte et le replay locaux explicitement exploratoires. Le propriétaire et l'exploitant doivent faire attester les sessions et vérifier les deux fenêtres du **14 et 15 décembre, 08:00–10:00 UTC**. Après cela, sécurité et validation quant doivent isoler les droits et préenregistrer R3 avant de chercher un feu vert. Pas de dépense ni calendrier de mise en service recommandé sur les preuves actuelles. [Rapport complet](FINAL_AUDIT_REPORT.md) · [Plan](REMEDIATION_PLAN.md) · [Registre](FINDINGS_REGISTER.json).
