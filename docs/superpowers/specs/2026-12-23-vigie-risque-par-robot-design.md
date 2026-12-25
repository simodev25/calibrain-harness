# Vigie — risque engagé et part du budget par robot

## Affichage validé

Sur la Vigie d'`AUDUSD.pro`, chaque robot affiche **Risque engagé** et **Part
simulée**. Le premier est l'estimation au stop des positions et des ordres en
attente attribués au robot, en euros et en pourcentage de l'équité du relevé.
Le second est sa cible dans le budget de 2 % partagé, par exemple `≈ 0,667 %`
en mode neutre. Ce n'est pas le risque de l'EA ni la somme déjà engagée.

Si une exposition est non chiffrable, non attribuée ou si l'équité est
inexploitable, ne pas afficher de faux zéro. `0,00 € · 0,00 %` signifie
qu'un relevé complet et frais ne montre aucun risque pour ce robot. Un export
absent ou périmé n'affiche aucun chiffre ancien. Conserver les comptes
positions/ordres, le net clôturé et le compteur du score en information secondaire.

## Approche retenue

- Deux mesures distinctes dans la ligne : on conserve le sens des deux chiffres
  et la lecture rapide. Une seule colonne « risque » ou deux cartes globales
  ne permettent pas cette distinction par robot.
- La passerelle transporte les nouveaux champs dans un format V2 ; le nouvel
  indicateur accepte aussi le V1 mais ne déduit aucun risque individuel de ce
  format. Les variantes d'affichage à faible largeur conservent le risque et la
  part sans réduire la police nominale de 16/18 px.

## Limites

Seulement `OANDATMS-MT5:62644067` démo. L'indicateur reste sans bouton, en
lecture seule. Ne pas modifier le calcul des allocations, les robots, les
ordres ni l'Auto-trading, et ne pas redémarrer MT5 pour cette retouche. Le
mode partagé n'est pas activé par l'affichage ; sa qualification et sa bascule
font l'objet d'un travail séparé.
