"""T-20: draw 20 repositories at random from the harvest table for the labeling trial.

Population: every repository in data/harvest/harvest.csv that carries one of the
plan's language tags (in_plan_tags = True). Gated repositories stay in, because
the trial also measures how often access and streaming fail (T-22).
Writes data/trial/trial_repos.csv. Run: python code/draw_trial.py
"""
import pathlib

import pandas as pd

SEED = 20261207
N = 20

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "trial"


def main():
    harvest = pd.read_csv(ROOT / "data" / "harvest" / "harvest.csv")
    population = harvest[harvest["in_plan_tags"]].sort_values("repo_id").reset_index(drop=True)
    trial = population.sample(n=N, random_state=SEED).sort_values("repo_id")
    trial = trial[["repo_id", "sha", "languages_matched", "n_language_tags", "created_at",
                   "gated", "downloads", "license_tags", "task_categories"]]
    trial.insert(0, "seed", SEED)
    trial.insert(1, "population_size", len(population))
    OUT.mkdir(parents=True, exist_ok=True)
    trial.to_csv(OUT / "trial_repos.csv", index=False)
    print(f"drew {N} of {len(population)} with seed {SEED}")
    print(trial[["repo_id", "languages_matched", "n_language_tags", "gated"]].to_string(index=False))


if __name__ == "__main__":
    main()
