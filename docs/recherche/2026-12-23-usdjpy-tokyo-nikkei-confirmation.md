# USD/JPY à Tokyo : la confirmation Nikkei n'est pas retenue

**Décision : ne pas ajouter de robot.** À 09:30 JST, le filtre `JP225.pro`
réduit le nombre de prises et améliore le net agrégé par rapport au témoin,
mais pas dans les deux blocs et pas suffisamment pour résister aux frais.

| Bloc | Jours appariés | USD/JPY seul, pips nets | Confirmé Nikkei, pips nets | Écart |
|---|---:|---:|---:|---:|
| 2023–2024 | 456 | +142,9 | +101,5 | −41,4 |
| 2025–octobre 2026 | 431 | −203,9 | −16,7 | +187,2 |
| Ensemble | 887 | −61,0 | +84,8 | +145,8 |

| Modèle | Trades | PF en pips | Net avec +1,7 pip de friction |
|---|---:|---:|---:|
| USD/JPY seul | 883 | 0,98 | −1 562,1 pips |
| Confirmation Nikkei | 534 | 1,05 | −823,0 pips |

- Les rendements du JP225 et d'USD/JPY ont une corrélation **+0,31** sur la
  même fenêtre 09:15–09:30 ; celle du JP225 avec les quinze minutes
  **suivantes** d'USD/JPY vaut **+0,003**. Le co-mouvement observé ici ne
  fournit pas une avance exploitable au modèle testé.
- L'écart filtré − témoin vaut **+0,16 pip par jour** en comptant zéro les
  jours évités ; l'intervalle à 95 % par bootstrap hebdomadaire est
  **−0,17 à +0,50 pip par jour** (200 semaines, 10 000 réplications). Les
  349 opérations évitées représentent un manque à gagner en 2023–2024 et
  une réduction des pertes en 2025–octobre 2026. Pas d'optimisation après
  résultat.

Rejeu Python sur bid/ask OANDA pour USD/JPY et bougies M1 clôturées du CFD
`JP225.pro` (Japan 225 Futures, devise de règlement USD, non tradé ici).
Sur 935 dates candidates, 12 fenêtres Nikkei étaient incomplètes ; 19
fenêtres USD/JPY n'avaient pas la cotation nécessaire au calcul du signal
et 17 n'avaient pas les cotations d'entrée/sortie. Les deux méthodes partagent
les **887** jours restants. Cinq tests synthétiques et un calcul alternatif
ont rapproché la chronologie, les 935 motifs de couverture et les deux
sommes en pips. Aucun stop ni rendement d'équité n'est simulé.

[Protocole avant résultats](../superpowers/specs/2026-12-23-usdjpy-tokyo-nikkei-confirmation-design.md).
Fenêtres déjà utilisées pour d'autres recherches, pas de validation sur
de nouvelles dates. Aucun signal d'annonce, aucun EA, aucun ordre, aucun
changement du démo ou des trois Forward. Preuves locales :
`usdjpy-tokyo-nikkei-qoCAnjbW/result-c7klra8l` (barres, métriques,
couverture, paires et empreintes des quotes USD/JPY source).
