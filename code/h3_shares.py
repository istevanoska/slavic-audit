"""H3: weighted shares of translated and generated text, and what the cards leave out (T-60).

  python code/h3_shares.py ADJUDICATED_LABELS.csv [--items data/evaluation/items.csv] [--out results/H3]

Takes one final row per item. Shares are weighted with the sampling weights; unknown values are counted
and shown, not dropped. A card 'leaves out' a fact when the label is known and the card says undisclosed.
Intervals: bootstrap over datasets within each language, 1,000 draws, seed 0.
"""
import argparse, csv
from collections import Counter

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("labels")
ap.add_argument("--items", default="data/evaluation/items.csv")
ap.add_argument("--full-list", default="data/full_list/full_list.csv")
ap.add_argument("--out", default="results/H3")
args = ap.parse_args()
read = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))

weight = {r["item_id"]: float(r["weight"]) for r in read(args.items)}
paper = {(r["entry_id"], r["language"]): bool(r["paper"].strip()) for r in read(args.full_list)}
rows = [r for r in read(args.labels) if r["labeler"] == "adjudicated"]
if len({r["item_id"] for r in rows}) != len(rows):
    raise SystemExit("an item has more than one adjudicated row")
missing = set(weight) - {r["item_id"] for r in rows}
if missing:
    print(f"WARNING: {len(missing)} items have no final label yet")
w = np.array([weight[r["item_id"]] for r in rows])
lang = np.array([r["language"] for r in rows])
has_paper = np.array([paper[(r["repo_id"], r["language"])] for r in rows])
col = lambda c: np.array([r[c] for r in rows])
rng = np.random.default_rng(0)
draws = [np.concatenate([rng.choice(np.flatnonzero(lang == l), (lang == l).sum()) for l in np.unique(lang)]) for _ in range(1000)]


def share(hit, group):
    f = lambda i: (w[i] * hit[i] * group[i]).sum() / (w[i] * group[i]).sum() if (w[i] * group[i]).sum() else np.nan
    low, high = np.nanpercentile([f(d) for d in draws], [2.5, 97.5])
    return round(f(np.arange(len(rows))), 4), round(low, 4), round(high, 4)


tr, orig, ann = col("translation_status"), col("text_origin"), col("annotation_origin")
measures = {
    "machine_translated": tr == "machine_translated", "human_translated": tr == "human_translated",
    "original": tr == "original", "translation mixed": tr == "mixed", "translation unknown": tr == "unknown",
    "generated": orig == "generated", "human text": orig == "human", "text origin mixed": orig == "mixed",
    "text origin unknown": orig == "unknown", "annotation unknown": ann == "unknown"}
measures["translated or generated"] = np.isin(tr, ["machine_translated", "human_translated", "mixed"]) | np.isin(orig, ["generated", "mixed"])
out = []
for g in ["all"] + sorted(set(lang)):
    group = np.ones(len(rows), bool) if g == "all" else lang == g
    out += [[g, m, int(group.sum()), int((hit & group).sum()), *share(hit, group)] for m, hit in measures.items()]
with open(f"{args.out}_shares.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f, lineterminator="\n").writerows([["language", "measure", "n_items", "n_hits", "weighted_share", "ci_low", "ci_high"]] + out)

cards = []
for l in ("text_origin", "translation_status", "annotation_origin"):
    known, silent = col(l) != "unknown", col(l + "_card") == "undisclosed"
    for g, group in (("with paper", has_paper), ("without paper", ~has_paper), ("all", np.ones(len(rows), bool))):
        cards.append([l, g, int((known & group).sum()), int((known & silent & group).sum()), *share(silent, known & group)])
with open(f"{args.out}_cards.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f, lineterminator="\n").writerows([["label", "group", "n_known", "n_undisclosed", "weighted_share", "ci_low", "ci_high"]] + cards)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
langs = sorted(set(lang))
parts = [("original", "#0b5cad"), ("human_translated", "#7fb2de"), ("translation mixed", "#f2c14e"), ("machine_translated", "#d1495b"), ("translation unknown", "#c9ced3")]
val = {(r[0], r[1]): r[4] for r in out}
fig, ax = plt.subplots(figsize=(6.3, 0.38 * len(langs) + 1.1))
left = np.zeros(len(langs))
for m, c in parts:
    v = np.array([val[(l, m)] for l in langs])
    ax.barh(langs, v, left=left, color=c, label=m.replace("translation ", "").replace("_", " "), edgecolor="white", linewidth=0.8)
    left += v
ax.set_xlim(0, 1); ax.invert_yaxis(); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
ax.set_xlabel("Weighted share of datasets"); ax.spines[["top", "right", "left"]].set_visible(False); ax.tick_params(left=False)
ax.legend(ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False, fontsize=7.5, handlelength=1, columnspacing=1)
fig.savefig(f"{args.out}_translation.pdf", bbox_inches="tight"); fig.savefig(f"{args.out}_translation.png", dpi=200, bbox_inches="tight")
for r in out[:len(measures)] + cards:
    print(*r, sep="\t")
