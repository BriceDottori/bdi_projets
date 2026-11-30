# Contrôle du local complet, coffrets et hottes

Ajout du 17 novembre 2026. Revue statique seulement : compilation et première
exécution sur Cronos restent nécessaires. Aucun ancien résultat n'est modifié.

## Périmètre énergétique

Le domaine comprend tout le calcul : air du local, air des coffrets/hottes,
émetteurs, acier et béton. Les échanges internes ne sont donc pas des pertes.

Le fichier `SRC/cs_tippi_convergence_monitor.h`, appelé par
`cs_user_extra_operations.c`, écrit `monitoring/tippi_energy.csv` toutes les
10 itérations et au dernier pas demandé. Il s'agit uniquement d'un diagnostic :
aucune condition limite, équation, taille de maille ni loi de paroi n'est changée.

- Les paires de faces d'internal coupling sont exclues du périmètre **avec
  l'API de couplage Saturne**, sans changement des groupes ou du joining.
- Les flux thermiques aux frontières physiques sont calculés par la fonction
  native `cs_flux_through_surface` : convection advective + diffusion, avec
  Cp, les conditions limites, la reconstruction et le signe du solveur.
  Aucun coefficient h ni température moyenne n'est inventé pour ce bilan.
- Trois ouvertures sont suivies séparément : Room_Inlet_face,
  Room_Outlet_face et l'union Hood_outlet_face (toutes les hottes). Le sélecteur
  boundary-face ne prend pas les faces intérieures héritées de l'extrusion.
- Les autres frontières physiques sont regroupées : notamment les faces
  extérieures du béton et de l'acier. La conduction vers le béton reste un
  transfert interne ; sa sortie au périmètre externe est comptée une fois.
- Le rayonnement aux ouvertures utilise q_rad(cellule) · normale_surfacique,
  suivant la méthode récente grande hauteur pour la condition DOM ifinfe
  présente dans notre SRC. Le simple champ fnet peut omettre la contribution
  implicite de cette condition. Si cette condition radiative change à l'avenir,
  il faudra adapter ce diagnostic.
- Sur les autres frontières physiques, le flux radiatif net natif est intégré.
  Sur les interfaces internes exclues, il n'est pas compté une seconde fois.
- Débits entrant/sortant (avec retours de flux) et stockage discret sont aussi
  enregistrés. La valeur absolue cellule par cellule du stockage est conservée
  comme diagnostic contre les compensations entre cellules.

Convention : puissance positive vers l'extérieur du domaine. Les fichiers
enregistrent la puissance native thermique séparément du rayonnement.

```text
Q_sortant = Q_thermique_frontières_physiques + Q_radiatif_frontières_physiques
Défaut_énergétique = Heatloads - Q_sortant
Fermeture_avec_stockage = Heatloads - Q_sortant - Stockage_discret
```

Le troisième terme permet d'auditer le diagnostic ; il ne remplace pas le
critère de régime stationnaire. Le bilan est distinct de la part évacuée
calculée à partir des pertes métalliques vers le local. Ces pertes ne sont
pas soustraites à nouveau dans le bilan global : elles restent internes.

## Profils de température

L'outil existant `user_create_profile` est réutilisé, avec la même méthode de
pondération massique et la même fréquence de sortie (15 itérations) :

- `T_vertical_profile` : air du local + bande extérieure, profil existant ;
- `T_vertical_transfo_1`, etc. : air intérieur de chaque coffret, 7 couches ;
- `T_vertical_hotte_1`, etc. : air de chaque hotte, 7 couches.

Les profils existants ne sont pas supprimés. Le suivi séparé évite que les
évolutions de deux transfos ou hottes se compensent dans une moyenne commune.

## Critères retenus à la fin du calcul

`lib/saturne_OT/base/Convergence.py` compare deux demi-fenêtres de 100
itérations, au sein des 200 dernières itérations. Les seuils initiaux repris
du principe grande hauteur sont :

1. `abs(moyenne(Défaut_énergétique)) / Heatloads < 1 %` ;
2. pour chaque couche de chaque profil d'air,
   `abs(moyenne_2e_demi_fenêtre - moyenne_1re_demi_fenêtre) < 0,3 K` ;
3. `abs(moyenne(débit_sortant - débit_entrant)) / moyenne(débit_entrant) < 0,1 %`.

Les seuils sont explicites et ne sont pas une preuve d'indépendance au maillage.
La conservation de masse est un contrôle supplémentaire de cohérence.
Les données doivent être finies, les couches non vides et la fenêtre complète.
Les éventuelles répétitions natives du dernier profil sont dédoublonnées par
itération. Les moyennes sont des moyennes d'échantillons en pseudo-itérations,
pas des moyennes en secondes physiques.

Le fichier `convergence.json` contient les valeurs, seuils et critères passés
ou échoués. `v08_convergence_validee` vaut 1 ou 0 dans Persalys. Un calcul
terminé mais non convergé conserve ses résultats avec cette valeur à 0.

**Pas d'arrêt anticipé ni de reprise automatique ajouté.** Le calcul atteint
la limite du setup, puis il est classé. Le contrôle n'est pas applicable
directement aux anciens résultats sans tippi_energy.csv et sans les nouveaux
profils. Il faut une nouvelle exécution pour disposer de tous les termes.
