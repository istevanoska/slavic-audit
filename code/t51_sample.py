import json, csv, random, os
from datasets import load_dataset

SEED = 20261215
eng = load_dataset("facebook/belebele", "eng_Latn", split="test")
random.seed(SEED)
picked = sorted(random.sample(range(900), 30))

os.makedirs("results/T-51", exist_ok=True)
for tgt in ["bul_Cyrl", "hrv_Latn", "mkd_Cyrl", "slv_Latn", "srp_Cyrl"]:
    rows = [json.loads(l) for l in open(f"data/mt/belebele_mt_qa_{tgt}.jsonl", encoding="utf-8")]
    with open(f"results/T-51/review_{tgt}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["idx", "correct", "question_en", "question_mt",
                    "A_en", "A_mt", "B_en", "B_mt", "C_en", "C_mt", "D_en", "D_mt",
                    "answer_changing_error (yes/no)", "note"])
        for i in picked:
            r, e = rows[i], eng[i]
            en = [e[f"mc_answer{k}"] for k in range(1, 5)]
            line = [i, "ABCD"[r["answer"]], e["question"], r["question"]]
            for k in range(4):
                line += [en[k], r["choices"][k]]
            w.writerow(line + ["", ""])
print("seed", SEED, "items", picked)

