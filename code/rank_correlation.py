import glob, json, csv, os, itertools
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr

data = defaultdict(dict)
for path in glob.glob("results/items/*.jsonl"):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["source"], r["lang"])].append(r)
    for (source, lang), rs in groups.items():
        rs.sort(key=lambda r: r["item"])
        data[(source, lang)][rs[0]["model"]] = np.array([r["correct"] for r in rs])

def boot(a, b, models, n_boot=1000, seed=0):
    rng = np.random.default_rng(seed)
    n1, n2 = len(a[models[0]]), len(b[models[0]])
    rhos = []
    for _ in range(n_boot):
        i1, i2 = rng.integers(0, n1, n1), rng.integers(0, n2, n2)
        rhos.append(spearmanr([a[m][i1].mean() for m in models],
                              [b[m][i2].mean() for m in models])[0])
    return np.percentile(rhos, [2.5, 97.5])

langs = sorted({lang for _, lang in data})
out = []
for lang in langs:
    sources = sorted(s for s, l in data if l == lang)
    for s1, s2 in itertools.combinations(sources, 2):
        a, b = data[(s1, lang)], data[(s2, lang)]
        models = sorted(set(a) & set(b))
        if len(models) < 3:
            continue
        rho = spearmanr([a[m].mean() for m in models], [b[m].mean() for m in models])[0]
        low, high = boot(a, b, models)
        out.append([lang, s1, s2, len(models), round(rho, 3), round(low, 3), round(high, 3)])
        print(lang, s1, "vs", s2, f"rho={rho:.3f} [{low:.3f}, {high:.3f}]", f"({len(models)} models)")

os.makedirs("results", exist_ok=True)
with open("results/T-56_rank_correlation.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["lang", "benchmark_1", "benchmark_2", "n_models", "rho", "ci_low", "ci_high"])
    w.writerows(out)
print("saved results/T-56_rank_correlation.csv")
