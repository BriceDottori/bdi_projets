#!/bin/bash -l
#SBATCH --job-name=tippi_transfos
#SBATCH --wckey=P12EV:CODE_SATURNE
#SBATCH --partition=cn
#SBATCH --nodes=2
#SBATCH --ntasks=96
#SBATCH --ntasks-per-node=48
#SBATCH --cpus-per-task=1
#SBATCH --exclusive
#SBATCH --time=07:30:00

set -eo pipefail

# Environnement Intel MPI observé dans le calcul Cronos validé 20261117-1017.
module load intel/2022.3-srun
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
# Le pilote n'utilise que la bibliothèque standard de Python.
# SALOME sera lancé séparément, uniquement pour le maillage.
unset PYTHONHOME PYTHONPATH

campaign_dir="${1:?Dossier de campagne requis}"
project_dir="$(dirname "$(dirname "$(dirname "$campaign_dir")")")"
python3 "$project_dir/scripts_persalys/lancement_10_cas.py" \
    --campaign "$campaign_dir" --case "${SLURM_ARRAY_TASK_ID:?Indice Slurm requis}"
