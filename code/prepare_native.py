import json, os
from collections import Counter
from datasets import load_dataset

out = []

exams = load_dataset("mhardalov/exams", "multilingual", split="test")
ex_langs = {"Bulgarian": "bg", "Croatian": "hr", "North Macedonian": "mk", "Serbian": "sr"}
skipped = Counter()
for r in exams:
    lang = r["info"]["language"]
    if lang not in ex_langs:
        continue
    labels = r["question"]["choices"]["label"]
    if r["answerKey"] not in labels:
        skipped[ex_langs[lang]] += 1
        continue
    out.append({"lang": ex_langs[lang], "source": "exams", "question": r["question"]["stem"],
                "choices": r["question"]["choices"]["text"], "answer": labels.index(r["answerKey"])})

inc_langs = {"Bulgarian": "bg", "Croatian": "hr", "North Macedonian": "mk", "Serbian": "sr"}
for name, code in inc_langs.items():
    for r in load_dataset("CohereLabs/include-base-44", name, split="test"):
        out.append({"lang": code, "source": "include", "question": r["question"],
                    "choices": [r["option_a"], r["option_b"], r["option_c"], r["option_d"]],
                    "answer": int(r["answer"])})

piqa_langs = {"bul_cyrl": "bg", "hrv_latn": "hr", "mkd_cyrl": "mk", "slv_latn": "sl", "srp_cyrl": "sr"}
for cfg, code in piqa_langs.items():
    for r in load_dataset("mrlbenchmarks/global-piqa-nonparallel", cfg, split="test"):
        out.append({"lang": code, "source": "global_piqa", "question": r["prompt"],
                    "choices": [r["solution0"], r["solution1"]], "answer": int(r["label"])})

os.makedirs("data/benchmarks", exist_ok=True)
with open("data/benchmarks/native.jsonl", "w", encoding="utf-8") as f:
    for x in out:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")

print("items:", Counter((x["source"], x["lang"]) for x in out))
print("exams skipped (no valid answer):", skipped)

