# Sélecteur de prévisions dans le replay EURUSD M15

**Spec :** [banc de comparaison](../specs/2026-12-04-backtest-model-comparison-design.md). Lot limité au choix du modèle et à ses probabilités au curseur.

- [x] Tester le contrat de lecture au curseur : modèle source par défaut, Laya distinct, mauvais symbole/cadence ou décision indisponible refusés. Aucun fallback vers Jev ; aucun résultat futur dans la requête locale.
- [x] Isoler l’inférence Laya dans un environnement local dédié, figer le checkpoint et la version de l’adaptateur, conserver les prédictions par empreinte des entrées. Lecture gratuite du cache, préparation explicite ; afficher la troncature éventuelle.
- [x] Tester puis ajouter `Replay forecast model` au panneau d’un run EURUSD.pro M15 ; actualiser la prévision au curseur, distinguer disponibilité et échec, conserver le P&L et les décisions du run d’origine.
- [x] Vérifier les tests, le navigateur, le build et une vraie lecture Jev/Laya sur `10662e9f`. Ni lancement payant ni déploiement implicite.

Revue : la sérialisation brute risquait de laisser le glossaire occuper le contexte du checkpoint. La projection compacte utilise 185 tokens d’état au maximum sur les 480 états ; le tokenizer épinglé conserve les 960 couples état/question sans troncature, avec trois options distinctes. Les ordres du bracket sont rétablis et la précision CPU FP32 est fixée. Les tests navigateur couvrent le changement de modèle, le retour arrière, le cache et le calcul local explicite.

Recette réelle : checkpoint de 842 609 210 octets vérifié par SHA-256 ; une inférence API isolée, puis 479 prévisions supplémentaires calculées en local. Les 480 résultats sont relisibles depuis le cache, sans troncature. Le sélecteur du build local a affiché les deux sources dans Chromium sur une copie mémoire du run existant, sans POST. Sur les 191 instants évaluables, Brier moyen long/short : Laya 0,7161, Jev 0,6626, fréquences historiques 0,6366. Résultat descriptif sur fenêtres chevauchantes, pas une validation. Aucun appel payant, déploiement ou modification du journal source.
