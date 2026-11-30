# Campagne TIPPI : préparation et calcul

Le plan de référence est
`CAMPAGNE/selena_cs9_20261005_1024_ach1_35/plan_experience.csv` :
1 024 configurations, 15 facteurs, renouvellement de 1 à 35 vol/h.
`campaign_settings.json` définit les paramètres communs et les réglages numériques.
`SOURCES/CS9` contient le modèle XML et les routines du solveur.

## Préparer les entrées

Depuis un clone du dépôt sur la machine de calcul, adapter le chemin distant :

```sh
python3 SCRIPTS/prepare_campaign_inputs.py CAMPAGNE/selena_cs9_20261005_1024_ach1_35 --remote-root /scratch/users/UTILISATEUR/TIPPI/CAMPAGNE/selena_cs9_20261005_1024_ach1_35
python3 SCRIPTS/submit_campaign.py CAMPAGNE/selena_cs9_20261005_1024_ach1_35 --check-only
```

Le générateur utilise le plan déjà figé et crée les dossiers `DATA`, `SRC`,
`MESH` et `RESU` de chaque cas. Il refuse l’écrasement d’un cas existant.
Les empreintes et fichiers de pilotage sont créés dans `SCRIPTS/runtime/`.
Ne pas relancer `freeze_campaign_1024.py` pour reproduire cette étude :
ce script sert à construire un nouveau plan.

## Maillage et lancement sur Selena

Adapter les chemins de SALOME, les modules et les ressources Slurm dans
`run_campaign_worker.py` et `selena_campaign.sbatch`, puis lancer :

```sh
python3 SCRIPTS/submit_campaign.py CAMPAGNE/selena_cs9_20261005_1024_ach1_35
python3 SCRIPTS/summarize_campaign.py CAMPAGNE/selena_cs9_20261005_1024_ach1_35
```

Le pilote génère les maillages avec `MeshGeneration.py` et `lib_py`, contrôle
les connexions, puis lance les calculs. Le contrôle de soumission refuse un
doublon enregistré. Les scripts de contrôle de maillage et de convergence
font partie de la chaîne d’exécution.

Le suivi `runs.csv` est produit à l’exécution. Les reprises utilisent les
checkpoints avec une limite cumulée de 20 000 itérations. Un cas accepté,
non convergé au plafond ou en échec technique n’est pas relancé automatiquement.

## Modèles et paramètres

- SIMPLEC à pas local : référence 0,1 s, CFL 1, Fourier 10 ; facteur minimal
  0,1, maximal 1 000 ; variation 0,1 ; limitation thermique locale désactivée.
- Initialisation à 25 °C ; conduction couplée et rayonnement DOM avec
  linéarisation implicite de l’émission aux interfaces fluides/solides.
- Convergence sur 200 itérations : défaut énergétique moyen sans stockage
  inférieur à 1 % et écart entre les deux moyennes de profils sur 100 pas
  inférieur à 0,3 K.
- Armoires entières translatées avec leurs ouvertures et sources : 12,5 %
  des positions au sol ; garde d’air minimale de 0,2 m pour les autres.
- Parois de 0,30 m, 15 couches ; conductivité de 2,3 W/(m·K).

Les propriétés numériques des solides et les distributions complètes sont
explicitement renseignées dans `campaign_settings.json`.

## Scripts

| Usage | Fichiers |
|---|---|
| Préparation du plan et des entrées | `freeze_campaign_1024.py`, `prepare_campaign_inputs.py` |
| Paramètres partagés | `campaign_common.py`, `campaign_settings.json` |
| Génération et contrôle des maillages | `MeshGeneration.py`, `mesh_validation.py`, `check_validation_mesh.py` |
| Lancement et reprises | `submit_campaign.py`, `selena_campaign.sbatch`, `run_campaign_worker.py` |
| Convergence et suivi | `check_campaign.py`, `summarize_campaign.py`, `retain_campaign_outputs.py` |
| Extraction et tracé des historiques | `fetch_successful_convergence.py`, `plot_successful_convergence.py` |
