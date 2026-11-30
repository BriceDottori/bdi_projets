# Méthode de lancement retenue

| Élément | Case_3D_4 | TIPPI grande hauteur | Campagne transfo actuelle |
|---|---|---|---|
| Soumission | Persalys / YDEFX / Launcher SALOME | `sbatch` direct | `sbatch` direct |
| Répartition | Blocs et branches YDEFX | Tableau de workers Slurm | Tableau de dix tâches, une active |
| Lecture des entrées | CSV complet | CSV et configuration JSON | CSV variable et JSON fixe |
| Préparation et calcul | Pilote `env()` / `_exec()` | Worker de campagne | Pilote `env()` / `_exec()` conservé |
| Maillage SALOME | Script dédié | Processus SALOME séparé | Processus SALOME séparé conservé |
| Suivi | Persalys et journaux | Slurm et fichiers | Slurm, journaux et CSV par cas |

La soumission Python `sbatch` et le fichier batch séparé suivent le principe
de `tippi_locaux_grande_hauteur/SCRIPTS/submit_campaign.py` et
`selena_campaign.sbatch`, avec les ressources Cronos déjà retenues.

Les mécanismes de reprise, de réaffectation de 1024 cas, de signaux et de
requeue de grande hauteur ne sont pas repris pour ce premier plan de dix cas.
Les modifications numériques propres à cette étude ne sont pas recopiées.
Le code transfo de maillage, les SRC et les bilans restent ceux du pilote actuel.
