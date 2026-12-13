# Deux questions tranchées par les archives : désaccord et risque d’annonce

**6 décembre 2026 · Recherche seulement.** Les décisions et entrées sont antérieures aux deux analyses. Le test de désaccord a un seuil appris sur le passé ; la sortie d'annonce est un cas rétrospectif motivé par un stop déjà connu. Les sélectionner dans la même semaine ne crée pas deux réplications indépendantes.

## 1. Quand le modèle est cohérent avec lui-même, bat-il enfin la fréquence ? Non sur ce lot.

[Protocole](MIRROR_PROTOCOL.md) · [calcul autonome Python](mirror_pilot.py). Les **5 484 dossiers**, miroir inclus, ont été rejoints aux étiquettes et aux fréquences archivées. Le même modèle a lu le marché puis son reflet : la distance compare des distributions trois classes remises dans **le même sens**, et non deux votes bruts. Le Brier miroir a été reconstruit et vérifié contre le CSV pour chaque ligne notée. Une décision manuelle ne réserve pas de fenêtre ; une décision automatique à issue inconnue en réserve une.

239 candidats sans chevauchement par instrument ont fixé la médiane à **0,075** avant le 3 décembre UTC. Trois fenêtres traversant la frontière et trois dépassant la fin ont été purgées. Sur les 196 candidats des 3 et 4 décembre, **144** avaient un score complet (27 instruments). Plus le Brier est bas, mieux c'est.

| Population test | Notées / candidates | Fréquence | Jev symétrisé | Jev si accord, fréquence sinon |
|---|---:|---:|---:|---:|
| Tous | 144/196 | **0,56565** | 0,61696 | 0,59091 |
| Faible désaccord (≤0,075) | 93/123 | **0,54658** | 0,58570 | 0,58570 |
| Fort désaccord | 51/73 | **0,60042** | 0,67397 | 0,60042 |
| 3 décembre | 71/93 | **0,54557** | 0,58161 | 0,57046 |
| 4 décembre | 73/103 | **0,58518** | 0,65134 | 0,61080 |

Le désaccord fort signale des cas plus difficiles **même pour le témoin**. Le filtre améliore Jev seul de 0,02605, mais il **détériore la fréquence de 0,02526**, et sur chacun des deux jours. Les 14 égalités exactes à 3/40 sont comptées dans le groupe faible comme prévu ; la contre-vérification a éliminé un artefact d'arrondi flottant. Le critère préfixé (+0,005 contre la fréquence) échoue. Rejeter cette règle pour le lot ; ne pas chercher après coup un autre percentile. Ce résultat ne tranche ni le désaccord entre experts réellement distincts, ni la rentabilité d'une politique exécutée. Les deux jours ne permettent pas d'inférence temporelle solide ; 52 candidats sans score pourraient différer des 144 notés.

## 2. Fermer les positions avant une annonce déjà programmée : gains évités **et** abandonnés

[Protocole](EVENT_PROTOCOL.md) · [calcul et capture](event_pilot.py) · [cotations gelées avec empreintes](event_quotes.json). Le calendrier officiel [BLS, décembre 2026](https://www.bls.gov/schedule/2026/12_sched.htm) indique le 4 à **08:30 ET = 13:30 UTC** ; voir le [communiqué sous embargo](https://www.bls.gov/news.release/archives/empsit_12042026.htm) et la [publication canadienne du même jour](https://www150.statcan.gc.ca/n1/daily-quotidien/261204/dq261204a-eng.htm). Les données publiées a posteriori ne servent pas au signal : seuls les horaires `High` visibles dans le dossier **à l'entrée** sont utilisés. Le code [du calendrier](../../ctb/market/economic_calendar.py) fait un contrôle d'entrée ; il n'implique pas que l'horizon d'une position déjà ouverte évite l'annonce.

Sur les 46 fills démo de la semaine, **37** n'avaient pas d'annonce `High` répertoriée dans leur horizon. Les **9** autres étaient ouvertes à 13:25 UTC, cinq minutes avant la même publication groupée. Huit ont une cotation utilisable dans la fenêtre gelée après 250 ms de délai ; **WTI n'en a aucune** (intervalle encadré mais sans tick dans les 2 s admissibles). Les prix alternatifs sont des simulations au premier bid/ask, non des fills observés. Commission, frais et swap des 46 : 0 € explicite ; le spread est dans les prix. Le score hors ligne utilise les stops du CSV. Contrôle séparé à la lecture du compte : les SL/TP archivés concordent avec les 46 ordres d'entrée MT5 des 3 et 4 décembre ; leurs valeurs ne sont pas contenues dans la seule empreinte des P&L.

| Position | Différence de sortie en unités de risque-prix | Après 1 pb supplémentaire à la sortie |
|---|---:|---:|
| Brent | +0,064 | +0,054 |
| EUR/USD | +0,931 | +0,874 |
| CAD/JPY | **−1,048** | −1,115 |
| GB100 | +0,014 | −0,017 |
| WTI | inconnue | inconnue |
| DE30 | +0,528 | +0,505 |
| US2000 | **+1,325** | +1,301 |
| GBP/CAD | **−0,889** | −0,955 |
| FR40 | +0,820 | +0,788 |
| **Somme sur les 8 appariées** | **+1,745** | **+1,435** |

Sur les huit cas connus, la somme passe de **−0,691 à +1,054 Rprix**, avant stress additionnel ; le P&L courtier de ces mêmes huit positions était −36,83 €. Les Rprix sont normalisés par position, ne se convertissent pas en rendement du compte par une constante et ne doivent pas être additionnés aux euros. Une seule heure d'annonce, choisie après examen : **preuve d'une exposition commune, pas de l'efficacité générale de liquider**. La règle abandonne deux beaux objectifs et le neuvième contrefactuel est inconnu. Pour la tester prospectivement, comparer aussi à des sorties de même ancienneté hors annonce.

### Refaire les deux calculs sans terminal

Depuis la racine, avec les entrées d'origine sous `data/analyses/2026-12-05-jev-semaine/` :

```sh
python3 research/global_audit/mirror_pilot.py
python3 research/global_audit/event_pilot.py
```

Pour une **nouvelle** capture locale, la commande `--capture` de l'en-tête du script vérifie mode démo, identité du marché, horloge Europe/Warsaw et rapprochement au centime des 61 positions. Le fichier de destination doit être neuf. L'export fixe ne contient ni identifiant de compte ni clé API.
