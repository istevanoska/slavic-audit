"""Agreement between the students, time per item, and the cases that need discussion (T-23, T-42, T-47).

  python code/agreement.py OUT_PREFIX LABEL_FILE LABEL_FILE [...]
  python code/agreement.py results/T-23_trial data/trial/labels_*.csv

Works for any number of labelers per item (four in the trial, two in the evaluation set).
Use only labels given before disagreements were settled; rows of 'adjudicated' are skipped.
Agreement is Krippendorff's alpha for nominal values: 1 is perfect, 0 is what chance gives.
Intervals: bootstrap over items, 1,000 draws, seed 0. Items with 'discussed' in a note were
talked about before labeling, so the numbers are also given without them.
Writes OUT_PREFIX_agreement.csv, _confusions.csv, _disagreements.csv and _report.md.
"""
import csv, itertools, statistics, sys
from collections import Counter, defaultdict

import numpy as np

LABELS = ["text_origin", "translation_status", "annotation_origin", "source_family"]
COLUMNS = LABELS + [f"{l}_card" for l in LABELS] + ["script"]


def alpha(units):
    """units: one list of values per item. Items with fewer than two values do not count."""
    units = [u for u in units if len(u) > 1]
    n = sum(map(len, units))
    if not n:
        return float("nan")
    observed = sum(sum(a != b for a, b in itertools.permutations(u, 2)) / (len(u) - 1) for u in units) / n
    totals = Counter(v for u in units for v in u)
    expected = sum(totals[a] * totals[b] for a, b in itertools.permutations(totals, 2)) / (n * (n - 1))
    return 1.0 if expected == 0 else 1 - observed / expected


def pairwise(units):
    pairs = [a == b for u in units for a, b in itertools.combinations(u, 2)]
    return sum(pairs) / len(pairs) if pairs else float("nan")


def interval(units, draws=1000):
    rng = np.random.default_rng(0)
    values = [alpha([units[i] for i in rng.integers(0, len(units), len(units))]) for _ in range(draws)]
    return np.nanpercentile(values, [2.5, 97.5])


def main(prefix, paths):
    rows = [r for p in paths for r in csv.DictReader(open(p, encoding="utf-8")) if r["labeler"] != "adjudicated"]
    rows = [r for r in rows if r["text_origin"].strip()]          # rows that were not labeled yet
    items = defaultdict(dict)
    for r in rows:
        if r["labeler"] in items[r["item_id"]]:
            raise SystemExit(f"{r['labeler']} labeled {r['item_id']} twice")
        items[r["item_id"]][r["labeler"]] = r
    people = sorted({r["labeler"] for r in rows})
    complete = {i: v for i, v in items.items() if len(v) > 1}
    if len(complete) < 2:
        raise SystemExit("fewer than two items have two labelers")
    discussed = {i for i, v in complete.items() if any("discussed" in r[f"{l}_note"].lower() for r in v.values() for l in LABELS)}
    value = lambda r, c: r[c].strip().lower().replace(" ", "_").replace("-", "_") if c.startswith("source") else r[c].strip()

    table, confusions, open_cases = [], [], []
    for c in COLUMNS:
        for name, chosen in (("all", list(complete)), ("not discussed", [i for i in complete if i not in discussed])):
            units = [[value(r, c) for r in complete[i].values()] for i in chosen]
            if len(units) < 2 or (name != "all" and not discussed):
                continue
            low, high = interval(units)
            table.append([c, name, len(units), round(pairwise(units), 3), round(alpha(units), 3), round(low, 3), round(high, 3)])
        pairs = Counter(tuple(sorted(p)) for v in complete.values() for p in itertools.combinations([value(r, c) for r in v.values()], 2))
        confusions += [[c, a, b, n] for (a, b), n in pairs.most_common() if a != b]
    for i, v in complete.items():
        for l in LABELS:
            if len({value(r, l) for r in v.values()}) > 1:
                open_cases.append([i, l] + [f"{value(v[p], l)} | {v[p][l + '_evidence']} | {v[p][l + '_note']}" if p in v else "" for p in people])

    def write(name, header, data):
        with open(f"{prefix}_{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(data)
    write("agreement", ["column", "items", "n_items", "pairwise_agreement", "alpha", "ci_low", "ci_high"], table)
    write("confusions", ["column", "value_1", "value_2", "pairs"], confusions)
    write("disagreements", ["item_id", "label"] + people, open_cases)

    minutes = {p: [int(r["minutes"]) for r in rows if r["labeler"] == p and r["minutes"]] for p in people}
    everyone = [m for v in minutes.values() for m in v]
    q1, med, q3 = np.percentile(everyone, [25, 50, 75])
    out = [f"# Agreement report\n\n{len(complete)} items with two or more labelers, {len(discussed)} of them discussed before labeling. Labelers: {', '.join(people)}.\n",
           "## Agreement\n\n| Label | Items | n | Same answer | Alpha | 95% interval |\n|---|---|---|---|---|---|"]
    out += [f"| {c} | {s} | {n} | {p:.0%} | {a:.2f} | {lo:.2f} to {hi:.2f} |" for c, s, n, p, a, lo, hi in table]
    out += [f"\n## Time\n\nMedian {med:g} minutes per item; the middle half took {q1:g} to {q3:g}.\n", "| Labeler | Items | Median minutes | Total hours |\n|---|---|---|---|"]
    out += [f"| {p} | {len(m)} | {statistics.median(m):g} | {sum(m) / 60:.1f} |" for p, m in minutes.items() if m]
    out += ["\n## Values that were confused most\n\n| Label | Values | Pairs |\n|---|---|---|"]
    out += [f"| {c} | {a} / {b} | {n} |" for c, a, b, n in sorted((x for x in confusions if x[0] in LABELS), key=lambda x: -x[3])[:12]]
    out += [f"\n{len(open_cases)} label decisions need discussion; they are in `{prefix.split('/')[-1]}_disagreements.csv` with everyone's notes."]
    open(f"{prefix}_report.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2:])
