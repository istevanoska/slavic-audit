"""Score table and rank correlations between benchmarks (T-54, T-55, T-56).

Reads results/items/*.jsonl. Writes
  results/T-54_T-55_scores.csv         one row per model, benchmark and language
  results/T-56_rank_correlation.csv    Spearman correlation per language and pair of benchmarks,
                                       for all models and for the 8 general models alone
Bootstrap: 1,000 draws of the items (seed 0), the same draw for every model. The human and the
machine version of Belebele hold the same questions, so the same questions are drawn for both.
"""
import argparse, csv, glob, itertools, json, os
from collections import defaultdict

import numpy as np
from scipy.stats import rankdata

ap = argparse.ArgumentParser()
ap.add_argument("--items", default="results/items")
ap.add_argument("--out", default="results")
ap.add_argument("--models", default="gpu/models.tsv")
args = ap.parse_args()

with open(args.models, encoding="utf-8") as f:
    group = {r["model"]: r["group"] for r in csv.DictReader(f, delimiter="\t")}

data = defaultdict(dict)   # (source, lang) -> model -> {item id: correct}
for path in sorted(glob.glob(f"{args.items}/*.jsonl")):
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        data[(r["source"], r["lang"])].setdefault(r["model"], {})[r["id"]] = r["correct"]

os.makedirs(args.out, exist_ok=True)
with open(f"{args.out}/T-54_T-55_scores.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["model", "group", "benchmark", "lang", "n_items", "accuracy"])
    for (source, lang), by_model in sorted(data.items()):
        for m, items in sorted(by_model.items()):
            w.writerow([m, group.get(m, "?"), source, lang, len(items), round(np.mean(list(items.values())), 4)])


def matrix(key, models):
    ids = sorted(data[key][models[0]])
    for m in models:
        if sorted(data[key][m]) != ids:
            raise SystemExit(f"{key}: {m} has different items from {models[0]}; was a run stopped or limited?")
    return ids, np.array([[data[key][m][i] for i in ids] for m in models], dtype=float)


def spearman(x, y):
    rx, ry = rankdata(x), rankdata(y)
    if rx.std() == 0 or ry.std() == 0:
        return np.nan
    return np.corrcoef(rx, ry)[0, 1]


def boot(a, b, paired, n_boot=1000, seed=0):
    rng, out = np.random.default_rng(seed), []
    for _ in range(n_boot):
        i = rng.integers(0, a.shape[1], a.shape[1])
        j = i if paired else rng.integers(0, b.shape[1], b.shape[1])
        out.append(spearman(a[:, i].mean(1), b[:, j].mean(1)))
    return np.nanpercentile(out, [2.5, 97.5])


rows = []
for lang in sorted({l for _, l in data}):
    for s1, s2 in itertools.combinations(sorted(s for s, l in data if l == lang), 2):
        common = sorted(set(data[(s1, lang)]) & set(data[(s2, lang)]))
        for name, models in (("all", common), ("general", [m for m in common if group.get(m) == "general"])):
            if len(models) < 4:
                continue
            ids1, a = matrix((s1, lang), models)
            ids2, b = matrix((s2, lang), models)
            paired = {s1, s2} == {"belebele_human", "belebele_mt"}
            assert not paired or ids1 == ids2
            rho = spearman(a.mean(1), b.mean(1))
            low, high = boot(a, b, paired)
            rows.append([lang, s1, s2, name, len(models), round(rho, 3), round(low, 3), round(high, 3)])
            print(*rows[-1], sep="\t")

with open(f"{args.out}/T-56_rank_correlation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["lang", "benchmark_1", "benchmark_2", "models", "n_models", "rho", "ci_low", "ci_high"])
    w.writerows(rows)
