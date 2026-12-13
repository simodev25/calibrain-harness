# Inverser les signaux Jev effectivement entrés ?

**Ne pas généraliser l’inversion.** En partant après la décision calculée, l’inverse rapporte **+0,00285 R cumulés sur 112 paires** après spread, soit **+0,000025 R/opportunité**, puis **−16,96 R** sous stress fort. Sur les **46 entrées réelles** des 3 et 4 décembre 2026, l’avantage relatif de l’inverse reste +0,308 R, mais son gain absolu sous stress n’est que **+0,013 R par entrée**, contre **0 R sans position**. Il perd le 3 décembre et quand on interdit les chevauchements par instrument. Le critère [figé avant le rejeu](PROTOCOL.md) échoue.

**Correction v2.** L’horodatage `decisions.ts` utilisé en v1 pour les refus précède les appels au modèle. La référence ci-dessous utilise, pour chaque refus, le premier tick après le calcul du signal, et conserve l’heure du premier deal pour les entrées. La [preuve et l’impact v1 → v2](#annexe--sensibilité-causale-et-preuve-dordre) sont en annexe ; le [protocole v1](PROTOCOL.md), le [rapport initial](archive_v1/RESULTS.md.txt) et les sorties v1 demeurent consultables.

## Les 46 entrées : un avantage relatif, peu de marge après coûts

Une opportunité = un déclenchement historique ; **1 R** = la distance au stop initial du rejeu. Chaque ligne du tableau utilise les 46 mêmes opportunités, même lorsque la politique s’abstient. « Base » comprend le spread bid/ask observé et les gaps au stop. Stress modéré : +1 pb de commission aller-retour et +0,5 pb de glissement par jambe ; fort : +2 pb et +1 pb par jambe. Ce sont des sensibilités, pas le barème du compte.

| Politique | Entrées / 46 | Base R/opp. | Modéré R/opp. | Fort R/opp. | Somme R, base → fort | Gagnants ; PF, base → fort |
|---|---:|---:|---:|---:|---:|---|
| Sens original | 46 | −0,172 | −0,233 | −0,295 | −7,89 → −13,56 | 37,0 % ; 0,61 → 30,4 % ; 0,43 |
| Sens inversé | 46 | +0,136 | +0,075 | +0,013 | +6,26 → +0,60 | 58,7 % ; 1,53 → 50,0 % ; 1,04 |
| Original si son EV > 0 | 2 | +0,028 | +0,025 | +0,023 | +1,27 → +1,07 | 50,0 % ; 6,58 → 50,0 % ; 4,64 |
| Inverse si sa propre EV > 0 | 0 | 0 | 0 | 0 | 0 → 0 | — |
| Aucune position | 0 | 0 | 0 | 0 | 0 → 0 | — |

PF = somme des gains / valeur absolue des pertes ; taux gagnant et PF calculés **sur entrées**. En base, la médiane est −0,198 R en original, +0,089 R en inverse ; l’inverse fait mieux sur **28/46** paires. Sous stress fort, sa médiane n’est plus que **+0,003 R**. Les coûts supplémentaires touchant les deux sens, la différence reste +0,308 R : battre une stratégie perdante ne suffit pas à battre l’abstention.

**Contrôle sur les deals MT5.** Les 46 exécutions démo ont effectivement rapporté **−168,53 € nets**, 15 gagnantes, PF 0,62 ; commission, frais explicites et swap sont tous nuls sur ces tickets. Refuser les 44 trades d’EV originale négative aurait évité **−186,35 €** et laissé les deux positifs à **+17,82 €**, à tailles et autres décisions *figées*. Rien ne dit que le portefeuille se serait reformé à l’identique. Les 46 avaient une décision stricte `flat` et ont été exécutés en exploration. Le filtre EV > 0 ne reproduit donc pas toute la politique stricte. L’inverse ne reçoit aucun P&L fictif en euros : ni sa taille exécutée, ni son change de règlement, ni son glissement réel ne sont observés.

## Qui porte le résultat ?

| Sous-ensemble des entrées réelles | Paires / candidates | Original, base | Inverse, base | Original, fort | Inverse, fort |
|---|---:|---:|---:|---:|---:|
| 3 décembre UTC | 31/31 | −0,190 | +0,104 | −0,304 | **−0,010** |
| 4 décembre UTC | 15/15 | −0,134 | +0,203 | −0,275 | +0,061 |
| Devises | 15/15 | +0,130 | −0,188 | −0,097 | **−0,414** |
| Indices | 21/21 | −0,333 | +0,255 | −0,422 | +0,166 |
| Matières premières | 10/10 | −0,285 | +0,373 | −0,324 | +0,334 |
| EV originale négative | 44/44 | −0,208 | +0,161 | −0,333 | +0,036 |
| EV originale positive | 2/2 | +0,634 | −0,403 | +0,537 | −0,499 |
| Une fenêtre à la fois par instrument | 39/39 | −0,173 | +0,110 | −0,307 | **−0,024** |
| Une fenêtre à la fois tous instruments | 4/4 | −0,351 | +0,029 | −0,444 | **−0,064** |

Unités : moyenne R/opportunité. Sous stress fort, indices et matières premières apportent respectivement +3,48 R et +3,34 R à l’inverse ; les devises retirent −6,22 R. Aucun signal d’EV originale exactement nulle. Les deux EV positives datent du même jour. Les résultats par famille décrivent la composition, pas des règles par actif validées.

Pour les lignes de capacité, on garde le premier déclenchement admissible, puis on réserve **tout son horizon + 30 s**, même si son trade sort tôt ou sa paire manque. Le retrait d’un des deux jours laisse une moyenne inverse sous stress de −0,010 ou +0,061 R. Avec seulement deux grappes temporelles, des marchés corrélés et des décisions simultanées, un IC supposant 46 essais indépendants, un Sharpe annualisé ou une probabilité de ruine seraient trompeurs.

## Les 74 refus changent le diagnostic

Sur les 120 signaux directionnels archivés : 46 entrées, 37 refus pour maximum de positions, 18 pour plafond dans le même sens, 18 en observation seule et un pour risque devenu inconnu pendant le dimensionnement. Les refus sont rejoués au premier tick à partir du plafond en millisecondes de l’événement `model_decision`, après les deux réponses. Ils n’ont ni ticket ni délai de remplissage courtier observé. Les accepter tous aurait ignoré les contraintes de portefeuille.

| Cohorte | Paires / candidates | Original base / modéré / fort | Inverse base / modéré / fort | Original si EV > 0 : entrées ; R/opp. fort |
|---|---:|---|---|---:|
| Entrées réelles | 46/46 | −0,172 / −0,233 / −0,295 | +0,136 / +0,075 / +0,013 | 2 ; +0,023 |
| Refus, exécution hypothétique | 66/74 | **+0,015 / −0,071 / −0,156** | **−0,095 / −0,180 / −0,266** | 4 ; +0,013 |
| Tous les signaux appariables | 112/120 | −0,062 / −0,137 / −0,213 | **+0,000025 / −0,076 / −0,151** | 6 ; +0,017 |

L’inverse perd même avec le seul spread sur les refus ; l’original y devient légèrement positif en base, puis négatif dès le stress modéré. Sur les 112 paires, le PF de l’inverse en base vaut **1,00007**, sa médiane **−0,018 R** ; le solde est pratiquement nul. Les huit paires manquantes sont inconnues : une perte moyenne de seulement 0,00036 R sur ces huit effacerait ce solde. En stress fort, l’inverse perd sur l’union chacun des deux jours (−0,055 puis −0,332 R/opportunité).

L’EV originale est positive sur **7** signaux seulement, dont **6** appariables (tous le 3 décembre) : par trade pris, +0,432 R en base et +0,325 R sous stress fort ; sur les **112** opportunités mesurables, +0,023 et +0,017 R respectivement. Une des sept issues reste inconnue. Sur les 106 paires à EV originale négative, l’original fait −0,090 R en base, −0,244 R sous stress fort ; l’inverse +0,022 puis −0,132 R. L’EV du côté inverse n’est positive sur **aucun des 120** : ce filtre prescrit réellement l’abstention. Le petit échantillon d’EV positives ne valide pas un avantage prédictif.

### Capacité recalculée après tri par déclenchement causal

| Population ; réservation | Paires / candidates retenues | Original base / fort | Inverse base / fort |
|---|---:|---:|---:|
| Entrées ; 1 par symbole | 39/39 | −0,173 / −0,307 | +0,110 / −0,024 |
| Entrées ; 1 globale | 4/4 | −0,351 / −0,444 | +0,029 / −0,064 |
| Refus ; 1 par symbole | 32/37 | −0,094 / −0,253 | +0,009 / **−0,150** |
| Refus ; 1 globale | 6/7 | +0,601 / +0,396 | −0,406 / **−0,612** |
| Union ; 1 par symbole | 58/63 | −0,114 / −0,252 | +0,060 / **−0,078** |
| Union ; 1 globale | 6/7 | +0,272 / +0,065 | −0,317 / **−0,524** |

Même horizon réservé qu’en v1 et mêmes identifiants retenus dans ces six scénarios après reclassement. Les résultats changent car les fills des refus changent. Ces sensibilités ne modélisent ni équité disponible, ni quotas de sens, ni marge libérée par les sorties.

## Microstructure, couverture et portée

- **Source primaire effective** : `Mt5Bridge.quote_history` (`COPY_TICKS_INFO`), compte OANDA TMS démo EUR vérifié et rattaché aux décisions, horloge `Europe/Warsaw` convertie en UTC. 3 255 903 ticks bid/ask archivés, 1 894 blocs certifiés sur 1 955 ; 23 instruments. Les signaux sont M5/M15, mais les barrières sont vérifiées **à chaque tick**. Pas de BTC parmi les 120 ; aucun panel FX substitué, aucun nouvel appel au modèle.
- **Déclenchement commun** : premier tick dans les 30 s après le premier deal réel (ou la décision pour les refus). Sur les 46, latence médiane 0,220 s, maximum 12,840 s ; écart absolu médian du prix d’entrée original rejoué au deal 0,456 pb, maximum 1,512 pb. L’écart signé médian est −0,360 pb (rejeu légèrement plus favorable). Une cotation n’est pas une garantie de remplissage. Avec les sorties standardisées et à risque unitaire, le signe du P&L original concorde avec le compte sur 44/46, tout comme la catégorie de sortie sur 44/46.
- **Sorties identiques dans leur définition, distinctes dans leur réalisation** : même distance commune au stop et à la cible issue du plan archivé, arrondie au tick ; horizon individuel d’origine. Long entré à l’ask, liquidé au bid ; short entré au bid, liquidé à l’ask. Le stop paie le premier prix coté au-delà du seuil ; la cible est plafonnée à sa limite. Sur les 46, original : **16 stops / 5 cibles / 25 échéances** ; inverse : **8 / 4 / 34**. Dépassement moyen du stop : 0,029 R en original, 0,018 R en inverse ; maximum original 0,397 R. La demi-fourchette d’entrée plus celle de sortie coûte en moyenne **0,040 R** en original et **0,054 R** en inverse sur leurs parcours respectifs. Elle est déjà incluse. Les stress ajoutent des débits sans déplacer les tickets ; financement hypothétique, profondeur du carnet et impact de taille restent inconnus.
- **Huit paires non mesurables**, toutes parmi les refus, à cause de blocs non certifiés : `10029` (EURGBP, original connu), `10034` (EURCAD, inverse connu), `13742` et `13967` (EURUSD), `13781` et `14230` (US500), `13955` (US2000), `14038` (GOLD). Les six dernières manquent dans les deux sens. L’inclusion dépend du parcours et de la liquidité ; l’extension est donc un résultat sur cas complets. Aucun gain ou zéro n’a été imputé à ces manques. Les 0 d’une **politique d’abstention** sont une absence d’exposition, pas une valorisation des cours manquants.

**Conséquence pratique :** sur ce lot, refuser les entrées à EV négative aurait évité la perte démo observée. Tout inverser aurait surtout bénéficié des indices sélectionnés ces jours-là ; cette amélioration relative ne survit pas aux deux contrôles prévus (coûts par jour et capacité). Garder l’abstention comme référence ; tester toute éventuelle règle sur des dates nouvelles avant d’en déduire une politique.

## Annexe : sensibilité causale et preuve d’ordre

L’[amendement v2](AMENDEMENT_V2.md) a été écrit après la revue de la v1 et avant le calcul du P&L corrigé. Dans `ctb/engine.py`, `_ask` horodate la ligne avant `model_request` et `await kairos.ask` (lignes 755–773). `decide` attend aussi le miroir, calcule la décision, émet `model_decision`, puis demande l’ouverture (661–708). `ctb/db.py:285–288` horodate l’événement au moment où il est journalisé. Un `signal_not_traded` intervient encore après : il n’est pas utilisé comme heure d’entrée.

**Association vérifiable.** En une transaction SQLite `mode=ro`, 120/120 lignes primaires concordent avec leurs symboles, sens, TF, modèle et compte. Pour chacun : un seul `model_decision` dans la fenêtre du symbole ; son message complet (sens, motif, EV long et short) concorde exactement. La requête et la réponse de chaque rôle sont identifiées une fois, la ligne miroir est liée à la primaire par `probe_of`, et aucun id d’événement n’est réutilisé. Ordre vérifié sur les ids et timestamps : demande < réponse de chaque rôle < `model_decision`, puis refus confirmé ou deal réel. Les 46 deals sont tous postérieurs, d’au moins 109 ms au plafond de l’événement. Les [ids et horodatages sources](evidence/decision_events.json) sont épinglés (SHA-256 `5b85acfaadf5c03ac47bc07bd898e37bdaf6146b4d46d759e04bf5282704c6d4`).

**Preuve sur les fills.** Plafond exact de `1000 × ts` depuis la fraction binaire SQLite, sans arrondir d’abord le produit en flottant. Pour les 120 signaux et les deux sens : `fill_ms ≥ trigger_ms ≥ ceil_ms(model_decision) ≥ ceil_ms(dernière réponse)`. Sur les refus, écart du premier tick au plafond de l’événement : 0 à 3 493 ms, médiane 89,5 ms. Par exemple, pour `9480`, dernière réponse `1796290202.731379` s, décision `1796290202.732335` s ; le fill v1 à `1796290202272` ms précède la réponse. Le nouveau seuil est `1796290202733` ms et le fill `1796290203299` ms. Les 120 entrées de cotation sont observées ; seuls les parcours de sortie des huit paires manquent en tout ou partie.

| Contrôle v1 → v2 | 46 réelles | 74 refus | Dont 66 refus notés |
|---|---:|---:|---:|
| Déclenchements déplacés | 0 | 74 | 66 |
| Anciens fills antérieurs à la dernière réponse (et à la décision) | 0 | **58** | **52** |
| Fills dont le tick d’entrée change | 0 | 58 | 52 |
| Paires gagnées ou perdues en couverture | 0 | 0 | 0 |

Les seuils des refus avancent dans le temps de 198 à 4 621 ms (médiane 453 ms). Sur les 66 paires de refus, le rendement de base change d’au moins un bras sur **43** (33 originaux, 36 inverses ; tolérance numérique 10⁻⁹ R). Trois catégories de sortie changent ; l’écart absolu maximal sur un bras atteint 1,404 R. Les huit ids censurés restent les mêmes. Les deux bras refont le parcours et leurs échéances depuis le nouveau tick ; il ne s’agit pas d’une simple translation de prix.

| Indicateur (R moyen, sauf mention) | V1 à titre de trace | V2 causale, référence |
|---|---:|---:|
| Refus, original / inverse après spread | −0,009 / −0,081 | +0,015 / −0,095 |
| Union, inverse après spread **cumulé** | +0,951 | +0,00285 |
| Union, inverse sous stress fort **cumulé** | −16,01 | −16,96 |
| Union, inverse sous stress fort ; 1 par symbole | −0,052 | −0,078 |
| Union, inverse sous stress fort ; 1 globale | −0,520 | −0,524 |

Il s’agit d’un parcours **forward à partir d’informations alors disponibles**, effectué rétrospectivement sur les mêmes deux jours. Le temps `model_decision` est celui du journal de l’application ; l’ordre par rapport aux ticks repose sur la conversion UTC du serveur épinglé et la synchronisation des horloges. Le délai entre une hypothétique soumission et son exécution, la disponibilité de liquidité et l’acceptation de l’ordre refusé ne sont pas observés. Un premier tick postérieur ne démontre donc pas qu’un ordre aurait été rempli à ce prix.

## Reproduire et vérifier sans écraser

Depuis la racine du dépôt, **une commande**, sans connexion au broker, sans modèle et sans écriture de résultats :

```sh
.venv/bin/python -B research/global_audit/counterfactual/verify.py --with-db
```

Le vérificateur contrôle **d’abord** les [empreintes v2](SHA256SUMS) et les 14 empreintes originales, puis refait la jointure SQLite en lecture seule, exécute les tests et compare **en mémoire, octet par octet**, les quatre sorties v1 et les six sorties v2 aux fichiers gelés. Sans `--with-db`, il utilise la preuve d’événements épinglée et les archives locales. La collecte et la relecture exigent le compte `mt5:cbd305f6fad56c182f45`, démo EUR, le serveur exact `OANDATMS-MT5` et `Europe/Warsaw`. Aucune recapture nécessaire pour la correction.

Pour **générer** une copie des résultats (facultatif), `P=research/global_audit/counterfactual` puis `.venv/bin/python -B "$P/replay.py" --version v2 --new-dir "$P/copie-v2"` : le répertoire cible ne doit **pas exister**, même vide. Sans `--new-dir`, `replay.py` compare et n’écrit rien. Pour une nouvelle capture de ticks indépendante : `PYTHONPATH=. .venv/bin/python -B "$P/collect.py" --new-dir "$P/nouvelle-capture"` sur le terminal démo configuré. Une telle capture aura un autre horodatage et n’est pas la source gelée.

**Données et traces.** [Ticks bruts](quotes.jsonl.gz), [capture et identité](capture.json), [entrées v1](opportunities.json) ; **v2** : [240 bras](v2/legs.csv), [120 paires](v2/coverage.csv), [comparaison fill/rendement par id](v2/impact.csv), [sélections de capacité](v2/capacity.csv), [deals](v2/deal_reference.csv) et [agrégats complets](v2/summary.json). La v1 reste dans les CSV/JSON à la racine ; son rapport et ses scripts historiques sont archivés en texte, sans remplacer le protocole. Les commandes ci-dessus remplacent les anciennes consignes de vérification.
