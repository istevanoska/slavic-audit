"""Size, draw and assign the evaluation set (T-25, T-40).

  python code/draw_evaluation.py size --minutes 9 --hours 15     which sizes fit the time we have
  python code/draw_evaluation.py draw --per-language 25          draw the items and assign the labelers

--minutes is the median from the trial, --hours the time each student has for labeling.
The draw takes the same number of datasets for each language from data/full_list/full_list.csv, without
the 20 trial repositories, because the guide was changed after looking at them. Every dataset of a
language has the same chance; the weight of an item is (datasets of the language) / (datasets drawn).
Each item gets two of the four students. The six pairs get equal numbers, also within each third.

Output: data/evaluation/items.csv
"""
import argparse, csv, itertools, os, random, re, sys
from collections import Counter

SEED = 20261224
STUDENTS = ["filip", "ilina", "luka", "petar"]
LANGUAGES = ["bg", "bs", "cnr", "hr", "mk", "sh", "sl", "sr"]
NAMES = {"bg": "bg|bul|bulgarian", "bs": "bs|bos|bosnian", "cnr": "cnr|montenegrin", "hr": "hr|hrv|croatian",
         "mk": "mk|mkd|macedonian", "sh": "sh|hbs|serbo.croatian", "sl": "sl|slv|slovenian|slovene", "sr": "sr|srp|serbian"}


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def frame():
    trial = {r["repo_id"] for r in read("data/trial/trial_repos.csv")}
    rows = [r for r in read("data/full_list/full_list.csv") if r["entry_id"] not in trial]
    return {l: [r for r in rows if r["language"] == l] for l in LANGUAGES}


def size(minutes, hours):
    pop = {l: len(v) for l, v in frame().items()}
    total = int(len(STUDENTS) * hours * 60 / (2 * minutes))
    print(f"{len(STUDENTS)} students x {hours} h, {minutes} min per item, two labelers: about {total} items\n")
    print("Items per language and the largest error of a share (95%, half width):")
    print("per language  total  hours each  " + "  ".join(f"{l:>4}" for l in LANGUAGES))
    for n in (10, 15, 20, 25, 30, 40, 50):
        err = []
        for l in LANGUAGES:
            k = min(n, pop[l])
            err.append(1.96 * (0.25 / k * (pop[l] - k) / max(pop[l] - 1, 1)) ** 0.5)
        items = sum(min(n, pop[l]) for l in LANGUAGES)
        print(f"{n:>12}  {items:>5}  {items * 2 * minutes / 60 / len(STUDENTS):>10.1f}  " + "  ".join(f"{e:>3.0%} " for e in err)
              + ("  <- fits" if items <= total else ""))


def subset(row, rng):
    """One subset that holds the language. Returns (subset, note); a note means a person has to check it."""
    if row["host"] != "huggingface":
        return "default", ""
    from huggingface_hub import HfApi
    try:
        card = HfApi().dataset_info(row["repo_id"], revision=row["revision"], timeout=20).card_data or {}
    except Exception as e:
        return "default", f"check: the version of 7 December could not be read ({type(e).__name__})"
    names = [c.get("config_name") for c in (card.get("configs") or []) if c.get("config_name")]
    if not names:
        info = card.get("dataset_info") or []
        names = [c.get("config_name") for c in (info if isinstance(info, list) else [info]) if c.get("config_name")]
    if len(names) < 2:
        return (names or ["default"])[0], ""
    hit = [n for n in names if re.search(rf"(?<![a-z])({NAMES[row['language']]})(?![a-z])", n.lower())]
    return (rng.choice(sorted(hit)), "") if hit else ("TO_PICK", "check: no subset name shows the language; pick one that holds it")


def draw(per_language, out):
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; the evaluation set is drawn once")
    rng = random.Random(SEED)
    pairs = list(itertools.combinations(STUDENTS, 2))
    drawn = []
    for l, rows in frame().items():
        rows = sorted(rows, key=lambda r: r["entry_id"])
        for r in rng.sample(rows, min(per_language, len(rows))):
            drawn.append((r, len(rows) / min(per_language, len(rows))))
    # Order: languages are spread evenly over the thirds, and pairs go round within each third.
    by_lang = {l: [d for d in drawn if d[0]["language"] == l] for l in LANGUAGES}
    ordered = [(k % 3 + 1, d) for v in by_lang.values() for k, d in enumerate(v)]
    ordered.sort(key=lambda x: x[0])
    rng.shuffle(pairs)
    items, turn = [], Counter({1: 0, 2: 2, 3: 4})   # start at different pairs, so the leftovers even out
    for third, (r, weight) in ordered:
        a, b = pairs[turn[third] % len(pairs)]
        turn[third] += 1
        name, note = subset(r, rng)
        items.append({"item_id": f"{r['entry_id']}|{name}|{r['language']}", "repo_id": r["entry_id"], "revision": r["revision"],
                      "subset": name, "language": r["language"], "third": third, "labeler_1": a, "labeler_2": b,
                      "weight": round(weight, 4), "url": r["url"], "subset_note": note})
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(items[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(items)
    print(len(items), "items; per language", dict(Counter(i["language"] for i in items)))
    print("per third", dict(Counter(i["third"] for i in items)))
    print("per pair", dict(Counter((i["labeler_1"], i["labeler_2"]) for i in items)))
    print("per student", dict(Counter(s for i in items for s in (i["labeler_1"], i["labeler_2"]))))
    print("subsets to check by hand:", sum(bool(i["subset_note"]) for i in items))


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("size"); s.add_argument("--minutes", type=float, required=True); s.add_argument("--hours", type=float, required=True)
d = sub.add_parser("draw"); d.add_argument("--per-language", type=int, required=True); d.add_argument("--out", default="data/evaluation/items.csv")
a = ap.parse_args()
size(a.minutes, a.hours) if a.cmd == "size" else draw(a.per_language, a.out)
