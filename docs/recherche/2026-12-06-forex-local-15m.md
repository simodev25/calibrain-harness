# Modèle local EUR/USD à +15 minutes

**Le modèle améliore le score des probabilités, mais ne montre pas d'avantage directionnel exploitable.** Sur le lot réservé, les arbres boostés entraînés uniquement sur EUR/USD battent les deux témoins au Brier multiclasses et franchissent le seuil prédéfini. En revanche, ils ne déclenchent aucune entrée avec la règle fixée. Le modèle reste un artefact de recherche, non une stratégie.

## Données et entraînement

| Partition UTC 2026 | Cas exploitables | Achat / vente / aucun après coûts |
|---|---:|---:|
| 20 avril–6 septembre, entraînement | 3 112 / 3 600 | 349 / 355 / 2 408 |
| 7 septembre–11 octobre, validation | 788 / 900 | 100 / 117 / 571 |
| 12 octobre–6 décembre, test | 1 300 / 1 440 | 192 / 209 / 899 |

Prévoir seulement à **+15 minutes** après une clôture M15, à partir des clôtures Last et du spread déjà disponible. Les balances hypothétiques d'un achat et d'une vente sont mesurées sur le Bid/Ask OANDA TMS démo, avec glissement adverse de 2 bp par exécution, sans stop ni objectif intermédiaire. La classe `aucun` signifie que les deux sens sont non positifs après ces coûts, non que la cotation a manqué. Sur le test, 111 fenêtres manquaient d'un fill dans le délai et 29 d'une donnée d'entrée causale. Ce sont des exclusions, sans imputation. La disponibilité atteinte ne prouve pas de couverture aux heures non étudiées.

Les ticks sont des **mises à jour de Bid/Ask** (`COPY_TICKS_INFO`), pas toutes les publications de Last ; un fill simulé est donc la première mise à jour Bid/Ask admissible, pas une garantie d'exécution. Les prix cotés sont au point courtier ; les prix après glissement restent fractionnaires. Les fenêtres adjacentes partagent la cotation frontière et ne sont pas indépendantes, d'où le rééchantillonnage par semaine. L'horodatage `matures` désigne l'échéance prévue ; le label n'est disponible qu'à `exit_at`, utilisé pour contrôler la séparation des périodes.

Les arbres ont été choisis par le Brier de **validation uniquement** (0,41769, contre 0,42295 pour la régression logistique). Les deux modèles, les témoins et le choix ont été scellés avant l'import de la partition d'évaluation. Les dates étaient réservées à cette cible ; des archives des mêmes mois avaient servi à d'autres études.

La chronologie du gel est enregistrée par les exécutions locales. Pour un nouvel essai, intégrer aussi l'empreinte du verrou à l'archive de test et les empreintes du code de préparation/notation au verrou avant de scorer ; les artefacts de ce premier essai ne contiennent pas ces attestations supplémentaires.

## Test apparié de huit semaines

| Prévision | Brier multiclasses ↓ | Exactitude de la classe la plus probable |
|---|---:|---:|
| Modèle local EUR/USD, arbres | **0,47608** | 69,08 % |
| Fréquences globales | 0,48422 | 69,15 % |
| Fréquences par heure UTC | 0,48491 | 69,15 % |

- Gain par rapport à la fréquence globale : **+0,00814**, intervalle descriptif hebdomadaire à 95 % **[+0,00016 ; +0,01575]**, 6 semaines sur 8.
- Gain par rapport à la fréquence horaire : **+0,00883 [+0,00199 ; +0,01519]**, 5 semaines sur 8. Les deux gains dépassent +0,002 et les deux bornes sont positives, mais la borne face au témoin global est proche de zéro. Le résultat porte sur les probabilités, non sur le classement dur ou le net.
- **Diagnostic a posteriori, pas critère de choix** : l'AUC de `achat ou vente` contre `aucun` atteint **0,573**, contre **0,535** pour le témoin horaire (fréquence globale 0,500). Sur les 401 cas où un côté couvre les coûts, l'AUC de `P(achat)/(P(achat)+P(vente))` est **0,502** : aucune indication de classement directionnel robuste. Ne pas réentraîner ni ajuster un seuil sur ce lot.
- **Zéro trade simulé** au seuil fixé : aucune probabilité achat ou vente n'atteint 50 % (maximum 42,25 %). L'exactitude très proche de la majorité s'explique par 899 cas `aucun`. Pas de mesure de rentabilité, même sous stress ; une somme vide n'est pas une performance de 0 bp.

**Verdict :** conserver le modèle de recherche ; ne pas le brancher sur Auto-trade ni répliquer aveuglément sur d'autres symboles. La valeur observée est surtout une indication de mouvement suffisant après coûts, pas un choix de côté. Un autre projet pourra évaluer cette distinction séparément, sans retoucher ce test.

Audit à partir des quotes archivées : 3 112 labels d'entraînement, 788 de validation, 1 300 labels et scores de test ; sept entrées, coûts, références, intervalles et critères de décision reproduits. Le modèle relu reproduit les scores sur validation et toutes les probabilités du test. **781 tests Python réussis**. Aucun appel Jev ni ordre ; même compte OANDA TMS démo, Jev 1.14 et Auto-trade inchangés.

[Protocole](../superpowers/specs/2026-12-06-forex-local-15m-design.md) · [Verrou EUR/USD +15 min](../../data/analyses/2026-12-06-forex-local-15m/frozen.json) · [Modèles locaux](../../data/analyses/2026-12-06-forex-local-15m/candidates.joblib) · [Scores](../../data/analyses/2026-12-06-forex-local-15m/scores.json) · [Audit](../../data/analyses/2026-12-06-forex-local-15m/audit_15m.py).
