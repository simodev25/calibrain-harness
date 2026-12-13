# Comparaison prospective A–F

`python -m ctb.cross_asset.ablation --file <cohorte.json>` lit une cohorte locale. Le programme ne lance aucun appel de modèle, n'enregistre aucun ordre, ne modifie aucun poids et ne convertit pas une prévision ponctuelle en probabilité.

## Données d'entrée

| Section | Champs | Contrat |
|---|---|---|
| `protocol` | `schema: 1`, `frozen_at`, `neutral_band`, `baseline`, `arms`, `schedule` | Définir les six bras, la bande neutre du rendement log et une baseline DOWN/FLAT/UP avant le premier événement. `arms` associe A–F à des identifiants de modèle/version ; A et B basculent uniquement le contexte du même modèle, idem C et D. |
| `protocol.schedule[]` | `id`, `symbol`, `decision`, `entry`, `exit` | Chronologie `frozen_at < decision < entry < exit`, secondes UTC ; le calendrier est identique pour tous les bras. |
| `outcomes[]` | `id`, `available`, `log_return` | Rendement log de la clôture à `entry` à la clôture à `exit`. Le label ne devient utilisable qu'à `available ≥ exit`. |
| `predictions[]` | `event`, `arm`, `model`, `information_at`, `published`, `calibration_end`, `probs` | Probabilités DOWN/FLAT/UP. `information_at ≤ decision ≤ published < entry`. La calibration doit s'arrêter au plus tard à `frozen_at`. Une abstention se traduit par l'absence de prévision, jamais par un vecteur inventé. |

A : Kairos sans XASSET. B : Kairos avec XASSET. C : Jev sans XASSET. D : Jev avec XASSET. E : XASSET seul. F : ensemble dont les paramètres sont gelés avant la cohorte.

Le rapport donne la couverture sur tous les événements maturés, puis les métriques uniquement sur l'intersection des six bras. Il indique l'empreinte du protocole et les intervalles appariés par blocs de jours (à partir de 20 blocs). `EVALUATED_SUPPLIED_COHORT` signifie que les fichiers fournis ont été scorés ; **cela ne prouve pas l'authenticité des exports, ni que le protocole a vraiment été gelé en avance**. Il faut conserver séparément les artefacts versionnés, la preuve de publication et le journal source. Aucun verdict d'activation n'est fait par ce programme.

Pour auditer un protocole scellé ailleurs : ajouter `--expected-protocol-sha256 <empreinte-enregistrée-avant-test>`. Le rapport distingue l'empreinte du protocole des documents de prédiction et d'outcome ; la correspondance ne signe ni les prévisions ni leurs horodatages.

Pour tester des relevés signés : ajouter `--attestation-keys <json>`, un mapping de **sept clés publiques OpenSSH Ed25519 distinctes** (A–F et OUTCOME). `predictions` et `outcomes` deviennent des listes d'enveloppes `attest_item()` ; chaque enveloppe signe le digest du protocole, le rôle, l'horodatage déclaré et le relevé complet. Une signature manquante ou modifiée, un bras absent et un horodatage incohérent sont refusés. Des prévisions individuelles peuvent manquer : leur couverture n'est pas artificiellement complétée. Une signature authentifie un relevé et **n'atteste pas à elle seule** l'heure via une autorité indépendante ; un canal d'horodatage append-only reste nécessaire pour le GO de marché. Aucun Kairos distinct ni ensemble A–F de marché n'est présumé disponible.
