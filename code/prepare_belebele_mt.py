import json
from collections import Counter
from datasets import load_dataset

eng = load_dataset("facebook/belebele", "eng_Latn", split="test")
key_of_idx = [(r["link"], r["question_number"]) for r in eng]

langs = {"bul_Cyrl": "bg", "hrv_Latn": "hr", "mkd_Cyrl": "mk", "slv_Latn": "sl", "srp_Cyrl": "sr"}
out = []
for cfg, code in langs.items():
    human = {(r["link"], r["question_number"]): r for r in load_dataset("facebook/belebele", cfg, split="test")}
    mt = [json.loads(l) for l in open(f"data/mt/belebele_mt_qa_{cfg}.jsonl", encoding="utf-8")]
    for m in mt:
        h = human[key_of_idx[m["idx"]]]
        assert int(h["correct_answer_num"]) - 1 == m["answer"]
        out.append({"lang": code, "source": "belebele_mt", "id": f"{h['link']}#{h['question_number']}", "passage": h["flores_passage"],
                    "question": m["question"], "choices": m["choices"], "answer": m["answer"]})

with open("data/benchmarks/belebele_mt.jsonl", "w", encoding="utf-8") as f:
    for x in out:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(Counter(x["lang"] for x in out))
