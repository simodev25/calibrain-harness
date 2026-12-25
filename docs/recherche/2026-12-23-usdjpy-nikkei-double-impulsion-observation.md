# Double impulsion USD/JPY + Nikkei : premier relevé sur de nouvelles dates

**Neuf trades simulés, +0,5 pip au bid/ask, −14,8 pips sous stress.**
L'échantillon ne permet pas de trancher sur le seuil de PF 1,30. Aucune
règle ni aucun seuil n'a été changé au vu du résultat.

| Modèle | Trades | Net bid/ask | PF descriptif | Avec +1,7 pip/trade |
|---|---:|---:|---:|---:|
| USD/JPY seul | 36 | −11,7 pips | 0,82 | −72,9 pips |
| USD/JPY confirmé Nikkei | 24 | +11,9 pips | 1,44 | −28,9 pips |
| Double impulsion figée | 9 | +0,5 pip | 1,04 | −14,8 pips |

Période fixée du **01/11/2026 au 23/12/2026 inclus** : 36 séances bancaires
japonaises, toutes exploitables. Les 60 séances d'amorçage sont arrêtées
au 30 octobre ; chaque nouvelle séance n'entre dans la fenêtre glissante
qu'après sa décision. L'observation au bid/ask reste un rejeu historique
effectué après les faits, pas un forward horodaté avant la séance. Les
seuils des 36 séances, les 9 sélections et leurs sorties ont été contrôlés
par un second calcul sur les cotations exportées. Pas d'annonce, aucun EA,
ordre, service permanent ni changement des Forward ou des 2 % partagés.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-nikkei-double-impulsion-observation-design.md).
Le terminal Wine isolé a signalé un crash en fin de collecte, après
l'écriture des données ; les 1 295 032 cotations et les 540 barres ont
été relues et les 36 séances vérifiées. Le processus d'exécution n'a pas
changé. Preuves locales :
`usdjpy-nikkei-observation-coZeDUHm/result-mtmm7p1n` (`observations.csv`,
`metrics.json`, `quotes.npz`, `nikkei-m1.csv`, `replay.sha256`).
