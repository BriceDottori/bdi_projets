# Environnement Cronos

## Soumission

`cronos_10_cas.sbatch` fixe les ressources : partition `cn`, WCKey
`P12EV:CODE_SATURNE`, deux nœuds × 48 rangs, un thread par rang, durée 7 h 30
par cas. Le lanceur soumet dix tâches avec `--array=0-9%1` : un seul cas actif.

Le script charge `intel/2022.3-srun`, environnement observé dans le calcul
Cronos validé `tests/CS_transfos_5_test/RESU/20261117-1017/summary`.
Il ne reprend pas le module AOCC de Selena utilisé pour grande hauteur.

## Chemins du pilote

Dans `CS_transfos_1_TIPPI_f.py`, fonction `env()` :

- SALOME : `/software/rd/salome/logiciels/salome/V9_15_0/salome` ;
- Saturne : `/software/rd/saturne/code_saturne/9.0/arch/cronos_impi/bin` ;
- racine du projet : déduite du chemin du pilote, ou variable `TIPPI_ROOT` ;
- rangs MPI : `SLURM_NTASKS` (96), ou `TIPPI_NPROCS` explicitement renseigné.

Le projet doit être accessible depuis les nœuds de calcul avec ses dossiers
`CS_transfos_1_TIPPI`, `lib`, `scripts_med`, `scripts_persalys` et `plan_exp`.
Le Python de lancement n'a besoin ni d'OpenTURNS ni de Persalys.
Aucun `CatalogResources.xml` n'est nécessaire à la soumission Slurm directe.
