# Campagne de dix cas — lancement Slurm direct

Le lancement suit désormais le principe de **TIPPI locaux de grande hauteur** :
un script Python soumet les jobs avec `sbatch`, puis chaque job appelle le
pilote de calcul existant. Persalys, OpenTURNS, YDEFX et le catalogue SALOME
ne sont pas utilisés pour soumettre cette campagne.

## Lancer sur Cronos

Depuis ce dossier, dans un terminal Cronos ordinaire :

```bash
python3 lancement_10_cas.py
```

Le script soumet un tableau de dix jobs, avec **un seul cas actif à la fois**.
Chaque cas dispose de **deux nœuds, 48 rangs par nœud, 7 h 30 maximum**.
Le terminal peut être fermé une fois l'identifiant Slurm affiché.
Chaque appel crée une nouvelle campagne ; il ne reprend pas la précédente.

Pour préparer les entrées sans soumettre :

```bash
python3 lancement_10_cas.py --prepare-only
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `../plan_exp/plan_experience.csv` | Dix cas et leurs paramètres variables |
| `../plan_exp/parametres_fixes.json` | Paramètres fixes complémentaires |
| `lancement_10_cas.py` | Lecture des entrées, soumission et appel du pilote pour chaque cas |
| `cronos_10_cas.sbatch` | Ressources Slurm et environnement Intel MPI de Cronos |
| `CS_transfos_1_TIPPI_f.py` | Préparation du cas privé, maillage, Saturne et lecture des résultats |
| `generer_maillage.py` | Appel du script MED existant dans SALOME |

Les noms des paramètres restent identiques dans le CSV, le JSON et le pilote.
Une entrée doit figurer dans l'un ou l'autre fichier, sans doublon ni valeur
implicite. `case_id` sert à identifier le dossier de résultat.

Les options `--plan` et `--fixed` permettent de choisir d'autres fichiers.
`--campaign` et `--case` sont des arguments internes transmis par Slurm.

## Suivre les calculs et lire les résultats

```bash
squeue -u "$USER"
```

Chaque campagne possède un dossier daté dans `resultats/`, avec :

- `entrees.json` : les dix points complets figés au moment du lancement ;
- `soumission.json` : identifiant Slurm et commande de soumission ;
- `slurm_<job>_<indice>.out` et `.err` : journaux du job ;
- un dossier par `case_id`, contenant `entrees.json`, `resultats.json`,
  `resultats.csv`, ou `erreur.log` si l'évaluation échoue.

Les DATA, SRC, MESH et résultats Saturne restent dans les dossiers privés
`CS_transfos_1_TIPPI/RESU/OT_Persalys_XXXXX/`, créés par le pilote conservé.
Le nombre `v07_run_id` permet de retrouver le dossier Saturne correspondant.

La campagne n'est plus suivie en direct dans Persalys. Les CSV de résultats
peuvent être importés ultérieurement dans Persalys ; aucune étude XML Persalys
n'est créée par ce lanceur.

## Calcul physique

Le pilote, les SRC, la géométrie et les critères de convergence n'ont pas été
modifiés par ce changement de soumission. SALOME 9.15 reste utilisé dans un
processus séparé pour générer les maillages. Modelica reste en pause dans le pilote.
Voir `CONVERGENCE.md` pour les bilans et les sorties de convergence.

L'ancien lanceur YDEFX, ses diagnostics et sa documentation sont sauvegardés
sous `old/avant_slurm_direct_20261118_104145/`. Les résultats précédents sont conservés.

Cette nouvelle soumission doit encore être validée sur Cronos. Aucun job
n'a été soumis lors de sa préparation ici.
