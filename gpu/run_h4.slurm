#!/bin/bash
# Only if the cluster uses Slurm. One job per model, after "bash gpu/run_h4.sh data" has finished:
#   sbatch gpu/run_h4.slurm
# Set the partition and activate the Python environment for your cluster.
#SBATCH --job-name=h4
#SBATCH --array=1-13
#SBATCH --gres=gpu:1
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=h4_%a.log
mkdir -p results/logs
bash gpu/run_h4.sh model "$SLURM_ARRAY_TASK_ID"
