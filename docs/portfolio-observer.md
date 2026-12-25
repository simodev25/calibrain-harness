# Observer les robots MT5 sans modifier le compte

L'observateur traite des exports **OANDA TMS démo** (`62644067`, `OANDATMS-MT5`).
Il ne passe, n'annule ni ne bloque d'ordre et ne modifie aucun réglage MT5.
Le branchement direct est désactivé : [le SDK officiel peut lancer MT5 lors
d'une connexion](https://www.mql5.com/en/docs/python_metatrader5/mt5initialize_py).
Le lecteur Python est conçu pour recevoir une session déjà connectée d'un
collecteur distinct ; aucun collecteur permanent n'est installé. **2,00 %
dynamiques partagés entre les robots** est le scénario de référence ; 1,50 %
reste un comparatif. Ces chiffres sont des budgets théoriques aux stops,
pas des plafonds de perte imposés au compte.

## Lancer depuis ce dossier Git

```sh
python3 -B scripts/portfolio-observer.py --fixture configs/portfolio-observer.fixture.json
```

La [fixture](../configs/portfolio-observer.fixture.json) est un exemple peuplé
et fictif, sans connexion ni calendrier. Pour un export d'un collecteur de
confiance, utiliser `--snapshot chemin.json`. Le JSON suit le même format
(`Snapshot` sérialisé par `dataclasses.asdict`, dates UTC en millisecondes),
avec en plus `"account": {"login": 62644067,
"server": "OANDATMS-MT5", "mode": "demo"}`. Le programme contrôle cette
identité déclarée et refuse un export daté du futur ou de plus de deux minutes ;
il ne garantit pas la provenance d'un fichier fourni par un tiers. Une fois
un instantané accepté, le suivi refuse les versions plus anciennes et
suspend l'analyse si l'horloge locale recule, même sans calendrier.

**Couverture historique :** fournir `history_coverage` avec `from_utc_ms`,
`through_utc_ms` (inclus) et `complete` (booléen) seulement si le collecteur
connaît la couverture. Déclarer `complete: true` uniquement si l'historique
des deals et des ordres n'est pas tronqué sur cet intervalle. Pour noter un
robot, le rapport exige une couverture complète depuis `since` jusqu'à la
révision hebdomadaire. Un export récent mais non attesté reste utilisable
pour l'observation, **sans score ni ajustement dynamique**. Le lecteur SDK
passif ne déclare pas de couverture à partir d'une simple réponse positive.

Les deals d'achat/de vente comportent notamment `ticket`, `position_id`,
`order`, `time_msc`, `entry`, `type`, `magic`, `symbol`, `volume`, `price`,
et les champs `profit`, `commission`, `swap`, `fee` connus. Les ordres
historiques fournissent le `sl` d'origine quand il est connu. Les positions
ouvertes requièrent un `identifier`, un sens `type` et un `volume` que le
rapport rapproche du volume restant ; les ordres en attente indiquent leur
`volume_current`. Une donnée monétaire manquante n'est pas remplacée par zéro.

Ajouter `--output "$HOME/portfolio-observer.jsonl"` pour un journal et
`--follow --interval 60` pour relire un export régulièrement rafraîchi.
`Ctrl+C` arrête le suivi, aucun service n'est installé. `--no-calendar`
évite tout appel calendrier. Une source absente ou invalide renvoie
`status=unavailable` et, en mode ponctuel, le code 2.

## Ajouter un robot

Copier `configs/portfolio-observer.demo.json` et passer la copie avec
`--config`. Ajouter l'entrée suivante au tableau `robots` en remplaçant
les valeurs par celles de l'EA :

```json
{"name": "MonRobot", "magic": 123456, "symbols": ["EURUSD.pro"], "currencies": ["EUR", "USD"]}
```

Utiliser le symbole broker exact et un couple `(magic, symbole)` unique.
Un robot peut déclarer plusieurs symboles et n'a pas besoin d'être dans
ce dépôt. Ajuster `since` si nécessaire, sans inclure les transactions
d'un ancien robot qui utilisait le même identifiant. Ajouter, si disponible,
le symbole FX broker exact à `conversion_symbols` pour une valorisation
historique entre devise de résultat et devise du compte. Aucun symbole
n'est ajouté automatiquement à la liste de cotations de MT5.

## Lire le rapport

- `recommendations` : résultats par robot et tailles **théoriques en risque
  au stop**, en pourcentage de l'équité et en devise du compte. Elles ne
  représentent pas des lots ni des ordres et ne sont pas des autorisations
  d'entrée. Score en R sur les 20 dernières clôtures connues avant le lundi
  à 00:00 heure serveur. Sans données suffisantes, part neutre et aucun
  signal de hausse, réduction ou pause. Une pause suggérée reste indicative.
- `positions_observed` et `pending_observed` : états observés auprès de MT5,
  distincts des recommandations. Les stops d'ordres en attente sont estimés
  jusqu'au niveau demandé et n'impliquent pas une exécution à ce prix. Pour
  les positions ouvertes, l'estimation utilise le plus grand écart entre le
  stop, le prix d'entrée et la cotation exécutable. Une position sans stop
  ou un ordre stop-limit non valorisé reste **inconnu** ; le total connu
  n'est pas présenté comme complet. Métriques hors registre : décompte seul.
- Les sorties sont rapprochées par identifiant de position, même lorsque
  le deal de sortie ne porte pas le magic. La V1 ne score pas les positions
  avec entrées multiples, retournement ou origine ambiguë ; plusieurs
  sorties partielles d'une entrée unique comptent ensemble après clôture.
  Une sortie sans entrée identifiable empêche de donner un score aux robots
  candidats sur ce symbole si elle se trouve dans leur fenêtre d'évaluation.
  Le R historique requiert le stop de l'ordre lié, un contrat linéaire et,
  si nécessaire, une cotation de conversion au plus 60 s avant le fill.
  Il s'agit d'une estimation utilisant les spécifications MT5 disponibles,
  pas d'une reconstitution de frais non rattachés à une position.
- `calendar` : annonces majeures pertinentes de la source publique Forex
  Factory/Fair Economy, alertes ±15 min, séparation des positions ouvertes
  et entrées. L'état du flux indique s'il a répondu ; calendrier périmé,
  non couvert ou invalide n'est jamais présenté comme une absence de risque.
- Les signaux privés des EA, notamment des `.ex5`, ne sont pas accessibles.
  Le rapport ne sait pas quels trades seraient pris si un robot était mis
  en pause, et ne valide ni rentabilité future ni règles FTMO.
