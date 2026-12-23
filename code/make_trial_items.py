"""Fix one item (repository, subset, language) for each of the 20 trial repositories (T-21).

Everybody must label the same 20 items, so where a repository has several of our languages
or subsets, one is drawn with the seed of the trial. Output:
  data/trial/trial_items.csv     the 20 items
  data/trial/labels_START.csv    the label file to copy, with the known columns filled in
"""
import csv, random, yaml

SEED = 20261207
CODES = {"Bulgarian": "bg", "Croatian": "hr", "Macedonian": "mk", "Slovenian": "sl", "Serbian": "sr",
         "Bosnian": "bs", "Montenegrin": "cnr", "Serbo-Croatian": "sh"}
# Subsets for each language, read from the Hub on 23 December 2026. Repositories not listed have one subset.
SUBSETS = {
    "CohereLabs/xP3x": {"bg": ["bul_Cyrl"], "bs": ["bos_Latn"], "hr": ["hrv_Latn"], "mk": ["mkd_Cyrl"],
                        "sh": ["hbs_Latn"], "sl": ["slv_Latn"], "sr": ["srp_Cyrl", "srp_Latn"]},
    "SevenAIGmbH/tatoeba_mt_parquet": {
        "bg": ["bul-eng"], "bs": ["eng-bos_Latn"], "hr": ["eng-hrv"], "mk": ["eng-mkd"], "sh": ["eng-hbs"],
        "sl": ["eng-slv"], "sr": ["eng-srp_Cyrl", "eng-srp_Latn"]},
    "disco-eth/WorldSpeech": {"cnr": ["cnr_me"]},
    "mhardalov/reasoning_bg": {"bg": ["biology-12th", "philosophy-12th", "geography-12th", "history-12th", "history-quiz"]},
    "omarkamali/wikipedia-monthly": {c: [f"20261001.{c}"] for c in ("bg", "bs", "hr", "mk", "sh", "sl", "sr")},
    "sentence-transformers/parallel-sentences-europarl": {"bg": ["en-bg"], "sl": ["en-sl"]},
}

rng = random.Random(SEED)
with open("data/trial/trial_repos.csv", encoding="utf-8") as f:
    repos = list(csv.DictReader(f))
items = []
for r in repos:
    lang = rng.choice(sorted(CODES[n] for n in r["languages_matched"].split(";")))
    subset = rng.choice(SUBSETS.get(r["repo_id"], {}).get(lang, ["default"]))
    items.append({"item_id": f"{r['repo_id']}|{subset}|{lang}", "repo_id": r["repo_id"], "revision": r["sha"],
                  "subset": subset, "language": lang, "gated": r["gated"],
                  "url": f"https://huggingface.co/datasets/{r['repo_id']}/tree/{r['sha']}"})

with open("schema/label_schema.yaml", encoding="utf-8") as f:
    cols = list(yaml.safe_load(f)["tables"]["labels"]["columns"])
with open("data/trial/trial_items.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(items[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(items)
with open("data/trial/labels_START.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows({**i, "guide_version": "0.1"} for i in items)
for n, i in enumerate(items, 1):
    print(n, i["item_id"], i["gated"])
