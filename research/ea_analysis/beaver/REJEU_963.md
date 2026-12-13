# Branche 963 : rejeu des premières demandes, de l’entrée à la sortie

Depuis `calibrain-harness` :

```sh
.venv/bin/python -B -m research.ea_analysis.beaver.replay_963
```

Le rejeu calcule ses propres signaux et protections avec les règles déjà décrites : pivot H4 projeté, confirmation **8+6**, demande à l’ouverture M1 suivante sur la bande OHLC M1, SL à 15 $ du niveau projeté, cible virtuelle 13,60 $, gestion de la prochaine ouverture M1 et variante de verrou à 5,30 $. Aucune tentative ou exécution native n’est donnée au moteur. Chaque signal reçoit une exécution immédiate hypothétique, puis ses modifications et sa sortie (rejeu de gestion de durée maximale une heure). Le journal est lu ensuite pour comparer. Les variantes 8+5 et verrou relatif ne sont pas départagées par ces observations.

| Référence | Traces complètes exactes / observées | Modifications SL exactes | Traces surnuméraires |
|---|---:|---:|---:|
| Titan 23–30 octobre 2026 | **1/1** | 2/2 | 0 |
| Titan 3–30 novembre 2026 | **7/7** | 5/5 | 0 |

Une trace inclut seconde, sens, prix d’exécution, protections initiales, toutes les modifications du stop, puis seconde, prix et motif de sortie. Les 8 cas concordent **avec ou sans** le veto calendrier exploratoire sur ces deux passages : ils ne permettent donc pas de le valider. La sélection des règles est rétrospective ; le contrôle ne constitue pas une validation en réel.

## Ne pas effacer les réessais de la comparaison Combo

Sur les **21 demandes visibles compatibles** du 7 septembre au 4 décembre 2026 (archive tarifée et vrais magics des passages locaux, multiplicité conservée), le témoin avec veto trouve **17 demandes exactes sur 17 produites**. Les quatre demandes manquées sont les reprises du **9 octobre à 06:22:00, 06:24:00, 06:25:20 et 06:29:20**. La dernière est effectivement exécutée dans l’archive. Sans veto, le rejeu produit 20 demandes pour 17 accords ; les trois supplémentaires sont conservées dans le JSON. Le corpus archive identifie par signature les refus, dont le magic n’est pas écrit.

**Limite :** le rejeu ne simule ni refus ni réessai après abstention, admission ou clôture. Le résultat Titan ne valide donc pas le comportement du Combo quand la marge ou le volume bloque le premier signal. Voir les [contre-exemples A/B](REESSAIS_963_AB.md). Aucun changement de règle dans le rejeu 962 et aucun nouveau test MT5.
