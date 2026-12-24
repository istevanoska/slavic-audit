"""T-35: accuracy of the language identification tools on text whose language is known.

Run: PYTHONPATH=~/lid_libs python code/t35_test_lid.py
Tools, test sets and how to read the table: notes/T-35.md
"""
import csv, io, json, os, random, re, zipfile
from collections import Counter

import fasttext, requests
from datasets import load_dataset
from huggingface_hub import HfApi, hf_hub_download

SEED = 20261224
TOOLS = {"OpenLID-v3": ("HPLT/OpenLID-v3", "openlid-v3.bin"),
         "GlotLID v3": ("cis-lmu/glotlid", "model_v3.bin"),
         "GlotLID v4": ("cis-lmu/glotlid", "model_v4.bin")}
LANGUAGES = {"bul": "bg", "mkd": "mk", "slv": "sl", "hrv": "hr", "bos": "bs", "srp": "sr", "cnr": "cnr"}
BCMS = {"bos", "hrv", "srp", "cnr", "hbs"}
SIB200 = ("Davlan/sib200", "38977a667f6fc264d5c26ec57a01e16db040b358")
UDHR = ("cis-lmu/udhr-lid", "81060753e62de7fb42591af9e915c1b30fb6bd37")
TWITTER = "https://raw.githubusercontent.com/clarinsi/benchich/7496f7830cb3c4a726d62982969f1ec1e538e9de/lang/data/Twitter-HBS.zip"
OUT, NOTE = "results/T-35", "notes/T-35.md"
LATIN = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџш",
                 "a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š".split()))
LATIN.update({c.upper(): l.capitalize() for c, l in LATIN.items()})


def test_items():
    """(test set, language_Script, text)"""
    for label in ("bul_Cyrl", "mkd_Cyrl", "slv_Latn", "hrv_Latn", "bos_Latn", "srp_Cyrl"):
        for split in load_dataset(SIB200[0], label, revision=SIB200[1]).values():
            for text in split["text"]:
                yield "SIB-200", label, text
                if label == "srp_Cyrl":
                    yield "SIB-200", "srp_Latn", "".join(LATIN.get(c, c) for c in text)
    for row in load_dataset(UDHR[0], split="test", revision=UDHR[1]):
        if row["id"].split("_")[0] in LANGUAGES:
            yield "UDHR", row["id"], row["sentence"]
    rng = random.Random(SEED)
    archive = zipfile.ZipFile(io.BytesIO(requests.get(TWITTER, timeout=120).content))
    for user in json.loads(archive.read("Twitter-HBS.json")):
        tweets = " ".join(rng.sample(user["tweets"], 10))
        code = {"bs": "bos", "hr": "hrv", "sr": "srp", "me": "cnr"}[user["language"]]
        yield "Twitter", f"{code}_Latn", re.sub(r"https?://\S+|[@#]\w+|\bRT\b", " ", tweets)


def prepare(text, tool):
    text = " ".join(text.split())
    if tool.startswith("OpenLID"):         # the cleaning that its model card asks for
        text = re.sub(r"[^\w\s]|\d", "", text.lower())
    return text


def main():
    items = list(test_items())
    print(len(items), "texts")
    versions, rows, wrong = [], [], []
    for tool, (repo, file) in TOOLS.items():
        sha = HfApi().model_info(repo).sha
        versions.append(f"{tool}: `{repo}` / `{file}` at `{sha[:7]}`")
        model = fasttext.load_model(hf_hub_download(repo, file, revision=sha))
        predicted = [model.predict(prepare(text, tool), k=1)[0] for _, _, text in items]
        predicted = [p[0].removeprefix("__label__") if p else "none" for p in predicted]
        del model
        for key in dict.fromkeys((s, l) for s, l, _ in items):
            got = Counter(p for p, (s, l, _) in zip(predicted, items) if (s, l) == key)
            n, code = sum(got.values()), key[1].split("_")[0]
            group = BCMS if code in BCMS else {code}
            rows.append({"test_set": key[0], "language": LANGUAGES[code], "script": key[1].split("_")[1], "tool": tool, "n": n,
                         "exact": round(got[key[1]] / n, 4),
                         "group": round(sum(c for p, c in got.items() if p.split("_")[0] in group) / n, 4)})
            wrong += [{"test_set": key[0], "true": key[1], "tool": tool, "predicted": p, "n": c}
                      for p, c in got.most_common() if p != key[1]]
        print(tool, "done", flush=True)

    os.makedirs(OUT, exist_ok=True)
    for name, data in (("accuracy", rows), ("errors", wrong)):
        with open(f"{OUT}/{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(data[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(data)

    cell = {(r["test_set"], r["language"], r["script"], r["tool"]): r for r in rows}
    table = ["Each cell: exact / group accuracy in %.", "", "| Test set | Language | Script | Texts | " + " | ".join(TOOLS) + " |",
             "|---" * (4 + len(TOOLS)) + "|"]
    for s, l, c in dict.fromkeys(k[:3] for k in cell):
        r = [cell[s, l, c, t] for t in TOOLS]
        table.append(f"| {s} | {l} | {c} | {r[0]['n']} | " + " | ".join(f"{100 * x['exact']:.1f} / {100 * x['group']:.1f}" for x in r) + " |")
    result = "\n".join(table + [""] + [f"- {v}" for v in versions]) + "\n"
    with open(NOTE, encoding="utf-8") as f:
        note = f.read().split("## Result")[0]
    with open(NOTE, "w", encoding="utf-8") as f:
        f.write(note + "## Result\n\n" + result)
    print(result)


if __name__ == "__main__":
    main()
