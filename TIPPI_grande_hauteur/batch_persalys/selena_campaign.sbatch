#!/bin/bash -l
#SBATCH --job-name=tippi_1024
#SBATCH --account=rd
#SBATCH --wckey=parc:parc
#SBATCH --partition=cn
#SBATCH --qos=cn_short
#SBATCH --nodes=2
#SBATCH --ntasks=128
#SBATCH --ntasks-per-node=64
#SBATCH --cpus-per-task=1
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --requeue
#SBATCH --signal=B:USR1@180
#SBATCH --open-mode=append
#SBATCH --output=tippi_%A_%a.out
#SBATCH --error=tippi_%A_%a.err

set -eo pipefail
export TIPPI_JOB_START_EPOCH=$(date +%s)
cd "${1:?Campaign directory argument required}"
campaign_dir="$PWD"
module use /software/shared/saturne/modulefiles
module load code_saturne-neptune_cfd/9.0/aocc
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
date -Is
hostname
python3 ../../SCRIPTS/run_campaign_worker.py "$campaign_dir" --slot "$SLURM_ARRAY_TASK_ID" &
runner_pid=$!
trap 'kill -USR1 "$runner_pid" 2>/dev/null || true' USR1 TERM
rc=0
while true; do
    rc=0
    wait "$runner_pid" || rc=$?
    if ! kill -0 "$runner_pid" 2>/dev/null; then break; fi
done
if [[ "$rc" == 10 ]]; then
    if [[ -e "../../SCRIPTS/runtime/$(basename "$campaign_dir")/PAUSE" ]]; then
        echo "Campaign paused; no automatic requeue."
        exit 0
    fi
    date -Is
    echo "Checkpoint/state saved; requeueing this production slot."
    requeue_job="$SLURM_JOB_ID"
    if [[ -n "${SLURM_ARRAY_JOB_ID:-}" && -n "${SLURM_ARRAY_TASK_ID:-}" ]]; then
        requeue_job="${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
    fi
    scontrol requeue "$requeue_job"
    exit 0
fi
exit "$rc"
