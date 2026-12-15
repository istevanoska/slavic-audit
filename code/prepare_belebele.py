import json, os
from collections import Counter
from datasets import load_dataset

langs = {"eng_Latn": "en", "bul_Cyrl": "bg", "hrv_Latn": "hr",
         "mkd_Cyrl": "mk", "slv_Latn": "sl", "srp_Cyrl": "sr"}
out = []
for cfg, code in langs.items():
    for r in load_dataset("facebook/belebele", cfg, split="test"):
        out.append({"lang": code, "source": "belebele_human",
                    "passage": r["flores_passage"], "question": r["question"],
                    "choices": [r["mc_answer1"], r["mc_answer2"], r["mc_answer3"], r["mc_answer4"]],
                    "answer": int(r["correct_answer_num"]) - 1})

os.makedirs("data/benchmarks", exist_ok=True)
with open("data/benchmarks/belebele_human.jsonl", "w", encoding="utf-8") as f:
    for x in out:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(Counter(x["lang"] for x in out))
